"""V5: nce_arch, a config-driven predictor architecture sweep.

Use train(..., objective="nce_arch", arch="deep") (arch is required for
this objective). The loss, embedding space and OPF are unchanged from nce.
ArchConfig defaults: depth=2 linear encoder layers (including the final
384-dimensional projection), width=768, head_hidden_width=256,
residual=False, norm="none", dropout=0.0, name=None (derived automatically).
Residual shortcuts apply to encoder hidden layers; mismatched input widths
use a bias-free projection. Norm and dropout affect encoder and head hidden
activations only; output projections stay linear. Existing nce_weight=1.0
and temperature=0.07 defaults are unchanged.

Presets: base, deep (depth=4), wide (width=1536), residual (shortcuts on).
Compare one architectural change at a time against base on the frozen split
to see whether predictor capacity/conditioning improves retrieval without
degrading failure-mode classification.
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict, dataclass, fields, replace
from itertools import product

import torch
from torch import nn
from torch.nn import functional as F


@dataclass(frozen=True)
class ArchConfig:
    depth: int = 2
    width: int = 768
    head_hidden_width: int = 256
    residual: bool = False
    norm: str = "none"
    dropout: float = 0.0
    name: str | None = None

    def __post_init__(self):
        for field, minimum in (("depth", 2), ("width", 1), ("head_hidden_width", 1)):
            value = getattr(self, field)
            if type(value) is not int or value < minimum:
                raise ValueError(f"arch {field} must be an integer >= {minimum}")
        if type(self.residual) is not bool:
            raise ValueError("arch residual must be a bool")
        if not isinstance(self.norm, str) or self.norm not in ("none", "layernorm"):
            raise ValueError("arch norm must be 'none' or 'layernorm'")
        if (type(self.dropout) not in (int, float)
                or not 0 <= self.dropout < 1):
            raise ValueError("arch dropout must be a number in [0, 1)")
        object.__setattr__(self, "dropout", float(self.dropout))
        if self.name is None:
            if (self.depth, self.width, self.head_hidden_width, self.residual,
                    self.norm, self.dropout) == (2, 768, 256, False, "none", 0.0):
                name = "base"
            else:
                name = (f"d{self.depth}-w{self.width}-h{self.head_hidden_width}"
                        f"-r{int(self.residual)}-{self.norm}-p{self.dropout:g}")
            object.__setattr__(self, "name", name)
        elif not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("arch name must be a nonempty string or None")

    @classmethod
    def from_dict(cls, data: Mapping) -> ArchConfig:
        if not isinstance(data, Mapping):
            raise ValueError("arch config must be a mapping")
        unknown = data.keys() - {field.name for field in fields(cls)}
        if unknown:
            raise ValueError(f"unknown arch config fields: {', '.join(sorted(map(str, unknown)))}")
        return cls(**data)

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True)

    @classmethod
    def from_json(cls, data: str) -> ArchConfig:
        try:
            config = json.loads(data)
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid arch JSON") from exc
        return cls.from_dict(config)

    @classmethod
    def from_preset(cls, name: str) -> ArchConfig:
        if not isinstance(name, str) or name not in PRESETS:
            raise ValueError(f"unknown arch preset {name!r}; choose from {', '.join(PRESETS)}")
        return PRESETS[name]


PRESETS = {
    "base": ArchConfig(),
    "deep": ArchConfig(depth=4, name="deep"),
    "wide": ArchConfig(width=1536, name="wide"),
    "residual": ArchConfig(residual=True, name="residual"),
}


def resolve_arch(arch: ArchConfig | Mapping | str) -> ArchConfig:
    if isinstance(arch, ArchConfig):
        return arch
    if isinstance(arch, str):
        return ArchConfig.from_preset(arch)
    if isinstance(arch, Mapping):
        return ArchConfig.from_dict(arch)
    raise ValueError("arch must be an ArchConfig, a config dict or a preset name")


def _hidden(in_dim: int, out_dim: int, norm: str, dropout: float) -> list[nn.Module]:
    layers: list[nn.Module] = [nn.Linear(in_dim, out_dim)]
    if norm == "layernorm":
        layers.append(nn.LayerNorm(out_dim))
    layers.append(nn.GELU())
    if dropout:
        layers.append(nn.Dropout(dropout))
    return layers


class ResidualBlock(nn.Module):
    """A hidden transform with an identity or dimension-matching shortcut."""

    def __init__(self, in_dim: int, out_dim: int, *, norm: str = "none", dropout: float = 0.0):
        super().__init__()
        self.hidden = nn.Sequential(*_hidden(in_dim, out_dim, norm, dropout))
        self.skip = nn.Identity() if in_dim == out_dim else nn.Linear(in_dim, out_dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.skip(x) + self.hidden(x)


def build_predictor(in_dim: int, out_dim: int, k: int, r: int,
                    arch: ArchConfig | Mapping | str) -> tuple[nn.Sequential, nn.ModuleList]:
    """Build encoder then heads, retaining legacy RNG order and keys for base."""
    cfg = resolve_arch(arch)
    layers: list[nn.Module] = []
    dim = in_dim
    for _ in range(cfg.depth - 1):
        if cfg.residual:
            layers.append(ResidualBlock(dim, cfg.width, norm=cfg.norm, dropout=cfg.dropout))
        else:
            layers.extend(_hidden(dim, cfg.width, cfg.norm, cfg.dropout))
        dim = cfg.width
    layers.append(nn.Linear(dim, out_dim))
    encoder = nn.Sequential(*layers)
    heads = nn.ModuleList(
        nn.Sequential(*_hidden(out_dim, cfg.head_hidden_width, cfg.norm, cfg.dropout),
                      nn.Linear(cfg.head_hidden_width, r))
        for _ in range(k)
    )
    return encoder, heads


def nce_loss(prediction: torch.Tensor, target: torch.Tensor, temperature: float = 0.07) -> torch.Tensor:
    """Same in-batch cosine InfoNCE as model.train's original nce arm."""
    z = F.normalize(prediction, dim=-1)
    logits = z @ F.normalize(target, dim=-1).T / temperature
    return F.cross_entropy(logits, torch.arange(len(prediction), device=prediction.device))


def sweep_grid(depths: Iterable[int], widths: Iterable[int],
               residuals: Iterable[bool]) -> Iterator[ArchConfig]:
    """Yield the Cartesian product in input order, dropping duplicate names."""
    seen = set()
    for depth, width, residual in product(depths, widths, residuals):
        cfg = ArchConfig(depth=depth, width=width, residual=residual)
        name = f"d{depth}-w{width}-r{int(residual)}"
        if name not in seen:
            seen.add(name)
            yield replace(cfg, name=name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", required=True, help="print presets and default grid")
    parser.parse_args()
    print(json.dumps({
        "presets": {name: cfg.to_dict() for name, cfg in PRESETS.items()},
        "grid": [cfg.to_dict() for cfg in sweep_grid((2, 4), (768, 1536), (False, True))],
    }, indent=2))


if __name__ == "__main__":
    main()
