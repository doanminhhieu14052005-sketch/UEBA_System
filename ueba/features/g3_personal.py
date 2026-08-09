"""g3_personal.py — nhom 3: lech so voi CHINH MINH (37 cot).

⚠️ Day la nhom bi thiet ke lai hoan toan sau vong phan bien thu hai.

v2 noi "cam z-score thuong, dung robust median/IQR". Nhung robust scaling CUNG LA MOT
PHEP CHIA. Do ti le o co `IQR = 0` tren cua so truot 60 ngay lam viec:

    n_http 99,7% · n_email 95,0% · n_logon_logon 88,6% · n_logon_logoff 86,4%
    n_file 80,0% · n_device_connect 78,4% · n_device_disconnect 78,3%
    n_attachments 26,5% · n_email_external 0,1% · n_domain 0,0% · email_bytes 0,0%

7/11 dac trung co IQR = 0 o hon nua so o. Chia cho `eps` bien mot don vi lech thanh
diem cuc lon — tuc BIEN TINH TAT DINH CUA SIMULATOR THANH TIN HIEU HOAN HAO.

    lich su: 143 moi ngay (IQR = 0)   hom nay: 144
    rz = (144 - 143) / (0 + 0,001) = 1000     <- vo nghia

=> HAI CHE DO theo tan mat DO DUOC, khong theo cam tinh:

    🅐 co tan mat that (4)  -> robust z, eps rieng tung dac trung, winsorize [-10, 10]
    🅑 hang so       (7)  -> KHONG chuan hoa, dung bo ba KHONG CAN CHIA:
                              chua_tung_thay · lech_mode (don vi tho) · phan_vi lich su

=> HAI BASELINE, vi cua so truot bi kb2 lam ban:

    truot  [t-60, t-1]      thich nghi voi troi dat hop le, NHUNG kb2 keo dai 45-59 ngay
                            nen trung binh 13,9/60 ngay trong cua so lai chinh la ngay
                            tan cong (65,2% ngay duong bi nhiem >= 10 ngay)
    neo    tenure 1-60      sach trong CERT (ngay duong som nhat o tenure 111).
                            ⚠️ Nhung do la SU THAT TA BIET NHO NHAN, khong phai dieu SOC
                            that biet duoc. Neu rz_neo thang lon, co the vi persona cua
                            CERT bi dong bang chu khong phai phuong phap vuot troi.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import CFG
from ..manifest import assert_cot_hop_le, cot_cua_nhom
from ._chung import KHOA, cua_so_ca_nhan, ngay_lam_viec_tu, truot_trong_user
from ._chung import mode_theo_hang as _mode_theo_hang   # noqa: F401  (test P3 nhap ten nay)

# phan loai theo IQR = 0 DO DUOC, khong phai theo cam tinh
CHE_DO_A = ["email_bytes", "n_domain", "n_email_external", "n_attachments"]
CHE_DO_B = ["n_http", "n_email", "n_logon_logon", "n_logon_logoff",
            "n_file", "n_device_connect", "n_device_disconnect"]

MIN_PERIODS = 30
BIEN = 10.0          # winsorize rz ve [-10, 10]


def _eps(dac_trung: str) -> float:
    """eps RIENG tung dac trung = phan vi 1% cua IQR khac 0 — DA DONG BANG, fit tren DEV.

    Khong dung chung mot eps giua `email_bytes` (hang trieu) va `n_device_connect` (0-3).

    ⚠️ Truoc P6 ham nay tinh eps NGAY TRONG `build()` tu chinh du lieu dau vao. Do la
    RO RI KEP, va phep kiem cat/xao du lieu tuong lai o P6 da bat duoc:

      (1) Ro ri thoi gian — eps la phan vi tren TOAN BO ngay, ke ca ngay > t. Xao du
          lieu sau ngay cat lam doi `rz_truot_email_bytes` o 19.490 o TRUOC ngay cat.
      (2) Ro ri locked test — eps fit tren ca 40% user cua test. Dung dieu §12 cam:
          "moi transform (scaler, phan vi, log) CHI fit tren development".

    Ba dac trung con lai khong lo ra vi eps cua chung roi dung vao 1,0 / 1,0 / 0,25 —
    lo hong y het, chi la khong nhin thay. Day la ly do phep kiem phai chay tren MOI
    cot chu khong phai cot ma ta nghi la dang ngo.

    Gio eps la THAM SO DONG BANG doc tu `feature_design.json` (sinh boi
    `probe_feature_design.py`, muc `eps_che_do_a`), cung hang voi `min_peer_size`,
    `M0`, `BIEN` — `build()` khong con uoc luong gi tu du lieu dau vao.
    """
    return float(CFG.design["eps_che_do_a"]["gia_tri"][dac_trung])


def _baseline_neo(lv: pd.DataFrame, cot: list[str]) -> pd.DataFrame:
    """Median va IQR tinh tren tenure 1-60 cua tung user — hang so theo user.

    ⚠️ Voi RIENG cac hang tenure < burn_in, vung neo chua ca ngay TUONG LAI cua chinh
    hang do (hang o tenure 5 co baseline gom tenure 6..59). Nhung hang do bi che thanh
    NaN o cuoi `build` — xem `_che_ngoai_risk_set`. Nhom 5 da lam dung dieu nay tu dau
    (`g5_cooccur._phan_vi_neo`); nhom 3 quen, va do la loi im lang thu hai bi bat khi ra
    soat truoc P6: 52.643/59.677 hang burn-in mang gia tri rz_neo khac 0.
    """
    vung = lv[lv["tenure"] < CFG.so_ngay_neo]
    g = vung.groupby("user")[cot]
    med = g.median().add_suffix("__med")
    iqr = (g.quantile(0.75) - g.quantile(0.25)).add_suffix("__iqr")
    return med.join(iqr)


def _che_ngoai_risk_set(phu: pd.DataFrame, lv: pd.DataFrame) -> None:
    """Xoa moi dai luong dan xuat tu baseline NEO o vung burn-in — sua tai cho.

    Hai ly do, deu du manh mot minh:
      1. CHONG RO RI: o do baseline chua ngay tuong lai cua chinh hang (xem tren).
      2. GIU DUNG KHAI BAO: `feature_manifest.csv` ghi `dung_du_lieu_tuong_lai = khong`
         cho ca 8 cot, va `manifest.py` assert dieu do. Manifest la allowlist — mot dong
         khai sai lam hong gia tri cua ca co che.

    Cac hang nay nam NGOAI risk set (tenure < 60) nen khong o trong bat ky precision@k
    nao — che chung khong doi mot con so bao cao nao, chi lam phep kiem xao/cat du lieu
    tuong lai o P6 co the chay that.
    """
    ngoai = (lv["tenure"] < CFG.so_ngay_neo).to_numpy()
    cot_neo = [f"{ho}_{c}" for ho in ("rz_neo", "troi_dat") for c in CHE_DO_A]
    phu.loc[ngoai, cot_neo] = np.nan


def build(luoi: pd.DataFrame) -> pd.DataFrame:
    cua_so = CFG.cua_so
    lv = ngay_lam_viec_tu(luoi)          # TU THAM SO — xem _chung.ngay_lam_viec_tu
    out = luoi[KHOA].copy()
    phu = pd.DataFrame(index=lv.index)

    # ---------------------------------------------------------- che do 🅐
    idx = lv.set_index(KHOA)
    neo = _baseline_neo(lv, CHE_DO_A)

    for c in CHE_DO_A:
        med = truot_trong_user(idx[c], cua_so, MIN_PERIODS, 0.50).to_numpy()
        q75 = truot_trong_user(idx[c], cua_so, MIN_PERIODS, 0.75).to_numpy()
        q25 = truot_trong_user(idx[c], cua_so, MIN_PERIODS, 0.25).to_numpy()
        iqr = q75 - q25
        e = _eps(c)                       # hang so dong bang, KHONG uoc luong tu `iqr`
        x = lv[c].to_numpy(dtype="float64")

        # IQR = 0 -> dat rz = 0, KHONG chia cho eps
        rz = np.where(iqr == 0, 0.0, (x - med) / (iqr + e))
        phu[f"rz_truot_{c}"] = np.clip(rz, -BIEN, BIEN)
        phu[f"scale_zero_{c}"] = (iqr == 0).astype("int8")

        m_neo = lv["user"].map(neo[f"{c}__med"]).to_numpy(dtype="float64")
        i_neo = lv["user"].map(neo[f"{c}__iqr"]).to_numpy(dtype="float64")
        rz_neo = np.where((i_neo == 0) | np.isnan(i_neo), 0.0, (x - m_neo) / (i_neo + e))
        phu[f"rz_neo_{c}"] = np.clip(rz_neo, -BIEN, BIEN)
        # ⚠️ `troi_dat` khong phan biet duoc "khong troi dat" voi "mot ben suy bien":
        # ca hai deu cho 0 khi IQR = 0 (vi rz duoc dat 0 chu khong chia cho eps). Chap
        # nhan — do phu cua `scale_zero_*` la 0,00-0,06% nen anh huong duoi 1 phan nghin.
        # Neu sang r5.2 ma `scale_zero_*` nhieu len thi phai tach lam hai cot.
        phu[f"troi_dat_{c}"] = phu[f"rz_truot_{c}"] - phu[f"rz_neo_{c}"]

    _che_ngoai_risk_set(phu, lv)

    # ---------------------------------------------------------- che do 🅑
    phu = phu.join(cua_so_ca_nhan(
        lv, CHE_DO_B, cua_so, can=("chua_tung_thay", "lech_mode", "phan_vi")))

    ghep = pd.concat([lv[KHOA].reset_index(drop=True), phu.reset_index(drop=True)], axis=1)
    out = out.merge(ghep, on=KHOA, how="left")

    for c in out.columns:
        if c.startswith(("scale_zero_", "chua_tung_thay_")):
            out[c] = out[c].fillna(0).astype("int8")

    assert len(out) == len(luoi), (len(out), len(luoi))
    assert not np.isinf(out.select_dtypes("number").to_numpy(dtype="float64",
                                                             na_value=0.0)).any(), \
        "co gia tri vo cung — kiem lai phep chia o che do A"
    assert_cot_hop_le(out, nhom="g3")
    return out[KHOA + cot_cua_nhom("g3")]
