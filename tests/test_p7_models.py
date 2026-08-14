"""Bat bien cua tang mo hinh P7.

Sau tep nay co ba loai bat bien, va loai thu ba la loai da bat duoc loi that:

  1. GUARDRAIL   `train.py` phai TU CHOI `--tap test` (R3) va tu choi vong tinh chinh thu 4.
  2. QUY UOC     moi mo hinh: diem CAO = bat thuong hon; diem huu han; dung do dai.
  3. HOI QUY     hai bat bien duoi day duoc viet SAU khi phep do lat nguoc tuyen bo cua toi:

     (a) Toi tuyen bo trong ke hoach: "ECOD(goc) == ECOD(rank) vi CDF thuc nghiem chinh la
         thu hang". SAI — do duoc 14,46% vs 12,91% tren dev. Chi HAI THANH PHAN DUOI la bat
         bien; thanh phan theo skew thi khong, vi 16/88 cot doi dau skew sau khi doi
         (ma tran nay hoa nhieu nen phep doi thu hang khong lam phang duoc phan phoi bien).
         Test khoa ban DUNG.

     (b) `diem_khoi_phat` ban dau dien HANG SO 0,0 cho ngay risk-set dau tien cua moi user.
         Cong metadata bat duoc ngay luot chay dau: `diem_khoi_phat == 0` <=> `tenure == 90`,
         584/584 o, lap kin khoang 1,00 — dung lop loi §13.4.10. Da sua thanh "so voi trung
         vi dan so". Test khoa de no khong quay lai.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import store                                         # noqa: E402
from ueba.config import CFG, STORE                             # noqa: E402
from ueba.models import DANG_KY, DANH_SACH, MaTranThuHang, tao  # noqa: E402
from ueba.models.cdf import _cdf_trai                          # noqa: E402
from ueba.models.khoi_phat import (diem_khoi_phat, kiem_lo_tenure,  # noqa: E402
                                   nen_dan_so_tu_dev)
from ueba.preprocess import TienXuLy                           # noqa: E402

NHOM = ["g1", "g2", "g3", "g4", "g5"]
PY = sys.executable

pytestmark = pytest.mark.skipif(
    not (STORE / "g5.parquet").exists(),
    reason="chua dung store — chay `python features/build_features.py --all`",
)


@pytest.fixture(scope="module")
def dev() -> pd.DataFrame:
    return store.nap(NHOM, "dev")


@pytest.fixture(scope="module")
def Z(dev) -> pd.DataFrame:
    return TienXuLy.doc().ap_dung(dev)


@pytest.fixture(scope="module")
def nho(Z, dev):
    """Lat 20.000 dong de test cac mo hinh dat (knn/lof/vae) chay trong vai giay."""
    i = np.random.default_rng(0).choice(len(Z), 20_000, replace=False)
    i.sort()
    return Z.iloc[i].reset_index(drop=True), dev.iloc[i].reset_index(drop=True)


# ------------------------------------------------------------------ 1. guardrail
def test_train_tu_choi_locked_test():
    """★ R3. Phai GAY va noi ro ly do, khong phai canh bao roi chay tiep."""
    r = subprocess.run([PY, str(GOC / "models" / "train.py"), "--model", "ecod",
                        "--tap", "test"], capture_output=True, text=True, cwd=GOC)
    assert r.returncode != 0
    assert "R3" in (r.stdout + r.stderr)


def test_train_tu_choi_vong_thu_tu():
    """★ Ngan sach tinh chinh la 3 vong — vong 4 phai bi tu choi bang CODE."""
    r = subprocess.run([PY, str(GOC / "models" / "train.py"), "--model", "ecod",
                        "--vong", "4"], capture_output=True, text=True, cwd=GOC)
    assert r.returncode != 0
    assert "3 vong" in (r.stdout + r.stderr)


def test_danh_sach_dung_8_mo_hinh_4_ho():
    assert len(DANH_SACH) >= 8
    assert {c.ho for c, _, _ in DANG_KY.values()} == {"cdf", "tai_tao", "khoang_cach"}


# --------------------------------------------------------------- 2. quy uoc diem
@pytest.mark.parametrize("ten", ["ecod", "hbos", "copula", "iforest", "pca"])
def test_diem_huu_han_va_dung_do_dai(ten, Z):
    X = Z.to_numpy(np.float64)
    d = tao(ten).fit(X).diem(X)
    assert d.shape == (len(X),)
    assert np.isfinite(d).all(), f"{ten} sinh NaN/inf"
    assert np.ptp(d) > 0, f"{ten} cho diem hang so"


@pytest.mark.parametrize("ten", ["ecod", "hbos", "copula", "iforest", "pca", "knn", "lof", "dagmm"])
def test_diem_cao_la_bat_thuong_hon(ten):
    """★ Quy uoc dung MOT chieu cho ca cac mo hinh. sklearn di nguoc o `score_samples` —
    neu quen doi dau thi bang xep hang se lon nguoc va khong ai nhin ra ngay."""
    rng = np.random.default_rng(0)
    X = rng.normal(size=(2000, 6))
    X[0] = 25.0                                   # mot diem xa han moi thu
    d = tao(ten).fit(X).diem(X)
    assert int(np.argmax(d)) == 0, f"{ten}: diem cao nhat khong roi vao diem bat thuong"


# ------------------------------------------- 3a. HOI QUY: bat bien ECOD/rank (ban DUNG)
def test_ecod_hai_duoi_bat_bien_voi_thu_hang(Z):
    """★ Ban DUNG cua bat bien ma toi tuyen bo sai trong ke hoach.

    Hai thanh phan duoi (trai/phai) bat bien voi phep doi thu hang; ECOD TRON THI KHONG,
    vi no chon huong theo skew ma skew khong bat bien khi cot hoa nhieu.
    """
    X = Z.to_numpy(np.float64)
    Xr = MaTranThuHang.fit(Z).ap_dung(Z).to_numpy(np.float64)
    for lay in (lambda M: -np.log(_cdf_trai(M, M)).sum(1),
                lambda M: -np.log(_cdf_trai(-M, -M)).sum(1)):
        r = stats.spearmanr(lay(X), lay(Xr)).statistic
        assert r >= 0.999, f"thanh phan duoi khong con bat bien: Spearman {r:.6f}"


def test_ecod_tron_KHONG_bat_bien_va_do_la_ky_vong_dung(Z):
    """Khoa lai chinh phat hien: neu mot ngay nao do ECOD tron thanh bat bien thi tuc la
    `MaTranThuHang` da doi cach xu ly hoa — phai xem lai, khong duoc mung."""
    X = Z.to_numpy(np.float64)
    Xr = MaTranThuHang.fit(Z).ap_dung(Z).to_numpy(np.float64)
    a, b = tao("ecod").fit(X).diem(X), tao("ecod").fit(Xr).diem(Xr)
    assert stats.spearmanr(a, b).statistic < 0.999


def test_copula_bat_bien_voi_thu_hang(Z):
    """Copula Gauss doi moi cot ve diem chuan tac truoc -> phai bat bien voi thang do."""
    X = Z.to_numpy(np.float64)
    Xr = MaTranThuHang.fit(Z).ap_dung(Z).to_numpy(np.float64)
    a, b = tao("copula").fit(X).diem(X), tao("copula").fit(Xr).diem(Xr)
    assert stats.spearmanr(a, b).statistic >= 0.99


def test_ma_tran_thu_hang_trong_khoang_va_cot_hang_so_thanh_nua(Z):
    R = MaTranThuHang.fit(Z)
    Zr = R.ap_dung(Z)
    assert Zr.to_numpy().min() >= 0.0 and Zr.to_numpy().max() <= 1.0
    hs = pd.DataFrame({"x": np.ones(1000)})
    assert MaTranThuHang.fit(hs).ap_dung(hs)["x"].unique().tolist() == [0.5], (
        "cot hang so phai cho thu hang giua 0,50 — day la loi da mac o v3 (§5.1b)"
    )


# ----------------------------------- 3b. HOI QUY: diem khoi phat khong tai dung tenure
def test_diem_khoi_phat_khong_tai_dung_dai_tenure(dev, Z):
    """★★ Test hoi quy cua mot loi DA XAY RA o luot chay dau tien cua P7.

    Ban dau dien hang so 0,0 cho ngay risk-set dau tien -> `diem_khoi_phat == 0` xac dinh
    `tenure == 90` voi 584/584 o. Da sua thanh "so voi trung vi dan so".
    """
    X = Z.to_numpy(np.float64)
    d = tao("ecod").fit(X).diem(X)
    lo = kiem_lo_tenure(dev, diem_khoi_phat(dev, d))
    assert lo.empty, "diem khoi phat tai dung lai mot lat cat tenure:\n" + lo.to_string()


def test_dien_hang_so_VAN_bi_bat(dev, Z):
    """⚠️ Chung duong: neu quay lai cach dien hang so thi cong PHAI bat duoc.

    Thieu phep nay thi test tren co the xanh chi vi cong da hong, chu khong phai vi cach
    dien da dung — dung cai bay da mac o P6 (`test_ghi_va_doc_lai` xanh trong khi artefact
    production hong).
    """
    X = Z.to_numpy(np.float64)
    d = tao("ecod").fit(X).diem(X)
    kp = diem_khoi_phat(dev, d, nen_dan_so=None)
    dau = dev.groupby("user")["day"].transform("min").to_numpy() == dev["day"].to_numpy()
    kp_xau = np.where(dau, 0.0, kp)                       # ep ve cach dien cu
    assert not kiem_lo_tenure(dev, kp_xau).empty, "cong lối tat metadata dang MU"


def test_diem_khoi_phat_khong_dung_du_lieu_tuong_lai(dev, Z):
    """Xao diem SAU ngay cat -> diem khoi phat TRUOC ngay cat phai khong doi."""
    X = Z.to_numpy(np.float64)
    d = tao("ecod").fit(X).diem(X)
    cat = dev["day"].quantile(0.6)
    sau = (dev["day"] > cat).to_numpy()
    d2 = d.copy()
    rng = np.random.default_rng(0)
    d2[sau] = rng.permutation(d2[sau])
    a, b = diem_khoi_phat(dev, d), diem_khoi_phat(dev, d2)
    truoc = ~sau
    assert np.allclose(a[truoc], b[truoc]), "diem khoi phat truoc ngay cat bi du lieu sau lam doi"


def test_nen_dan_so_KHONG_duoc_uoc_luong_ngoai_dev(dev, Z):
    """★ Guard R3 (them 2026-08-06): transform duy nhat truoc day khong co artefact dong bang.

    `nen_dan_so=None` = tu tinh trung vi tren chinh tap dang cham. Tren dev thi vo hai;
    tren locked test thi do la FIT MOT TRANSFORM TREN TEST — §12 cam. Truoc vong soat, dieu
    duy nhat chan viec do la mot cau trong docstring.

    Phep kiem gia lap dung tinh huong cua P9: mot bang mang `tap == "test"`.
    """
    import pytest

    X = Z.to_numpy(np.float64)
    d = tao("ecod").fit(X).diem(X)
    gia_test = dev.copy()
    gia_test["tap"] = "test"

    with pytest.raises(AssertionError, match="development"):
        diem_khoi_phat(gia_test, d)                       # quen truyen -> phai NEM LOI
    with pytest.raises(AssertionError, match="development"):
        nen_dan_so_tu_dev(gia_test, d)                    # uoc luong tren test -> nem loi

    # truyen gia tri da dong bang tu dev thi hop le, va cho dung ket qua nhu tren dev
    nen0 = nen_dan_so_tu_dev(dev, d)
    assert np.allclose(diem_khoi_phat(gia_test, d, nen_dan_so=nen0),
                       diem_khoi_phat(dev, d, nen_dan_so=nen0))


def test_train_ghi_lai_nen_dan_so(dev, Z):
    """Gia tri dong bang phai CO CHO DE GHI — khong thi loi hua o docstring la rong.

    Kiem thang tren cac JSON da chay: moi luot co `diem_khoi_phat` deu phai kem
    `nen_dan_so_khoi_phat`. JSON cu (chay truoc guard) duoc bo qua co y — dieu kien la
    tu day ve sau, khong phai hoi to.
    """
    import json
    from pathlib import Path

    ra = Path(__file__).resolve().parent.parent / "models" / "ket_qua"
    moi = [p for p in ra.glob("*__*__c*__*.json")
           if "nen_dan_so_khoi_phat" in p.read_text(encoding="utf-8")]
    for p in moi:
        k = json.loads(p.read_text(encoding="utf-8"))
        assert isinstance(k["nen_dan_so_khoi_phat"], float), p.name
        assert "diem_khoi_phat" in k or k.get("khoi_phat_bi_gan_co"), p.name


def test_diem_khoi_phat_khong_tran_qua_ranh_gioi_user(dev, Z):
    """Cua so truot phai nam TRONG tung user — bug `shift` cua §14 vong 2 diem 10."""
    X = Z.to_numpy(np.float64)
    d = tao("ecod").fit(X).diem(X)
    kp = diem_khoi_phat(dev, d)
    mot = dev["user"] == dev["user"].iloc[0]
    rieng = diem_khoi_phat(dev[mot].reset_index(drop=True), d[mot.to_numpy()],
                           nen_dan_so=float(np.median(d)))
    assert np.allclose(kp[mot.to_numpy()], rieng)


# ------------------------------------------------------------------ 4. mo hinh dat
def test_knn_va_lof_chay_duoc(nho):
    """Da KIEM va BAC BO gia thuyet 'nhieu dong trung lap -> k-distance = 0 -> LOF vo':
    0/144.416 dong trung lap tren ma tran that."""
    Zn, _ = nho
    X = Zn.to_numpy(np.float64)
    assert Zn.duplicated().sum() == 0
    for ten in ("knn", "lof"):
        d = tao(ten).fit(X).diem(X)
        assert np.isfinite(d).all() and np.ptp(d) > 0


def test_vae_chay_va_dung_tach_theo_user(nho):
    torch = pytest.importorskip("torch")
    Zn, dn = nho
    X = Zn.to_numpy(np.float64)
    m = tao("vae", epochs=3, kien_nhan=99)
    m.ghi_log = False
    m.fit(X, user=dn["user"].to_numpy())
    assert m.tach_theo_user_, "VAE phai tach valid theo USER, khong theo dong"
    d = m.diem(X)
    assert d.shape == (len(X),) and np.isfinite(d).all()


def test_dagmm_smoke_synthetic():
    torch = pytest.importorskip("torch")
    rng = np.random.default_rng(42)
    X = rng.normal(size=(200, 10)).astype("float32")
    user = np.array([f"U{i % 5}" for i in range(200)])
    m = tao("dagmm", epochs=2, kien_nhan=5, seed=42)
    m.ghi_log = False
    m.fit(X, user=user)
    assert m.tach_theo_user_, "DAGMM phai tach valid theo USER"
    scores = m.diem(X)
    assert scores.shape == (200,)
    assert np.isfinite(scores).all()


# ------------------------------------------------------------------ 5. ket qua ghi ra
def test_ket_qua_ghi_du_moc_tu_config():
    """Moi JSON ket qua phai mang k/nguong/nen LAY TU CFG — khong so nao go tay."""
    p = GOC / "models" / "ket_qua" / "ecod__goc__c1__day_du.json"
    if not p.exists():
        pytest.skip("chua chay `python models/train.py --model ecod`")
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["moc"]["k_dev"] == CFG.k("dev")
    assert d["moc"]["nguong_dev"] == pytest.approx(CFG.tran("dev"))
    assert d["moc"]["n_o_dev"] == CFG.n_o("dev")
    assert d["n_cot"] == len(TienXuLy.doc().cot) == 88
    assert "precision_khoi_phat" in d["diem_tho"]
    assert "tap_trung_canh_bao" in d["diem_tho"]
