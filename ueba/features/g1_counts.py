"""g1_counts.py — nhom 1: dem/tan suat cua CHINH ngay t (24 cot).

Tang nen cua ba nhom con lai. Khong bien doi gi, chi dem.

Dung tren LUOI DAY DU 464.687 dong (gom cuoi tuan/le) — nhom 3 can luoi day du de
trung binh truot khong lan sang thang truoc.

⚠️ Gioi han phai neu khi bao cao: o nguoi lanh, `n_device_connect` / `n_file` /
`n_logon_logoff` co std trong-user 0,000 va 79,0% / 79,0% / 65,5% nguoi lanh la HANG SO
tuyet doi. Nhom 1 tren CERT de hon thuc te rat nhieu.
"""

from __future__ import annotations

from typing import Callable

import pandas as pd

from ..config import EXT, GIO_BAT_DAU, GIO_KET_THUC, PQ
from ..manifest import assert_cot_hop_le, cot_cua_nhom
from ._chung import KHOA, gio_trong_ngay


# ⚠️ Luong su kien tho phai TIEM DUOC, khong doc cung trong than ham. Phep kiem chong
# ro ri thoi gian (P6) hoat dong bang cach xao/cat du lieu roi dung lai dac trung — neu
# ham tu doc tu dia thi khong xao duoc gi va phep kiem bao xanh gia.
def _logon() -> pd.DataFrame:
    return pd.read_parquet(PQ / "logon.parquet", columns=["ts", "user", "pc", "activity"])


def _device() -> pd.DataFrame:
    return pd.read_parquet(PQ / "device.parquet", columns=["ts", "user"])


def _file() -> pd.DataFrame:
    return pd.read_parquet(PQ / "file.parquet", columns=["ts", "user", "ext"])


NGUON_MAC_DINH: dict[str, Callable[[], pd.DataFrame]] = {
    "logon": _logon, "device": _device, "file": _file,
}


def _dem_ngoai_gio(d: pd.DataFrame, cot_ts: str = "ts") -> pd.DataFrame:
    d = d[[cot_ts, "user"]].copy()
    d["day"] = d[cot_ts].dt.normalize()
    h = d[cot_ts].dt.hour
    d = d[(h < GIO_BAT_DAU) | (h >= GIO_KET_THUC)]
    return d.groupby(KHOA).size().rename("n").reset_index()


def build(luoi: pd.DataFrame,
          nguon: dict[str, Callable[[], pd.DataFrame]] | None = None) -> pd.DataFrame:
    """luoi = panel.luoi_day_du(). Tra ve DataFrame cung so dong, chi cot cua g1.

    `nguon` de test bom ban da xao/da cat; mac dinh la loader that.
    """
    lay = {**NGUON_MAC_DINH, **(nguon or {})}
    out = luoi[KHOA].copy()

    # --- 11 cot da co san trong panel_full ---------------------------------
    for c in ["n_logon_logon", "n_logon_logoff", "n_device_connect", "n_device_disconnect",
              "n_file", "n_email", "email_bytes", "n_attachments", "n_email_external",
              "n_http", "n_domain"]:
        out[c] = luoi[c].astype("int64")

    # --- moc thoi gian trong ngay ------------------------------------------
    out["gio_logon_dau"] = gio_trong_ngay(luoi["first_logon"])
    out["gio_logoff_cuoi"] = gio_trong_ngay(luoi["last_logon"])
    out["do_dai_ngay"] = out["gio_logoff_cuoi"] - out["gio_logon_dau"]

    # --- ngoai gio ----------------------------------------------------------
    lg = lay["logon"]()
    for ten, d in [("n_logon_ngoai_gio", lg), ("n_device_ngoai_gio", lay["device"]())]:
        g = _dem_ngoai_gio(d)
        out = out.merge(g.rename(columns={"n": ten}), on=KHOA, how="left")
        out[ten] = out[ten].fillna(0).astype("int64")

    # --- so may phan biet (KHONG giu ten may — R1) --------------------------
    lg = lg[lg["activity"] == "Logon"].copy()
    lg["day"] = lg["ts"].dt.normalize()
    npc = lg.groupby(KHOA)["pc"].nunique().rename("n_pc").reset_index()
    out = out.merge(npc, on=KHOA, how="left")
    out["n_pc"] = out["n_pc"].fillna(0).astype("int64")

    # --- dem theo LOAI tep tong quat (da qua cong R2: doc 1,68% · exe 1,26%) --
    f = lay["file"]().copy()
    f["day"] = f["ts"].dt.normalize()
    piv = (f.groupby(KHOA + ["ext"]).size().unstack("ext", fill_value=0)
             .reindex(columns=EXT, fill_value=0).reset_index())
    piv.columns = KHOA + [f"n_file_{e}" for e in EXT]
    out = out.merge(piv, on=KHOA, how="left")
    for e in EXT:
        out[f"n_file_{e}"] = out[f"n_file_{e}"].fillna(0).astype("int64")

    # --- dan xuat -----------------------------------------------------------
    out["ty_le_email_ra_ngoai"] = out["n_email_external"] / out["n_email"].clip(lower=1)

    assert len(out) == len(luoi), (len(out), len(luoi))
    assert_cot_hop_le(out, nhom="g1")
    return out[KHOA + cot_cua_nhom("g1")]
