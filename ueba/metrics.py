"""metrics.py — hien thuc hoa hop dong do luong (PROBLEM-DEFINITION.md §5–§7).

Bon tang metric, phai bao cao CUNG NHAU, khong duoc chon tang co loi:

    1. Ngay      precision@k dang khoang · recall muc ngay      <- chi so chinh
    2. Su co     incident recall — moi insider co bi bat >=1 lan
    3. Thoi gian time-to-first-alert
    4. Van hanh  canh bao/ngay · FP/ngay · canh bao/1.000 user/ngay

⚠️ KHONG dung ROC-AUC lam chi so chinh (bai hoc phase 1: baseline ROC-AUC 0,9972
   khi do bang thuoc that chi giam 30,7% khoi luong va xoa sach 2 pha tan cong).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


# ------------------------------------------------------------------ tang 1
@dataclass(frozen=True)
class PrecisionK:
    """precision@k khi co o DONG HANG o bien top-k.

    Thu tu giua cac o cung diem la tuy tien, va bien do khong nho: da do
    `n_device_connect` co 5.749 o hoa tranh 30 suat cuoi -> [1,14%, 1,55%].
    """
    k: int
    bi_quan: float
    ky_vong: float
    lac_quan: float
    n_dong_hang: int

    @property
    def bien_do(self) -> float:
        return self.lac_quan - self.bi_quan

    @property
    def mot_so_duy_nhat(self) -> bool:
        """Chi duoc bao cao mot con so khi bien do < 0,1 diem phan tram."""
        return self.bien_do < 0.001

    def __str__(self) -> str:
        if self.mot_so_duy_nhat:
            return f"{self.ky_vong * 100:.2f}%"
        return (f"[{self.bi_quan * 100:.2f}% · {self.ky_vong * 100:.2f}% · "
                f"{self.lac_quan * 100:.2f}%]")


def precision_at_k(diem, y, k: int) -> PrecisionK:
    """Tra ve ca ba gia tri. So CHINH THUC la bi quan; ky vong la hieu nang trung binh.

    Cam pha hoa bang random_state / thu tu dong / ten user — cho mot con so trong
    chinh xac nhung khong tai lap duoc ve mat y nghia.
    """
    diem = np.asarray(diem, dtype=float)
    y = np.asarray(y).astype(bool)
    assert len(diem) == len(y), (len(diem), len(y))
    assert 0 < k <= len(diem), f"k={k} ngoai pham vi {len(diem)}"

    nguong = np.partition(diem, -k)[-k]
    tren = diem > nguong
    bang = diem == nguong
    con = k - int(tren.sum())               # so suat con lai chia cho nhom hoa
    d_tren = int(y[tren].sum())
    d_bang = int(y[bang].sum())
    n_bang = int(bang.sum())
    am_bang = n_bang - d_bang

    lac = (d_tren + min(con, d_bang)) / k
    bi = (d_tren + max(0, con - am_bang)) / k
    ky = (d_tren + con * d_bang / n_bang) / k if n_bang else lac
    return PrecisionK(k=k, bi_quan=bi, ky_vong=ky, lac_quan=lac, n_dong_hang=n_bang)


def khoang_wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoang tin cay Wilson cho ti le `k/n`.

    ⚠️ Dung Wilson chu khong phai Wald (`p ± z·√(p(1−p)/n)`): voi `k = 0` thi Wald cho
    khoang RONG `[0, 0]` — dung ra la mot tuyen bo chac chan tuyet doi tu 0 quan sat.
    Chinh truong hop do da xay ra: onset moc rolling cuoi la **0/5**, va bao cao no thanh
    "0,00%" tran trui khien mot con so vo nghia trong nhu mot phat hien.
    """
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    mau = 1 + z * z / n
    tam = (p + z * z / (2 * n)) / mau
    nua = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / mau
    # ⚠️ Voi k = 0 thi `tam` va `nua` bang nhau ve GIAI TICH, nhung dau phay dong cho
    #    hieu ~1e-17 > 0 — du de mot `assert lo <= p` do. Chot hai bien bang TRUONG HOP
    #    RIENG chinh xac thay vi mot epsilon uoc chung.
    lo = 0.0 if k <= 0 else max(0.0, tam - nua)
    hi = 1.0 if k >= n else min(1.0, tam + nua)
    return (lo, hi)


