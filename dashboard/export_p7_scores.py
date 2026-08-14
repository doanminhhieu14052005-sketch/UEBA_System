"""Export actual P7 development scores for the local dashboard.

This is intentionally a separate, explicit step. It does not edit train.py or
overwrite result JSON from other team members. Running VAE can take several
minutes on CPU because it re-fits the deterministic selected configuration.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ueba import store  # noqa: E402
from ueba.models import tao  # noqa: E402
from ueba.preprocess import TienXuLy  # noqa: E402


P7_MODELS = ("iforest", "lof", "vae", "copula", "ecod")
ALL_GROUPS = ["g1", "g2", "g3", "g4", "g5"]
MODEL_GROUPS = {
    "iforest": ALL_GROUPS,
    "lof": ALL_GROUPS,
    "vae": ALL_GROUPS,
    # Must match the exact P7 result JSON displayed by the dashboard.
    "copula": ["g3", "g5"],
    "ecod": ALL_GROUPS,
}


def load_matrix(groups: list[str]) -> tuple[pd.DataFrame, np.ndarray]:
    dev = store.nap_khong_nhan(ALL_GROUPS, "dev")
    prep = TienXuLy.doc()
    transformed = prep.ap_dung(dev)
    generated = [column for column in prep.cot if column not in store.cot(ALL_GROUPS)]
    columns = [column for column in prep.cot if column in store.cot(groups) or column in generated]
    return dev, transformed[columns].to_numpy(np.float64)


def build_model(name: str):
    if name == "iforest":
        return tao("iforest", n_cay=256, max_mau=256, seed=20260805)
    if name == "lof":
        return tao("lof", k=20)
    if name == "vae":
        return tao("vae", latent=16, epochs=1000, batch=1024, lr=1e-3, beta=1.0, L=16, kien_nhan=20, seed=20260805)
    if name == "copula":
        return tao("copula")
    if name == "ecod":
        return tao("ecod")
    raise ValueError(name)


def export_one(name: str, dev: pd.DataFrame, X: np.ndarray, output_dir: Path, force: bool) -> Path:
    target = output_dir / f"{name}__dev.parquet"
    if target.exists() and not force:
        print(f"BO QUA {target.name}: da co; dung --force de tao lai", flush=True)
        return target
    model = build_model(name)
    print(f"Fit va cham diem {name} tren {len(X):,} user-ngay...", flush=True)
    if name == "vae":
        model.fit(X, user=dev["user"].to_numpy())
    else:
        model.fit(X)
    score = model.diem(X)
    out = dev[["user", "day", "tenure", "tap"]].copy()
    out["model"] = name
    out["score"] = score
    out["score_hop_le"] = np.isfinite(score)
    target.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(target, index=False)
    print(f"Da ghi {target}", flush=True)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Export score P7 that cho dashboard UEBA")
    parser.add_argument("--models", default=",".join(P7_MODELS),
                        help="iforest,lof,vae,copula,ecod")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data" / "ueba-dashboard" / "scores")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    names = tuple(item.strip().lower() for item in args.models.split(",") if item.strip())
    invalid = sorted(set(names) - set(P7_MODELS))
    if invalid:
        parser.error(f"model khong hop le: {', '.join(invalid)}")
    for name in names:
        dev, matrix = load_matrix(MODEL_GROUPS[name])
        export_one(name, dev, matrix, args.output_dir, args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
