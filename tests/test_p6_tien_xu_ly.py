"""Bat bien cua hop dong tien xu ly §12 (`ueba/preprocess.py`).

Nam dieu quan trong nhat, tat ca deu tung suyt bi bo qua:

  1. ⚠️ Scaler KHONG duoc fit tren locked test — test nay nam trong bang pytest cua P0
     nhung CHUA TUNG DUOC VIET, cung so phan voi phep kiem ro ri thoi gian.
  2. ⚠️ Phai doc duoc ARTEFACT PRODUCTION. Ban dau chi co test round-trip tren mot object
     vua fit roi ghi vao thu muc tam — no chay xanh trong khi `features/tien_xu_ly.json`
     that su HONG (thieu truong `cot_song`, `ap_dung` nem KeyError).
  3. ⚠️ Cot HANG SO phai bi loai TRUOC khi scale.
  4. ⚠️ Khong duoc dien sentinel lon. Ban dau dien 999 cho `ngay_ke_tu_lan_cuoi_*`: dung
     ve NGHIA nhung sau RobustScaler thanh ~997, va ba cot do chiem 96,82% tong phuong
     sai, effective dimension tut ve 2,38.
  5. ⚠️ Khong con loai thieu "chua du lich su" — da loai tru bang bat bien cau truc
     `burn_in_danh_gia >= so_ngay_neo + max_ngay_xu_huong`, khong phai bang mot co.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel, store                                    # noqa: E402
from ueba.config import CFG, STORE                               # noqa: E402
from ueba.preprocess import (BIEN, COT_METADATA, KHONG_CO_SU_KIEN,  # noqa: E402
                             NGUONG_CHET, NGUONG_SPEARMAN, OUT, TienXuLy)

NHOM = ["g1", "g2", "g3", "g4", "g5"]

pytestmark = pytest.mark.skipif(
    not (STORE / "g5.parquet").exists(),
    reason="chua dung store — chay `python features/build_features.py --all`",
)


@pytest.fixture(scope="module")
def dev() -> pd.DataFrame:
    return store.nap(NHOM, "dev")


@pytest.fixture(scope="module")
def s(dev) -> TienXuLy:
    return TienXuLy.fit(dev, store.cot(NHOM))


# ------------------------------------------------------------------ R3 / §12
def test_tu_choi_fit_ngoai_development():
    """★ Quy tac R3. `fit` phai GAY chu khong phai canh bao."""
    te = store.nap(["g1"], "test")
    with pytest.raises(AssertionError, match="development"):
        TienXuLy.fit(te, store.cot("g1"))


def test_scaler_khong_fit_tren_test(s, dev):
    """★ Tham so scaler phai TRUNG KHIT khi fit lai chi tu dev — tuc test khong gop vao."""
    lai = TienXuLy.fit(dev, store.cot(NHOM))
    assert lai.tam == s.tam and lai.thang == s.thang and lai.cot == s.cot

    # ... va phai KHAC ban fit tren toan bo, neu khong thi phep kiem tren vo nghia.
    # ⚠️ Khong so bang MOT cot: `n_http` hang so o 79% user nen trung vi dev trung khit
    # trung vi toan bo — chon nham cot se cho ket luan sai. So CA BO tham so.
    toan = store.nap(NHOM).assign(tap="dev")
    ban_toan = TienXuLy.fit(toan, store.cot(NHOM))
    khac = [c for c in s.tam if ban_toan.tam.get(c) != s.tam[c]
            or ban_toan.thang.get(c) != s.thang[c]]
    assert khac, "fit tren dev va tren toan bo cho tham so y het -> phep kiem vo nghia"


def test_artefact_production_doc_duoc_va_cho_dung_ket_qua(s, dev):
    """★★ Test nay bat duoc loi ma `test_ghi_va_doc_lai` KHONG bat duoc.

    Loi da mac that: truong `cot_song` duoc them vao dataclass SAU khi `chuan_bi()` da
    ghi JSON, va khong ai chay lai. `doc()` khong bao loi (dataclass lay default `[]`),
    no hong IM LANG roi moi vo o `ap_dung` voi KeyError. Round-trip tren object vua fit
    khong the thay dieu do — phai doc dung tep production.
    """
    assert OUT.exists(), f"thieu {OUT} — chay `python -c 'from ueba.preprocess import chuan_bi; chuan_bi()'`"
    tu_tep = TienXuLy.doc()
    assert tu_tep.cot_song, "artefact thieu `cot_song` — da cu so voi schema hien tai"
    assert tu_tep.cot == s.cot and tu_tep.tam == s.tam

    A = tu_tep.ap_dung(dev)
    B = s.ap_dung(dev)
    pd.testing.assert_frame_equal(A, B)


def test_ap_dung_len_test_khong_uoc_luong_lai(s):
    """Ap len locked test chi la thay so. Cot ra phai dung bang danh sach da chot."""
    te = store.nap(NHOM, "test")
    Z = s.ap_dung(te)
    assert list(Z.columns) == s.cot
    assert len(Z) == CFG.n_o("test")
    assert not Z.isna().any().any()
    assert not np.isinf(Z.to_numpy(dtype="float64")).any()


# ------------------------------------------- ⓪ metadata · ① cot chet · bat bien
def test_loai_cot_metadata_theo_provenance(s):
    """Cot metadata mo ta cau truc to chuc, khong mo ta hanh vi user-ngay.

    Bo theo PROVENANCE (da dung ben trong shrinkage roi), khong theo nhan va khong theo
    eta². Them lai CA CUM trong mot ablation o P10.
    """
    for c in COT_METADATA:
        assert c not in s.cot and c not in s.cot_song, c
    assert not [c for c in s.cot if c.startswith("scale_zero_")]


def test_khong_con_thieu_vi_chua_du_lich_su(dev):
    """★ Bat bien cau truc thay cho co `thieu_lich_su`.

    Co cu bang DUNG `(60 <= tenure <= 89)` — 0 o lech — nen no la `dang_khoi_dong` doi
    ten, dung thu §9 cam. Bo co thoi thi CHUA DU: gia tri dien vao van tai dung dai do
    (`slope_truot_30 == 0` cho precision 98,78%, recall 100%). Cach duy nhat sach la
    nang moc danh gia len 90 de dai luong xu huong tinh duoc o MOI o.
    """
    CFG.assert_bat_bien_lich_su()
    con = [c for c in store.cot(NHOM)
           if c not in KHONG_CO_SU_KIEN and not c.startswith("scale_zero_")
           and dev[c].isna().any()]
    assert not con, f"con cot thieu vi chua du lich su: {con}"


def test_loai_cot_chet_truoc_khi_scale(s, dev):
    """Cot hang so lam RobustScaler chia cho 0 va lam hiep phuong sai VAE suy bien."""
    for x in s.cot_chet:
        assert x["do_phu"] < NGUONG_CHET or x["n_gia_tri_phan_biet"] <= 1
    Z = s.ap_dung(dev)
    assert (Z.nunique() > 1).all(), f"con cot hang so: {list(Z.columns[Z.nunique() <= 1])}"


# --------------------------------------------------------- ③ gia tri thieu
def test_dien_trung_tinh_khong_dung_sentinel(s, dev):
    """★ Dien 999 lam ba cot khoang cach chiem 96,82% phuong sai. Phai dien TRUNG VI."""
    assert set(s.trung_vi_dien) == {c for c in KHONG_CO_SU_KIEN if c in s.cot_song}
    for c, v in s.trung_vi_dien.items():
        assert v == pytest.approx(float(dev[c].median()), abs=1e-9), c
        assert v < 100, f"{c} dien {v} — nghi ngo sentinel lon quay lai"
    for c in ("gio_logon_dau", "gio_logoff_cuoi"):
        assert s.trung_vi_dien[c] > 1.0, "gio giac dien 0 = 'dang nhap luc 0 gio', sai nghia"


def test_chi_con_mot_co_va_no_mang_nghia_hanh_vi(s, dev):
    """`khong_co_su_kien` hop le vi mang NGHIA HANH VI, khong phai vi no chua ngay duong."""
    Z = s.ap_dung(dev)
    assert "khong_co_su_kien" in Z.columns
    assert "thieu_lich_su" not in Z.columns
    thieu = dev[[c for c in KHONG_CO_SU_KIEN if c in s.cot_song]].isna().any(axis=1)
    assert (Z["khong_co_su_kien"].to_numpy() == thieu.to_numpy().astype(int)).all()


# ---------------------------------------------------------- ④ scale · winsorize
def test_winsorize_sau_scale(s, dev):
    """RobustScaler KHONG cat outlier (tai lieu sklearn) — phai winsorize nhu §5.1 lam."""
    Z = s.ap_dung(dev)
    co_scale = [c for c in Z.columns if c in s.tam]
    assert Z[co_scale].abs().max().max() <= BIEN + 1e-9


def test_thu_hang_va_co_nhi_phan_khong_bi_scale(s, dev):
    Z = s.ap_dung(dev)
    for c in Z.columns:
        if c.startswith(("phan_vi_", "pz_")):
            assert 0.0 <= Z[c].min() and Z[c].max() <= 1.0, c
    nhi = [c for c in Z.columns if c.startswith(("chua_tung_thay_", "khac_mode_peer_",
                                                 "co_", "som_hon_", "muon_hon_"))
           or c == "khong_co_su_kien"]
    assert nhi
    for c in nhi:
        assert set(pd.unique(Z[c])) <= {0, 1}, c


def test_hinh_hoc_khong_bi_mot_nhom_chi_phoi(s, dev):
    """★ Cong hinh hoc: truoc khi sua, g2 chiem 96,82% phuong sai va effective dim = 2,38.

    Voi LOF/OC-SVM/VAE thi "88 cot" khi do thuc chat chi la 3 cot.
    """
    from ueba.manifest import manifest
    Z = s.ap_dung(dev)
    v = Z.var()
    nhom = manifest().set_index("ten")["nhom"].to_dict()
    theo = v.groupby(pd.Series({c: nhom.get(c, "co") for c in Z.columns})).sum()
    assert (theo / theo.sum()).max() < 0.50, f"mot nhom chi phoi: {(theo/theo.sum()).round(3).to_dict()}"

    lam = np.linalg.svd((Z - Z.mean()).to_numpy(dtype="float64"), compute_uv=False) ** 2
    lam = lam / lam.sum()
    assert 1 / np.sum(lam ** 2) > 5.0, "effective dimension qua thap"


# ------------------------------------------------------------- ⑤ du thua
def test_khong_con_cap_nao_vuot_nguong(s, dev):
    Z = s.ap_dung(dev)
    R = Z.rank().corr().abs().to_numpy()
    np.fill_diagonal(R, 0.0)
    assert R.max() < NGUONG_SPEARMAN, f"con cap r = {R.max():.4f} sau khi loc"


def test_loc_du_thua_khong_bo_ca_hai_ben_cua_mot_kenh(s):
    """Moi cot bi loai phai co mot cot GIU van con trong ket qua."""
    con = set(s.cot)
    for x in s.cap_bi_loai:
        assert x["giu"] in con and x["loai"] not in con, x


def test_uu_tien_giu_ban_truot_hon_ban_neo(s):
    for x in s.cap_bi_loai:
        if "_neo" in x["loai"] or "_neo" in x["giu"]:
            assert "_neo" in x["loai"] and "_truot" in x["giu"], x


def test_kenh_goc_khong_bi_dai_luong_gop_hat_cang(s):
    assert "n_device_connect" in s.cot and "n_kenh_hoat_dong" not in s.cot


def test_ghi_va_doc_lai_khong_mat_gi(s, tmp_path):
    p = s.ghi(tmp_path / "tien_xu_ly.json")
    lai = TienXuLy.doc(p)
    assert lai.cot == s.cot and lai.tam == s.tam and lai.cot_song == s.cot_song