def nhan_ngay_khoi_phat(df: pd.DataFrame) -> np.ndarray:
    """y' = 1 CHI o ngay duong DAU TIEN cua moi insider. Tra mang bool cung do dai df.

    Dung `y_event` thi kb2 dong gop 89,1% o duong va keo 45-59 ngay, nen mot mo hinh
    bao dong o ngay thu 40 van duoc tinh la dung. `y'` bo het nhung ngay do.

    ⚠️ ⚠️ "DAU TIEN" o day la **dau tien TRONG BANG DUOC TRUYEN VAO**, khong phai dau tien
    cua cuoc tan cong. Tren toan `dev` hai thu trung nhau; tren mot LAT CAT THOI GIAN thi
    khong, va ham se **che ra nhan gia**: insider da tan cong tu truoc moc van duoc gan mot
    "ngay khoi phat" moi — chinh la ngay giua chien dich dau tien roi vao cua so.

    Do duoc o `cuon_nghiem_ngat` (2026-08-06), ti le nhan gia tang dan theo moc:

        moc 2010-10-25   k' = 26   that 22   gia  4  (15%)
        moc 2010-12-18   k' = 17   that 15   gia  2  (12%)
        moc 2011-02-11   k' = 10   that  5   gia  5  (50%)   <- MOT NUA la gia

    Do la nguon chinh cua cai tung duoc goi la *"onset suy giam 15,38 → 11,76 → 0,00%"*.
    Voi nhan toan cuc, hai moc dau bang nhau trong sai so: **13,64% → 13,33% → 0,00%**.

    => Moi cho cham diem tren LAT CAT phai truyen `nhan=` vao `precision_ngay_khoi_phat`,
       lay tu bang DAY DU. Cung lop loi voi `nen_dan_so` cua `diem_khoi_phat`: mot ham tu
       suy tham so tu chinh bang duoc truyen vao.
    """
    y = df["y_event"].to_numpy().astype(bool)
    ra = np.zeros(len(df), dtype=bool)
    t = df.reset_index(drop=True)
    for _, g in t[y].sort_values(["user", "day"]).groupby("user", sort=False):
        ra[g.index[0]] = True
    return ra


def precision_ngay_khoi_phat(df: pd.DataFrame, diem, k: int | None = None,
                             nhan: np.ndarray | None = None) -> PrecisionK:
    """★ precision@k' voi k' = so insider, nhan = NGAY KHOI PHAT (§13.4.8).

    Vi sao can rieng mot chi so: `precision@k` khong phan biet "bat dung ngay dau" voi
    "bat ngay thu 40". Cong R2 gan co 10/16 cot cua nhom 5 chinh vi trung binh mu cua
    nhung ngay truoc DA CAO tu giua cuoc tan cong kb2 — phat hien that, nhung la phat
    hien *cuoc tan cong dang dien ra*, khong phai *ngay no bat dau*.

    Chi so nay tra loi thang: dac trung co dinh vi duoc NGAY KHOI PHAT khong. So sanh
    truc tiep voi `precision_at_k` tren cung tap se lo ra cot nao chi "an theo" chuoi
    ngay dai. Bo sung cho `time_to_first_alert`, khong thay the.

    ⚠️ `nhan`: mang bool cung do dai `df`, DA TINH TU BANG DAY DU. **Bat buoc truyen khi
    `df` la mot lat cat thoi gian** — neu khong, `nhan_ngay_khoi_phat(df)` se che ra nhan
    gia (xem canh bao trong ham do). De `None` chi hop le khi `df` la toan bo tap danh gia.
    """
    y = nhan_ngay_khoi_phat(df) if nhan is None else np.asarray(nhan, dtype=bool)
    assert len(y) == len(df), (len(y), len(df))
    return precision_at_k(diem, y, k or int(y.sum()))


def recall_muc_ngay(diem, y, k: int) -> float:
    y = np.asarray(y).astype(bool)
    if y.sum() == 0:
        return float("nan")
    chon = _top_k_mask(np.asarray(diem, dtype=float), k)
    return float((chon & y).sum() / y.sum())


def _top_k_mask(diem: np.ndarray, k: int) -> np.ndarray:
    """Mat na top-k BI QUAN: o dong hang o bien bi loai truoc (an toan nhat)."""
    nguong = np.partition(diem, -k)[-k]
    m = diem > nguong
    con = k - int(m.sum())
    if con > 0:
        idx = np.flatnonzero(diem == nguong)[:con]
        m = m.copy()
        m[idx] = True
    return m


