"""g2_firstseen.py — nhom 2: "lan dau user lam viec X" (13 cot).

BA HO, khong phai mot. v2 chi co "toan doi", nhung doanh nghiep that quan tam
"lau roi khong thay" hon "chua tung thay trong doi":

    toan doi     n_domain_moi · n_pc_moi · n_nguoi_nhan_moi (+ 2 co nhi phan)
    cua so 60    n_*_vang_60 — tung thay nhung vang bong >= 60 ngay lam viec
    khoang cach  ngay_ke_tu_lan_cuoi_* — trung vi so ngay ke tu lan gap gan nhat
    gio giac     som_hon_p05_60ngay · muon_hon_p95_60ngay

⚠️ Burn-in 60 ngay lam viec. Do tren toan bo 1.000 user:

    dai tenure   domain moi/ngay   % ngay co domain moi   % ngay duong
      1-30            3,13               69,2%              0,000%
     31-60            0,51               34,0%              0,000%
    61-120            0,26               19,7%              0,031%
     >120             0,11                8,8%              0,447%

Hai ket luan doc lap: (a) o 30 ngay dau "co cai moi" la CHUYEN THUONG nen dac trung
first-seen vo nghia; (b) hai dai dau co 0,000% ngay duong nen mot co `dang_khoi_dong`
se noi thang voi mo hinh "nhung ngay nay chac chan am" — do la NHAN TRA HINH.

Vi vay burn-in duoc xu ly bang cach LOAI KHOI RISK SET (panel.risk_set), khong phai
bang mot co. O day van tinh du cho ca luoi: 60 ngay dau chinh la giai doan TICH LUY
tap "da tung thay", nen den ngay 61 tap do da day.

R1: ham `lan_dau_va_khoang_cach` chi tra ve SO LUONG va KHOANG CACH — danh tinh cua
ten mien / may / dia chi nhan khong bao gio ra khoi ham.
"""

from __future__ import annotations

import glob
from typing import Callable

import pandas as pd

from ..config import CFG, PQ
from ..manifest import assert_cot_hop_le, cot_cua_nhom
from ._chung import (KHOA, gio_trong_ngay, lan_dau_va_khoang_cach,
                     ngay_lam_viec_tu, truot_trong_user)

MIN_PERIODS = 30


def _http_domain() -> pd.DataFrame:
    fr = []
    for p in sorted(glob.glob(str(PQ / "http" / "month=*" / "part.parquet"))):
        d = pd.read_parquet(p, columns=["ts", "user", "domain"])
        d["day"] = d["ts"].dt.normalize()
        fr.append(d[["user", "day", "domain"]].drop_duplicates())
    return pd.concat(fr, ignore_index=True).rename(columns={"domain": "muc"})


def _logon_pc() -> pd.DataFrame:
    d = pd.read_parquet(PQ / "logon.parquet", columns=["ts", "user", "pc", "activity"])
    d = d[d["activity"] == "Logon"].copy()
    d["day"] = d["ts"].dt.normalize()
    return d[["user", "day", "pc"]].drop_duplicates().rename(columns={"pc": "muc"})


def _nguoi_nhan() -> pd.DataFrame:
    """Dia chi nhan tach tu to/cc/bcc (ngan cach bang ';')."""
    d = pd.read_parquet(PQ / "email.parquet", columns=["ts", "user", "to", "cc", "bcc"])
    d["day"] = d["ts"].dt.normalize()
    gop = (d["to"].fillna("") + ";" + d["cc"].fillna("") + ";" + d["bcc"].fillna(""))
    d = d[["user", "day"]].assign(muc=gop.str.split(";")).explode("muc")
    d["muc"] = d["muc"].str.strip()
    return d[d["muc"] != ""].drop_duplicates()


# ⚠️ Ba luong su kien tho phai TIEM DUOC — cung ly do voi g1: phep kiem chong ro ri
# thoi gian o P6 phai xao/cat duoc chinh nguon ma ham nay doc.
NGUON_MAC_DINH: dict[str, Callable[[], pd.DataFrame]] = {
    "domain": _http_domain, "pc": _logon_pc, "nguoi_nhan": _nguoi_nhan,
}


def build(luoi: pd.DataFrame,
          nguon: dict[str, Callable[[], pd.DataFrame]] | None = None) -> pd.DataFrame:
    lay = {**NGUON_MAC_DINH, **(nguon or {})}
    out = luoi[KHOA].copy()
    ten = ngay_lam_viec_tu(luoi)[KHOA + ["tenure"]]   # TU THAM SO
    cua_so = CFG.cua_so

    # --- ba ho dau: dem moi · dem vang · khoang cach ------------------------
    for hau_to in ("domain", "pc", "nguoi_nhan"):
        r = lan_dau_va_khoang_cach(lay[hau_to](), ten, cua_so)
        r = r.rename(columns={
            "n_moi": f"n_{hau_to}_moi",
            "n_vang": f"n_{hau_to}_vang_60",
            "khoang_cach": f"ngay_ke_tu_lan_cuoi_{hau_to}",
        })
        out = out.merge(r, on=KHOA, how="left")
        for c in (f"n_{hau_to}_moi", f"n_{hau_to}_vang_60"):
            out[c] = out[c].fillna(0).astype("int64")
        # ngay_ke_tu_lan_cuoi_* de NaN khi hom do khong gap muc nao da tung thay

    out["co_domain_moi"] = (out["n_domain_moi"] > 0).astype("int8")
    out["co_pc_moi"] = (out["n_pc_moi"] > 0).astype("int8")

    # --- gio giac: pha ky luc CUA SO, khong phai ky luc toan doi ------------
    # Ky luc toan doi tu suy giam: user lam 300 ngay thi rat kho pha them lan nua,
    # dung co che voi n_domain_moi. Ban cua so gan van hanh that hon.
    lv = luoi[luoi["vang_mat"] == 0].sort_values(KHOA).copy()
    lv["gio_dau"] = gio_trong_ngay(lv["first_logon"])
    lv["gio_cuoi"] = gio_trong_ngay(lv["last_logon"])
    idx = lv.set_index(KHOA)

    q05 = truot_trong_user(idx["gio_dau"], cua_so, MIN_PERIODS, 0.05)
    q95 = truot_trong_user(idx["gio_cuoi"], cua_so, MIN_PERIODS, 0.95)
    gio = pd.DataFrame({
        "som_hon_p05_60ngay": (idx["gio_dau"] < q05).astype("int8"),
        "muon_hon_p95_60ngay": (idx["gio_cuoi"] > q95).astype("int8"),
    }).reset_index()

    out = out.merge(gio, on=KHOA, how="left")
    for c in ("som_hon_p05_60ngay", "muon_hon_p95_60ngay"):
        out[c] = out[c].fillna(0).astype("int8")

    assert len(out) == len(luoi), (len(out), len(luoi))
    assert_cot_hop_le(out, nhom="g2")
    return out[KHOA + cot_cua_nhom("g2")]
