"""g4_peer.py — nhom 4: lech so voi NHOM DONG CAP (19 cot).

Ba rang buoc bat buoc, deu tu vong phan bien:

1. LEAVE-ONE-OUT. Baseline cua nhom khong duoc chua chinh user dang cham. 42 role co
   trung vi 6 nguoi/ngay -> user chiem ~17% baseline dung de cham chinh minh.

2. NHOM DONG CAP DINH DUNG BENH CUA NHOM 3. Do `IQR_peer = 0` tren nhom >= 5 nguoi:
   n_http 98,7% · n_logon_logoff 95,7% · n_file 94,1% · n_email 91,7% · device 91,0%/90,9%
   nhung n_logon_logon chi 28,5% -> danh sach nay KHAC danh sach cua nhom 3.
   -> 6/11 dac trung. `min_peer_size` chi giai quyet *it nguoi*, KHONG giai quyet
   *nhieu nguoi nhung giong het nhau* (he qua cua eta² toi 0,999).

   => Vi vay `pz_*` KHONG dung (x - median)/(IQR + eps) nua. Dung THU HANG trong phan
      phoi thuc nghiem: khong co phep chia nao, dinh nghia duoc ca voi phan phoi diem.

3. SHRINKAGE dinh nghia day du. Khong tron median/IQR roi rac, ma tron PHAN PHOI roi
   lay thu hang (FEATURE-PLAN.md §6.3):

        p = w · p_role_LOO + (1 - w) · p_dan_so_LOO      w = n / (n + m0)

⚙️ Meo tinh LOO chinh xac ma khong can vong lap: voi thu hang trung binh `r` trong nhom
   n phan tu (DA gom chinh minh), thu hang LOO chuan hoa la

        p_LOO = (r - 1) / (n - 1)

   Chung minh: r = (#nho hon) + (#bang + 1)/2. Bo chinh minh khoi #bang thi tu so thanh
   (#nho hon) + (#bang - 1)/2 = r - 1, mau so thanh n - 1. Chinh xac tuyet doi,
   vector hoa hoan toan — ma tran che se ton 27.849.072 phan tu.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import CFG, COUNTS
from ..manifest import assert_cot_hop_le, cot_cua_nhom
from ._chung import KHOA, ngay_lam_viec_tu

def _peer_thoai_hoa() -> list[str]:
    """Dac trung co IQR_peer = 0 o hon nua so o — SUY RA TU SO DO, khong hardcode.

    ⚠️ Danh sach nay KHAC danh sach thoai hoa ca nhan cua nhom 3. `n_logon_logon` co
    IQR ca nhan = 0 o 88,6% o nhung IQR_peer = 0 chi 28,5% — moi nguoi tu minh la hang so
    nhung cac dong nghiep KHAC nhau. Chep nham hai danh sach la loi im lang dien hinh.
    """
    ty_le = CFG.design["iqr_zero_peer"]["ty_le"]
    return [c for c in COUNTS if ty_le[c] > 0.5]


PEER_THOAI_HOA = _peer_thoai_hoa()

# ⚠️ Sieu tham so shrinkage — DOC TU JSON, khong hardcode (`config.py` §nguyen tac).
#    Doi `m0` la doi 12/19 cot cua nhom nay nen phai DUNG LAI store; `min_peer_size` thi
#    chi doi mot cot `nhom_qua_nho`. Hai tham so KHONG doi xung, dung gop chung.
M0 = CFG.m0


def _thu_hang_loo(df: pd.DataFrame, nhom: list[str], cot: str) -> tuple[pd.Series, pd.Series]:
    """(thu hang LOO chuan hoa trong [0,1], so dong nghiep) — chinh xac, khong vong lap.

    Nhom co 1 nguoi -> khong co dong nghiep -> NaN.
    """
    g = df.groupby(nhom)[cot]
    r = g.rank(method="average")
    n = g.transform("size")
    p = (r - 1) / (n - 1)
    return p.where(n > 1), (n - 1)


def _dong_nghiep_cung_gia_tri(df: pd.DataFrame, nhom: list[str], cot: str) -> pd.Series:
    """So dong nghiep (tru chinh minh) co CUNG gia tri hom nay.

    #bang = rank_max - rank_min + 1, tru chinh minh di mot.
    """
    g = df.groupby(nhom)[cot]
    return g.rank(method="max") - g.rank(method="min")


def build(luoi: pd.DataFrame, m0: int | None = None) -> pd.DataFrame:
    from ..panel import assert_role_tinh_la_no_op, role_tinh

    # anh xa tinh chi hop le khi khong ai doi role — kiem lai moi lan dung
    assert_role_tinh_la_no_op()

    m0 = M0 if m0 is None else int(m0)
    lv = ngay_lam_viec_tu(luoi)          # TU THAM SO — xem _chung.ngay_lam_viec_tu
    lv["role"] = lv["user"].map(role_tinh())
    assert lv["role"].notna().all(), "co user khong co role trong LDAP"

    phu = pd.DataFrame(index=lv.index)
    n_dong_nghiep = None

    for c in COUNTS:
        p_role, n_dn = _thu_hang_loo(lv, ["role", "day"], c)
        p_dan, _ = _thu_hang_loo(lv, ["day"], c)
        if n_dong_nghiep is None:
            n_dong_nghiep = n_dn

        # shrinkage: nhom cang nho thi cang nga ve phan phoi dan so
        w = n_dn / (n_dn + m0)
        pz = w * p_role.fillna(0.5) + (1 - w) * p_dan
        phu[f"pz_{c}"] = pz.where(p_dan.notna())

        if c in PEER_THOAI_HOA:
            phu[f"khac_mode_peer_{c}"] = (
                _dong_nghiep_cung_gia_tri(lv, ["role", "day"], c) == 0
            ).astype("int8").where(n_dn > 0)

    phu["nhom_qua_nho"] = (n_dong_nghiep < CFG.min_peer_size).astype("int8")
    phu["trong_so_shrinkage"] = n_dong_nghiep / (n_dong_nghiep + m0)

    ghep = pd.concat([lv[KHOA].reset_index(drop=True), phu.reset_index(drop=True)], axis=1)
    out = luoi[KHOA].merge(ghep, on=KHOA, how="left")

    for c in out.columns:
        if c.startswith("khac_mode_peer_") or c == "nhom_qua_nho":
            out[c] = out[c].fillna(0).astype("int8")

    assert len(out) == len(luoi), (len(out), len(luoi))
    assert not np.isinf(out.select_dtypes("number").to_numpy(dtype="float64",
                                                             na_value=0.0)).any()
    assert_cot_hop_le(out, nhom="g4")
    return out[KHOA + cot_cua_nhom("g4")]
