"""Bat bien cua P5 — nhom 5 (dong hien da kenh).

Cong kiem: `n_events_chuan` KHONG bi HTTP chi phoi (tho: 86,8%) · phan vi la THU HANG
GIUA nen kenh hang so cho dung 0,5 · dung `>` khong phai `>=` · ewma/slope chi doc
ngay `< t`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel                                  # noqa: E402
from ueba.config import CFG, STORE                      # noqa: E402
from ueba.features._chung import cua_so_ca_nhan         # noqa: E402
from ueba.features.g5_cooccur import (KENH, NGUON_KENH,  # noqa: E402
                                      SPAN_EWMA, SPAN_SLOPE, _do_doc)
from ueba.manifest import assert_cot_hop_le             # noqa: E402
from ueba import store                                  # noqa: E402

pytestmark = pytest.mark.skipif(
    not (STORE / "g5.parquet").exists(),
    reason="chua dung g5 — chay `python features/build_features.py --group g5`",
)


@pytest.fixture(scope="module")
def g5() -> pd.DataFrame:
    d = pd.read_parquet(STORE / "g5.parquet")
    d["day"] = pd.to_datetime(d["day"])
    return d


@pytest.fixture(scope="module")
def lv(g5) -> pd.DataFrame:
    g3 = pd.read_parquet(STORE / "g3.parquet")
    g3["day"] = pd.to_datetime(g3["day"])
    d = panel.ngay_lam_viec().merge(g5, on=["user", "day"]).merge(g3, on=["user", "day"])
    return d[d["n_events_chuan_truot"].notna()]


def test_kich_thuoc_va_cot(g5):
    assert len(g5) == 464_687
    assert len(store.cot("g5")) == 16
    assert_cot_hop_le(g5, nhom="g5")


# ------------------------------------------------------ cong kiem chinh cua P5
def test_n_events_chuan_khong_bi_http_chi_phoi(lv):
    """★ `n_events` tho co 86,8% la HTTP — EWMA/slope tren no chi la EWMA/slope cua HTTP.

    Sau chuan hoa, moi kenh phai dong gop NGANG NHAU: do bang tuong quan Spearman giua
    tung kenh va dai luong gop. Ban tho lech hoan toan ve hai kenh lon.
    """
    ty = CFG.design["n_events_thanh_phan"]
    assert max(ty.values()) > 0.86, "ty trong HTTP khac voi so da do"

    tho = {c: lv[c].corr(lv["n_events"], method="spearman") for c in KENH}
    chuan = {c: lv[c].corr(lv["n_events_chuan_truot"], method="spearman") for c in KENH}

    lon = [c for c in KENH if ty[c] > 0.05]        # n_http, n_email
    nho = [c for c in KENH if ty[c] < 0.02]

    assert min(tho[c] for c in lon) > 0.9
    assert max(tho[c] for c in nho) < 0.3
    # ban chuan hoa: khong con khoang cach giua kenh lon va kenh nho
    assert max(chuan.values()) - min(chuan.values()) < 0.15, chuan
    assert chuan["n_http"] < max(chuan[c] for c in nho), (
        "HTTP van tro hon cac kenh nho -> chua chuan hoa that su"
    )


def test_dung_dinh_nghia_tong_phan_vi_cua_nhom_3(lv):
    """★ `n_events_chuan_truot` PHAI bang dung tong `phan_vi_*` cua nhom 3.

    Hai nhom dung chung `_chung.cua_so_ca_nhan`; phep kiem nay bat truong hop ai do
    tach ra hai ban rieng roi chung troi khoi nhau.
    """
    tong = lv[[f"phan_vi_{c}" for c in KENH]].sum(axis=1)
    assert np.allclose(tong, lv["n_events_chuan_truot"])


def test_phan_vi_la_thu_hang_giua_khong_phai_ti_le_nho_hon_bang(lv):
    """★ Loi da mac that: `(W <= x).mean()` cho kenh HANG SO bang 1,0 — tuc dat TRAN.

    Do duoc truoc khi sua: phan_vi_n_http = 1,0 o 99,2% so o, va n_events_chuan nam tren
    6,5/7 o 66,4% so o. Nguoi cang nham chan cang bi cham diem cao.
    Thu hang giua cho kenh hang so dung 0,5 — trung tinh.
    """
    for c in KENH:
        s = lv[f"phan_vi_{c}"]
        assert (s == 1.0).mean() < 0.02, f"phan_vi_{c} van dat tran o {(s==1).mean():.1%} o"
        assert s.between(0, 1).all()

    # tran cua tong la 7; trung vi phai quanh trung tinh 3,5 chu khong sat tran
    x = lv["n_events_chuan_truot"]
    assert (x >= 6.5).mean() < 0.01
    assert 3.0 < x.median() < 4.0


def test_dung_lon_hon_han_khong_phai_lon_hon_bang():
    """★ Chot 1: voi kenh hang so, P95 bang dung gia tri co dinh.

    `>=` se bien MOI ngay binh thuong thanh "bat thuong" — do duoc: 5,844 kenh/ngay
    thay vi 0,038, tuc bao dong gap 152 lan.
    """
    lv = pd.DataFrame({
        "user": ["u"] * 6 + ["v"] * 6,
        "hang_so": [5.0] * 6 + [1, 1, 1, 1, 1, 9],
    })
    r = cua_so_ca_nhan(lv, ["hang_so"], 3, can=("phan_vi", "vuot_p95", "chua_tung_thay"))

    u = r.iloc[:6]
    assert u["vuot_p95_hang_so"].iloc[3:].eq(0).all(), "kenh hang so KHONG duoc tu bao dong"
    assert u["phan_vi_hang_so"].iloc[3:].eq(0.5).all(), "kenh hang so phai cho dung 0,5"
    assert u["chua_tung_thay_hang_so"].iloc[3:].eq(0).all()

    v = r.iloc[6:]
    assert v["vuot_p95_hang_so"].iloc[-1] == 1, "gia tri vot len phai kich hoat"
    assert v["vuot_p95_hang_so"].iloc[3:5].eq(0).all()


def test_do_doc_dung_cong_thuc_va_chi_doc_ngay_truoc_t():
    """★ slope phai la do doc hoi quy that, va KHONG duoc nhin gia tri cua chinh ngay t."""
    y = np.arange(10, dtype="float64")          # duong thang do doc 1
    s = _do_doc(y, 3)
    # can 3 ngay TRUOC t -> gia tri dau tien o vi tri 3, khong phai 2: chinh cai lech mot
    # nay la khac biet giua "3 ngay ke ca hom nay" va "3 ngay truoc hom nay"
    assert np.isnan(s[:3]).all()
    assert np.allclose(s[3:], 1.0)

    y2 = np.arange(10, dtype="float64") * -2.0  # do doc -2
    assert np.allclose(_do_doc(y2, 3)[3:], -2.0)

    # doi gia tri cua chinh ngay t KHONG duoc lam doi slope tai t
    y3 = y.copy()
    y3[7] = 999.0
    assert _do_doc(y3, 3)[7] == pytest.approx(s[7])
    assert _do_doc(y3, 3)[8] != pytest.approx(s[8]), "ngay t-1 PHAI anh huong den t"


def test_n_kenh_hoat_dong_dem_dung_5_nguon(g5):
    p = panel.luoi_day_du().merge(g5[["user", "day", "n_kenh_hoat_dong"]],
                                  on=["user", "day"])
    dem = sum((p[ke].sum(axis=1) > 0).astype(int) for ke in NGUON_KENH.values())
    assert (p["n_kenh_hoat_dong"] == dem).all()
    assert p["n_kenh_hoat_dong"].between(0, 5).all()
    assert p.loc[p["vang_mat"] == 1, "n_kenh_hoat_dong"].eq(0).all()


def test_so_cap_bang_to_hop_chap_2(lv):
    """n_cap = C(m,2) voi m la so kenh vuot han. Gia tri hop le: 0,1,3,6,10,15,21."""
    hop_le = {m * (m - 1) / 2 for m in range(len(KENH) + 1)}
    assert set(pd.unique(lv["n_cap_kenh_cung_bat_thuong"].dropna())) <= hop_le


def test_chuoi_tang_dung_va_khong_tran_qua_ranh_gioi_user(g5):
    d = panel.ngay_lam_viec().merge(g5, on=["user", "day"]).sort_values(["user", "day"])
    for b in ("truot", "neo"):
        s, streak = d[f"n_events_chuan_{b}"], d[f"so_ngay_lien_tiep_tang_{b}"]
        assert streak.dropna().min() >= 0
        # o dau tien cua moi user khong the co chuoi tang
        dau = d.groupby("user").head(1)
        assert dau[f"so_ngay_lien_tiep_tang_{b}"].fillna(0).eq(0).all()
        # streak > 0 <=> hom nay tang so voi hom qua
        tang = s > s.groupby(d["user"]).shift(1)
        assert ((streak > 0) == tang).loc[s.notna()].all()


def test_khong_ngay_duong_nao_mat_vi_thieu_lich_su(g5):
    """slope_30 can them 30 ngay sau burn-in — phai chung minh khong ngay duong nao roi vao do.

    Ngay duong som nhat o tenure 111, burn-in 60 -> con du cho. Neu doi cua so, test gay.
    """
    rs = panel.risk_set().merge(g5, on=["user", "day"])
    duong = rs[rs["y_event"] == 1]
    assert len(duong) == CFG.k("toan_bo")
    for c in store.cot("g5"):
        assert duong[c].isna().sum() == 0, f"{c} thieu tren {duong[c].isna().sum()} ngay duong"


def test_baseline_neo_bi_che_ngoai_risk_set(g5):
    """Voi hang tenure < burn_in, vung neo chua ca ngay tuong lai cua chinh hang do.

    Nen chung phai la NaN — nham hai muc: (a) khong bao gio duoc dung, (b) phep kiem xao
    du lieu tuong lai o P6 khong bao dong nham.
    """
    d = panel.ngay_lam_viec().merge(g5, on=["user", "day"])
    som = d[d["tenure"] < CFG.so_ngay_neo]
    for c in [f"n_events_chuan_{b}" for b in ("truot", "neo")]:
        assert som[c].isna().all(), f"{c} co gia tri trong vung burn-in"
    assert d.loc[d["tenure"] >= CFG.so_ngay_neo, "n_events_chuan_neo"].notna().all()


def test_neo_giu_duoc_tin_hieu_ma_truot_danh_mat_tren_kb2(g5):
    """★ Chot 3: cua so truot bi kb2 lam ban (13,9/60 ngay), neo thi khong.

    Trong mot cuoc tan cong dai, hanh vi cao tro thanh "binh thuong moi" nen phan vi truot
    tut ve trung tinh. Hieu `neo - truot` phai DUONG tren ngay duong va gan 0 tren ngay am.
    """
    rs = panel.risk_set().merge(g5, on=["user", "day"])
    hieu = rs["n_events_chuan_neo"] - rs["n_events_chuan_truot"]
    duong, am = hieu[rs["y_event"] == 1], hieu[rs["y_event"] == 0]

    assert duong.mean() > 0, "neo khong giu duoc gi hon truot -> chot 3 khong con co so"
    assert duong.mean() > 5 * am.mean()

    kb2 = hieu[(rs["y_event"] == 1) & (rs["kich_ban"] == 2)]
    assert kb2.mean() > am.mean() * 10, (
        "kb2 la kich ban lam ban baseline nang nhat nen phai la noi hieu lon nhat"
    )


def test_moi_cot_xu_huong_co_du_hai_baseline():
    cot = set(store.cot("g5"))
    for b in ("truot", "neo"):
        assert f"n_events_chuan_{b}" in cot
        assert f"so_ngay_lien_tiep_tang_{b}" in cot
        assert all(f"ewma_{b}_{n}" in cot for n in SPAN_EWMA)
        assert all(f"slope_{b}_{n}" in cot for n in SPAN_SLOPE)
    # hai cot cung ngay chi co mot ban — chung mo ta HOM NAY, khong phai xu huong
    assert "n_kenh_hoat_dong_neo" not in cot
    assert "n_cap_kenh_cung_bat_thuong_neo" not in cot


def test_7_kenh_gop_lay_tu_so_do_khong_go_tay():
    from ueba.features.g3_personal import CHE_DO_B
    assert set(KENH) == set(CFG.design["n_events_thanh_phan"])
    assert set(KENH) == set(CHE_DO_B), (
        "7 kenh gop thanh n_events dung bang 7 kenh thoai hoa cua che do 🅑 — "
        "day la ly do chot 1 (`>`) khong phai truong hop hiem ma la pho bien"
    )
    assert sum(CFG.design["n_events_thanh_phan"].values()) == pytest.approx(1.0)
