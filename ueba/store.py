"""store.py — nap feature store va ghep vao risk set.

`panel_full.parquet` da chua 11 cot dem goc, va nhom g1 cung sinh lai chung. Ghep thang
se ra `_x`/`_y`. Ham o day giai quyet mot lan cho tat ca cac phase sau: cot dac trung
LUON lay tu store, cot goc trong panel chi giu vai tro khoa/nhan.
"""

from __future__ import annotations

import functools

import pandas as pd

from pathlib import Path

from .config import STORE
from .manifest import KHOA, cot_cua_nhom
from .panel import risk_set

KHOA_GHEP = ["user", "day"]


@functools.lru_cache(maxsize=8)
def _nap_nhom(nhom: str) -> pd.DataFrame:
    p = STORE / f"{nhom}.parquet"
    if not p.exists():
        raise FileNotFoundError(
            f"thieu {p} — chay `python features/build_features.py --group {nhom}`"
        )
    df = pd.read_parquet(p)
    df["day"] = pd.to_datetime(df["day"])
    return df


def nap(nhom: str | list[str], tap: str | None = None) -> pd.DataFrame:
    """Risk set (241.331 / 144.416 / 96.915 dong) + cot dac trung cua cac nhom.

    Cot nhan va khoa giu tu panel; cot dac trung lay tu store, khong bi trung ten.
    """
    nhoms = [nhom] if isinstance(nhom, str) else list(nhom)
    rs = risk_set(tap)
    giu = [c for c in rs.columns if c in KHOA] + ["y_event"]
    out = rs[list(dict.fromkeys(giu))].copy()

    for n in nhoms:
        g = _nap_nhom(n)
        cot = cot_cua_nhom(n)
        out = out.merge(g[KHOA_GHEP + cot], on=KHOA_GHEP, how="left")

    n_thieu = int(out[[c for n in nhoms for c in cot_cua_nhom(n)]].isna().all(axis=1).sum())
    assert n_thieu == 0, f"{n_thieu} o cua risk set khong co trong feature store"
    return out


def cot(nhom: str | list[str]) -> list[str]:
    nhoms = [nhom] if isinstance(nhom, str) else list(nhom)
    return [c for n in nhoms for c in cot_cua_nhom(n)]


KHOA_RISK_SET = STORE / "khoa_risk_set.parquet"


def dung_khoa_risk_set() -> Path:
    """Dung artefact KHOA cua risk set: chi `user · day · tenure · tap`. CHAY MOT LAN.

    ⚠️ ⚠️ VI SAO PHAI CO ARTEFACT RIENG. `panel_full.parquet` **tu no** mang `y_event`,
    `la_insider`, `kich_ban`, `y_window`, `n_malicious`. Nen bat ky ham nao goi
    `panel.ngay_lam_viec()` — ke ca de lay dung hai cot `user`/`day` — deu **doc nhan vao
    bo nho cua tien trinh do**. Ban truoc cua `nap_khong_nhan` goi `nap()` roi `drop`; ban
    sau goi `ngay_lam_viec()` roi chon cot. **Ca hai deu chua dung** so voi dieu chung
    tuyen bo, va test cu chi kiem OUTPUT chu khong kiem NGUON.

    Ham nay la **buoc rieng, chay mot lan**, va no CO cham nhan — do la ly do no phai tach
    ra khoi tien trinh tham do chu khong duoc goi lazy tu trong do.
    """
    from .panel import risk_set

    rs = risk_set(None)
    khoa = rs[["user", "day", "tenure", "tap"]].copy()
    con = [c for c in ("y_event", "la_insider", "kich_ban", "y_window", "n_malicious")
           if c in khoa.columns]
    assert not con, f"artefact khoa van mang {con}"
    KHOA_RISK_SET.parent.mkdir(parents=True, exist_ok=True)
    khoa.to_parquet(KHOA_RISK_SET, index=False)
    return KHOA_RISK_SET


def nap_khong_nhan(nhom: str | list[str], tap: str | None = None) -> pd.DataFrame:
    """Bang dac trung KHONG BAO GIO cham toi nhan — ke ca trong bo nho cua tien trinh.

    Doc **chi** `khoa_risk_set.parquet` (user · day · tenure · tap) + feature store.
    **Khong** goi `nap`, **khong** goi `risk_set`, **khong** cham `panel_full.parquet`
    — vi chinh panel mang `y_event`/`la_insider`/`kich_ban`.

    ⚠️ Neu artefact chua co thi ham **tu choi**, khong tu dung lazy: dung lazy nghia la
    doc panel co nhan ngay trong tien trinh dang tuyen bo la khong nhan.
    """
    if not KHOA_RISK_SET.exists():
        raise SystemExit(
            f"⛔ Thieu {KHOA_RISK_SET.name}. Chay MOT LAN o mot tien trinh RIENG:\n"
            "     python models/ensemble.py --dung-khoa-risk-set\n"
            "   Khong tu dung lazy o day: doc panel co nhan trong chinh tien trinh dang "
            "tuyen bo la khong-nhan thi tuyen bo do sai."
        )
    nhoms = [nhom] if isinstance(nhom, str) else list(nhom)
    out = pd.read_parquet(KHOA_RISK_SET)
    out["day"] = pd.to_datetime(out["day"])
    if tap is not None:
        assert tap in ("dev", "test"), tap
        out = out[out["tap"] == tap]
    for n in nhoms:
        g = _nap_nhom(n)
        out = out.merge(g[KHOA_GHEP + cot_cua_nhom(n)], on=KHOA_GHEP, how="left")
    NHAN = ("y_event", "la_insider", "kich_ban", "y_window", "n_malicious")
    con = [c for c in NHAN if c in out.columns]
    assert not con, f"loader khong-nhan van mang {con} — kiem lai nguon"
    return out.reset_index(drop=True)
