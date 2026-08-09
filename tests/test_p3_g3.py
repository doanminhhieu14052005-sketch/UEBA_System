"""Bat bien cua P3 — nhom 3 (lech so voi chinh minh).

Cong kiem: phan che do 🅐/🅑 khop ti le IQR = 0 DO DUOC · khong gia tri vo cung ·
`shift` khong tran qua ranh gioi user.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel, store                          # noqa: E402
from ueba.config import CFG, DS, STORE                 # noqa: E402
from ueba.features._chung import truot_trong_user      # noqa: E402
from ueba.features.g3_personal import (BIEN, CHE_DO_A,  # noqa: E402
                                       CHE_DO_B, _mode_theo_hang)
from ueba.manifest import assert_cot_hop_le            # noqa: E402

pytestmark = pytest.mark.skipif(
    not (STORE / "g3.parquet").exists(),
    reason="chua dung g3 — chay `python features/build_features.py --group g3`",
)


@pytest.fixture(scope="module")
def iqr0() -> dict:
    return json.loads((DS / "feature_design.json").read_text(encoding="utf-8"))["iqr_zero"]["ty_le"]


@pytest.fixture(scope="module")
def g3() -> pd.DataFrame:
    d = pd.read_parquet(STORE / "g3.parquet")
    d["day"] = pd.to_datetime(d["day"])
    return d


def test_kich_thuoc_va_cot(g3):
    assert len(g3) == 464_687
    assert len(store.cot("g3")) == 37
    assert_cot_hop_le(g3, nhom="g3")


def test_phan_che_do_theo_so_do_khong_theo_cam_tinh(iqr0):
    """★ 🅐 phai co IQR=0 <= 50%, 🅑 phai > 50% — quyet dinh bang phep do."""
    assert set(CHE_DO_A) | set(CHE_DO_B) == set(iqr0)
    for c in CHE_DO_A:
        assert iqr0[c] <= 0.5, f"{c} co IQR=0 {iqr0[c]:.1%} -> phai o che do B"
    for c in CHE_DO_B:
        assert iqr0[c] > 0.5, f"{c} co IQR=0 {iqr0[c]:.1%} -> phai o che do A"


def test_scale_zero_khop_ti_le_iqr0(g3, iqr0):
    """`scale_zero_x` phai bang dung ti le IQR=0 da do o khao sat."""
    lv = panel.ngay_lam_viec()[["user", "day"]]
    g = lv.merge(g3, on=["user", "day"])
    for c in CHE_DO_A:
        co_lich_su = g[f"rz_truot_{c}"].notna()
        assert g.loc[co_lich_su, f"scale_zero_{c}"].mean() == pytest.approx(
            iqr0[c], abs=2e-3), c


def test_khong_gia_tri_vo_cung(g3):
    """★ Ly do ton tai cua che do 🅑: chia cho eps khi IQR=0 bien 1 don vi thanh 1000."""
    so = g3.select_dtypes("number").to_numpy(dtype="float64", na_value=0.0)
    assert not np.isinf(so).any()
    assert np.abs(so).max() < 1e9


def test_rz_da_winsorize(g3):
    rz = [c for c in g3.columns if c.startswith(("rz_truot_", "rz_neo_"))]
    assert g3[rz].min().min() >= -BIEN
    assert g3[rz].max().max() <= BIEN


def test_che_do_b_dung_mien_gia_tri(g3):
    pv = [c for c in g3.columns if c.startswith("phan_vi_")]
    assert g3[pv].min().min() >= 0 and g3[pv].max().max() <= 1
    ctt = [c for c in g3.columns if c.startswith("chua_tung_thay_")]
    assert set(pd.unique(g3[ctt].to_numpy().ravel())) <= {0, 1}


# ------------------------------------------------- cai bay `shift` da mac that
def test_shift_khong_tran_qua_ranh_gioi_user():
    """★ Loi da mac that: `groupby(...).rolling(...).shift(1)` lam 995 o tran.

    Ban DUNG phai droplevel roi shift TRONG tung user. Test so hai ban va bat buoc
    chung phai KHAC nhau — neu giong nhau tuc la ban dung dang bi cai lai thanh ban sai.
    """
    lv = panel.ngay_lam_viec().sort_values(["user", "day"])
    s = lv.set_index(["user", "day"])["n_device_connect"].astype(float)

    dung = truot_trong_user(s, CFG.cua_so, 30, 0.75)

    g = s.groupby(level=0)
    sai = g.rolling(CFG.cua_so, min_periods=30).quantile(0.75).shift(1).droplevel(0)

    khac = int((~((dung == sai) | (dung.isna() & sai.isna()))).sum())
    assert khac > 0, "ban dung va ban sai giong nhau -> phep kiem nay da mat tac dung"
    assert khac == 995, f"so o tran qua ranh gioi user = {khac}, truoc do do duoc 995"


def test_o_dau_moi_user_phai_thieu_lich_su():
    """Cua so truot chi bat dau co gia tri tu ngay thu `min_periods` cua CHINH user do."""
    lv = panel.ngay_lam_viec().sort_values(["user", "day"])
    s = lv.set_index(["user", "day"])["n_domain"].astype(float)
    q = truot_trong_user(s, CFG.cua_so, 30, 0.5).reset_index()
    q["tenure"] = lv["tenure"].values
    assert q.loc[q["tenure"] < 30, 0 if 0 in q.columns else q.columns[-2]].isna().all() \
        or q.loc[q["tenure"] < 30].iloc[:, 2].isna().all()


def test_mode_theo_hang_dung():
    S = np.sort(np.array([[1, 1, 2, 3, 3, 3], [5, 5, 5, 7, 7, 9]], dtype=float), axis=1)
    assert list(_mode_theo_hang(S)) == [3.0, 5.0]


def test_baseline_neo_bi_che_ngoai_risk_set(g3):
    """★ Loi im lang bi bat khi ra soat truoc P6 (2026-08-04).

    `_baseline_neo` tinh median/IQR tren tenure < 60 roi ap cho MOI hang, ke ca chinh
    cac hang tenure < 60 — hang o tenure 5 co baseline gom tenure 6..59, tuc NGAY TUONG
    LAI cua chinh no. Do duoc truoc khi sua: 52.643/59.677 hang burn-in mang rz_neo != 0.

    Nhom 5 da che dung tu dau; nhom 3 quen. Cac hang nay ngoai risk set nen khong doi
    so bao cao nao, NHUNG:
      - manifest khai `dung_du_lieu_tuong_lai = khong` cho ca 8 cot -> dang tu mau thuan
      - phep kiem xao/cat du lieu tuong lai o P6 se bao do dung
    """
    lv = panel.ngay_lam_viec()[["user", "day", "tenure"]]
    m = lv.merge(g3, on=["user", "day"])
    cot_neo = [f"{ho}_{c}" for ho in ("rz_neo", "troi_dat") for c in CHE_DO_A]
    assert len(cot_neo) == 8

    burn = m[m["tenure"] < CFG.so_ngay_neo]
    assert len(burn) == 59_677
    for c in cot_neo:
        assert burn[c].isna().all(), f"{c} con gia tri o vung burn-in -> dung du lieu tuong lai"

    # nhung TRONG risk set thi khong duoc mat gi
    trong = m[m["tenure"] >= CFG.so_ngay_neo]
    for c in cot_neo:
        assert trong[c].notna().all(), f"{c} bi che nham trong risk set"


def test_baseline_neo_khong_the_bi_kb2_lam_ban():
    """Vung neo (tenure < 60) khong chua ngay duong nao — do la ca ly do chon no.

    ⚠️ Nhung do la su that ta biet NHO NHAN, khong phai dieu SOC that biet duoc.
    """
    lv = panel.ngay_lam_viec()
    assert int(lv.loc[lv["tenure"] < CFG.so_ngay_neo, "y_event"].sum()) == 0
