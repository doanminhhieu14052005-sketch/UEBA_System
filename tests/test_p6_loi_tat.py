"""Cong LOI TAT METADATA — chay tren MA TRAN CUOI CUNG, khong phai tren feature store.

Vi sao phai co mot tep test rieng cho mot ham duy nhat:

  `quet_loi_tat_metadata` la cong DUY NHAT bat duoc lop loi §13.4.10 — mot cot khong vi
  pham R1 (khong phan giai toi danh tinh), khong vi pham R2 (precision THAP, khong phai
  cao), khong nam trong manifest (sinh trong `preprocess`, di vong qua allowlist), nhung
  van tai dung lai `tenure`:

        thieu_lich_su       == (60 <= tenure <= 89)     0 o lech
        slope_truot_30 == 0 => tenure 60-89             precision 98,78% · recall 100%

  Truoc do no chi duoc chay MOT LAN bang tay luc dieu tra. Mot cong chi chay mot lan thi
  khong phai cong — dung so phan cua `kiem_khong_dung_tuong_lai` (viet o P0, khong ai goi,
  va neu goi se bao xanh gia). Tep nay bien no thanh phep do chay moi lan `pytest`.

Ba phep kiem, va CA BA deu can thiet:

  1. ✅ ma tran production sach                — thuoc do se dung o P7 tro di
  2. ⚠️ CHUNG DUONG tong hop (`slope == 0`)    — chung minh cong CON NHAY; neu bo phep
     nay thi mot ham `return DataFrame()` rong cung se cho test 1 mau xanh
  3. ⚠️ CHUNG AM tren du lieu that            — bo `nguong_khoang` di thi 72/232 vi tat bi
     gan co, phan lon la cot phu ~99,8% so dong (khoang tenure trai het dai nen "lap kin"
     mot cach tam thuong). Phep nay khoa lai rang bug do khong quay lai.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import store                                            # noqa: E402
from ueba.config import CFG, STORE                                # noqa: E402
from ueba.leakage import VI_TAT, quet_loi_tat_metadata            # noqa: E402
from ueba.preprocess import TienXuLy                              # noqa: E402

NHOM = ["g1", "g2", "g3", "g4", "g5"]

pytestmark = pytest.mark.skipif(
    not (STORE / "g5.parquet").exists(),
    reason="chua dung store — chay `python features/build_features.py --all`",
)


@pytest.fixture(scope="module")
def dev() -> pd.DataFrame:
    return store.nap(NHOM, "dev")


@pytest.fixture(scope="module")
def Z(dev) -> pd.DataFrame:
    """Ma tran CUOI CUNG — doc artefact production, khong fit lai."""
    return TienXuLy.doc().ap_dung(dev)


@pytest.fixture(scope="module")
def meta(dev) -> pd.DataFrame:
    """⚠️ Phai co CA `role`. Truyen thieu cot nay thi lop kiem "tap trung theo dinh danh"
    im lang khong chay va cong tra ve 0 muc — mot mau xanh gia dung kieu cu."""
    from ueba import panel
    m = dev[["user", "day", "tenure"]].reset_index(drop=True)
    m["role"] = m["user"].map(panel.role_tinh())
    assert m["role"].notna().all()
    return m


@pytest.fixture(scope="module")
def bang(Z, meta, dev) -> pd.DataFrame:
    """`y` truyen vao CHI de xep uu tien dieu tra — lop 1 khong dung no de quyet dinh."""
    return quet_loi_tat_metadata(Z.reset_index(drop=True), meta,
                                 dien=TienXuLy.doc().trung_vi_dien,
                                 y=dev["y_event"].to_numpy())


# ------------------------------------------------------------------ 1. production
def _tai_dung_tenure(b: pd.DataFrame) -> pd.DataFrame:
    return b[(b["lap_kin_khoang"] >= 0.90) & (b["ty_le_khoang"] <= 0.90)]


def test_khong_vi_tat_nao_tai_dung_dai_TENURE(bang):
    """★★ Cong CUNG. Day dung la lop loi §13.4.10 — phai bang 0, khong co ngoai le."""
    xau = _tai_dung_tenure(bang)
    assert xau.empty, "vi tat tai dung dai tenure:\n" + xau.head(10).to_string()


def test_bon_muc_tap_trung_theo_role_da_dong_bang(bang):
    """4/232 muc con lai deu la **tap trung theo `role`**, khong phai theo tenure (§13.4.10).

    Ba muc dau la su that ve to chuc chu khong phai loi ma hoa: mot so `role` gan nhu khong
    dung kenh http/email nen phan duoi cua phan phoi don ve ho. Muc thu tu suy bien — tap
    ho tro chi co **2** dong. Danh sach duoc DONG BANG o day de mot muc MOI xuat hien se
    lam pytest do va bat phai dieu tra, thay vi troi qua im lang.
    """
    co = bang[bang["gan_co"]]
    assert len(co) == 4, co.to_string()
    assert set(zip(co["cot"], co["vi_tat"])) == {
        ("n_http", "<= p05"),
        ("n_domain", "<= p05"),
        ("ngay_ke_tu_lan_cuoi_nguoi_nhan", ">= p95"),
        ("phan_vi_n_logon_logoff", "== 0"),
    }
    assert _tai_dung_tenure(co).empty, "mot muc vua chuyen sang tai dung tenure"


def test_quet_du_bon_vi_tat_va_moi_cot(bang, Z):
    """Cong phai thuc su quet — mot bang rong cung se lam test tren xanh."""
    assert len(bang) > 0
    assert set(bang["vi_tat"]) <= set(VI_TAT)
    assert bang["cot"].nunique() >= 0.5 * Z.shape[1], (
        "qua it cot duoc quet — vi tat co the dang bi bo qua im lang"
    )


def test_khong_con_cot_nao_trung_khit_mot_dai_tenure(Z, meta):
    """Phat bieu truc tiep cua §13.4.10, khong qua vi tat: khong co cot nao la ham cua
    rieng `tenure`. Doi chieu bang tuong quan tuyet doi voi `tenure` tren tung cot."""
    t = meta["tenure"].to_numpy(dtype="float64")
    r = Z.reset_index(drop=True).apply(
        lambda c: abs(np.corrcoef(c.to_numpy(dtype="float64"), t)[0, 1])
        if c.nunique() > 1 else 0.0)
    assert r.max() < 0.90, f"cot gan nhu la ham cua tenure: {r.idxmax()} r = {r.max():.4f}"


# --------------------------------------------------- 2. chung duong (cong con nhay)
def test_chung_duong_cot_tai_dung_dai_tenure_phai_bi_bat(Z, meta):
    """⚠️ Tai dung DUNG lop loi §13.4.10: mot cot bang 0 tren mot LAT CAT tenure.

    Day chinh la hinh dang cua `slope_truot_30` khi moc danh gia con la 60 — no bang 0 o
    moi hang tenure 60-89 vi cua so 30 ngay chua tinh duoc, va bang 0 o gan nhu khong hang
    nao khac. Neu cong khong bat duoc no thi cong vo dung.
    """
    lat = CFG.burn_in_danh_gia + 30            # 90 -> 119, dung do rong cua bug that
    t = meta["tenure"].to_numpy()
    gia = pd.DataFrame({"gia_slope_30": np.where(t < lat, 0.0, np.abs(np.sin(t)) + 0.1)})
    b = quet_loi_tat_metadata(gia, meta)
    assert b["gan_co"].any(), "cong KHONG bat duoc chung duong — no dang mu"
    d = b[b["gan_co"]].iloc[0]
    assert d["vi_tat"] == "== 0"
    assert d["tenure_tu"] == CFG.burn_in_danh_gia and d["tenure_den"] == lat - 1
    assert d["lap_kin_khoang"] == pytest.approx(1.0)


def test_chung_duong_co_nhi_phan_dung_bang_dai_tenure(meta):
    """Hinh dang goc: chinh la co `thieu_lich_su` da bi bo o v7."""
    t = meta["tenure"].to_numpy()
    gia = pd.DataFrame({"gia_thieu_lich_su": (t < CFG.burn_in_danh_gia + 30).astype(float)})
    b = quet_loi_tat_metadata(gia, meta)
    assert b["gan_co"].any(), "cong KHONG bat duoc co nhi phan trung khit dai tenure"


# ------------------------------------------------- 3. chung am (khong bao dong gia)
def test_cot_phu_gan_het_so_dong_khong_bi_gan_co(bang):
    """★ Bug cua ban v1 cua chinh ham nay: 72/232 vi tat bi gan co.

    Nguyen nhan: v1 chi doi "tap ho tro LAP KIN khoang tenure cua no". Mot vi tat phu
    99,8% so dong tat nhien trai het dai tenure, nen no lap kin khoang do MOT CACH TAM
    THUONG. Phai doi them dieu thu hai: khoang do la mot LAT CAT HEP.
    """
    rong = bang[bang["ty_le"] > 0.90]
    assert not rong.empty, "khong con vi tat nao phu > 90% — chung am da mat, xem lai"
    assert _tai_dung_tenure(rong).empty, (
        "vi tat phu gan het so dong bi coi la tai dung tenure — `nguong_khoang` mat tac dung:\n"
        + _tai_dung_tenure(rong).head().to_string()
    )


def test_lop_1_khong_dung_nhan(Z, meta, dev):
    """★ R2/§9: mot cot bi cam vi no TAI DUNG metadata, khong phai vi vung do khong co
    ngay duong. Bo `y` di thi ket luan `gan_co` phai KHONG DOI mot dong nao."""
    Zr = Z.reset_index(drop=True)
    co_nhan = quet_loi_tat_metadata(Zr, meta, y=dev["y_event"].to_numpy())
    khong = quet_loi_tat_metadata(Zr, meta)
    khoa = ["cot", "vi_tat"]
    a = co_nhan.set_index(khoa)["gan_co"].sort_index()
    b = khong.set_index(khoa)["gan_co"].sort_index()
    pd.testing.assert_series_equal(a, b)
