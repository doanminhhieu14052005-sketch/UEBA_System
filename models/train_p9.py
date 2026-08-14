"""CLI huan luyen P9 tren DEVELOPMENT, khong doc nhan.

    python models/train_p9.py --list
    python models/train_p9.py --model lstm_vae --epochs 80
    python models/train_p9.py --model stl

Ket qua la score khong nhan va provenance. Danh gia co nhan/guardrail phai chay o buoc P9
kiem chung rieng; CLI nay khong co va tu choi `--tap test`.
"""

from __future__ import annotations

import argparse
import inspect
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba.models.co_ban import dau_van_tay, dau_van_tay_cot  # noqa: E402
from ueba.models.ngu_canh import goi_diem, goi_fit  # noqa: E402
from ueba.models.p9 import DANH_SACH_P9, DANG_KY_P9, tao_p9  # noqa: E402
from ueba.models.p9 import tao_du_lieu_p9  # noqa: E402

RA = Path(__file__).resolve().parent / "ket_qua" / "p9"


def main() -> int:
    ap = argparse.ArgumentParser(description="P9 — detector co ngu canh tren DEVELOPMENT")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--model", choices=DANH_SACH_P9)
    ap.add_argument("--tap", default="dev", help="chi dev; test khoa theo R3")
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--seed", action="append", type=int,
                    help="lap lai duoc; deep model mac dinh chay 5 seed P9")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.list:
        for ten, (cls, mo_ta, tg) in DANG_KY_P9.items():
            print(f"{ten:10} {cls.ho:12} {mo_ta} ({tg})")
        return 0
    if a.tap != "dev":
        raise SystemExit("R3: P9 training CLI chi chay development; locked test khong mo o day.")
    if not a.model:
        ap.error("phai co --model hoac --list")

    RA.mkdir(parents=True, exist_ok=True)
    p_score, p_meta = RA / f"{a.model}__dev.parquet", RA / f"{a.model}__dev.json"
    if p_score.exists() and p_meta.exists() and not a.force:
        print(f"BO QUA: {p_score.name} da ton tai; dung --force de chay lai")
        return 0
    print("Nap luoi P9 khong-nhan va fit tien xu ly tren development...", flush=True)
    full, X, ctx, prep = tao_du_lieu_p9("dev")
    print(f"  luoi={len(full):,} | risk={int(ctx.risk_mask.sum()):,} | features={X.shape[1]}",
          flush=True)
    accepted = set(inspect.signature(DANG_KY_P9[a.model][0].__init__).parameters)
    seeds = a.seed or ([20260810 + i for i in range(5)] if a.model in {"lstm_vae", "vgae"}
                       else [20260810])
    raw_scores, models, t_fit = [], [], 0.0
    for i_seed, seed in enumerate(seeds, start=1):
        print(f"\n[{i_seed}/{len(seeds)}] Train {a.model} | seed={seed}", flush=True)
        kw = {k: v for k, v in {"epochs": a.epochs, "seed": seed}.items()
              if v is not None and k in accepted}
        m = tao_p9(a.model, **kw)
        t0 = time.time()
        goi_fit(m, X, ctx)
        t_fit += time.time() - t0
        print("    Cham diem...", flush=True)
        raw_scores.append(goi_diem(m, X, ctx))
        models.append(m)
    risk = ctx.risk_mask
    out = full.loc[risk, ["user", "day", "tenure", "tap"]].copy()
    for seed, d in zip(seeds, raw_scores):
        out[f"score_seed_{seed}"] = d[risk]
    raw = out[[f"score_seed_{seed}" for seed in seeds]].to_numpy(dtype="float64")
    # Khac scale NLL/BCE giua cac seed, nen gop phan vi giua tren CUNG risk set, khong cong
    # thang score tho. Khong nhan duoc dung o day.
    if len(seeds) == 1:
        out["score"] = raw[:, 0]
    else:
        phan_vi = pd.DataFrame(raw).rank(method="average", pct=True).to_numpy(dtype="float64")
        out["score"] = phan_vi.mean(axis=1)
    out["score_hop_le"] = np.isfinite(out["score"])
    out.to_parquet(p_score, index=False)
    meta = {"phase": "P9", "model": a.model, "tap": "dev", "co_nhan": False,
            "n_luoi": len(full), "n_risk": int(risk.sum()),
            "n_score_hop_le": int(out["score_hop_le"].sum()),
            "n_cot": int(X.shape[1]), "cot": list(prep.cot),
            "cot_md5": dau_van_tay_cot(prep.cot),
            "diem_md5": dau_van_tay(np.nan_to_num(out["score"].to_numpy(), nan=-np.inf)),
            "seeds": seeds, "sieu_tham_so": [m.sieu_tham_so() for m in models],
            "fit_giay": t_fit,
            "moi_truong": {"python": platform.python_version(), "numpy": np.__version__,
                           "pandas": pd.__version__}}
    p_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"P9 {a.model}: fit {t_fit:.1f}s; da ghi {p_score} va {p_meta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
