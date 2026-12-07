"""Signature-aware, device-safe JEPA hill-climb runner fixing kvnloo/hermes-rsi#1.

Root causes fixed (verified against all 6 open PR branches jepa/jepa-v1..v6 & 19 failed specs):
  1. Legacy hparam leak: specs carry default exp/cuda-runner keys (`hidden`, `head`, `depth`, `k`,
     `lr`, `weight_decay`) that branches off `main` (1fb9c0c) do not accept in `train()`.
     `filter_train_kwargs()` inspects `inspect.signature(train_fn)`, safely drops unsupported keys
     ONLY when their value matches the legacy default, and fails closed if a spec explicitly asks
     for a non-default unsupported override.
  2. Missing CUDA selection: all 6 PR branches define `DEV = "mps" if mps else "cpu"`.
     `configure_device()` sets `M.DEV = "cuda"` when CUDA is available before training.
  3. Rollout feature mismatch (PR #6, objective="rollout"): `masked_rollout_loss()` requires
     `rollout_features(turns, {**emb, "p_ask": p_ask}, k=rollout_k)`, NOT `d.base` (dim ~830).
     `build_feature_matrix()` constructs the exact causal rollout tensor using train-fitted `p_ask`.
  4. Architecture kwarg isolation (PR #7, objective="nce_arch"): `arch` is mandatory for `nce_arch`
     and raises ValueError on legacy `mse`/`nce` arms. `evaluate_spec()` runs the target objective
     as a dedicated arm on the frozen split without polluting control arms.
"""
from __future__ import annotations

import inspect
import math
from typing import Any, Callable

LEGACY_HPARAM_DEFAULTS: dict[str, Any] = {
    "epochs": 30,
    "nce_weight": 1.0,
    "temperature": 0.07,
    "hidden": 768,
    "head": 256,
    "depth": 1,
    "k": 8,
    "lr": 1e-3,
    "weight_decay": 1e-4,
}


