"""Kiem thu khong phu thuoc CERT store cho ba detector P9."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ueba.config import COUNTS
from ueba.models import DANH_SACH
from ueba.models.chuoi import _cua_so_lien_tuc
from ueba.models.ngu_canh import NguCanhNgay, goi_diem, goi_fit
from ueba.models.p9 import DANH_SACH_P9, tao_p9


def _du_lieu(n_user: int = 6, n_day: int = 112, p: int = 5, spike: bool = False):
    rng = np.random.default_rng(7)
    days = pd.date_range("2020-01-01", periods=n_day, freq="D")
    rows = []
    x = []
    raw = []
    for u in range(n_user):
        for i, day in enumerate(days):
            weekly = 4.0 + 2.0 * (day.dayofweek < 5) + .15 * u
            row = {"user": f"U{u:02d}", "day": day, "tenure": 100 + i, "vang_mat": 0}
            rows.append(row)
            x.append(rng.normal(0, .2, p) + weekly / 8)
            count = {c: max(0.0, weekly + rng.normal(0, .1)) for c in COUNTS}
            if spike and u == 0 and i == 100:
                count = {c: v + 40 for c, v in count.items()}
            raw.append(count)
    frame = pd.DataFrame(rows)
    return np.asarray(x, dtype="float32"), NguCanhNgay.tu_bang(
        frame, [f"f{i}" for i in range(p)], pd.DataFrame(raw)), frame


def test_p9_registry_tach_khoi_danh_sach_p7():
    assert len(DANH_SACH) >= 8
    assert set(DANH_SACH_P9) == {"lstm_vae", "vgae", "stl"}


def test_cua_so_56_khong_dung_ngay_tuong_lai_va_gap_bi_loai():
    X, ctx, frame = _du_lieu(n_user=2, n_day=60)
    ends, paths, _ = _cua_so_lien_tuc(ctx, 56)
    assert len(ends) == 10
    for end, path in zip(ends, paths):
        assert path[-1] == end
        assert pd.Timestamp(ctx.day[path[-1]]) == pd.Timestamp(ctx.day[end])
        assert (pd.Timestamp(ctx.day[path[-1]]) - pd.Timestamp(ctx.day[path[0]])).days == 55

    keep = ~((frame["user"] == "U00") & (frame["day"] == frame["day"].iloc[30]))
    short = frame.loc[keep].reset_index(drop=True)
    short_ctx = NguCanhNgay.tu_bang(short, [f"f{i}" for i in range(X.shape[1])],
                                    pd.DataFrame(np.ones((len(short), len(COUNTS))), columns=COUNTS))
    _, paths_gap, _ = _cua_so_lien_tuc(short_ctx, 56)
    assert len(paths_gap) < len(paths), "gap ngay khong duoc bi suy dien thanh cua so lien tuc"


def test_lstm_vae_smoke_tra_score_thang_hang():
    pytest.importorskip("torch")
    X, ctx, _ = _du_lieu(n_user=4, n_day=64)
    m = tao_p9("lstm_vae", epochs=1, kien_nhan=1, batch=32, seed=3, thiet_bi="cpu")
    goi_fit(m, X, ctx)
    d = goi_diem(m, X, ctx)
    assert d.shape == (len(X),)
    assert np.isfinite(d).sum() == 4 * (64 - 56 + 1)
    assert np.isfinite(d).any()


def test_vgae_smoke_tra_score_thang_hang():
    pytest.importorskip("torch")
    X, ctx, _ = _du_lieu(n_user=6, n_day=12)
    m = tao_p9("vgae", k=2, epochs=1, kien_nhan=1, seed=4, thiet_bi="cpu")
    goi_fit(m, X, ctx)
    d = goi_diem(m, X, ctx)
    assert d.shape == (len(X),)
    assert np.isfinite(d[ctx.risk_mask]).all()
    assert np.all(m.so_canh_cham_[ctx.risk_mask] > 0)


def test_vgae_giu_risk_row_khong_du_peer_bang_score_khong_alert():
    pytest.importorskip("torch")
    X, ctx, frame = _du_lieu(n_user=6, n_day=12)
    day_thua = frame["day"].iloc[0]
    is_day_thua = (frame["day"] == day_thua).to_numpy()
    # Chi hai user du burn-in o ngay nay: khong the dung k-NN graph, nhung
    # van phai duoc giu trong risk set de metric khong am tham doi mau so.
    ctx.tenure = ctx.tenure.copy()
    ctx.tenure[is_day_thua] = -1
    ctx.tenure[is_day_thua & frame["user"].isin(["U00", "U01"]).to_numpy()] = 100
    m = tao_p9("vgae", k=2, epochs=1, kien_nhan=1, seed=4, thiet_bi="cpu")
    goi_fit(m, X, ctx)
    d = goi_diem(m, X, ctx)
    sparse_risk = is_day_thua & ctx.risk_mask
    graph_risk = ctx.risk_mask & ~sparse_risk
    assert sparse_risk.sum() == 2
    assert np.isfinite(d[ctx.risk_mask]).all()
    assert np.all(m.so_canh_cham_[sparse_risk] == 0)
    assert m.n_khong_du_peer_ == 2
    assert np.all(d[sparse_risk] < np.min(d[graph_risk]))


def test_stl_causal_bat_spike_tong_hop():
    pytest.importorskip("statsmodels")
    X, ctx, frame = _du_lieu(n_user=3, n_day=112, spike=True)
    m = tao_p9("stl")
    goi_fit(m, X, ctx)
    d = goi_diem(m, X, ctx)
    spike = ((frame["user"] == "U00") & (frame["day"] == frame["day"].iloc[100])).to_numpy()
    hop_le = np.isfinite(d)
    assert hop_le.any()
    assert d[spike][0] > np.nanmedian(d[hop_le]) * 3
