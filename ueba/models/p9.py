"""Loader khong nhan va registry rieng cho P9.

P9 can luoi lich day du, nen khong the dung ``store.nap`` (chi risk set va co y_event).
Loader nay doc chinh xac cac cot duoc phep tu panel/store; y_event khong bao gio vao tien trinh.
"""

from __future__ import annotations

import pandas as pd

from ..config import COUNTS, STORE
from ..manifest import cot_cua_nhom
from ..preprocess import TienXuLy
from ..split import gan_tap
from .chuoi import LSTMVAE, STLResidual
from .do_thi import VGAE
from .ngu_canh import NguCanhNgay


NHOM_P9 = ("g1", "g2", "g3", "g5")

DANG_KY_P9: dict[str, tuple] = {
    "lstm_vae": (LSTMVAE, "LSTM-VAE tai tao cua so 56 ngay lich", "GPU ~ phut"),
    "vgae": (VGAE, "VGAE daily k-NN theo tuong dong hanh vi", "GPU ~ phut"),
    "stl": (STLResidual, "STL causal tren 11 chi so goc", "CPU ~ phut-gio"),
}
DANH_SACH_P9 = list(DANG_KY_P9)


def tao_p9(ten: str, **kw):
    assert ten in DANG_KY_P9, f"khong co P9 model `{ten}` — co: {DANH_SACH_P9}"
    return DANG_KY_P9[ten][0](**kw)


def nap_luoi_p9(tap: str = "dev", nhom: tuple[str, ...] = NHOM_P9) -> pd.DataFrame:
    """Nap luoi calendar P9 tu feature store va khoa risk-set, khong doc panel co nhan.

    `panel_full.parquet` la nguon build feature ban dau va co the khong duoc dong hanh voi
    repository. G1 da luu luoi 464k user-day va 11 COUNTS nguyen goc; `khoa_risk_set` luu
    duy nhat user/day/tenure/tap, nen day la du lieu du de P9 tai lap ma khong cham `y_event`.
    """
    assert tap in ("dev", "test"), tap
    keys = ["user", "day"]
    assert "g1" in nhom, "P9 can g1 lam luoi calendar va raw COUNTS cho STL"
    p_g1 = STORE / "g1.parquet"
    if not p_g1.exists():
        raise FileNotFoundError(f"thieu {p_g1} — chay feature build g1 truoc P9")
    full = pd.read_parquet(p_g1, columns=keys + cot_cua_nhom("g1"))
    full["day"] = pd.to_datetime(full["day"])
    full = gan_tap(full)
    full = full[full["tap"] == tap].copy()

    p_khoa = STORE / "khoa_risk_set.parquet"
    if not p_khoa.exists():
        raise FileNotFoundError(
            f"thieu {p_khoa} — chay `python models/ensemble.py --dung-khoa-risk-set` mot lan")
    khoa = pd.read_parquet(p_khoa, columns=keys + ["tenure", "tap"])
    khoa["day"] = pd.to_datetime(khoa["day"])
    full = full.merge(khoa.rename(columns={"tap": "tap_khoa"}), on=keys,
                      how="left", validate="one_to_one")
    co_risk = full["tenure"].notna()
    assert (full.loc[co_risk, "tap"] == full.loc[co_risk, "tap_khoa"]).all(), (
        "split_users.csv lech so voi khoa_risk_set.parquet")
    full["tenure"] = full["tenure"].fillna(-1).astype("int64")
    full = full.drop(columns="tap_khoa")
    # `vang_mat` khong can tai tao: chi risk row co tenure >= 90 moi duoc cham. Cac dong
    # ngoai risk co tenure=-1, nen khong the lot vao score du da la cuoi tuan/le.
    full["vang_mat"] = 0

    for n in nhom:
        if n == "g1":
            continue
        cot = cot_cua_nhom(n)
        p = STORE / f"{n}.parquet"
        if not p.exists():
            raise FileNotFoundError(f"thieu {p} — chay feature build truoc P9")
        g = pd.read_parquet(p, columns=keys + cot)
        g["day"] = pd.to_datetime(g["day"])
        full = full.merge(g, on=keys, how="left", validate="one_to_one")
    full = full.sort_values(["user", "day"]).reset_index(drop=True)

    # g1 chua dung 11 COUNTS tu panel. Khong merge lai ``raw`` vi se sinh hau to _x/_y va
    # lam feature manifest lech; assert nay khoa rang g1 van giu dung raw count da duoc phep.
    thieu_count = set(COUNTS) - set(full.columns)
    assert not thieu_count, f"P9 can g1 chua raw COUNTS: {sorted(thieu_count)}"
    assert full[list(COUNTS)].notna().all().all(), "g1/PANEL thieu raw COUNTS"
    return full


def tao_du_lieu_p9(tap: str = "dev", nhom: tuple[str, ...] = NHOM_P9):
    """Tra ``(luoi, X, ngu_canh, tien_xu_ly)``; fit transform chi cho phep tren dev."""
    assert tap == "dev", (
        "P9 training CLI chi chay development. Locked test phai qua quy trinh P9 xac nhan rieng.")
    full = nap_luoi_p9(tap, nhom)
    cot = [c for n in nhom for c in cot_cua_nhom(n)]
    risk = (full["vang_mat"] == 0) & (full["tenure"] >= 90)
    prep = TienXuLy.fit(full.loc[risk].copy(), cot)
    Z = prep.ap_dung(full)
    ctx = NguCanhNgay.tu_bang(full, Z.columns, raw_counts=full[list(COUNTS)])
    return full, Z.to_numpy(dtype="float32"), ctx, prep
