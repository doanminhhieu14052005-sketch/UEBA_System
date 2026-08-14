"""Aggregate va danh gia DAGMM P7 tren nhanh ``ca_nhan``.

Script nay khong sua ``train.py`` va khong ghi de JSON cua tung seed. No tai tao score
cho 5 seed theo cau hinh DAGMM da dang ky, cache score trong ``data/ueba-dashboard``,
roi moi aggregate *median percentile-rank*. Trung binh metric cua cac seed la sai vi do
khong phai score cua mot detector duy nhat.

Nguoi dung tu chay, vi moi seed phai fit lai DAGMM:

    .\\.venv\\Scripts\\python.exe models\\aggregate_dagmm_p7.py

Chi tong hop score cache da co (khong fit):

    .\\.venv\\Scripts\\python.exe models\\aggregate_dagmm_p7.py --scores-only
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

from ueba import store  # noqa: E402
from ueba.config import CFG  # noqa: E402
from ueba.danh_gia import bang_day_du  # noqa: E402
from ueba.models import tao  # noqa: E402
from ueba.models.co_ban import dau_van_tay, dau_van_tay_cot, thu_hang_giua  # noqa: E402
from ueba.models.khoi_phat import diem_khoi_phat, kiem_lo_tenure, nen_dan_so_tu_dev  # noqa: E402
from ueba.phan_chung import tuong_quan_diem  # noqa: E402
from ueba.preprocess import TienXuLy  # noqa: E402


NHANH = ("g3", "g5")
SEEDS = (20260810, 20260811, 20260812, 20260813, 20260814)
CACHE = ROOT / "data" / "ueba-dashboard" / "dagmm-p7"
RESULT = ROOT / "models" / "ket_qua" / "dagmm__goc__c1__ca_nhan__aggregate.json"
SCORE_EXPORT = ROOT / "data" / "ueba-dashboard" / "scores" / "dagmm__dev.parquet"
P8_SCORES = ROOT / "models" / "ket_qua" / "diem"


def load_personal_matrix() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Nap dung 42 cot cua P7 ``ca_nhan``, ke ca cot do preprocess sinh ra."""
    all_groups = ["g1", "g2", "g3", "g4", "g5"]
    dev = store.nap(all_groups, "dev")
    prep = TienXuLy.doc()
    transformed = prep.ap_dung(dev)
    generated = [column for column in prep.cot if column not in store.cot(all_groups)]
    columns = [column for column in prep.cot
               if column in store.cot(list(NHANH)) or column in generated]
    assert len(columns) == 42, f"DAGMM P7 ca_nhan phai co 42 cot, nhan {len(columns)}"
    return dev, transformed[columns]


def aggregate_percentile_ranks(scores: list[np.ndarray]) -> np.ndarray:
    """Median percentile-rank 5 seed; cao van co nghia la bat thuong hon."""
    assert scores, "can it nhat mot vector score"
    matrix = np.asarray(scores, dtype="float64")
    assert matrix.ndim == 2, f"score phai la ma tran seed x row, nhan {matrix.shape}"
    assert np.isfinite(matrix).all(), "khong aggregate score NaN/Inf"
    ranks = np.vstack([thu_hang_giua(row) for row in matrix])
    return np.median(ranks, axis=0)


def _cache_path(seed: int) -> Path:
    return CACHE / f"dagmm__goc__c1__ca_nhan__s{seed}.npy"


def load_or_fit_seed(X: np.ndarray, users: np.ndarray, seed: int, *,
                     scores_only: bool, force: bool) -> np.ndarray:
    path = _cache_path(seed)
    if path.exists() and not force:
        score = np.load(path)
        assert score.shape == (len(X),), f"{path.name} lech do dai score"
        assert np.isfinite(score).all(), f"{path.name} co NaN/Inf"
        print(f"  cache seed={seed}: {path.name}", flush=True)
        return score.astype("float64", copy=False)
    if scores_only:
        raise FileNotFoundError(f"thieu {path}; bo --scores-only de fit seed {seed}")

    print(f"  fit DAGMM seed={seed} tren {len(X):,} user-ngay x {X.shape[1]} feature...", flush=True)
    model = tao("dagmm", seed=seed)
    started = time.time()
    model.fit(X, user=users)
    score = model.diem(X)
    assert score.shape == (len(X),) and np.isfinite(score).all(), "DAGMM tra score khong hop le"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, score)
    print(f"  seed={seed}: {time.time() - started:.1f}s; da cache {path.name}", flush=True)
    return score.astype("float64", copy=False)


def _load_reference(path: Path, n_rows: int) -> np.ndarray:
    if not path.exists():
        raise FileNotFoundError(f"thieu score tham chieu {path}")
    score = np.asarray(np.load(path), dtype="float64")
    assert score.shape == (n_rows,), f"{path.name} lech do dai score"
    assert np.isfinite(score).all(), f"{path.name} co NaN/Inf"
    return score