# ------------------------------------------------------------- tang 2 va 3
def incident_recall(df: pd.DataFrame, diem, k: int) -> tuple[int, int]:
    """(so insider bi bat it nhat mot lan, tong so insider cua tap).

    Cau analyst that su hoi la "co phat hien duoc vu nay khong", khong phai
    "bat duoc bao nhieu ngay".
    """
    chon = _top_k_mask(np.asarray(diem, dtype=float), k)
    duong = df["y_event"].values.astype(bool)
    u = df["user"].values
    return int(pd.unique(u[chon & duong]).size), int(pd.unique(u[duong]).size)


def time_to_first_alert(df: pd.DataFrame, diem, k: int) -> pd.DataFrame:
    """TTFA cho tung insider, don vi NGAY LAM VIEC. TTFA = 0 la bat ngay hom dau.

    Insider khong bao gio bi bat -> TTFA = NaN, bao cao rieng la "khong phat hien x/n",
    KHONG tinh vao trung vi.
    """
    chon = _top_k_mask(np.asarray(diem, dtype=float), k)
    t = df.assign(_chon=chon).sort_values(["user", "day"])
    ra = []
    for u, g in t[t["user"].isin(t.loc[t["y_event"] == 1, "user"].unique())].groupby("user"):
        g = g.reset_index(drop=True)
        doc_hai = g.index[g["y_event"] == 1]
        dung = g.index[g["_chon"] & (g["y_event"] == 1)]
        ra.append({"user": u, "kich_ban": int(g["kich_ban"].iloc[0]),
                   "ttfa": float(dung[0] - doc_hai[0]) if len(dung) else float("nan")})
    return pd.DataFrame(ra)


def macro_recall(df: pd.DataFrame, diem, k: int) -> tuple[float, dict[int, float]]:
    """Trung binh recall cua kb1/kb2/kb3 voi TRONG SO NGANG NHAU.

    Can thiet vi kb2 chiem 89,1% o duong — bao cao recall gop se bi kb2 nuot het.
    """
    chon = _top_k_mask(np.asarray(diem, dtype=float), k)
    duong = df["y_event"].values.astype(bool)
    kb = df["kich_ban"].values
    theo: dict[int, float] = {}
    for b in np.unique(kb[duong]):
        m = duong & (kb == b)
        theo[int(b)] = float(chon[m].sum() / m.sum())
    return (float(np.mean(list(theo.values()))) if theo else float("nan")), theo


# ------------------------------------------------------------------ tang 4
def tai_van_hanh(df: pd.DataFrame, k: int) -> dict:
    """Canh bao/ngay va canh bao/1.000 user hoat dong/ngay.

    Phai chuan hoa theo dan so: be nguyen k cua toan to chuc vao test se phong dai
    2,5 lan (test chi co 246,6 user/ngay so voi 614).
    """
    n_ngay = int(df["day"].nunique())
    user_moi_ngay = len(df) / n_ngay
    return {
        "k": k,
        "n_ngay": n_ngay,
        "user_moi_ngay": user_moi_ngay,
        "canh_bao_moi_ngay": k / n_ngay,
        "canh_bao_tren_1000_user_ngay": 1000 * (k / n_ngay) / user_moi_ngay,
    }


# ------------------------------------------------------ bat dinh thong ke
def bootstrap_theo_user(df: pd.DataFrame, diem, k: int, n_lan: int = 1000,
                        seed: int = 0) -> tuple[float, float]:
    """Khoang tin cay 95% bang cach lay lai mau theo USER.

    ⚠️ TUYET DOI khong bootstrap tung o (user, ngay). 385 ngay duong cua test chi den
    tu 28 insider (kb2 chiem 88,6%, phan lon la chuoi ngay lien tiep) — co mau doc lap
    that la 28, khong phai 385. Bootstrap theo o se cho khoang tin cay hep gia tao.
    """
    diem = np.asarray(diem, dtype=float)
    y = df["y_event"].values.astype(bool)
    rng = np.random.default_rng(seed)
    us = df["user"].unique()
    chi_so = {u: np.flatnonzero(df["user"].values == u) for u in us}
    ty_le_k = k / len(df)

    ra = []
    for _ in range(n_lan):
        lay = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([chi_so[u] for u in lay])
        kk = max(1, int(round(ty_le_k * len(idx))))
        ra.append(precision_at_k(diem[idx], y[idx], kk).ky_vong)
    return float(np.percentile(ra, 2.5)), float(np.percentile(ra, 97.5))


