"""Bat bien cua P4 — nhom 4 (lech so voi nhom dong cap).

Cong kiem: leave-one-out phai KHAC non-LOO va khac nhieu nhat o nhom nho ·
khong phep chia nao (thu hang, khong phai (x-median)/IQR) · shrinkage dung huong.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel, store                        # noqa: E402
from ueba.config import CFG, COUNTS, DS, STORE       # noqa: E402
from ueba.features.g4_peer import (M0, PEER_THOAI_HOA,  # noqa: E402
                                   _thu_hang_loo)
from ueba.manifest import assert_cot_hop_le          # noqa: E402

pytestmark = pytest.mark.skipif(
    not (STORE / "g4.parquet").exists(),
    reason="chua dung g4 — chay `python features/build_features.py --group g4`",
)


@pytest.fixture(scope="module")
def g4() -> pd.DataFrame:
    d = pd.read_parquet(STORE / "g4.parquet")
    d["day"] = pd.to_datetime(d["day"])
    return d


@pytest.fixture(scope="module")
def lv_role() -> pd.DataFrame:
    lv = panel.ngay_lam_viec().sort_values(["user", "day"]).copy()
    lv["role"] = lv["user"].map(panel.role_tinh())
    return lv


def test_kich_thuoc_va_cot(g4):
    assert len(g4) == 464_687
    assert len(store.cot("g4")) == 19
    assert_cot_hop_le(g4, nhom="g4")


def test_loo_khac_non_loo_va_manh_nhat_o_nhom_nho(lv_role):
    """★ Cong kiem P4: user khong duoc tu lam baseline cho chinh minh.

    Anh huong phai GIAM DAN theo kich thuoc nhom — neu khong, cong thuc LOO sai.
    """
    c = "n_device_connect"
    g = lv_role.groupby(["role", "day"])[c]
    n = g.transform("size")
    r = g.rank(method="average")
    loo = ((r - 1) / (n - 1)).where(n > 1)
    non = r / n
    m = loo.notna()

    assert (loo[m] != non[m]).mean() > 0.9, "LOO gan nhu trung non-LOO -> cong thuc sai"

    dn = n - 1
    chenh = {}
    for lo, hi, lab in [(1, 4, "nho"), (5, 9, "vua"), (10, 49, "lon"), (50, 10**9, "rat_lon")]:
        k = m & (dn >= lo) & (dn <= hi)
        chenh[lab] = float((loo[k] - non[k]).abs().mean())
    assert chenh["nho"] > chenh["vua"] > chenh["lon"] > chenh["rat_lon"], chenh
    assert chenh["nho"] > 0.1, f"nhom nho chi chenh {chenh['nho']:.4f} — LOO khong phat huy"
    assert chenh["rat_lon"] < 0.01


def test_cong_thuc_loo_dung_tren_vi_du_tay():
    """p_LOO = (r_tb - 1)/(n - 1). Kiem bang mot nhom 4 nguoi tinh tay."""
    df = pd.DataFrame({"role": ["A"] * 4, "day": [1] * 4, "x": [10.0, 20.0, 20.0, 40.0]})
    p, n_dn = _thu_hang_loo(df, ["role", "day"], "x")
    # nguoi co x=10: khong ai thap hon trong 3 dong nghiep -> 0
    # nguoi co x=40: ca 3 dong nghiep deu thap hon      -> 1
    # hai nguoi x=20: 1 thap hon + 1 bang (tinh nua)    -> (1 + 0,5)/3 = 0,5
    assert list(np.round(p.values, 6)) == [0.0, 0.5, 0.5, 1.0]
    assert list(n_dn.values) == [3, 3, 3, 3]


def test_nhom_mot_nguoi_khong_co_dong_nghiep():
    df = pd.DataFrame({"role": ["A"], "day": [1], "x": [7.0]})
    p, n_dn = _thu_hang_loo(df, ["role", "day"], "x")
    assert p.isna().all(), "nhom 1 nguoi phai cho NaN, khong duoc tu so voi chinh minh"
    assert list(n_dn.values) == [0]


def test_khong_phep_chia_nao_pz_nam_trong_0_1(g4):
    """Nhom 4 dinh dung benh cua nhom 3: 6/11 dac trung co IQR_peer = 0 o >90% o.

    Vi vay pz la THU HANG chu khong phai (x-median)/(IQR+eps).
    """
    peer = json.loads((DS / "feature_design.json").read_text(encoding="utf-8"))["iqr_zero_peer"]
    assert peer["n_dac_trung_tren_50"] == 6
    for c in PEER_THOAI_HOA[:5]:
        assert peer["ty_le"][c] > 0.5

    pz = [c for c in g4.columns if c.startswith("pz_")]
    assert len(pz) == len(COUNTS)
    assert g4[pz].min().min() >= 0.0
    assert g4[pz].max().max() <= 1.0
    assert not np.isinf(g4.select_dtypes("number").to_numpy(dtype="float64",
                                                            na_value=0.0)).any()


def test_shrinkage_dung_huong(g4):
    """Nhom cang nho -> trong so cang thap -> cang nga ve phan phoi dan so."""
    rs = store.nap("g4")
    assert rs.loc[rs["nhom_qua_nho"] == 1, "trong_so_shrinkage"].max() < \
        rs.loc[rs["nhom_qua_nho"] == 0, "trong_so_shrinkage"].min() + 1e-9
    n_dn_toi_da_nho = CFG.min_peer_size - 1
    assert rs.loc[rs["nhom_qua_nho"] == 1, "trong_so_shrinkage"].max() <= \
        n_dn_toi_da_nho / (n_dn_toi_da_nho + M0) + 1e-9


def test_role_van_la_anh_xa_tinh():
    """g4 dung anh xa tinh — chi hop le khi khong ai doi role. Sang r5.2 se GAY."""
    panel.assert_role_tinh_la_no_op()


def test_khac_mode_peer_chi_o_dac_trung_thoai_hoa(g4):
    co = [c for c in g4.columns if c.startswith("khac_mode_peer_")]
    assert sorted(co) == sorted(f"khac_mode_peer_{c}" for c in PEER_THOAI_HOA)
    assert set(pd.unique(g4[co].to_numpy().ravel())) <= {0, 1}
