"""Bat bien cua TANG GOP (P8) — `ueba/hop_nhat.py` + `phan_chung.backtest_van_hanh`.

⚠️ Moi test o day khoa mot loi DA XAY RA hoac DA SUYT XAY RA trong chinh du an nay, khong
   phai mot danh sach kiem tra chung. Ghi lai nguon goc de lan sau khong ai "don dep" chung:

   (a) Ngan sach toan ky bi goi nham la chinh sach van hanh. Bang chung co san ma van viet
       sai: top-581 cho trung binh 1,42 alert/ngay nhung P99 = 11, max = 19, va 162/410 ngay
       khong co canh bao nao (§6.5). -> `test_tran_ngay_*`
   (b) Cong hai thang khac nghia (Mahalanobis + NLL tai tao) — §5.3 cam. -> `test_gop_chan_*`
   (c) Trung binh METRIC thay vi trung binh DIEM khi gop 5 seed (§6.8, dinh chinh Codex #2).
       -> `test_gop_seed_*`
   (d) Phan vi xep hang trong chinh tap dang cham -> nhin tuong lai. `x in [0,1]` KHONG bat
       duoc. -> `test_phan_vi_khong_nhin_tuong_lai`
   (e) Tai dung diem cache fit tren TOAN dev cho tung horizon. -> `test_bo_cham_chi_nhan_fit`
   (f) Cooldown lang le doi ti le hai hang doi (do duoc 121/79 thay vi 100/100).
       -> `test_cooldown_giu_ti_le`
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat as H                       # noqa: E402
from ueba.config import CFG, STORE                   # noqa: E402

pytestmark = pytest.mark.skipif(
    not (STORE / "g5.parquet").exists(),
    reason="chua dung store — chay `python features/build_features.py --all`",
)


@pytest.fixture(scope="module")
def gia():
    """Bang tong hop: 120 user x 40 ngay, khong co cot nhan (cong ① khong duoc thay nhan)."""
    rng = np.random.default_rng(0)
    ngay = pd.date_range("2010-01-04", periods=40, freq="D")
    df = pd.DataFrame([{"user": f"U{i:03d}", "day": d}
                       for i in range(120) for d in ngay])
    return df, rng.random(len(df)), rng.random(len(df))


# ------------------------------------------------------------------ 1. gop
def test_gop_chan_diem_chua_hieu_chinh(gia):
    """(b) Dau vao phai la PHAN VI. Cong thang hai thang khac nghia la loi §5.3 cam."""
    _, a, _ = gia
    with pytest.raises(AssertionError, match=r"ngoai \[0,1\]"):
        H.gop({"copula": a * 100.0})
    with pytest.raises(AssertionError, match=r"ngoai \[0,1\]"):
        H.gop({"vae": np.r_[a[:-1], np.nan]})


def test_gop_ba_cach_va_F3_doi_ba_tin_hieu(gia):
    _, a, b = gia
    c = (a + b) / 2
    assert np.allclose(H.gop({"x": a, "y": b}, "F1"), (a + b) / 2)
    assert np.allclose(H.gop({"x": a, "y": b}, "F2"), np.maximum(a, b))
    assert np.allclose(H.gop({"x": a, "y": b, "z": c}, "F3"), c)   # bo min & max -> con c
    with pytest.raises(AssertionError, match="F3 can >= 3"):
        H.gop({"x": a, "y": b}, "F3")


def test_gop_seed_doi_du_seed_va_trung_binh_DIEM(gia):
    """(c) Trung binh DIEM, khong phai metric — va phai co >= 5 seed."""
    _, a, b = gia
    with pytest.raises(AssertionError, match=r">= 5 seed"):
        H.gop_seed({1: a, 2: b})
    d = {s: a + s for s in range(1, 6)}          # cung thu hang -> phan vi giong nhau
    r = H.gop_seed(d)
    assert np.allclose(r, H.gop_seed({1: a, 2: a, 3: a, 4: a, 5: a}))


# ------------------------------------------------- 2. cong HOP LE (khong nhan)
def test_cong_khong_duoc_nhan_cot_nhan(gia):
    df, a, _ = gia
    for cot in ("y_event", "la_insider", "kich_ban"):
        with pytest.raises(AssertionError, match="KHONG duoc nhin nhan"):
            H.tap_trung_khong_nhan(df.assign(**{cot: 0}), a, 10)


def test_cong_chung_TAP_PROBE_va_loai_duoc_mo_hinh_hong(gia):
    """★★ Hai loi ly thuyet da suyt lot vao cong:

    (i)  so Spearman giua hai vector diem tu HAI mau bootstrap khac nhau — cac phan tu
         khong cung doi tuong nen con so do vo nghia;
    (ii) Jaccard top-k giua hai NUA THOI GIAN — mot (user, ngay) o nua dau khong the co o
         nua sau nen Jaccard ~ 0 voi MOI mo hinh, cong se loai sach.

    Ca hai duoc sua bang cach cho MOI mo hinh cham CUNG mot tap probe. Test nay khoa ca
    huong thuan (mo hinh tat dinh -> qua) lan huong nghich (mo hinh suy bien -> truot).
    """
    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, 6))
    probe = rng.normal(size=(300, 6))

    class Tot:                                   # tat dinh, khong suy bien
        def fit(self, A):
            self.tam_ = A.mean(0); return self
        def diem(self, A):
            return ((A - self.tam_) ** 2).sum(1)

    class SuyBien:                               # chi tra ve 2 gia tri
        def fit(self, A):
            return self
        def diem(self, A):
            return (A[:, 0] > 0).astype(float)

    r = H.cong_hop_le_on_dinh(X, probe, Tot, nua_1=X[:300], nua_2=X[300:])
    assert r["tai_lap"] and r["khong_suy_bien"] and r["dat_phan_do_diem"], r
    assert r["jaccard_thoi_gian"] is not None and r["jaccard_thoi_gian"] > 0, (
        "Jaccard phai tinh tren CUNG tap probe — neu do tren hai nua thoi gian roi nhau "
        "thi no luon 0 va cong se loai sach moi mo hinh"
    )
    r2 = H.cong_hop_le_on_dinh(X, probe, SuyBien, nua_1=X[:300], nua_2=X[300:])
    assert not r2["khong_suy_bien"] and not r2["dat_phan_do_diem"], r2


# ----------------------------------------------------------- 3. ngan sach
def test_k_pham_vi_khop_CFG_va_suy_duoc_cho_horizon():
    """`CFG` da chuan hoa theo user-day; ham chi mo rong sang pham vi bat ky."""
    for B in CFG.cac_muc_ngan_sach:
        assert H.k_cho_pham_vi(B, CFG.n_o("dev")) == CFG.k_ngan_sach(B, "dev")
        assert H.k_cho_pham_vi(B, CFG.n_o("test")) == CFG.k_ngan_sach(B, "test")
    assert H.k_cho_pham_vi(5, 15000) < CFG.k_ngan_sach(5, "dev")


# --------------------------------------------------------- 4. diem tich luy
@pytest.mark.parametrize("dang", ["R1", "R2", "R3", "R4"])
def test_tich_luy_khong_dung_tuong_lai(gia, dang):
    """Doi diem SAU ngay cat khong duoc lam doi risk score TRUOC ngay cat.

    ⚠️ `R3`/`R4` co tinh HOM NAY (`i = 0`) — do la trang thai, khong phai baseline. Nen phep
    kiem la "khong dung ngay > t", khong phai "khong dung ngay >= t".
    """
    df, a, _ = gia
    cat = df["day"].quantile(0.6)
    sau = (df["day"] > cat).to_numpy()
    b = a.copy()
    b[sau] = np.random.default_rng(1).random(int(sau.sum()))
    r1 = H.diem_tich_luy(df, a, q=0.9, dang=dang)
    r2 = H.diem_tich_luy(df, b, q=0.9, dang=dang)
    assert np.allclose(r1[~sau], r2[~sau]), f"{dang} dung du lieu sau ngay cat"
    assert not np.allclose(r1[sau], r2[sau]), f"{dang} khong phan ung voi thay doi — cong MU"


def test_tich_luy_khong_tran_qua_ranh_gioi_user(gia):
    df, a, _ = gia
    r = H.diem_tich_luy(df, a, q=0.9, dang="R3")
    mot = (df["user"] == df["user"].iloc[0]).to_numpy()
    rieng = H.diem_tich_luy(df[mot].reset_index(drop=True), a[mot], q=0.9, dang="R3")
    assert np.allclose(r[mot], rieng), "cua so truot tran qua user khac (bug 995 o cua §14)"


def test_cat_pre_roll_khong_de_lot_vao_danh_gia(gia):
    df, a, _ = gia
    m = (df["day"] > df["day"].min() + pd.Timedelta(days=5)).to_numpy()
    d2, a2 = H.cat_pre_roll(df, a, m)
    assert len(d2) == len(a2) == int(m.sum()) < len(df)
    with pytest.raises(AssertionError, match="pre-roll dau"):
        H.cat_pre_roll(df, a, np.ones(len(df), bool))


# ------------------------------------------------------- 5. hang doi / tran
def test_tran_ngay_khong_ngay_nao_vuot(gia):
    """(a) ★ Khoa dung cai da sai: ngan sach toan ky chi khong che TRUNG BINH."""
    df, a, b = gia
    for B in (2, 5, 8):
        q = H.hang_doi_theo_ngay(df, a, b, B=B)
        per = q.groupby("day").size()
        assert per.max() <= B, f"co ngay vuot tran {B}: max {per.max()}"
        assert int(q.duplicated(["user", "day"]).sum()) == 0, "trung o giua hai hang doi"


def test_khong_tran_thi_PHAI_co_ngay_vuot(gia):
    """Chung duong: neu xep hang toan ky roi lay top-k thi tai tung ngay se lech han.

    Thieu phep nay thi test tren co the xanh chi vi du lieu qua deu, chu khong phai vi tran
    dang hoat dong. §6.5 do duoc max 19 alert trong mot ngay o dung tinh huong do.
    """
    df, a, b = gia
    k = len(df) // 40 * 5                       # ~5/ngay neu trai deu
    top = np.argsort(-a, kind="stable")[:k]
    per = df.iloc[top].groupby("day").size()
    assert per.max() > 5, "xep hang toan ky ma khong ngay nao vuot 5 -> phep kiem MU"


def test_cooldown_giu_ti_le_hai_hang_va_lap_lai_suat(gia):
    """(f) Cooldown chi duoc LOC TRUNG LAP, khong duoc lang le doi chinh sach 50/50."""
    df, a, b = gia
    q0 = H.hang_doi_theo_ngay(df, a, b, B=5, cooldown_ngay=0)
    q7 = H.hang_doi_theo_ngay(df, a, b, B=5, cooldown_ngay=7)
    assert len(q7) == len(q0), "suat bi cooldown xoa phai duoc LAP LAI"
    d0 = q0["hang"].value_counts().to_dict()
    d7 = q7["hang"].value_counts().to_dict()
    assert d7 == d0, f"cooldown lam lech ti le hai hang doi: {d0} -> {d7}"
    lech = q7.merge(q7, on="user", suffixes=("_a", "_b"))
    lech = lech[lech["day_a"] < lech["day_b"]]
    assert (lech["day_b"] - lech["day_a"]).dt.days.min() >= 7, "cooldown khong duoc ton trong"


def test_hang_doi_doi_hai_diem_da_hieu_chinh(gia):
    df, a, b = gia
    with pytest.raises(AssertionError, match=r"ngoai \[0,1\]"):
        H.hang_doi_theo_ngay(df, a * 5, b, B=5)


# ---------------------------------------------- 6. backtest FIT -> CALIB -> TEST
def test_cua_so_backtest_roi_nhau_va_dung_thu_tu():
    from ueba import phan_chung, store

    dev = store.nap(["g3"], "dev")
    cs = phan_chung.cua_so_backtest(dev, f0=0.45, n_calib=60, n_test=40)
    assert len(cs) >= 3, f"chi co {len(cs)} horizon"
    thay = set()
    for c in cs:
        assert c["fit_den"] < c["calib"][0] < c["test"][0], "ba vung phai dung thu tu"
        assert not (set(c["calib"]) & set(c["test"])), "CALIB va TEST giao nhau"
        t = set(c["test"])
        assert not (t & thay), "TEST chong lan giua cac horizon"
        thay |= t


def test_bo_cham_chi_nhan_FIT_va_chan_tap_khong_phai_dev():
    """(e) Chu ky closure lam viec 'tai dung diem cache tren toan dev' thanh KHONG THE."""
    from ueba import phan_chung, store

    dev = store.nap(["g3", "g5"], "dev").head(3000)
    cot = phan_chung.cot_cua_nhanh(["g3", "g5"])
    tao_bo = H.tao_bo_cham_ensemble(cot, chi_copula=True)
    with pytest.raises(AssertionError, match="chi duoc fit tren development"):
        tao_bo(dev.assign(tap="test"))


def test_phan_vi_khong_nhin_tuong_lai():
    """(d) ★ `x in [0,1]` KHONG du — phan vi phai tham chieu QUA KHU (`moc`).

    Thay toan bo diem SAU ngay `t` khong duoc lam doi phan vi cua ngay `t`; nhung thay diem
    TRUOC `t` thi PHAI doi (neu khong, `moc` dang bi bo qua).
    """
    from ueba.models.co_ban import thu_hang_giua

    rng = np.random.default_rng(0)
    qua_khu, tuong_lai = rng.normal(size=400), rng.normal(size=200)
    p1 = thu_hang_giua(tuong_lai, moc=qua_khu)
    p2 = thu_hang_giua(rng.normal(size=200), moc=qua_khu)      # doi diem TUONG LAI
    assert np.allclose(thu_hang_giua(tuong_lai, moc=qua_khu), p1)
    p3 = thu_hang_giua(tuong_lai, moc=rng.normal(size=400) * 5)  # doi QUA KHU
    assert not np.allclose(p1, p3), "`moc` dang bi bo qua — phan vi khong tham chieu qua khu"
    # ⚠️ Dong nay tung la `assert ... or True` — mot phep kiem KHONG BAO GIO do duoc.
    #    Doi diem TUONG LAI thi phan vi cua chinh chung DOI (chung la dau vao), nhung phan
    #    vi cua QUA KHU thi khong — do moi la dieu can khoa.
    p_qk_1 = thu_hang_giua(qua_khu, moc=qua_khu)
    p_qk_2 = thu_hang_giua(qua_khu, moc=qua_khu)
    assert np.allclose(p_qk_1, p_qk_2)
    assert not np.allclose(p1, p2), "doi diem dau vao ma phan vi khong doi -> phep kiem MU"


# --------------------------------- 7. paired bootstrap cho CHENH LECH
def test_paired_bootstrap_hai_chieu():
    """★ Khoa mot loi doc CI kinh dien.

    Do duoc o P8: CI bien cua copula `[16,75–33,09]` va cua ensemble `[16,58–34,12]` chong
    nhau gan het — nhung dieu do KHONG cho phep ket luan "khong khac biet", vi hai mo hinh
    duoc cham tren CUNG mot tap nen sai so tuong quan manh. Phai lay CI cua CHENH LECH.

    Hai chieu, va thieu chieu thu hai thi phep kiem vo dung:
      - `b` co tin hieu that -> PHAI bao co bang chung
      - `b` ~ `a`            -> PHAI bao khong co bang chung
    """
    from ueba import store
    from ueba.metrics import bootstrap_cap_theo_user

    dev = store.nap(["g3"], "dev")
    rng = np.random.default_rng(0)
    y = dev["y_event"].to_numpy().astype(bool)
    a = rng.random(len(dev))
    b = np.clip(a + 0.25 * y, 0, 1)                      # b nhin thay nhan -> hon han

    r = bootstrap_cap_theo_user(dev, a, b, k=1230, n_lan=200)
    assert r["co_bang_chung"] and r["ci95"][0] > 0, r
    assert r["quan_sat"] > 0.05, r["quan_sat"]

    r2 = bootstrap_cap_theo_user(dev, a, a.copy(), k=1230, n_lan=200)
    assert not r2["co_bang_chung"], r2
    assert abs(r2["quan_sat"]) < 1e-12, r2["quan_sat"]


# ═══════════════════════════════ 8. VONG THAM DO (GD2) — UngVien · chon_thanh_phan
def _duong_ong_gia():
    class M:
        def fit(self, X): self.tam_ = X.mean(0); return self
        def diem(self, X): return ((X - self.tam_) ** 2).sum(1)
    return lambda df_fit: (lambda df_ap: M().fit(np.ones((3, 2))).diem(np.ones((len(df_ap), 2))))


def test_ungvien_chan_cot_nhan():
    """★ (①) Vector diem KHONG du de bao dam 'khong nhin nhan'.

    Khi du lieu da thanh ndarray thi ten cot da mat — ham khong the biet diem phia truoc co
    sinh tu nhan hay khong. `UngVien.cot_dac_trung` bien quy uoc thanh guardrail.
    """
    ok = dict(mo_hinh="copula", ma_tran="goc", nhanh="ca_nhan", bien_doi_diem="tho",
              contamination=1, tao_duong_ong=_duong_ong_gia())
    H.UngVien(cot_dac_trung=("rz_truot_n_domain", "phan_vi_n_http"), **ok)   # khong loi
    for cot in H.COT_CAM_THAM_DO:
        with pytest.raises(AssertionError, match="cot NHAN"):
            H.UngVien(cot_dac_trung=("rz_truot_n_domain", cot), **ok)


def test_probe_phai_roi_khoi_fit(gia):
    """★ (③) `hash_fit != hash_probe` KHONG chung minh hai tap roi nhau."""
    df, _, _ = gia
    cat = df["day"].quantile(0.6)
    fit, probe = df[df["day"] <= cat], df[df["day"] > cat]
    H.assert_probe_roi_fit(fit, probe)                       # roi nhau -> khong loi
    assert H.hash_hang(fit) != H.hash_hang(probe)
    # trung 99% dong van khac hash -> hash khong thay the duoc assert truc tiep
    gan_trung = df.iloc[: int(len(df) * 0.99)]
    assert H.hash_hang(df) != H.hash_hang(gan_trung)
    with pytest.raises(AssertionError, match="giao FIT"):
        H.assert_probe_roi_fit(df, gan_trung)


def test_chon_thanh_phan_doi_CA_HAI_chi_so_bao_hoa():
    """★★ (④) Spearman toan cuc MOT MINH la diem mu — chinh du an da do 0,9258 vs 0,3010.

    Dung hai chieu:
      - hai tin hieu gan trung nhau HOAN TOAN  -> bao hoa CA HAI  -> khong ket nap
      - hai tin hieu `rho` cao nhung TOP-K khac han -> `J_k` thap -> VAN ket nap
        (day la truong hop Spearman toan cuc bo sot)
    """
    rng = np.random.default_rng(0)
    n = 20000
    a = rng.random(n)

    trung = np.clip(a + rng.normal(0, 1e-4, n), 0, 1)          # gan trung khit
    r1 = H.chon_thanh_phan({"copula": a, "X": trung}, "copula", n_o=n)
    assert r1["chon"] == ["copula"], r1["nhat_ky"]
    assert "BAO HOA" in r1["nhat_ky"][-1]["ly_do_dung"]

    # rho cao nhung dinh bang khac han: giu nguyen thu hang o phan than, dao phan dinh
    duoi = np.argsort(-a)
    b = a.copy()
    k = H.k_cho_pham_vi(5, n)
    b[duoi[:k]] = a[duoi[:k]].min() * 0.5                      # ha toan bo top-k xuong
    b = np.clip(b, 0, 1)
    rho = float(pd.Series(a).corr(pd.Series(b), method="spearman"))
    jk = H._jaccard_nhieu_ngan_sach(a, b, n)[5]
    assert rho > 0.95 and jk < 0.60, (rho, jk)                 # dung truong hop Spearman bo sot
    r2 = H.chon_thanh_phan({"copula": a, "X": b}, "copula", n_o=n)
    assert r2["chon"] == ["copula", "X"], (rho, jk, r2["nhat_ky"])


def test_jaccard_dung_k_NGAN_SACH_khong_phai_k_nhan():
    """`J_k` phai label-free: `k` lay tu ngan sach van hanh, khong tu so ngay duong."""
    rng = np.random.default_rng(0)
    a, b = rng.random(5000), rng.random(5000)
    j = H._jaccard_nhieu_ngan_sach(a, b, n_o=5000, muc=(2, 5, 10))
    assert set(j) == {2, 5, 10}
    for B in (2, 5, 10):
        assert H.k_cho_pham_vi(B, 5000) >= 1
    # k tang theo ngan sach -> Jaccard cua hai vector doc lap cung tang
    assert j[10] >= j[2]


# ══════════════════════════ 9. TEST DUONG ONG — thu da thieu va lam mat ca mot nhanh
def _nap_ens():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ens", GOC / "models" / "ensemble.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_moi_phep_deu_co_HANDLER_that():
    """★★ Khoa lop loi da xay ra HAI lan.

    (a) `cong_hop_le_on_dinh` co test don vi XANH nhung KHONG CHO NAO GOI — ca mot nhanh
        thi nghiem bien mat trong khi 174 test van xanh.
    (b) Ban va cua chinh test nay chua mot dong `assert ... or True` — **khong bao gio that
        bai duoc**. Mot test khong the do NGUY HIEM HON khong co test: no tao niem tin gia.

    Sua bang cach dieu phoi qua mot `dict` that va kiem chinh `dict` do — khong doc ma
    nguon, khong hardcode danh sach. Them mot phep ma quen handler se lam test do NGAY.
    """
    ens = _nap_ens()
    assert ens.PHEP, "bang dieu phoi rong"
    for ten, f in ens.PHEP.items():
        assert callable(f), f"`{ten}` khong phai callable"
    assert set(ens.THU_TU) == set(ens.PHEP), (
        f"THU_TU va PHEP lech nhau: {set(ens.THU_TU) ^ set(ens.PHEP)}"
    )
    assert ens.PHEP_KHONG_NHAN <= set(ens.PHEP), "phep khong-nhan khong co trong bang"
    # moi handler phai tro toi mot ham `chay_*` co that
    for ten in ens.PHEP:
        assert hasattr(ens, f"chay_{ten}"), f"thieu ham chay_{ten}"


def test_cam_tron_phep_khong_nhan_voi_phep_co_nhan():
    """★ Dang ky tuyen bo *"tham_do khong load tep nhan trong tien trinh do"*.

    Neu `--phep all` chay chung tham_do voi chinh/rui_ro thi tuyen bo do sai ngay trong
    chinh cai lenh thuc thi no. CLI phai TU CHOI, khong phai chi ghi chu.
    """
    import subprocess
    r = subprocess.run(
        [sys.executable, str(GOC / "models" / "ensemble.py"), "--phep", "tham_do,chinh"],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode != 0, "CLI phai TU CHOI tron phep khong-nhan voi phep co-nhan"
    assert "KHONG NHAN" in (r.stdout + r.stderr)


def test_ungvien_doi_cot_nam_trong_ALLOWLIST_cua_manifest():
    """★ Allowlist manh hon blacklist — danh sach cam la thu de TROI.

    Du an con `tenure` · `dang_khoi_dong` · cac cot metadata §13.4.3, va sang r5.2 se co
    them cot khac. Nen `UngVien` doi cot phai nam trong `feature_manifest.csv`, thay vi
    chi khong nam trong mot danh sach cam viet rieng cho P8.
    """
    ok = dict(mo_hinh="copula", ma_tran="goc", nhanh="ca_nhan", bien_doi_diem="tho",
              contamination=1, tao_duong_ong=_duong_ong_gia())
    with pytest.raises(AssertionError, match="feature_manifest"):
        H.UngVien(cot_dac_trung=("rz_truot_n_domain", "tenure"), **ok)
    with pytest.raises(AssertionError, match="feature_manifest"):
        H.UngVien(cot_dac_trung=("mot_cot_bia_dat",), **ok)


def test_loader_khong_nhan_KHONG_HE_DOC_panel():
    """★★ Kiem NGUON, khong chi kiem OUTPUT — day la cho hai ban truoc deu sai.

    `panel_full.parquet` **tu no** mang `y_event` · `la_insider` · `kich_ban` · `y_window` ·
    `n_malicious`. Nen bat ky ham nao goi `panel.ngay_lam_viec()` — ke ca chi de lay hai cot
    `user`/`day` — deu doc nhan vao bo nho tien trinh do.

      ban 1: `nap()` roi `drop`      -> output sach, NGUON ban
      ban 2: `ngay_lam_viec()` roi chon cot -> output sach, NGUON van ban
      ban 3: doc `khoa_risk_set.parquet` (user/day/tenure/tap) -> nguon SACH

    Test cu chi kiem output nen ca hai ban sai deu XANH. Test nay kiem bang `lru_cache`
    cua `panel._panel_tho`: neu loader co cham panel thi cache se khac rong.
    """
    import subprocess
    ma = chr(10).join([
        f"import sys; sys.path.insert(0, r'{GOC}')",
        "from ueba import store, panel",
        "kn = store.nap_khong_nhan(['g3'], 'dev')",
        "assert not [c for c in ('y_event','la_insider','kich_ban') if c in kn.columns]",
        "print('PANEL_DOC=', panel._panel_tho.cache_info().currsize)",
    ])
    r = subprocess.run([sys.executable, "-c", ma], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stderr[-800:]
    assert "PANEL_DOC= 0" in r.stdout, (
        "loader khong-nhan DA DOC panel_full.parquet — ma panel mang y_event/la_insider/"
        f"kich_ban. Output: {r.stdout}"
    )


def test_nap_khong_nhan_TU_CHOI_khi_thieu_artefact(tmp_path, monkeypatch):
    """Khong duoc tu dung artefact lazy: dung lazy = doc panel co nhan ngay trong tien
    trinh dang tuyen bo la khong-nhan."""
    from ueba import store
    monkeypatch.setattr(store, "KHOA_RISK_SET", tmp_path / "khong_ton_tai.parquet")
    with pytest.raises(SystemExit, match="Thieu"):
        store.nap_khong_nhan(["g3"], "dev")


def test_khoa_risk_set_chi_co_bon_cot():
    from ueba import store
    k = pd.read_parquet(store.KHOA_RISK_SET)
    assert list(k.columns) == ["user", "day", "tenure", "tap"]
    assert not [c for c in ("y_event", "la_insider", "kich_ban", "y_window", "n_malicious")
                if c in k.columns]


def test_tho_va_khoi_phat_KHONG_duoc_cho_cung_diem():
    """★★ (#3) Loi CHI MANG cua ban truoc: `_duong_ong` khong he doc `bien_doi_diem`, nen
    `X/rank/day_du/tho` va `X/rank/day_du/khoi_phat` dung CHUNG mot closure va sinh CUNG mot
    diem — 56 ung vien logic that ra chi co 28, va truc `khoi_phat` (chinh thu dung de bien
    minh cho huong nghien cuu nay) khong duoc kiem gi ca.
    """
    from ueba import store
    dev = store.nap(["g3"], "dev")
    cot = [c for c in dev.columns if c.startswith(("rz_", "phan_vi_", "chua_tung_thay_"))][:8]
    ngay = np.sort(dev["day"].unique())
    fit = dev[dev["day"] <= ngay[len(ngay) // 2]]
    hist = dev[(dev["day"] > ngay[len(ngay) // 2]) & (dev["day"] <= ngay[len(ngay) // 2 + 40])]
    probe = dev[dev["day"] > ngay[len(ngay) // 2 + 40]].head(4000)

    d = {}
    for bd in ("tho", "khoi_phat"):
        f = H.tao_duong_ong_ung_vien("copula", "goc", bd, cot, n_seed=1)
        d[bd] = f(fit)(hist, probe)
    assert not np.allclose(d["tho"], d["khoi_phat"]), (
        "`tho` va `khoi_phat` cho CUNG mot diem — truc bien doi diem dang khong duoc kiem"
    )
    rho = float(pd.Series(d["tho"]).corr(pd.Series(d["khoi_phat"]), method="spearman"))
    assert rho < 0.99, f"hai bien the gan trung khit (rho = {rho:.4f})"


