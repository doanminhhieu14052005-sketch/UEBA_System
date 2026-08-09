"""_chung.py — tien ich dung chung giua cac nhom dac trung.

De o day de g1 va g2 khong tu dinh nghia hai ban khac nhau roi troi khoi nhau.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

KHOA = ["user", "day"]


def ngay_lam_viec_tu(luoi: pd.DataFrame) -> pd.DataFrame:
    """Ngay lam viec + `tenure`, dung TU THAM SO chu khong doc lai tu dia.

    ⚠️ Ly do ton tai cua ham nay khong phai la tien nghi ma la MOT PHEP KIEM.
    Truoc day g3/g4/g5 goi `panel.ngay_lam_viec()` ben trong `build(luoi)`, ma ham do
    doc `panel_full.parquet` qua `functools.lru_cache`. Hau qua: tham so `luoi` chi con
    dung lam khoa merge, nen phep kiem chong ro ri thoi gian (`leakage`) — von hoat dong
    bang cach XAO/CAT du lieu roi truyen vao — KHONG doi duoc mot gia tri nao va se bao
    xanh gia. Phai lay du lieu tu tham so thi phep kiem moi co that.

    Logic phai TRUNG KHIT `panel.ngay_lam_viec()`; `tests/test_p6_tuong_lai.py` khoa
    dieu do bang cach so tung o.
    """
    lv = luoi[luoi["vang_mat"] == 0].sort_values(KHOA).copy()
    lv["tenure"] = lv.groupby("user").cumcount()
    return lv


def gio_trong_ngay(ts: pd.Series) -> pd.Series:
    """Gio dang so thuc. NaT -> NaN (hom do khong co su kien loai nay)."""
    return ts.dt.hour + ts.dt.minute / 60 + ts.dt.second / 3600


def truot_trong_user(s: pd.Series, cua_so: int, min_periods: int,
                     phan_vi: float) -> pd.Series:
    """Phan vi truot theo TUNG USER, da shift(1) DUNG CACH.

    ⚠️ Cai bay da mac that: `groupby(...).rolling(...).shift(1)` cho shift chay tren
    toan Series nen gia tri cuoi cua user A tran sang o dau cua user B (995 o sai).
    Phai droplevel roi shift TRONG tung user.

    `s` phai co MultiIndex (user, day) va da sap xep.
    """
    g = s.astype(float).groupby(level=0)
    q = g.rolling(cua_so, min_periods=min_periods).quantile(phan_vi).droplevel(0)
    return q.groupby(level=0).shift(1)


def mode_theo_hang(S: np.ndarray) -> np.ndarray:
    """Gia tri xuat hien nhieu nhat tren tung hang cua mang DA SAP XEP.

    Tim doan lap dai nhat: nhanh hon scipy.stats.mode nhieu lan tren mang nho.
    """
    n, w = S.shape
    doi = np.ones((n, w), dtype=bool)
    doi[:, 1:] = S[:, 1:] != S[:, :-1]
    nhom = np.cumsum(doi, axis=1) - 1
    ra = np.empty(n)
    for i in range(n):
        dem = np.bincount(nhom[i])
        ra[i] = S[i][np.flatnonzero(doi[i])[int(np.argmax(dem))]]
    return ra


CAN_HOP_LE = ("chua_tung_thay", "lech_mode", "phan_vi", "vuot_p95")


def cua_so_ca_nhan(lv: pd.DataFrame, cot: list[str], cua_so: int,
                   can: tuple[str, ...] = CAN_HOP_LE) -> pd.DataFrame:
    """Dai luong tren cua so truot [t-cua_so, t-1] CUA CHINH USER — khong phep chia nao.

        chua_tung_thay  gia tri hom nay chua he xuat hien trong cua so       {0,1}
        lech_mode       hom nay - gia tri lap nhieu nhat trong cua so        don vi tho
        phan_vi         thu hang GIUA cua hom nay trong cua so               [0,1]
        vuot_p95        hom nay VUOT HAN (>) phan vi 95% cua cua so          {0,1}

    ⚠️ `phan_vi` phai la THU HANG GIUA, khong phai `(W <= x).mean()`:

        phan_vi = [ (W < x).mean() + (W <= x).mean() ] / 2

    Voi kenh hang so, `(W <= x).mean()` bang 1,0 MOI ngay — tuc dat TRAN. Do duoc:
    phan_vi_n_http = 1,0 o 99,2% so o, va `n_events_chuan` cua nhom 5 nam tren 6,5/7 o
    66,4% so o. Nguoi cang nham chan cang bi cham diem cao — nguoc hoan toan.
    Thu hang giua cho kenh hang so dung 0,5 (trung tinh: hom nay khong noi len gi),
    va dung CUNG quy uoc voi `rank(method="average")` cua nhom 4.

    ⚠️ MOT ban duy nhat cho ca nhom 3 va nhom 5. Nhom 5 dinh nghia `n_events_chuan` la
    tong cac `phan_vi` — neu hai nhom tu tinh hai ban rieng thi chung se troi khoi nhau
    ma khong ai biet. `can` chi de bo qua `lech_mode` (dat nhat: tim mode tung hang).

    ⚠️ Dung sliding_window_view theo TUNG user nen `shift` khong the tran qua ranh gioi
    user — day la lop loi da mac that (995 o) va la ly do ham nay khong dung groupby-rolling.

    ⚠️ `>` chu khong `>=` o `vuot_p95`: voi kenh hang so, P95 bang dung gia tri co dinh,
    dung `>=` thi MOI ngay binh thuong deu thanh "bat thuong".
    """
    xau = set(can) - set(CAN_HOP_LE)
    assert not xau, f"dai luong khong biet: {sorted(xau)}"

    ra = {f"{ten}_{c}": [] for ten in can for c in cot}
    chi_so = []

    for _, g in lv.groupby("user", sort=False):
        n = len(g)
        chi_so.append(g.index.values)
        for c in cot:
            v = g[c].to_numpy(dtype="float64")
            kq = {ten: np.full(n, np.nan) for ten in can}
            if n > cua_so:
                W = sliding_window_view(v, cua_so)[:-1]       # cua so ket thuc tai t-1
                x = v[cua_so:][:, None]
                if "chua_tung_thay" in can:
                    kq["chua_tung_thay"][cua_so:] = (~(W == x).any(axis=1)).astype(float)
                if "phan_vi" in can:
                    kq["phan_vi"][cua_so:] = (
                        (W < x).mean(axis=1) + (W <= x).mean(axis=1)) / 2
                if "vuot_p95" in can:
                    kq["vuot_p95"][cua_so:] = (
                        v[cua_so:] > np.percentile(W, 95, axis=1)).astype(float)
                if "lech_mode" in can:
                    kq["lech_mode"][cua_so:] = v[cua_so:] - mode_theo_hang(np.sort(W, axis=1))
            for ten in can:
                ra[f"{ten}_{c}"].append(kq[ten])

    idx = np.concatenate(chi_so)
    return pd.DataFrame({k: np.concatenate(v) for k, v in ra.items()}, index=idx)


def lan_dau_va_khoang_cach(su_kien: pd.DataFrame, tenure: pd.DataFrame,
                           cua_so: int) -> pd.DataFrame:
    """Cho mot luong (user, day, muc) -> ba dai luong KHONG GIU DANH TINH.

    `muc` la ten mien / may / dia chi nhan. Ham nay chi tra ve SO LUONG va KHOANG
    CACH — danh tinh cua `muc` khong bao gio ra khoi ham (quy tac R1).

        n_moi        so muc chua tung thay TOAN DOI
        n_vang       so muc tung thay nhung vang bong >= `cua_so` ngay lam viec
        khoang_cach  trung vi so ngay lam viec ke tu lan gap gan nhat
                     (chi tinh tren muc DA tung thay; toan bo la moi -> NaN)

    Khoang cach do bang NGAY LAM VIEC cua chinh user do, khong phai ngay lich —
    dung cung mot bien `tenure` voi burn-in va W5.
    """
    sk = su_kien.drop_duplicates().merge(tenure, on=KHOA, how="left")
    thieu = int(sk["tenure"].isna().sum())
    assert thieu == 0, f"{thieu} su kien roi vao ngay khong co trong luoi ngay lam viec"

    sk = sk.sort_values(["user", "muc", "tenure"])
    truoc = sk.groupby(["user", "muc"])["tenure"].shift(1)
    sk["cach"] = sk["tenure"] - truoc

    # Gop bang cot phu + sum/median thay vi groupby.apply(lambda): apply chay mot lan
    # cho MOI nhom (hang tram nghin nhom) nen cham gap ~30 lan.
    sk["_moi"] = sk["cach"].isna()
    sk["_vang"] = sk["cach"] >= cua_so
    g = sk.groupby(KHOA, sort=False)
    ra = g.agg(n_moi=("_moi", "sum"), n_vang=("_vang", "sum"),
               khoang_cach=("cach", "median")).reset_index()
    ra["n_moi"] = ra["n_moi"].astype("int64")
    ra["n_vang"] = ra["n_vang"].astype("int64")
    return ra
