"""panel.py — nap bang goc va dung RISK SET chinh thuc.

Ba mau so phai luon goi dung ten (PROBLEM-DEFINITION.md §2):

    feature store   464.687   luoi day du, gom cuoi tuan/le — CHI de tinh cua so truot
    ngay lam viec   330.452   trung gian, KHONG dung bao cao
    risk set        241.331   MOI precision@k, lift, FP/ngay

`966 / 464.687 = 0,208%` khong phai ti le nen va khong duoc xuat hien o dau.
"""

from __future__ import annotations

import functools

import pandas as pd

from .config import CFG, LDAP, PANEL_FULL


@functools.lru_cache(maxsize=1)
def _panel_tho() -> pd.DataFrame:
    p = pd.read_parquet(PANEL_FULL)
    p["day"] = pd.to_datetime(p["day"])
    return p


def luoi_day_du() -> pd.DataFrame:
    """464.687 dong — luoi day du, dung de tinh cua so truot (co cuoi tuan/le)."""
    return _panel_tho().copy()


def ngay_lam_viec() -> pd.DataFrame:
    """330.452 dong — them cot `tenure` (so ngay LAM VIEC da qua cua user do).

    `tenure` la BIEN THONG NHAT giua W5, burn-in va suy giam novelty. Dung mot
    dinh nghia duy nhat o day de khong con ba khai niem "ngay hoat dong" khac nhau.
    """
    lv = _panel_tho()
    lv = lv[lv["vang_mat"] == 0].sort_values(["user", "day"]).copy()
    lv["tenure"] = lv.groupby("user").cumcount()
    return lv


def risk_set(tap: str | None = None) -> pd.DataFrame:
    """241.331 dong — tap danh gia chinh thuc: ngay lam viec co tenure >= 90.

    tap = None | "dev" | "test". Cot `tap` luon co mat.

    ⚠️ Moc la `burn_in_danh_gia` = 90, KHONG phai 60. Ly do CAU TRUC (§12, §13.4.10):
    dac trung xu huong 30 ngay can 60 ngay dung baseline roi 30 ngay nua quan sat, nen
    truoc ngay 90 chung khong tinh duoc. Neu van cham diem tu ngay 60 thi phai DIEN gia
    tri, va gia tri dien tai dung lai dai tenure 60-89: luat `slope_truot_30 == 0` cho
    precision 98,78% va recall 100% — tuc `dang_khoi_dong` quay lai duoi dang khac.

    Ly do KHONG phai "burn-in 90 mat 0 ngay duong". Do la lap luan dua tren nhan (R3
    cam khi chon tham so); no chi la he qua duoc BAO CAO, khong phai can cu duoc CHON.
    """
    from .split import gan_tap

    CFG.assert_bat_bien_lich_su()
    rs = ngay_lam_viec()
    rs = rs[rs["tenure"] >= CFG.burn_in_danh_gia].copy()
    rs = gan_tap(rs)
    if tap is not None:
        assert tap in ("dev", "test"), tap
        rs = rs[rs["tap"] == tap].copy()
    return rs


@functools.lru_cache(maxsize=1)
def _ldap() -> pd.DataFrame:
    return pd.read_parquet(LDAP)


def role_as_of(ngay: pd.Series) -> pd.DataFrame:
    """Anh xa user -> role theo kieu AS-OF: dung ban LDAP gan nhat KHONG vuot qua `ngay`.

    Tren r4.2 day la no-op (0/1.000 user doi role qua 18 thang) — nhung van phai lam
    dung vi: (a) lay snapshot moi nhat la dung THONG TIN TUONG LAI; (b) sang r5.2 hoac
    du lieu that role co the doi. Ham `assert_role_tinh_la_no_op` kiem dieu do.
    """
    ld = _ldap()[["month", "user_id", "role"]].copy()
    ld["thang"] = pd.PeriodIndex(ld["month"], freq="M").to_timestamp()
    tra = pd.DataFrame({"day": pd.to_datetime(ngay).values}).drop_duplicates().sort_values("day")
    ra = []
    for u, g in ld.sort_values("thang").groupby("user_id"):
        m = pd.merge_asof(tra, g[["thang", "role"]].rename(columns={"thang": "day"}),
                          on="day", direction="backward")
        m["user"] = u
        ra.append(m)
    return pd.concat(ra, ignore_index=True)[["user", "day", "role"]].dropna(subset=["role"])


@functools.lru_cache(maxsize=1)
def role_tinh() -> pd.Series:
    """Anh xa tinh user -> role. Chi dung sau khi `assert_role_tinh_la_no_op()` da qua."""
    ld = _ldap()[["user_id", "role"]].drop_duplicates("user_id")
    return pd.Series(ld["role"].values, index=ld["user_id"].values, name="role")


def assert_role_tinh_la_no_op() -> None:
    """Chung minh anh xa tinh == as-of tren r4.2. Sang dataset khac PHAI chay lai."""
    ld = _ldap()
    n = ld.groupby("user_id")[["role"]].nunique()
    doi = int((n["role"] > 1).sum())
    assert doi == 0, (
        f"{doi} user doi role qua cac thang LDAP -> anh xa tinh KHONG con hop le, "
        "phai dung role_as_of()"
    )
