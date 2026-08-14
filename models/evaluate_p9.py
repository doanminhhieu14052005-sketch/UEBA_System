"""Danh gia score P9 tren DEVELOPMENT sau khi `train_p9.py` da hoan tat.

Tach khoi huan luyen khong-nhan de tien trinh fit khong bao gio cham y_event. Script nay la
noi DUY NHAT trong P9 doc nhan, va van tu choi test theo R3.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ueba.config import CFG  # noqa: E402
from ueba.danh_gia import bang_day_du  # noqa: E402
from ueba import panel as panel_cu  # noqa: E402
from ueba.models.co_ban import dau_van_tay  # noqa: E402
from ueba.models.p9 import DANH_SACH_P9  # noqa: E402
from ueba.split import gan_tap  # noqa: E402

RA = Path(__file__).resolve().parent / "ket_qua" / "p9"
DEFAULT_DATA = ROOT / "data" / "CERT-r4.2"


def risk_set_tu_panel(panel_full: Path, tap: str) -> pd.DataFrame:
    """Dung lai risk set tu panel local, khong phu thuoc duong dan code cu."""
    if not panel_full.exists():
        raise FileNotFoundError(
            f"thieu {panel_full}\n"
            "Hay chay `python models/build_cert_p9_data.py` de tao panel_full.parquet."
        )
    full = pd.read_parquet(panel_full)
    full["day"] = pd.to_datetime(full["day"])
    work = full[full["vang_mat"] == 0].sort_values(["user", "day"]).copy()
    work["tenure"] = work.groupby("user").cumcount()
    risk = work[work["tenure"] >= CFG.burn_in_danh_gia].copy()
    risk = gan_tap(risk)
    return risk[risk["tap"] == tap].copy()


def cau_hinh_ldap_local(data_dir: Path) -> None:
    """De metric role-lift cua code cu doc LDAP local trong phien hien tai."""
    ldap = data_dir / "parquet" / "ldap.parquet"
    if not ldap.exists():
        raise FileNotFoundError(f"thieu {ldap}; can build parquet LDAP truoc khi danh gia")
    panel_cu.LDAP = ldap
    panel_cu._ldap.cache_clear()
    panel_cu.role_tinh.cache_clear()


def main() -> int:
    ap = argparse.ArgumentParser(description="P9 — danh gia co nhan tren DEVELOPMENT")
    ap.add_argument("--model", required=True, choices=DANH_SACH_P9)
    ap.add_argument("--tap", default="dev", help="chi dev; locked test bi chan R3")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA,
                    help="thu muc CERT-r4.2 chua parquet/panel_full.parquet")
    a = ap.parse_args()
    if a.tap != "dev":
        raise SystemExit("R3: evaluate_p9.py chi danh gia development; locked test chua duoc mo.")
    p = RA / f"{a.model}__dev.parquet"
    if not p.exists():
        raise SystemExit(f"thieu {p}; chay train_p9.py --model {a.model} truoc")
    s = pd.read_parquet(p)
    data_dir = a.data_dir.expanduser().resolve()
    panel_full = data_dir / "parquet" / "panel_full.parquet"
    dev = risk_set_tu_panel(panel_full, "dev")
    x = dev.merge(s[["user", "day", "score", "score_hop_le"]], on=["user", "day"],
                  how="left", validate="one_to_one")
    assert len(x) == len(dev), "join P9 lam thay doi risk set"
    bad = ~x["score_hop_le"].fillna(False).to_numpy() | ~np.isfinite(x["score"].to_numpy())
    assert not bad.any(), (
        f"{int(bad.sum())} risk row chua co score P9 — khong duoc am tham bo chung khi do metric")
    d = x["score"].to_numpy(dtype="float64")
    cau_hinh_ldap_local(data_dir)
    out = {"phase": "P9", "model": a.model, "tap": "dev", "n_o": len(x),
           "diem_md5": dau_van_tay(d), "diem_tho": bang_day_du(x, d, boot=True),
           "ghi_chu": "Ket qua nay chua la quyen mo locked test hay quyen vao ensemble."}
    q = RA / f"{a.model}__dev__danh_gia.json"
    q.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Da ghi {q}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