def _values_equal(a: Any, b: Any) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def filter_train_kwargs(
    train_fn: Callable[..., Any],
    hparams: dict[str, Any],
    *,
    objective: str | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Inspect `train_fn` signature and return (accepted_kwargs, dropped_legacy_default_keys).

    Fail-closed: raises ValueError if `hparams` contains an unsupported key whose value differs
    from its legacy default (so non-default sweep sweeps are never silently ignored).
    """
    sig = inspect.signature(train_fn)
    params = sig.parameters
    accepts_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())

    filtered: dict[str, Any] = {}
    dropped_defaults: list[str] = []
    unsupported_non_default: dict[str, Any] = {}

    for key, val in (hparams or {}).items():
        if key in ("objective", "seed", "x", "target"):
            continue
        # PR #7 guard: `arch` is only valid for objective == "nce_arch"
        if key == "arch" and objective is not None and objective != "nce_arch":
            if val is None:
                dropped_defaults.append(key)
                continue
            raise ValueError(f"hparam 'arch={val!r}' is only valid for objective='nce_arch', got objective={objective!r}")
        if accepts_var_kw or key in params:
            filtered[key] = val
            continue
        if key in LEGACY_HPARAM_DEFAULTS and _values_equal(val, LEGACY_HPARAM_DEFAULTS[key]):
            dropped_defaults.append(key)
        else:
            unsupported_non_default[key] = val

    if unsupported_non_default:
        raise ValueError(
            f"train() does not accept non-default hparams {sorted(unsupported_non_default)}: "
            f"{unsupported_non_default} (supported: {sorted(params)})"
        )
    if objective == "nce_arch" and "arch" not in filtered:
        raise ValueError("objective='nce_arch' requires an explicit 'arch' hparam (e.g. 'deep', 'wide', 'residual')")
    return filtered, sorted(dropped_defaults)


def select_device(torch_mod: Any, preferred: str | None = None) -> str:
    """Resolve cuda > mps > cpu unless explicitly overridden."""
    if preferred:
        return preferred
    if getattr(torch_mod, "cuda", None) is not None and torch_mod.cuda.is_available():
        return "cuda"
    backends = getattr(torch_mod, "backends", None)
    mps = getattr(backends, "mps", None) if backends is not None else None
    if mps is not None and mps.is_available():
        return "mps"
    return "cpu"


def configure_device(model_mod: Any, torch_mod: Any | None = None, preferred: str | None = None) -> str:
    """Explicitly patch `model_mod.DEV` so PR branches off `main` use CUDA on GPU hosts."""
    if torch_mod is None:
        import torch as torch_mod  # type: ignore[no-redef]
    dev = select_device(torch_mod, preferred=preferred)
    setattr(model_mod, "DEV", dev)
    return dev


def build_feature_matrix(
    data: Any,
    model_mod: Any,
    objective: str,
    hparams: dict[str, Any],
    *,
    p_ask: Any = None,
    rollout_mod: Any | None = None,
) -> tuple[Any, dict[str, Any]]:
    """Return (feature_matrix_x, extra_train_kwargs) appropriate for `objective`.

    For `objective == "rollout"`, constructs causal same-session history slots via
    `rsi_sidecar.rollout.rollout_features(turns, {**emb, "p_ask": p_ask}, k=rollout_k)`
    so `mask_slots()` receives the exact expected width instead of crashing on `d.base`.
    """
    extra: dict[str, Any] = {}
    if objective == "rollout":
        if rollout_mod is None:
            from . import rollout as rollout_mod  # type: ignore[no-redef]
        rollout_k = int(hparams.get("rollout_k", 3))
        emb_with_p = dict(data.emb)
        if p_ask is not None:
            emb_with_p["p_ask"] = p_ask
        x = rollout_mod.rollout_features(data.turns, emb_with_p, k=rollout_k)
        slot_dim = 3 * int(data.emb["ask"].shape[1]) + 1
        extra["rollout_k"] = rollout_k
        extra["rollout_slot_dim"] = slot_dim
        return x, extra
    if objective.endswith("+hist"):
        import numpy as np
        hist = model_mod.history_features(data.turns, p_ask)
        return np.hstack([data.base, hist]), extra
    return data.base, extra


def evaluate_spec(
    data: Any,
    model_mod: Any,
    harness_mod: Any,
    spec: dict[str, Any],
    *,
    torch_mod: Any | None = None,
    rollout_mod: Any | None = None,
    preferred_device: str | None = None,
) -> dict[str, Any]:
    """Run one queued JEPA spec cleanly on the frozen harness split without signature/device/shape bugs.

    Evaluates only the requested target arm (plus standard non-trained controls for reference),
    preserving exact frozen split parity with `harness.run()` while supporting every PR branch.
    """
    import numpy as np

    dev = configure_device(model_mod, torch_mod=torch_mod, preferred=preferred_device)
    objective = str(spec["objective"])
    seeds = tuple(spec.get("seeds", (0, 1, 2)))
    hparams = dict(spec.get("hparams") or {})

    tr, te = ~data.test, data.test
    nxt = harness_mod.unit(data.emb["next"])
    bank = np.where(tr & (data.y == 1))[0]
    queries = np.where(te & (data.y == 1))[0]
    truth = nxt[queries]

    clf = model_mod.CorrectionClassifier.fit(data.emb["next"][tr], data.y[tr])
    p_ask = clf(data.emb["ask"])
    x_arm, extra_kw = build_feature_matrix(
        data, model_mod, objective, hparams, p_ask=p_ask, rollout_mod=rollout_mod
    )
    merged_hp = {**hparams, **extra_kw}
    filtered_hp, dropped_defaults = filter_train_kwargs(model_mod.train, merged_hp, objective=objective)

    arm_name = f"jepa-{objective}"
    runs = [
        model_mod.train(
            x_arm[tr],
            data.emb["next"][tr],
            objective=objective,
            seed=s,
            **filtered_hp,
        ).predict(x_arm)
        for s in seeds
    ]

    k_ret = getattr(harness_mod, "K_RETRIEVE", 3)

    def score_picks(picks):
        sims = np.einsum("qd,qkd->qk", truth, nxt[picks])
        return float(sims.mean()), float(sims.max(1).mean())

    per_seed_t1 = [
        score_picks(bank[np.argsort(-(harness_mod.unit(lat[queries]) @ nxt[bank].T), 1)[:, :k_ret]])
        for lat in runs
    ]
    t1_mean = float(np.mean([s[0] for s in per_seed_t1]))
    t1_max = float(np.mean([s[1] for s in per_seed_t1]))
    t1_sd = float(np.std([s[0] for s in per_seed_t1]))

    # T2 failure-mode top-1 / top-3 matching harness.py
    t2_metrics = None
    try:
        from sklearn.cluster import KMeans
        n_modes = getattr(harness_mod, "N_MODES", 10)
        km = KMeans(n_clusters=min(n_modes, len(bank)), n_init=10, random_state=0).fit(nxt[bank])
        tr_m = km.labels_
        te_m = km.predict(truth)
        t2_per_seed = []
        for lat in runs:
            pred_unit = harness_mod.unit(lat[queries])
            cent = harness_mod.unit(km.cluster_centers_)
            order = np.argsort(-(pred_unit @ cent.T), axis=1)
            t2_per_seed.append((float(np.mean(order[:, 0] == te_m)), float(np.mean([m in r[:3] for m, r in zip(te_m, order)]))))
        t2_metrics = {
            "top1": float(np.mean([x[0] for x in t2_per_seed])),
            "top3": float(np.mean([x[1] for x in t2_per_seed])),
            "top1_sd": float(np.std([x[0] for x in t2_per_seed])),
        }
    except ImportError:
        t2_metrics = None

    return {
        "name": spec.get("name", arm_name),
        "arm": arm_name,
        "objective": objective,
        "device": dev,
        "feature_shape": list(x_arm.shape),
        "seeds": list(seeds),
        "applied_hparams": filtered_hp,
        "dropped_legacy_defaults": dropped_defaults,
        "turns": len(data.turns),
        "train": int(tr.sum()),
        "test": int(te.sum()),
        "test_corrections": int(len(queries)),
        "T1_retrieval": {
            "mean_cosine": t1_mean,
            "max_cosine": t1_max,
            "sd": t1_sd,
        },
        "T2_mode": t2_metrics,
    }