def bootstrap_cap_theo_user(df: pd.DataFrame, diem_a, diem_b, k: int,
                            n_lan: int = 1000, seed: int = 0) -> dict:
    """★ Paired bootstrap theo CUM USER cho CHENH LECH `p@k(b) − p@k(a)`.

    ⚠️ ⚠️ HAI SAI LAM MA HAM NAY SINH RA DE CHAN — ca hai deu suyt xay ra o P8:

    (1) **Doc CI BIEN roi ket luan ve CHENH LECH.** Do duoc o P8: `copula` cho
        `[16,75 – 33,09]`, `ensemble` cho `[16,58 – 34,12]` — hai khoang chong nhau gan het.
        Ket luan *"vay khong co khac biet"* la LOI DOC CI KINH DIEN: hai mo hinh duoc cham
        tren CUNG mot tap nen sai so cua chung TUONG QUAN MANH, va CI cua HIEU hep hon nhieu
        so voi hieu cua hai CI. Phai tai lay mau MOT LAN roi cham CA HAI tren cung mau do.

    (2) **Bootstrap tung O `(user, ngay)`.** `bootstrap_theo_user` ngay tren da ghi ro ly do:
        co mau doc lap that la so USER, khong phai so o. Va o P8 con them mot ly do nua —
        `S_tich_luy` CO Y tao phu thuoc thoi gian giua cac ngay cua cung mot nguoi.

    Tra ve CI cua **hieu**; `co_bang_chung` = khoang do KHONG chua 0. `k` duoc chuan hoa theo
    co mau tai lay nen moi lan van la cung mot NGAN SACH tuong doi.
    """
    a = np.asarray(diem_a, dtype=float)
    b = np.asarray(diem_b, dtype=float)
    y = df["y_event"].values.astype(bool)
    assert len(a) == len(b) == len(y), (len(a), len(b), len(y))
    rng = np.random.default_rng(seed)
    us = pd.unique(df["user"])
    chi_so = {u: np.flatnonzero(df["user"].values == u) for u in us}
    ty_le_k = k / len(df)

    hieu = np.empty(n_lan)
    for i in range(n_lan):
        lay = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([chi_so[u] for u in lay])
        kk = max(1, int(round(ty_le_k * len(idx))))
        hieu[i] = (precision_at_k(b[idx], y[idx], kk).ky_vong
                   - precision_at_k(a[idx], y[idx], kk).ky_vong)   # CUNG mau -> co cap
    lo, hi = float(np.percentile(hieu, 2.5)), float(np.percentile(hieu, 97.5))
    return {"n_lan": n_lan, "don_vi": "user", "k": int(k),
            "quan_sat": float(precision_at_k(b, y, k).ky_vong
                              - precision_at_k(a, y, k).ky_vong),
            "trung_binh": float(hieu.mean()), "ci95": [lo, hi],
            "ty_le_lan_duong": float((hieu > 0).mean()),
            "co_bang_chung": bool(lo > 0.0)}


# --------------------------------------------------------------- bao cao
def bao_cao_day_du(df: pd.DataFrame, diem, k: int, boot: bool = True) -> dict:
    """Sau muc bat buoc cua PROBLEM-DEFINITION §5.4."""
    p = precision_at_k(diem, df["y_event"], k)
    bat, tong = incident_recall(df, diem, k)
    ttfa = time_to_first_alert(df, diem, k)
    macro, theo_kb = macro_recall(df, diem, k)
    ra = {
        "precision_at_k": {"k": p.k, "bi_quan": p.bi_quan, "ky_vong": p.ky_vong,
                           "lac_quan": p.lac_quan, "n_dong_hang": p.n_dong_hang},
        "recall_ngay": recall_muc_ngay(diem, df["y_event"], k),
        "macro_recall": macro,
        "recall_theo_kich_ban": theo_kb,
        "incident_recall": {"bat": bat, "tong": tong, "ty_le": bat / tong if tong else float("nan")},
        "ttfa": {
            "trung_vi_theo_kich_ban": ttfa.groupby("kich_ban")["ttfa"].median().to_dict(),
            "khong_phat_hien": int(ttfa["ttfa"].isna().sum()),
        },
        "tai_van_hanh": tai_van_hanh(df, k),
    }
    if boot:
        lo, hi = bootstrap_theo_user(df, diem, k)
        ra["khoang_tin_cay_95_bootstrap_user"] = [lo, hi]
    return ra
