"""Ngu canh user-day cho cac detector P9.

P7 chi cham tung dong cua ma tran, con P9 can biet dong do thuoc user/ngay nao va co lich
day du hay khong. Tep nay dat giao dien chung de khong ep 8 model cu phai nhan tham so moi.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..config import CFG


@dataclass
class NguCanhNgay:
    """Metadata song song voi ma tran ``X``; khong chua nhan hay raw identifier feature."""

    user: np.ndarray
    day: np.ndarray
    tenure: np.ndarray
    vang_mat: np.ndarray
    feature_columns: tuple[str, ...] = ()
    raw_counts: pd.DataFrame | None = None

    @classmethod
    def tu_bang(cls, df: pd.DataFrame, feature_columns=(),
                raw_counts: pd.DataFrame | None = None) -> "NguCanhNgay":
        can = {"user", "day"}
        thieu = can - set(df.columns)
        assert not thieu, f"ngu canh thieu cot {sorted(thieu)}"
        return cls(
            user=df["user"].astype(str).to_numpy(),
            day=pd.to_datetime(df["day"]).to_numpy(dtype="datetime64[ns]"),
            tenure=df.get("tenure", pd.Series(-1, index=df.index)).to_numpy(dtype="int64"),
            vang_mat=df.get("vang_mat", pd.Series(0, index=df.index)).to_numpy(dtype="int8"),
            feature_columns=tuple(feature_columns),
            raw_counts=raw_counts.reset_index(drop=True) if raw_counts is not None else None,
        )

    def kiem_tra(self, X: np.ndarray, *, can_counts: bool = False) -> None:
        X = np.asarray(X)
        assert X.ndim == 2, f"X phai la ma tran 2D, dang la {X.shape}"
        assert len(X) == len(self.user) == len(self.day), (
            f"X/context lech do dai: {len(X)}, {len(self.user)}, {len(self.day)}")
        assert np.isfinite(X).all(), "P9 khong nhan NaN/inf sau tien xu ly"
        if self.feature_columns:
            assert len(self.feature_columns) == X.shape[1], (
                f"feature_columns={len(self.feature_columns)} lech X={X.shape[1]}")
        if can_counts:
            assert self.raw_counts is not None, "STL can 11 COUNTS trong ngu canh"
            assert len(self.raw_counts) == len(X), "raw_counts/context lech do dai"

    @property
    def risk_mask(self) -> np.ndarray:
        """Dong duoc phep cham diem chinh thuc; cuoi tuan va giai doan khoi dong bi bo."""
        return (self.vang_mat == 0) & (self.tenure >= CFG.burn_in_danh_gia)


def goi_fit(model, X: np.ndarray, ngu_canh: NguCanhNgay | None = None):
    """Goi dung interface cua detector, bao loi som neu thieu lich P9."""
    if getattr(model, "can_ngu_canh", False):
        assert ngu_canh is not None, f"{model.ten} can NguCanhNgay"
        return model.fit(X, ngu_canh)
    return model.fit(X)


def goi_diem(model, X: np.ndarray, ngu_canh: NguCanhNgay | None = None) -> np.ndarray:
    if getattr(model, "can_ngu_canh", False):
        assert ngu_canh is not None, f"{model.ten} can NguCanhNgay"
        return model.diem(X, ngu_canh)
    return model.diem(X)

