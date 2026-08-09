"""split.py — doc split dev/test DA DONG BANG.

Chia theo USER 60/40, phan tang theo kich ban. Chia theo THOI GIAN khong bao ve duoc:
cung mot user co ngay dau o dev va ngay sau o test thi chan dung y het nhau, nen ro ri
persona 75,7% chuyen thang sang test.

Split ghi ra file chu khong dua vao seed — seed khong on dinh giua cac phien ban
numpy/pandas, file thi on dinh. File nay CHI DOC, khong bao gio sinh lai.
"""

from __future__ import annotations

import functools

import pandas as pd

from .config import SPLIT_CSV


@functools.lru_cache(maxsize=1)
def bang_split() -> pd.DataFrame:
    if not SPLIT_CSV.exists():
        raise FileNotFoundError(
            f"thieu {SPLIT_CSV} — chay `python dataset_selection/probe_problem_def.py` mot lan"
        )
    return pd.read_csv(SPLIT_CSV)


@functools.lru_cache(maxsize=1)
def _anh_xa() -> dict[str, str]:
    sp = bang_split()
    return dict(zip(sp["user"], sp["tap"]))


def gan_tap(df: pd.DataFrame) -> pd.DataFrame:
    """Them cot `tap` (dev/test) theo `user`. Khong lam thay doi df goc."""
    out = df.copy()
    out["tap"] = out["user"].map(_anh_xa())
    thieu = int(out["tap"].isna().sum())
    assert thieu == 0, f"{thieu} dong co user khong nam trong split_users.csv"
    return out


def users(tap: str) -> set[str]:
    assert tap in ("dev", "test"), tap
    sp = bang_split()
    return set(sp.loc[sp["tap"] == tap, "user"])


def assert_khong_giao_nhau() -> None:
    """dev va test phai roi nhau hoan toan o muc USER — day la ca ly do ton tai cua split."""
    d, t = users("dev"), users("test")
    chung = d & t
    assert not chung, f"{len(chung)} user nam o CA dev lan test: {sorted(chung)[:5]}"