def comparison_report(dev: pd.DataFrame, dagmm: np.ndarray) -> dict:
    """Do bo sung tin hieu tren dung P7 ca_nhan va cung population score."""
    copula = _load_reference(P8_SCORES / "copula__ca_nhan.npy", len(dev))
    vae_seeds = [_load_reference(P8_SCORES / f"vae__ca_nhan__s{seed}.npy", len(dev))
                 for seed in (1, 2, 3, 4, 5)]
    vae = np.mean([thu_hang_giua(score) for score in vae_seeds], axis=0)
    trio = np.median(np.vstack([thu_hang_giua(copula), vae, thu_hang_giua(dagmm)]), axis=0)
    return {
        "population": "P7/goc/c1/ca_nhan; cung user-day va 42 feature",
        "copula_vs_dagmm": tuong_quan_diem(dev, copula, dagmm, "copula", "dagmm"),
        "vae_vs_dagmm": tuong_quan_diem(dev, vae, dagmm, "vae_5seed", "dagmm"),
        "trio_median_rank_copula_vae_dagmm": bang_day_du(dev, trio, boot=True),
    }


def seed_stability_report(dev: pd.DataFrame, scores: list[np.ndarray]) -> dict:
    """Bao cao phuong sai metric va overlap Top-K, khong gop metric thanh score."""
    k = CFG.k("dev")
    rows = []
    top_sets = []
    for seed, score in zip(SEEDS, scores):
        metric = bang_day_du(dev, score, boot=False)
        rows.append({
            "seed": seed,
            "precision_at_k": metric["precision_at_k"]["ky_vong"],
            "incident_recall": metric["incident_recall"]["ty_le"],
            "macro_recall": metric["macro_recall"],
        })
        top_sets.append(set(np.argsort(-score, kind="stable")[:k].tolist()))
    values = pd.DataFrame(rows)
    overlap = [len(a & b) / k for i, a in enumerate(top_sets)
               for b in top_sets[i + 1:]]
    return {
        "per_seed": rows,
        "summary": {
            "precision_at_k_mean": float(values["precision_at_k"].mean()),
            "precision_at_k_std": float(values["precision_at_k"].std(ddof=1)),
            "incident_recall_mean": float(values["incident_recall"].mean()),
            "incident_recall_std": float(values["incident_recall"].std(ddof=1)),
            "macro_recall_mean": float(values["macro_recall"].mean()),
            "macro_recall_std": float(values["macro_recall"].std(ddof=1)),
            "top_k_overlap_pairwise_mean": float(np.mean(overlap)),
            "top_k_overlap_pairwise_min": float(np.min(overlap)),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate va danh gia DAGMM P7 5 seed")
    parser.add_argument("--scores-only", action="store_true", help="khong fit; chi doc cache score")
    parser.add_argument("--force", action="store_true", help="fit lai va ghi de cache score/artefact")
    parser.add_argument("--no-export-score", action="store_true", help="khong export parquet score cho dashboard")
    args = parser.parse_args()

    dev, features = load_personal_matrix()
    X = features.to_numpy(dtype="float64")
    print(f"DAGMM P7 aggregate | rows={len(X):,} | features={X.shape[1]} | seeds={list(SEEDS)}", flush=True)
    scores = [load_or_fit_seed(X, dev["user"].to_numpy(), seed,
                               scores_only=args.scores_only, force=args.force)
              for seed in SEEDS]
    aggregate = aggregate_percentile_ranks(scores)

    raw_metric = bang_day_du(dev, aggregate, boot=True)
    baseline = nen_dan_so_tu_dev(dev, aggregate)
    onset_score = diem_khoi_phat(dev, aggregate, nen_dan_so=baseline)
    leakage = kiem_lo_tenure(dev, onset_score)
    report = {
        "mo_hinh": "dagmm", "phase": "P7", "tap": "dev", "ma_tran": "goc",
        "contamination": 1, "nhanh": "ca_nhan", "n_dong": len(dev),
        "n_cot": int(X.shape[1]), "cot_md5": dau_van_tay_cot(features.columns),
        "aggregation": {"method": "median_percentile_rank", "seeds": list(SEEDS),
                        "score_md5": dau_van_tay(aggregate)},
        "moc": {"k_dev": CFG.k("dev"), "nguong_dev": CFG.tran("dev"),
                "nen_dev": CFG.nen("dev"), "n_o_dev": CFG.n_o("dev")},
        "diem_tho": raw_metric, "nen_dan_so_khoi_phat": baseline,
        "khoi_phat_bi_gan_co": bool(len(leakage)),
        "diem_khoi_phat": None if len(leakage) else bang_day_du(dev, onset_score, boot=False),
        "on_dinh_seed": seed_stability_report(dev, scores),
        "so_lieu_tham_chieu": comparison_report(dev, aggregate),
        "moi_truong": {"python": platform.python_version(), "numpy": np.__version__,
                       "pandas": pd.__version__},
        "ghi_chu": "Development only. Khong suy dien locked test/production; khong cong raw score.",
    }
    if len(leakage):
        report["loi_tat_metadata"] = leakage.to_dict("records")

    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    if not args.no_export_score:
        output = dev[["user", "day", "tenure", "tap"]].copy()
        output["model"] = "dagmm"
        output["score"] = aggregate
        output["score_hop_le"] = True
        SCORE_EXPORT.parent.mkdir(parents=True, exist_ok=True)
        output.to_parquet(SCORE_EXPORT, index=False)

    p_at_k = raw_metric["precision_at_k"]["ky_vong"] * 100
    incident = raw_metric["incident_recall"]
    print(f"Da ghi {RESULT}", flush=True)
    if not args.no_export_score:
        print(f"Da ghi {SCORE_EXPORT}", flush=True)
    print(f"DAGMM aggregate: P@{CFG.k('dev')}={p_at_k:.2f}% | incident="
          f"{incident['bat']}/{incident['tong']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
