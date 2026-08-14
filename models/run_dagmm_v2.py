"""DAGMM v2: experiment moi, khong ghi de baseline P7.

Cau hinh da chot truoc khi chay: day_du/88 cot, latent=8, GMM=6, hidden
96->32, estimation dropout=0.2, 5 seed. Ket qua chi duoc chap nhan neu qua
mot trong hai gate: standalone manh, hoac uplift ensemble Copula+VAE.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.aggregate_dagmm_p7 import (  # noqa: E402
    aggregate_percentile_ranks, seed_stability_report,
)
from ueba import store  # noqa: E402
from ueba.config import CFG  # noqa: E402
from ueba.danh_gia import bang_day_du  # noqa: E402
from ueba.models import tao  # noqa: E402
from ueba.models.co_ban import dau_van_tay, dau_van_tay_cot, thu_hang_giua  # noqa: E402
from ueba.models.khoi_phat import diem_khoi_phat, kiem_lo_tenure, nen_dan_so_tu_dev  # noqa: E402
from ueba.preprocess import TienXuLy  # noqa: E402

SEEDS = (20260820, 20260821, 20260822, 20260823, 20260824)
MODEL_KW = dict(latent=8, n_gmm=6, hidden=(96, 32), dropout_est=0.2,
                epochs=120, kien_nhan=15, batch=512, lr=1e-3,
                lambda_energy=0.1, lambda_cov=0.005, ridge=1e-5)
CACHE = ROOT / "data" / "ueba-dashboard" / "dagmm-v2"
RESULT = ROOT / "models" / "ket_qua" / "dagmm_v2__goc__c1__day_du__aggregate.json"
PILOT_RESULT = ROOT / "models" / "ket_qua" / "dagmm_v2__goc__c1__day_du__pilot.json"
REFERENCE = ROOT / "models" / "ket_qua" / "diem"

# Dong bang truoc khi chay v2; khong suy ra lai tu bang ket qua sau nay.
STANDALONE_GATE = {
    "precision_at_k_min": 0.249569707401033,
    "incident_recall_min": 0.95,
    "macro_recall_min": 0.25,
    "onset_precision_at_k_min": 0.10,
}


def load_full_matrix() -> tuple[pd.DataFrame, pd.DataFrame]:
    groups = ["g1", "g2", "g3", "g4", "g5"]
    dev = store.nap(groups, "dev")
    features = TienXuLy.doc().ap_dung(dev)
    assert features.shape[1] == 88, f"DAGMM v2 day_du phai co 88 cot, nhan {features.shape[1]}"
    return dev, features


def cache_path(seed: int) -> Path:
    return CACHE / f"dagmm_v2__goc__c1__day_du__s{seed}.npy"


def fit_seed(X: np.ndarray, users: np.ndarray, seed: int, *, force: bool) -> np.ndarray:
    path = cache_path(seed)
    if path.exists() and not force:
        score = np.load(path)
        assert score.shape == (len(X),) and np.isfinite(score).all()
        return score.astype("float64", copy=False)
    model = tao("dagmm", seed=seed, **MODEL_KW)
    started = time.time()
    model.fit(X, user=users)
    score = model.diem(X)
    assert score.shape == (len(X),) and np.isfinite(score).all()
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, score)
    print(f"seed={seed} xong trong {time.time() - started:.1f}s", flush=True)
    return score


def metric_values(metric: dict) -> dict[str, float]:
    onset = metric.get("diem_khoi_phat") or {}
    return {
        "precision_at_k": float(metric["diem_tho"]["precision_at_k"]["ky_vong"]),
        "incident_recall": float(metric["diem_tho"]["incident_recall"]["ty_le"]),
        "macro_recall": float(metric["diem_tho"]["macro_recall"]),
        "onset_precision_at_k": float(onset.get("precision_at_k", {}).get("ky_vong", 0.0)),
    }


def evaluate_standalone_gate(values: dict[str, float]) -> dict:
    checks = {name: values[name.removesuffix("_min")] >= threshold
              for name, threshold in STANDALONE_GATE.items()}
    return {"thresholds": STANDALONE_GATE, "checks": checks, "passed": all(checks.values())}


def evaluate_uplift_gate(base: dict[str, float], trial: dict[str, float]) -> dict:
    # Khong doi precision lay recall: ca bon chi so deu khong duoc lui; it nhat
    # precision hoac macro phai tang >= 1 diem phan tram.
    delta = {key: trial[key] - base[key] for key in base}
    no_regression = all(value >= -1e-12 for value in delta.values())
    material = delta["precision_at_k"] >= 0.01 or delta["macro_recall"] >= 0.01
    return {"delta": delta, "no_regression": no_regression,
            "material_uplift": material, "passed": no_regression and material}


def _load_score(path: Path, n: int) -> np.ndarray:
    score = np.asarray(np.load(path), dtype="float64")
    assert score.shape == (n,) and np.isfinite(score).all(), f"score tham chieu loi: {path}"
    return score


def ensemble_metrics(dev: pd.DataFrame, dagmm: np.ndarray) -> tuple[dict, dict]:
    copula = _load_score(REFERENCE / "copula__ca_nhan.npy", len(dev))
    vae = np.mean([thu_hang_giua(_load_score(REFERENCE / f"vae__ca_nhan__s{s}.npy", len(dev)))
                   for s in (1, 2, 3, 4, 5)], axis=0)
    pair = np.median(np.vstack([thu_hang_giua(copula), vae]), axis=0)
    trio = np.median(np.vstack([thu_hang_giua(copula), vae,
                                thu_hang_giua(dagmm)]), axis=0)

    def full(score: np.ndarray) -> dict:
        raw = bang_day_du(dev, score, boot=False)
        onset_score = diem_khoi_phat(dev, score, nen_dan_so=nen_dan_so_tu_dev(dev, score))
        assert len(kiem_lo_tenure(dev, onset_score)) == 0, "onset score bi gan co tenure"
        return {"diem_tho": raw, "diem_khoi_phat": bang_day_du(dev, onset_score, boot=False)}

    return full(pair), full(trio)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true", help="chi chay seed dau; khong ra quyet dinh gate")
    parser.add_argument("--scores-only", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    dev, frame = load_full_matrix()
    X, users = frame.to_numpy("float64"), dev["user"].to_numpy()
    seeds = SEEDS[:1] if args.pilot else SEEDS
    scores = []
    for seed in seeds:
        path = cache_path(seed)
        if args.scores_only and not path.exists():
            raise FileNotFoundError(path)
        scores.append(fit_seed(X, users, seed, force=args.force))
    aggregate = aggregate_percentile_ranks(scores)
    raw = bang_day_du(dev, aggregate, boot=not args.pilot)
    onset_score = diem_khoi_phat(dev, aggregate,
                                 nen_dan_so=nen_dan_so_tu_dev(dev, aggregate))
    leakage = kiem_lo_tenure(dev, onset_score)
    onset = None if len(leakage) else bang_day_du(dev, onset_score, boot=False)
    if args.pilot:
        decision = {"status": "pilot_no_gate"}
        ensemble = None
    else:
        assert onset is not None, "khong duoc ra quyet dinh khi onset score bi gan co"
        standalone_input = metric_values({"diem_tho": raw, "diem_khoi_phat": onset})
        pair, trio = ensemble_metrics(dev, aggregate)
        uplift = evaluate_uplift_gate(metric_values(pair), metric_values(trio))
        standalone = evaluate_standalone_gate(standalone_input)
        accepted = standalone["passed"] or uplift["passed"]
        decision = {"status": "accepted" if accepted else "rejected",
                    "standalone": standalone, "ensemble_uplift": uplift,
                    "rule": "standalone OR ensemble_uplift"}
        ensemble = {"copula_vae": pair, "copula_vae_dagmm_v2": trio}
    report = {
        "mo_hinh": "dagmm_v2", "phase": "P7-v2", "tap": "dev", "nhanh": "day_du",
        "n_dong": len(dev), "n_cot": X.shape[1], "cot_md5": dau_van_tay_cot(frame.columns),
        "config": {**MODEL_KW, "hidden": list(MODEL_KW["hidden"]), "seeds": list(seeds)},
        "aggregation": {"method": "median_percentile_rank", "score_md5": dau_van_tay(aggregate)},
        "diem_tho": raw, "diem_khoi_phat": onset,
        "khoi_phat_bi_gan_co": bool(len(leakage)),
        "on_dinh_seed": None if args.pilot else seed_stability_report(dev, scores),
        "ensemble": ensemble, "decision": decision,
        "moi_truong": {"python": platform.python_version(), "numpy": np.__version__,
                        "pandas": pd.__version__},
        "ghi_chu": "Development only; pilot khong duoc dung de chon model.",
    }
    target = PILOT_RESULT if args.pilot else RESULT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Da ghi {target}; P@{CFG.k('dev')}={raw['precision_at_k']['ky_vong']:.2%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
