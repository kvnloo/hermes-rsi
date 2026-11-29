"""V2: standardized-slice SIGReg for the composed predicted latent.

Use train(objective="sigreg", sigreg_weight=1.0, sigreg_num_slices=256,
sigreg_knots=17). The added term uses a fresh sketch per eligible batch and
does not use InfoNCE. Batches with fewer than four samples skip it.

Inspired by Balestriero and LeCun (2025), arXiv:2511.08544v3, section 4.2.3:
https://arxiv.org/abs/2511.08544
The full [-5, 5] trapezoid grid and Gaussian window follow the paper's code
listing; the reference EppsPulley implementation uses a folded [0, 3] grid.

Per-slice population standardization is specific to this experiment, not the
authors' SIGReg: it tests marginal shape, not raw latent mean or covariance.
Exactly constant projections incur positive loss but are stationary points.
The finite-sample, batch-scaled statistic is not expected to vanish exactly
under the null. The experiment tests whether adding this Gaussian-shape
pressure to the MSE arm improves frozen-split retrieval without hurting mode
accuracy.
"""
from __future__ import annotations

import torch


def make_generator(device: torch.device, seed: int) -> torch.Generator:
    """Create an independent stream; MPS has no portable device generator."""
    device = torch.device(device)
    return torch.Generator(device="cpu" if device.type == "mps" else device).manual_seed(seed)


def sigreg_loss(
    z: torch.Tensor, *, generator: torch.Generator,
    num_slices: int = 256, knots: int = 17,
) -> torch.Tensor:
    """Mean of N times the integrated squared ECF error on random unit slices.

    z: (N, D) floating-point composed predictions, not normalized embeddings.
    Direction sampling is nondifferentiable; the projection, standardization,
    characteristic function and quadrature remain differentiable in z.
    """
    if z.ndim != 2 or z.shape[1] == 0:
        raise ValueError("SIGReg expects a nonempty feature dimension in (N, D)")
    if num_slices < 1 or knots < 3:
        raise ValueError("SIGReg requires at least one slice and three knots")
    n, d = z.shape
    if n < 4:
        return z.sum() * 0.0

    # Keep reductions in at least float32, and move only the sampled directions
    # if the generator cannot live on the input device (notably MPS).
    if z.dtype in (torch.float16, torch.bfloat16):
        z = z.float()
    directions = torch.randn(
        (d, num_slices), generator=generator, device=generator.device, dtype=z.dtype,
    ).to(z.device)
    directions = directions / directions.norm(dim=0, keepdim=True).clamp_min(1e-12)

    projected = z @ directions
    centered = projected - projected.mean(dim=0, keepdim=True)
    # Clamp variance before sqrt to give constant columns finite gradients.
    variance = centered.square().mean(dim=0, keepdim=True)
    standardized = centered / variance.clamp_min(1e-12).sqrt()

    t = torch.linspace(-5.0, 5.0, knots, device=z.device, dtype=z.dtype)
    phi = torch.exp(-0.5 * t.square())
    angles = standardized.unsqueeze(-1) * t
    error = (angles.cos().mean(dim=0) - phi).square() + angles.sin().mean(dim=0).square()
    # Real-valued ECF components also work on devices without complex support.
    integrand = error * phi
    integral = ((integrand[:, :-1] + integrand[:, 1:]) * (0.5 * (10.0 / (knots - 1)))).sum(dim=-1)
    return n * integral.mean()
