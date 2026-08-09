"""build_features.py — CLI mong: dung feature store theo tung nhom.

    python features/build_features.py --group g1
    python features/build_features.py --all

Moi logic nam trong goi `ueba/`; file nay chi dieu phoi va ghi ra
`features/store/<nhom>.parquet` tren LUOI DAY DU 464.687 dong.

Sau moi nhom, `assert_cot_hop_le` da chay ben trong module -> cot khong khai bao
truoc trong feature_manifest.csv se FAIL ngay, khong phai canh bao.
"""

from __future__ import annotations

import argparse
import importlib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel                      # noqa: E402
from ueba.config import STORE               # noqa: E402
from ueba.manifest import cot_cua_nhom      # noqa: E402

NHOM = {
    "g1": "ueba.features.g1_counts",
    "g2": "ueba.features.g2_firstseen",
    "g3": "ueba.features.g3_personal",
    "g4": "ueba.features.g4_peer",
    "g5": "ueba.features.g5_cooccur",
    "g6": "ueba.features.g6_threat",
}


def dung(nhom: str, luoi, m0: int | None = None) -> Path:
    """`m0` chi co nghia voi g4. Khi dat, ghi ra TEP RIENG de khong de ban chinh —
    ablation `min_peer_size`/`m0` o P10 can nhieu ban song song."""
    mod = importlib.import_module(NHOM[nhom])
    t0 = time.time()
    df = mod.build(luoi, m0=m0) if (nhom == "g4" and m0 is not None) else mod.build(luoi)
    STORE.mkdir(parents=True, exist_ok=True)
    ra = STORE / (f"{nhom}_m0={m0}.parquet" if (nhom == "g4" and m0 is not None)
                  else f"{nhom}.parquet")
    df.to_parquet(ra, compression="zstd", index=False)
    can = cot_cua_nhom(nhom)
    print(f"  {nhom}: {len(df):,} dong x {len(can)} cot -> {ra.name} ({time.time()-t0:.1f}s)")
    return ra


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=sorted(NHOM), help="dung mot nhom")
    ap.add_argument("--all", action="store_true", help="dung moi nhom da co module")
    ap.add_argument("--m0", type=int, default=None,
                    help="ghi de sieu tham so shrinkage cua g4; ghi ra g4_m0=<N>.parquet")
    a = ap.parse_args()
    if not a.group and not a.all:
        ap.error("can --group hoac --all")

    luoi = panel.luoi_day_du()
    print(f"luoi day du: {len(luoi):,} dong")

    can_dung = sorted(NHOM) if a.all else [a.group]
    for n in can_dung:
        try:
            importlib.import_module(NHOM[n])
        except ModuleNotFoundError:
            if a.all:
                print(f"  {n}: chua co module, bo qua")
                continue
            raise
        dung(n, luoi, a.m0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
