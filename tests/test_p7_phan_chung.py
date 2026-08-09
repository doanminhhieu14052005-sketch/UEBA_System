"""Bat bien cua cac phep kiem PHAN CHUNG (`ueba/phan_chung.py`).

⚠️ Mot phep kiem phan chung sai cach cai thi NGUY HIEM HON la khong co: no cho mot mau xanh
   ma khong ai kiem lai, va ket luan sai duoc dong dau. Nen moi ham o day phai co CHUNG
   DUONG — mot tinh huong ma no BAT BUOC phai bao do.

Ba nhom bat bien:

  1. XAO NGAY   phai sap khi tin hieu that nam o ngay; phai GIU NGUYEN khi tin hieu chi la
                persona. Ca hai chieu deu duoc dung du lieu tong hop de kiem.
  2. OOF/CUON   phai that su khong cho mo hinh nhin thay du lieu cham diem: kiem bang cach
                dem, khong bang cach doc code.
  3. TAI        duong cong ngan sach phai lay `k` tu `CFG`, khong tu go tay.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import phan_chung, store                     # noqa: E402
from ueba.config import CFG, STORE                     # noqa: E402

pytestmark = pytest.mark.skipif(
    not (STORE / "g5.parquet").exists(),
    reason="chua dung store — chay `python features/build_features.py --all`",
)


def _gia(n_user=40, n_ngay=60, seed=0):
    """Du lieu tong hop: 8/40 user la 'insider', moi nguoi co 5 ngay duong."""
    rng = np.random.default_rng(seed)
    hang = []
    ngay = pd.date_range("2010-01-04", periods=n_ngay, freq="D")
    for i in range(n_user):
        ins = i < 8
        duong = set(rng.choice(n_ngay, 5, replace=False)) if ins else set()
        for j, d in enumerate(ngay):
            hang.append({"user": f"U{i:03}", "day": d, "tenure": 90 + j,
                         "la_insider": int(ins), "y_event": int(j in duong),
                         "kich_ban": 1 if ins else 0})
    return pd.DataFrame(hang)


# ------------------------------------------------------------------ 1. xao ngay
def test_xao_ngay_SAP_khi_tin_hieu_nam_o_ngay():
    """Chung duong: diem cao dung o ngay duong -> xao phai lam precision SAP."""
    df = _gia()
    diem = df["y_event"].to_numpy(float) + np.random.default_rng(0).normal(0, .01, len(df))
    r = phan_chung.xao_ngay_trong_user(df, diem, k=int(df["y_event"].sum()), n_lan=50)
    assert r["precision_that"] > 0.95
    assert r["precision_xao_tb"] < 0.5
    assert r["ty_le_tin_hieu_ngay"] > 0.5


def test_xao_ngay_KHONG_DOI_khi_tin_hieu_chi_la_persona():
    """★ Chung AM — quan trong hon chung duong.

    Neu diem chi phu thuoc vao NGUOI (moi ngay cua insider deu cao nhu nhau) thi xao ngay
    trong user KHONG duoc lam precision giam: bat ky ngay nao cua ho cung duoc chon.
    Neu phep kiem nay do, tuc ham dang bao "co tin hieu ngay" ca khi khong co.
    """
    df = _gia()
    diem = df["la_insider"].to_numpy(float)      # THUAN TUY persona
    r = phan_chung.xao_ngay_trong_user(df, diem, k=int(df["y_event"].sum()), n_lan=50)
    assert abs(r["precision_that"] - r["precision_xao_tb"]) < 0.05, (
        "diem thuan persona ma xao ngay lai lam doi precision -> ham sai"
    )
    assert abs(r["ty_le_tin_hieu_ngay"]) < 0.2


# ------------------------------------------------- 2. khoang cach truoc tan cong
def test_khoang_cach_chi_tinh_ngay_TRUOC_va_cua_chinh_insider():
    df = _gia()
    diem = np.random.default_rng(0).normal(size=len(df))
    r = phan_chung.canh_bao_theo_khoang_cach(df, diem, k=200)
    tong = sum(x["n_o"] for x in r["theo_khoang"])
    dau = df[df["y_event"] == 1].groupby("user")["day"].min()
    truoc = df[df["la_insider"].astype(bool) & (df["day"] < df["user"].map(dau))]
    assert tong == len(truoc), "so o theo khoang phai bang so ngay TRUOC ngay tan cong dau"
    assert r["n_o_user_lanh"] == int((~df["la_insider"].astype(bool)).sum())


# ------------------------------------------------------------------ 3. OOF
def test_user_oof_khong_cho_mo_hinh_thay_user_duoc_cham():
    """★ Kiem bang DEM chu khong bang doc code: mot mo hinh gia ghi lai user da fit; neu
    user duoc cham co trong tap fit thi phep kiem OOF vo nghia."""
    dev = store.nap(["g3", "g5"], "dev")
    nho = dev[dev["user"].isin(sorted(dev["user"].unique())[:40])].copy()
    da_fit: list[set] = []

    class GiaLap:
        def fit(self, X):
            self.n_ = len(X)
            da_fit.append(self.n_)
            return self

        def diem(self, X):
            return np.arange(len(X), dtype=float)

    phan_chung.user_oof(nho, store.cot(["g3", "g5"]), GiaLap, n_fold=4)
    assert len(da_fit) == 4
    # moi fold fit tren ~3/4 du lieu -> tong xap xi 3x tong so dong
    assert abs(sum(da_fit) - 3 * len(nho)) < 0.05 * 3 * len(nho)


def test_oof_refit_tien_xu_ly_moi_fold():
    """Neu tien xu ly khong duoc refit thi `n_cot` moi fold se y het nhau MOI LUC —
    dieu do khong tu no chung minh gi, nen ta kiem THANG rang `TienXuLy.fit` duoc goi."""
    import ueba.phan_chung as pc
    dev = store.nap(["g3", "g5"], "dev")
    nho = dev[dev["user"].isin(sorted(dev["user"].unique())[:40])].copy()
    goc = pc.TienXuLy.fit
    dem = {"n": 0}

    def dem_fit(cls_dev, cot):
        dem["n"] += 1
        return goc(cls_dev, cot)

    pc.TienXuLy.fit = staticmethod(dem_fit)
    try:
        class G:
            def fit(self, X): return self
            def diem(self, X): return np.zeros(len(X))
        pc.user_oof(nho, store.cot(["g3", "g5"]), G, n_fold=3)
    finally:
        pc.TienXuLy.fit = goc
    assert dem["n"] == 3, f"TienXuLy.fit chi duoc goi {dem['n']} lan, phai la 3 (moi fold)"


# ------------------------------------------------------------------ 4. cuon
def test_cuon_bo_moc_khong_du_ngay_duong():
    """Nguong 30: moc thu tu cua dev chi co 5 ngay duong -> phai nam trong `bo_qua`,
    va phai duoc GHI RA chu khong loai lang le (§7 muc 9)."""
    dev = store.nap(["g3", "g5"], "dev")

    class G:
        def fit(self, X): return self
        def diem(self, X): return np.random.default_rng(0).normal(size=len(X))

    r = phan_chung.cuon_nghiem_ngat(dev, store.cot(["g3", "g5"]), G, n_goc=4)
    assert r["bo_qua"], "phai ghi lai moc bi bo, khong duoc im lang"
    assert all(b["n_duong"] < 30 for b in r["bo_qua"])
    assert all(g["k"] >= 30 for g in r["goc"])


# ------------------------------------------------------------------ 5. tai
def test_duong_cong_ngan_sach_lay_k_tu_config():
    dev = store.nap(["g3", "g5"], "dev")
    diem = np.random.default_rng(0).normal(size=len(dev))
    r = phan_chung.tai_van_hanh_chi_tiet(dev, diem)
    muc = [x["alert_moi_ngay"] for x in r["duong_cong_ngan_sach"]]
    assert muc == list(CFG.cac_muc_ngan_sach)
    for x in r["duong_cong_ngan_sach"]:
        assert x["k"] == CFG.k_ngan_sach(x["alert_moi_ngay"], "dev")
    a = r["alert_moi_ngay"]
    assert a["max"] >= a["p99"] >= a["p90"] >= a["p50"]
    assert r["n_ngay_khong_alert"] <= r["n_ngay_lich"]


# ---------------------------------------------- 6. nhan khoi phat tren LAT CAT
def test_nhan_khoi_phat_tren_lat_cat_SINH_RA_NHAN_GIA():
    """★★ Test hoi quy cua lop loi da lam sai mot ket luan (§7 muc 26).

    `nhan_ngay_khoi_phat(df)` dinh nghia "ngay duong DAU TIEN trong bang duoc truyen vao".
    Tren mot LAT CAT thoi gian, insider da tan cong tu truoc moc van duoc gan mot "ngay
    khoi phat" moi. Test nay khoa CHINH HANH VI DO — de khong ai vo tinh "sua" no roi
    tuong da xong, va de bat ky ai doc code cung thay ngay vi sao phai truyen `nhan=`.
    """
    from ueba.metrics import nhan_ngay_khoi_phat

    dev = store.nap(["g3"], "dev")
    kp_that = nhan_ngay_khoi_phat(dev)
    cat = dev["day"].quantile(0.5)
    te = (dev["day"] > cat).to_numpy()
    kp_lat = nhan_ngay_khoi_phat(dev[te])

    assert kp_lat.sum() > kp_that[te].sum(), (
        "lat cat phai sinh THEM nhan khoi phat gia — neu bang nhau thi hoac du lieu doi, "
        "hoac phep kiem nay khong con do dung thu can do"
    )
    # va nhan that phai la TAP CON cua nhan tren lat cat
    assert (kp_that[te] & ~kp_lat).sum() == 0


def test_cuon_nghiem_ngat_dung_nhan_TOAN_CUC_va_ghi_lai_so_nhan_gia():
    """Chieu nguoc lai: `cuon_nghiem_ngat` phai dung nhan toan cuc, va PHAI ghi ra
    chenh lech so voi ban tu-suy — vi chinh chenh lech do la thu da lam sai ket luan."""
    dev = store.nap(["g3", "g5"], "dev")

    class G:
        def fit(self, X): return self
        def diem(self, X): return np.random.default_rng(0).normal(size=len(X))

    r = phan_chung.cuon_nghiem_ngat(dev, store.cot(["g3", "g5"]), G, n_goc=4)
    for g in r["goc"]:
        assert g["k_onset"] <= g["k_onset_lat_cat"], g["moc"]
        assert g["n_nhan_gia"] == g["k_onset_lat_cat"] - g["k_onset"]
        lo, hi = g["onset_ci95"]
        assert 0.0 <= lo <= g["onset"] <= hi <= 1.0, (g["moc"], lo, g["onset"], hi)
    assert any(g["n_nhan_gia"] > 0 for g in r["goc"]), (
        "khong moc nao co nhan gia -> hoac dang tu-suy nhan (dung loi da sua), "
        "hoac phep doi chieu hong"
    )


def test_khoang_wilson_khong_sap_ve_diem_khi_khong_co_quan_sat():
    """Wald cho `[0, 0]` tu 0/5 — mot tuyen bo chac chan tuyet doi tu khong bang chung."""
    from ueba.metrics import khoang_wilson

    lo, hi = khoang_wilson(0, 5)
    assert lo == 0.0 and hi > 0.4, (lo, hi)
    lo, hi = khoang_wilson(3, 22)
    assert lo < 3 / 22 < hi and hi > 0.3
