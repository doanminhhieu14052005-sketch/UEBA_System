"""Cac BAT BIEN cua P0 — khoa dung nhung thu PROBLEM-DEFINITION.md da chot.

Day khong phai test "code chay khong loi". Day la test "hop dong do luong con nguyen
khong". Loai loi nguy hiem nhat o de tai nay la LOI IM LANG: loi `shift` lam 995 o tran
qua ranh gioi user van chay tron tru; robust scaling chia cho IQR = 0 van ra so.

Chay:  cd phase2-ueba && pytest tests/ -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel, split                                    # noqa: E402
from ueba.config import CFG                                      # noqa: E402
from ueba.manifest import assert_cot_hop_le, manifest            # noqa: E402
from ueba.metrics import (bootstrap_theo_user, incident_recall,  # noqa: E402
                          macro_recall, precision_at_k, tai_van_hanh)


@pytest.fixture(scope="module")
def rs() -> pd.DataFrame:
    return panel.risk_set()


# ------------------------------------------------------------------ panel
def test_risk_set_dung_kich_thuoc(rs):
    """241.331 o — mau so cua MOI chi so. Moc la burn_in_danh_gia = 90, xem panel.risk_set."""
    assert len(rs) == CFG.n_o("toan_bo") == 241_331
    assert rs["user"].nunique() == 979   # 4 user khong du 90 ngay lam viec
    assert rs["day"].nunique() == CFG.n_ngay_lich
    assert int(rs["y_event"].sum()) == CFG.k("toan_bo") == 966


def test_burn_in_khong_chua_ngay_duong():
    """Ly do ton tai cua burn-in: 89.121 o bi loai va TAT CA deu am."""
    lv = panel.ngay_lam_viec()
    bi_loai = lv[lv["tenure"] < CFG.burn_in_danh_gia]
    assert len(bi_loai) == 89_121
    assert int(bi_loai["y_event"].sum()) == 0, (
        "co ngay duong trong vung burn-in -> khong duoc loai vung nay khoi risk set"
    )


def test_ba_mau_so_khac_nhau():
    """464.687 / 330.452 / 241.331 — nham mau so la cach nhanh nhat lam hong moi so."""
    assert len(panel.luoi_day_du()) == 464_687
    assert len(panel.ngay_lam_viec()) == 330_452
    assert len(panel.risk_set()) == 241_331


def test_role_tinh_van_la_no_op():
    """Tren r4.2 anh xa tinh == as-of. Sang r5.2/LANL test nay se GAY va phai dung as-of."""
    panel.assert_role_tinh_la_no_op()


# ------------------------------------------------------------------ split
def test_split_da_dong_bang_va_roi_nhau(rs):
    split.assert_khong_giao_nhau()
    sp = split.bang_split()
    theo = pd.crosstab(sp["kich_ban"], sp["tap"])
    assert theo.loc[1, "dev"] == 18 and theo.loc[1, "test"] == 12
    assert theo.loc[2, "dev"] == 18 and theo.loc[2, "test"] == 12
    assert theo.loc[3, "dev"] == 6 and theo.loc[3, "test"] == 4


@pytest.mark.parametrize("tap,n_o,k", [("dev", 144_416, 581), ("test", 96_915, 385)])
def test_kich_thuoc_tung_tap(tap, n_o, k):
    t = panel.risk_set(tap)
    assert len(t) == CFG.n_o(tap) == n_o
    assert int(t["y_event"].sum()) == CFG.k(tap) == k


# ---------------------------------------------------------------- metrics
@pytest.mark.parametrize("tap", ["toan_bo", "dev", "test"])
def test_nha_tien_tri_persona(tap):
    """★ Phep tu kiem dat gia nhat: xac nhan CUNG LUC panel, split va metrics.

    "Nha tien tri persona" = chi dung ca 70 insider nhung KHONG biet ngay nao.
    Precision cua no phai bang dung tran persona da chot: 10,56 / 9,33 / 13,17%.
    """
    df = panel.risk_set() if tap == "toan_bo" else panel.risk_set(tap)
    p = precision_at_k(df["la_insider"].astype(float), df["y_event"], CFG.k(tap))
    assert p.ky_vong == pytest.approx(CFG.tran(tap), abs=1e-9)


def test_ba_moc_khac_nhau():
    """10,56% chi MO TA · 9,33% de CHON tren dev · 13,17% de PHAN tren test."""
    assert CFG.tran("dev") < CFG.tran("toan_bo") < CFG.tran("test")
    assert CFG.nguong_r2 == CFG.tran("dev")


def test_khoang_pha_hoa(rs):
    """n_device_connect: 5.178 o dong hang o bien -> phai bao cao DANG KHOANG."""
    p = precision_at_k(rs["n_device_connect"].astype(float), rs["y_event"], 966)
    assert p.n_dong_hang == 5_178
    assert p.bi_quan < p.ky_vong < p.lac_quan
    assert p.bien_do == pytest.approx(0.0041, abs=5e-4)
    assert not p.mot_so_duy_nhat, "bien do >= 0,1 diem thi CAM bao cao mot so duy nhat"


def test_precision_bien_khong_hoa():
    """Khong co o dong hang -> ba gia tri trung nhau."""
    diem = np.arange(100, dtype=float)
    y = np.zeros(100, bool)
    y[95:] = True
    p = precision_at_k(diem, y, 5)
    assert (p.bi_quan, p.ky_vong, p.lac_quan) == (1.0, 1.0, 1.0)
    assert p.mot_so_duy_nhat


def test_incident_recall_va_macro(rs):
    """Nha tien tri persona bat duoc TAT CA insider (vi no xep ho len dau)."""
    bat, tong = incident_recall(rs, rs["la_insider"].astype(float), 966)
    assert tong == 70
    assert bat > 0
    macro, theo = macro_recall(rs, rs["la_insider"].astype(float), 966)
    assert set(theo) == {1, 2, 3}
    assert 0 <= macro <= 1


def test_macro_khac_recall_gop(rs):
    """kb2 chiem 89,1% o duong -> macro (trong so ngang nhau) PHAI khac recall gop."""
    diem = rs["la_insider"].astype(float)
    macro, theo = macro_recall(rs, diem, 966)
    assert abs(macro - np.mean([theo[1], theo[2], theo[3]])) < 1e-12
    assert theo[2] != theo[3], "neu bang nhau thi macro vo nghia"


def test_tai_van_hanh_chuan_hoa():
    """Be nguyen k cua toan to chuc vao test se phong dai ~2,5 lan."""
    tb = tai_van_hanh(panel.risk_set(), 966)
    te = tai_van_hanh(panel.risk_set("test"), 966)
    assert tb["canh_bao_moi_ngay"] == pytest.approx(2.35, abs=0.02)
    assert te["canh_bao_tren_1000_user_ngay"] > 2 * tb["canh_bao_tren_1000_user_ngay"]
    assert CFG.k_ngan_sach(10, "test") < CFG.k_ngan_sach(10, "toan_bo")


def test_bootstrap_lay_mau_theo_user(rs):
    """385 ngay duong cua test chi den tu 28 insider -> phai bootstrap theo USER.

    Bootstrap theo o se cho khoang tin cay hep gia tao. Test nay khong chung minh
    duoc dieu do truc tiep, nhung khoa lai rang ham chay va tra khoang hop le.
    """
    te = panel.risk_set("test")
    assert te.loc[te["y_event"] == 1, "user"].nunique() == 28
    lo, hi = bootstrap_theo_user(te, te["la_insider"].astype(float), CFG.k("test"), n_lan=50)
    assert 0 <= lo <= hi <= 1


# --------------------------------------------------------------- manifest
def test_manifest_hop_le():
    m = manifest()
    assert len(m) >= 100
    assert set(m["nhom"]) <= {"g1", "g2", "g3", "g4", "g5", "g6", "khoa"}


def test_manifest_co_du_bay_truong_ke_ca_nhanh():
    """§2 khai BAY truong bat buoc, trong do co `nhanh` (chinh / tham do).

    CSV thieu truong nay tu dau — phat hien khi ra soat truoc P6. `nhanh` la co che thao
    tac cua §8: ket qua chinh thuc CHI la nhanh chinh (nhom 1-5), nhanh threat-informed
    (nhom 6) bao cao BANG RIENG. Khong co truong nay thi viec tach phai lam bang tay.
    """
    m = manifest()
    assert "nhanh" in m.columns
    assert set(m["nhanh"]) <= {"chinh", "tham_do"}
    assert (m.loc[m["nhom"] == "g6", "nhanh"] == "tham_do").all()
    assert (m.loc[m["nhom"].isin(["g1", "g2", "g3", "g4", "g5"]), "nhanh"] == "chinh").all()


def test_cong_r2_bo_qua_cot_khong_khai_huong():
    """6 co phu tro khai `huong = "-"` khong duoc cham ngam nhu huong "cao".

    Truoc P6, `cong_r2` anh xa `"-" -> x` nen chung VAN bi cham — mot quyet dinh ngam,
    dung loai thu R2 sinh ra de chan.
    """
    from ueba import store
    from ueba.leakage import quet_r2
    from ueba.manifest import huong
    cot = store.cot(["g3", "g4"])
    khong_huong = [c for c in cot if huong(c) == "-"]
    assert len(khong_huong) == 6, khong_huong
    r = quet_r2(store.nap(["g3", "g4"], "dev"), cot)
    assert set(r["cot"]) == set(cot) - set(khong_huong)


def test_m0_doc_tu_json_khong_hardcode():
    """Sieu tham so shrinkage phai o JSON — cung nguon voi tai lieu (§nguyen tac config)."""
    from ueba.features.g4_peer import M0
    assert M0 == CFG.m0 == CFG.design["shrinkage"]["m0"]


def test_manifest_chan_cot_la(rs):
    """R1 la ALLOWLIST: cot khong khai bao truoc thi FAIL, khong phai canh bao."""
    df = pd.DataFrame({"user": ["A"], "day": [pd.Timestamp("2010-01-01")],
                       "dem_tu_khoa_la_trong_email": [1]})
    with pytest.raises(AssertionError, match="feature_manifest"):
        assert_cot_hop_le(df)


def test_cot_khoa_luon_duoc_phep(rs):
    assert_cot_hop_le(rs[["user", "day", "tenure", "tap", "y_event", "kich_ban", "la_insider"]])
