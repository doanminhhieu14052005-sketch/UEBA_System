"""phan_chung.py — PHEP KIEM PHAN CHUNG. Muc tieu la lam ket luan DO, khong phai xac nhan no.

Sau khi P7c chot `copula`/`ca_nhan`, moi phep do them deu co nguy co bien thanh "tim cau
hinh dep hon" — ma ta da nhin nhan qua nhieu lan tren cung 42 insider cua dev. Tep nay
chua NAM phep kiem duoc dang ky truoc, tat ca deu thiet ke de **bac bo** ket luan:

  1. `xao_ngay_trong_user`   tin hieu nam o "NGAY NAO" hay o "AI"?
  2. `canh_bao_theo_khoang_cach`  canh bao truoc tan cong la dau hieu tien trieu hay persona?
  3. `user_oof`              mo hinh co dung duoc cho NGUOI CHUA THAY khong? (refit ca tien xu ly)
  4. `cuon_nghiem_ngat`      con dung khi chi duoc nhin QUA KHU khong? (refit ca tien xu ly)
  5. `tai_van_hanh_chi_tiet` top-k co bien thanh mot co che canh bao dung duoc khong?

⚠️ Ba diem thiet ke chung cho ca nam:

  - **Refit TIEN XU LY trong tung fold.** `TienXuLy` mac dinh fit tren TOAN dev, nen scaler,
    trung vi va danh sach cot da biet phan phoi cua "tuong lai development". Voi phep kiem
    thoi gian, do la ro ri. `fit` chi `assert` tap == dev nen fit tren tap con hop le.

  - **Fit tren DUNG cot cua nhanh**, khong phai "fit tren 88 cot roi loc lay 42". Bo loc du
    thua va scaler cua ban 88 cot da nhin thay g1/g2/g4 — chon cot nao song sot la mot quyet
    dinh co thong tin cua ca 88 cot. Ban nghiem ngat fit tu dau tren cot cua nhanh.

  - **Khong ham nao o day tu dat nguong hay tu loai mo hinh.** Chung tra ve so.
"""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from . import store
from .config import CFG
from .metrics import (khoang_wilson, nhan_ngay_khoi_phat, precision_at_k,
                      precision_ngay_khoi_phat)
from .models.co_ban import dau_van_tay
from .preprocess import TienXuLy


def _ma_tran(dev: pd.DataFrame, cot_store: list[str],
             hoc: pd.DataFrame | None = None) -> tuple[np.ndarray, TienXuLy]:
    """Fit `TienXuLy` tren `hoc` (mac dinh = `dev`) roi ap len `dev`. NGHIEM NGAT."""
    s = TienXuLy.fit(dev if hoc is None else hoc, cot_store)
    return s.ap_dung(dev).to_numpy(np.float64), s


# ------------------------------------------------------------------ 1. xao ngay
def xao_ngay_trong_user(df: pd.DataFrame, diem: np.ndarray, k: int | None = None,
                        n_lan: int = 200, seed: int = 0) -> dict:
    """★ Xao NHAN trong tung user: giu nguyen persona, pha lien he hanh vi <-> ngay.

    Neu tin hieu chi la "nguoi nay la insider" thi xao ngay se KHONG lam giam precision —
    bat ky ngay nao cua ho cung duoc. Neu tin hieu la "hom nay nguoi nay bat thuong" thi
    precision phai sap ve gan muc ngau nhien-trong-insider.

    Tra ve ca `ty_le_tin_hieu_ngay` = (that - xao) / that: phan cua precision KHONG giai
    thich duoc bang persona.
    """
    k = int(k or CFG.k("dev"))
    y = df["y_event"].to_numpy()
    that = precision_at_k(diem, y, k).ky_vong
    rng = np.random.default_rng(seed)
    t = pd.DataFrame({"u": df["user"].to_numpy(), "y": y})
    ra = []
    for _ in range(n_lan):
        yp = t.groupby("u")["y"].transform(
            lambda s: rng.permutation(s.to_numpy())).to_numpy()
        ra.append(precision_at_k(diem, yp, k).ky_vong)
    ra = np.asarray(ra)
    return {
        "k": k, "n_lan": n_lan,
        "precision_that": float(that),
        "precision_xao_tb": float(ra.mean()),
        "precision_xao_ci95": [float(np.percentile(ra, 2.5)), float(np.percentile(ra, 97.5))],
        "ty_le_tin_hieu_ngay": float((that - ra.mean()) / that) if that else float("nan"),
    }


# ------------------------------------------------- 2. canh bao truoc tan cong
def canh_bao_theo_khoang_cach(df: pd.DataFrame, diem: np.ndarray,
                              k: int | None = None) -> dict:
    """★ Ti le bi canh bao theo KHOANG CACH toi ngay tan cong dau tien cua chinh user do.

    Phan biet hai gia thuyet ma mot con so gop KHONG phan biet duoc:
      - **tien trieu**  : ti le tang dan khi toi gan ngay tan cong
      - **persona**     : ti le cao DEU o moi khoang cach, ke ca rat xa

    ⚠️ Con mot gia thuyet thu ba khong the loai bang du lieu nay: **nhan khong day du**.
    `answers/` danh dau HANH DONG doc hai cu the, khong danh dau moi hanh vi dang ngo trong
    giai doan chuan bi — nen mot phan "FP" o khoang gan co the la duong that bi tinh nham.
    """
    k = int(k or CFG.k("dev"))
    nguong = float(np.quantile(diem, 1 - k / len(diem)))
    t = df[["user", "day", "y_event", "la_insider"]].copy()
    t["diem"] = np.asarray(diem, dtype="float64")
    dau = t[t["y_event"] == 1].groupby("user")["day"].min()
    t["ngay_dau"] = t["user"].map(dau)
    ins = t["la_insider"].astype(bool)
    truoc = t[ins & t["ngay_dau"].notna() & (t["day"] < t["ngay_dau"])].copy()
    truoc["cach"] = (truoc["ngay_dau"] - truoc["day"]).dt.days

    dai = []
    for lo, hi, ten in [(1, 14, "1-14"), (15, 30, "15-30"),
                        (31, 60, "31-60"), (61, 10**9, ">60")]:
        m = (truoc["cach"] >= lo) & (truoc["cach"] <= hi)
        co = truoc.loc[m & (truoc["diem"] > nguong)]
        dai.append({"khoang": ten, "n_o": int(m.sum()),
                    "ty_le_canh_bao": float((truoc.loc[m, "diem"] > nguong).mean())
                    if int(m.sum()) else None,
                    "n_canh_bao": int(len(co)),
                    # ⚠️ BAT BUOC bao cao: 26 canh bao den tu BAO NHIEU nguoi? Neu chung
                    #    don vao 2-3 insider thi "tien trieu" chi la hien tuong cua vai ca,
                    #    khong phai mot quy luat. Mot ti le gop khong noi duoc dieu nay.
                    "n_insider_tao_ra": int(co["user"].nunique()),
                    "n_insider_trong_khoang": int(truoc.loc[m, "user"].nunique())})
    lanh = t[~ins]
    return {"k": k, "nguong": nguong, "theo_khoang": dai,
            "n_o_user_lanh": int(len(lanh)),
            "ty_le_canh_bao_user_lanh": float((lanh["diem"] > nguong).mean())}


# ------------------------------------------------------------------ 3. user OOF
def _chia_fold_phan_tang(dev: pd.DataFrame, n_fold: int, seed: int) -> np.ndarray:
    """Chia user vao fold, PHAN TANG theo kich ban — cung quy uoc voi `split_users.csv`.

    ⚠️ Ly do bat buoc: chia ngau nhien deu cho fold lech nhau **4,6 lan** ve so ngay duong
    (do duoc: 207 vs 45). Nguyen nhan la kb2 tao 26-35 ngay duong moi nguoi trong khi trung
    vi toan bo chi la 4 — nen chi can vai insider kb2 don vao mot fold la phan phoi doi han,
    va `precision@k` cua fold do khong con so sanh duoc voi fold khac.
    """
    rng = np.random.default_rng(seed)
    kb = dev.groupby("user")["kich_ban"].first()
    fold = {}
    for _, nhom_u in kb.groupby(kb):
        u = rng.permutation(np.sort(nhom_u.index.to_numpy()))
        for i, x in enumerate(u):
            fold[x] = i % n_fold
    return dev["user"].map(fold).to_numpy()


def user_oof(dev: pd.DataFrame, cot_store: list[str], tao_mo_hinh, n_fold: int = 5,
             seed: int = 20260805, n_lap: int = 1) -> dict:
    """★ K-fold theo USER: fit tren 80% user, cham 20% user CHUA TUNG THAY.

    Ba dieu bat buoc, va ca ba deu la sua loi cua ban dau:

    ⚠️ **(1) Refit CA `TienXuLy` trong tung fold.** Neu khong, scaler/trung vi/danh sach cot
    da nhin thay du lieu cua chinh nhung user dang duoc cham.

    ⚠️ **(2) PHAN TANG fold theo kich ban** — xem `_chia_fold_phan_tang`.

    ⚠️ **(3) HIEU CHINH diem ve phan vi trong tung fold TRUOC khi gop.** Moi fold fit mot
    copula khac nhau, nen khoang cach Mahalanobis cua fold A **khong cung thang** voi fold
    B. Ban dau ghep thang nam mang diem roi xep hang toan cuc — do la so sanh nam thuoc do
    khac nhau. Phan vi duoc tinh so voi phan phoi diem cua **tap TRAIN** cua chinh fold do,
    vi do la thu duy nhat biet duoc luc trien khai.

    `n_lap > 1` lap lai voi nhieu cach chia fold khac nhau va tra ve trung binh + dai —
    mot lan chia don le van con phu thuoc may rui cua phep chia.
    """
    from .metrics import bootstrap_theo_user, incident_recall, macro_recall
    from .models.co_ban import thu_hang_giua

    k = CFG.k("dev")
    lan = []
    for it in range(n_lap):
        ma = _chia_fold_phan_tang(dev, n_fold, seed + it)
        tho = np.full(len(dev), np.nan)
        hc = np.full(len(dev), np.nan)
        chi_tiet = []
        for f in range(n_fold):
            te, tr = ma == f, ma != f
            s = TienXuLy.fit(dev[tr], cot_store)
            Xtr = s.ap_dung(dev[tr]).to_numpy(np.float64)
            Xte = s.ap_dung(dev[te]).to_numpy(np.float64)
            m = tao_mo_hinh().fit(Xtr)
            d_tr, d_te = m.diem(Xtr), m.diem(Xte)
            tho[te] = d_te
            hc[te] = thu_hang_giua(d_te, moc=d_tr)     # phan vi so voi TRAIN cua fold
            chi_tiet.append({"fold": f, "n_user_test": int(dev.loc[te, "user"].nunique()),
                             "n_o_test": int(te.sum()), "n_cot": int(Xtr.shape[1]),
                             "n_duong_test": int(dev.loc[te, "y_event"].sum())})
        assert not np.isnan(hc).any()
        kp = precision_ngay_khoi_phat(dev, hc)
        bat, tong = incident_recall(dev, hc, k)
        lan.append({"lan": it, "fold": chi_tiet,
                    "precision_tho": precision_at_k(tho, dev["y_event"], k).ky_vong,
                    "precision_hieu_chinh": precision_at_k(hc, dev["y_event"], k).ky_vong,
                    "precision_khoi_phat": kp.ky_vong,
                    "incident": [bat, tong],
                    "macro_recall": macro_recall(dev, hc, k)[0]})

    a = np.array([[x["precision_tho"], x["precision_hieu_chinh"],
                   x["precision_khoi_phat"]] for x in lan])
    lo, hi = bootstrap_theo_user(dev, hc, k)
    return {"n_fold": n_fold, "n_lap": n_lap, "k": k, "k_khoi_phat": kp.k,
            "lan": lan,
            "precision_tho_tb": float(a[:, 0].mean()),
            "precision_at_k": float(a[:, 1].mean()),          # ban CHINH = da hieu chinh
            "precision_hieu_chinh_min": float(a[:, 1].min()),
            "precision_hieu_chinh_max": float(a[:, 1].max()),
            "precision_khoi_phat": float(a[:, 2].mean()),
            "khoang_bootstrap": [lo, hi],
            "incident": lan[-1]["incident"],
            "macro_recall": float(np.mean([x["macro_recall"] for x in lan]))}


# --------------------------------------------------------- 4. cuon nghiem ngat
def cuon_nghiem_ngat(dev: pd.DataFrame, cot_store: list[str], tao_mo_hinh,
                     n_goc: int = 4, min_duong: int = 30) -> dict:
    """★ Rolling-origin NGHIEM NGAT: tai moi moc `t0`, refit CA tien xu ly LAN mo hinh chi
    tren `day <= t0`, roi cham `day > t0`.

    Khac ban o `danh_gia.goc_thoi_gian_cuon`: ban do dung `TienXuLy` da fit tren TOAN dev,
    nen scaler biet phan phoi cua tuong lai. O day khong.
    """
    ngay = np.sort(dev["day"].unique())
    # ⚠️ Nhan khoi phat phai tinh MOT LAN tren toan `dev` roi cat theo mat na. Tinh lai
    #    tren tung lat cat se che ra nhan GIA: insider da tan cong tu truoc moc van duoc
    #    gan mot "ngay khoi phat" moi. Do duoc: moc cuoi co **5/10** muc tieu la gia.
    #    Xem canh bao trong `metrics.nhan_ngay_khoi_phat`.
    kp_toan_cuc = nhan_ngay_khoi_phat(dev)
    ra, bo_qua = [], []
    for f in np.linspace(0.5, 0.9, n_goc):
        t0 = ngay[int(len(ngay) * f)]
        tr = (dev["day"] <= t0).to_numpy()
        te = ~tr
        n_duong = int(dev.loc[te, "y_event"].sum())
        if te.sum() < 1000 or n_duong < min_duong:
            bo_qua.append({"moc": str(pd.Timestamp(t0).date()), "n_duong": n_duong})
            continue
        s = TienXuLy.fit(dev[tr], cot_store)
        m = tao_mo_hinh().fit(s.ap_dung(dev[tr]).to_numpy(np.float64))
        d = m.diem(s.ap_dung(dev[te]).to_numpy(np.float64))
        sau = dev[te]
        p = precision_at_k(d, sau["y_event"], n_duong)
        kp = precision_ngay_khoi_phat(sau, d, nhan=kp_toan_cuc[te])
        kp_lat = precision_ngay_khoi_phat(sau, d)      # ban CU — giu de doi chieu
        n_bat = int(round(kp.ky_vong * kp.k))
        lo, hi = khoang_wilson(n_bat, kp.k)
        ra.append({"moc": str(pd.Timestamp(t0).date()), "n_train": int(tr.sum()),
                   "n_test": int(te.sum()), "k": n_duong, "n_cot": int(len(s.cot)),
                   "precision": p.ky_vong, "onset": kp.ky_vong, "k_onset": kp.k,
                   # ⚠️ BA truong duoi day ton tai de khong ai doc "0,00%" ma khong thay
                   #    `n = 5`. Bao mot ti le tran trui tren mau mot chu so la cach bien
                   #    nhieu thanh "phat hien" — chinh dieu da xay ra voi tuyen bo
                   #    "onset suy giam theo thoi gian".
                   "n_onset_bat": n_bat, "onset_ci95": [lo, hi],
                   # doi chieu voi nhan tu-suy-tren-lat-cat: chenh lech = so nhan GIA
                   "k_onset_lat_cat": kp_lat.k, "onset_lat_cat": kp_lat.ky_vong,
                   "n_nhan_gia": int(kp_lat.k - kp.k),
                   # ⚠️ Bon truong duoi day them 2026-08-06 va co mot muc dich duy nhat:
                   #    lam cho "hai lan chay ra hai con so" TU TO CAO nguyen nhan.
                   #    Muc §6.4 tung ghi 19,45 / 20,06 / 20,36% la "bien dong khong tai
                   #    lap duoc"; do lai thi do la BA CACH DUNG MA TRAN khac nhau
                   #    (44 / 43 / 42 cot). Neu luc do JSON co `n_cot` va `diem_md5` thi
                   #    dieu do lo ra ngay, khong ton mot vong dieu tra nao.
                   "diem_md5": dau_van_tay(d), "p_bi_quan": p.bi_quan,
                   "p_lac_quan": p.lac_quan, "n_dong_hang": p.n_dong_hang})
    if not ra:
        return {"goc": [], "bo_qua": bo_qua}
    v = [x["precision"] for x in ra]
    return {"goc": ra, "bo_qua": bo_qua, "trung_vi": float(np.median(v)),
            "min": float(np.min(v)), "max": float(np.max(v)),
            "onset_muon": onset_khoi_phat_muon(dev, cot_store, tao_mo_hinh, n_goc)}


def onset_khoi_phat_muon(dev: pd.DataFrame, cot_store: list[str], tao_mo_hinh,
                         n_goc: int = 4) -> dict:
    """★ Phep kiem PHAN TACH: "onset suy giam theo thoi gian" hay "onset cua insider
    KHOI PHAT MUON von da kem"?

    Hai gia thuyet nay cho cung mot bang rolling, nen bang do khong phan biet duoc chung.
    Phep tach: lay DUNG tap ngay khoi phat cua moc CUOI (nhung insider khoi phat muon
    nhat), roi cham no bang CA BA mo hinh — ke ca mo hinh huan luyen it nhat.

      - neu mo hinh muon te hon tren cung tap  -> suy giam theo thoi gian la THAT
      - neu ca ba deu nhu nhau                 -> khong phai suy giam; tap muc tieu chi
                                                  co lai thanh nhung ca ai cung truot

    Do duoc 2026-08-06: **0/5 o ca ba mo hinh**. Tuc gia thuyet thu hai.
    """
    ngay = np.sort(dev["day"].unique())
    kp_toan_cuc = nhan_ngay_khoi_phat(dev)
    moc = [ngay[int(len(ngay) * f)] for f in np.linspace(0.5, 0.9, n_goc)]
    # tap muc tieu = ngay khoi phat con nam sau moc AP CHOT (moc thu ba)
    chot = moc[2]
    muc_tieu = kp_toan_cuc & (dev["day"] > chot).to_numpy()
    if not muc_tieu.any():
        return {}
    ra = []
    for t0 in moc[:3]:
        tr = (dev["day"] <= t0).to_numpy()
        s = TienXuLy.fit(dev[tr], cot_store)
        m = tao_mo_hinh().fit(s.ap_dung(dev[tr]).to_numpy(np.float64))
        # cham TOAN BO phan sau `chot` de moi mo hinh doi mat cung mot bai toan
        te = (dev["day"] > chot).to_numpy()
        d = m.diem(s.ap_dung(dev[te]).to_numpy(np.float64))
        p = precision_ngay_khoi_phat(dev[te], d, nhan=muc_tieu[te])
        n_bat = int(round(p.ky_vong * p.k))
        lo, hi = khoang_wilson(n_bat, p.k)
        ra.append({"mo_hinh_huan_luyen_den": str(pd.Timestamp(t0).date()),
                   "n_train": int(tr.sum()), "k_onset": p.k, "n_bat": n_bat,
                   "onset": p.ky_vong, "ci95": [lo, hi]})
    return {"moc_cham": str(pd.Timestamp(chot).date()),
            "k_onset_muon": int(muc_tieu.sum()), "theo_mo_hinh": ra,
            "tat_ca_bang_nhau": len({x["n_bat"] for x in ra}) == 1}


# ------------------------------ 4b. BACKTEST VAN HANH: FIT -> CALIB -> TEST
def cua_so_backtest(dev: pd.DataFrame, f0: float = 0.45, n_calib: int = 60,
                    n_test: int = 40) -> list[dict]:
    """Sinh cac horizon `FIT -> CALIB -> TEST`, TEST **khong chong lan**.

    ⚠️ Moc chon theo LICH, khong theo so ngay duong. `cuon_nghiem_ngat` bo moc co
    `n_duong < 30` — dung cho phep do PRECISION (§7 muc 9: `precision@5` nhay bac 20 diem),
    nhung SAI cho phep do TAI VAN HANH: alert/ngay, P95, max, do troi khong can nhan nao ca.
    O day moi horizon deu duoc bao cao; chi rieng precision/onset mang co `du_mau`.

    ⚠️ TEST cua `cuon_nghiem_ngat` la LONG NHAU (`te = ~tr`) nen ba con so khong phai ba
    quan sat doc lap — §6.4 da tu ghi dieu do. O day TEST truot dung `n_test` ngay moi luot.

    `n_calib = 60` (khong phai 40) de co che nguong phan vi truot 60 ngay co du du lieu ngay
    tu ngay TEST dau tien — neu khong se phai vay 20 ngay tu vung FIT, ma diem tren FIT thi
    LAC QUAN CO HE THONG (Mahalanobis tren du lieu da uoc luong hiep phuong sai tu no).
    """
    ngay = np.sort(dev["day"].unique())
    ra, i = [], int(len(ngay) * f0)
    while i + n_calib + n_test <= len(ngay):
        cal = ngay[i:i + n_calib]
        te = ngay[i + n_calib:i + n_calib + n_test]
        ra.append({"fit_den": ngay[i - 1], "calib": cal, "test": te,
                   "moc": str(pd.Timestamp(te[0]).date())})
        i += n_test
    return ra


def _tai_theo_ngay(df: pd.DataFrame, chon: np.ndarray, moi_ngay) -> dict:
    """Tai canh bao theo ngay lich + chuan hoa theo dan so hoat dong.

    ⚠️ Chi bao `alert/ngay` thi do troi TRON LAN *troi phan phoi hanh vi* voi *thay doi so
    nguoi hoat dong*. Phai co ca hai.
    """
    d = pd.Series(chon.astype(int), index=df["day"].to_numpy())
    per = d.groupby(level=0).sum().reindex(moi_ngay, fill_value=0)
    n_ud = len(df)
    return {"n_canh_bao": int(chon.sum()), "n_ngay": len(moi_ngay),
            "alert_moi_ngay": float(per.mean()), "p50": float(per.quantile(.50)),
            "p95": float(per.quantile(.95)), "max": int(per.max()),
            "n_ngay_khong_alert": int((per == 0).sum()),
            "alert_tren_1000_user_ngay": float(chon.sum() / n_ud * 1000)}


def backtest_van_hanh(dev: pd.DataFrame, cot_store: list[str], tao_bo_cham,
                      B: int = 5, f0: float = 0.45, n_calib: int = 60, n_test: int = 40,
                      cooldown_ngay: int = 7, min_duong: int = 30) -> dict:
    """★ Nguong ONLINE that: khop tren QUA KHU, dong bang, ap ve phia truoc.

    §6.5 la duong cong OFFLINE — no xep hang TOAN BO 410 ngay roi lay top-k, tuc nguong duoc
    xac dinh SAU KHI da thay diem cua ca tuong lai. Ham nay khong lam vay.

    `tao_bo_cham(dev_fit) -> cham(dev_ap) -> diem`: **fit MOT LAN tren dung vung FIT** roi
    tra ve ham cham. ⚠️ Ky thuat truyen closure la co y — no lam cho viec "tai dung diem da
    cache tren toan dev" tro thanh KHONG THE, vi ham chi nhan duoc lat cat FIT. Cache
    `diem/*.npy` fit tren toan dev; cat ra cho tung horizon nghia la mo hinh DA NHIN TUONG
    LAI, va sidecar hash tot den may cung khong cuu duoc neu quy trinh da sai.

    Bon co che, cung mot ngan sach:
        A  nguong GIA TRI dong bang tu CALIB
        B  nguong PHAN VI truot — tinh lai tren `n_calib` ngay DA TROI QUA
        C  top-N moi ngay            <- on dinh theo dinh nghia, la MOC phai thang
        D  = A + cooldown `cooldown_ngay` ngay

    ⚠️ Moi co che deu bi ap TRAN NGAY `B`, va so canh bao BI TRAN CAT duoc bao cao rieng —
    do la so ca SOC khong kip xu ly, mot chi phi that chu khong phai chi tiet ky thuat.
    """
    from .hop_nhat import _ty_le_ngan_sach

    ty_le = _ty_le_ngan_sach(B)
    kp_toan_cuc = nhan_ngay_khoi_phat(dev)
    ra = []

    for cs in cua_so_backtest(dev, f0, n_calib, n_test):
        m_fit = (dev["day"] <= cs["fit_den"]).to_numpy()
        m_cal = dev["day"].isin(cs["calib"]).to_numpy()
        m_te = dev["day"].isin(cs["test"]).to_numpy()
        cham = tao_bo_cham(dev.loc[m_fit])              # <- fit CHI tren FIT
        d_cal, d_te = cham(dev.loc[m_cal]), cham(dev.loc[m_te])
        sau = dev.loc[m_te].reset_index(drop=True)
        ngay_te = sorted(pd.unique(sau["day"]))

        # --- A: nguong gia tri dong bang tu CALIB
        q_a = float(np.quantile(d_cal, 1 - ty_le))
        chon_a = d_te > q_a

        # --- B: phan vi truot tren `n_calib` ngay DA TROI QUA (calib + test da qua)
        lich_su_d = list(d_cal)
        lich_su_n = [int((dev.loc[m_cal, "day"] == x).sum()) for x in cs["calib"]]
        chon_b = np.zeros(len(sau), dtype=bool)
        for x in ngay_te:
            mm = (sau["day"] == x).to_numpy()
            q_b = float(np.quantile(np.concatenate([np.asarray(lich_su_d)]), 1 - ty_le))
            chon_b[mm] = d_te[mm] > q_b
            # truot: them ngay vua cham, bo ngay cu nhat
            lich_su_d = list(np.concatenate([np.asarray(lich_su_d)[lich_su_n[0]:],
                                             d_te[mm]]))
            lich_su_n = lich_su_n[1:] + [int(mm.sum())]

        # --- C: top-N moi ngay
        # ⚠️ `N` phai suy tu SO O CUA CHINH NGAY DO, khong nhan them so ngay cua horizon.
        #    Ban dau nhan nham -> 118 alert/ngay, do_troi 23,6. Va day cung la cho lo ra
        #    van de o duoi: `B = 5` la muc TOAN TO CHUC, con dev chi ~58% dan so.
        chon_c = np.zeros(len(sau), dtype=bool)
        for x in ngay_te:
            mm = np.flatnonzero((sau["day"] == x).to_numpy())
            n = max(1, int(round(ty_le * len(mm))))
            chon_c[mm[np.argsort(-d_te[mm], kind="stable")[:min(n, len(mm))]]] = True

        # --- D: A + cooldown
        chon_d = chon_a.copy()
        cuoi: dict = {}
        for j in np.flatnonzero(chon_a)[np.argsort(sau.loc[chon_a, "day"].to_numpy(),
                                                   kind="stable")]:
            u, x = sau.at[j, "user"], sau.at[j, "day"]
            if u in cuoi and (x - cuoi[u]).days < cooldown_ngay:
                chon_d[j] = False
            else:
                cuoi[u] = x

        n_duong = int(sau["y_event"].sum())
        du_mau = n_duong >= min_duong
        y = sau["y_event"].to_numpy().astype(bool)

        # ⚠️ ⚠️ `B` la nang luc cua TOAN TO CHUC. Development chi co ~58% dan so, nen ap
        #    thang `B = 5` len dev la CAP PHAT DU nang luc — dung dieu §6.5 da canh bao
        #    (*"'5 alert/ngay' la muc toan to chuc; tren dev la ~3"*) ma ban dau van de lot.
        #    Tran va muc tieu do troi deu phai quy ve dung PHAM VI dang do.
        muc_tieu_ngay = ty_le * len(sau) / max(len(ngay_te), 1)
        tran_ngay = max(1, int(round(muc_tieu_ngay)))

        co = {}
        for ten, chon in (("A_nguong_gia_tri", chon_a), ("B_phan_vi_truot", chon_b),
                          ("C_top_n_moi_ngay", chon_c), ("D_A_cong_cooldown", chon_d)):
            truoc = _tai_theo_ngay(sau, chon, ngay_te)
            # ⚠️ TRAN NGAY: giu top theo diem trong TUNG ngay
            sau_tran = np.zeros(len(sau), dtype=bool)
            for x in ngay_te:
                mm = np.flatnonzero((sau["day"] == x).to_numpy() & chon)
                sau_tran[mm[np.argsort(-d_te[mm], kind="stable")[:tran_ngay]]] = True
            st = _tai_theo_ngay(sau, sau_tran, ngay_te)
            n_bat = int(y[sau_tran].sum())
            k_eff = max(int(sau_tran.sum()), 1)
            lo, hi = khoang_wilson(n_bat, k_eff)
            co[ten] = {
                "truoc_tran": truoc, "sau_tran": st,
                "n_bi_tran_cat": int(chon.sum() - sau_tran.sum()),
                # do troi so voi muc tieu CUA CHINH PHAM VI, khong so voi `B` toan to chuc
                "do_troi": truoc["alert_moi_ngay"] / muc_tieu_ngay,
                "do_troi_chuan": truoc["alert_tren_1000_user_ngay"] / (ty_le * 1000),
                "du_mau": du_mau,
                "precision": (n_bat / k_eff) if du_mau else None,
                "precision_ci95": [lo, hi] if du_mau else None,
                "n_bat": n_bat if du_mau else None,
            }
        ra.append({"moc": cs["moc"],
                   "fit_den": str(pd.Timestamp(cs["fit_den"]).date()),
                   "calib_tu": str(pd.Timestamp(cs["calib"][0]).date()),
                   "test_den": str(pd.Timestamp(cs["test"][-1]).date()),
                   "n_o_fit": int(m_fit.sum()), "n_o_calib": int(m_cal.sum()),
                   "n_o_test": int(m_te.sum()), "n_duong_test": n_duong,
                   "n_user_test": int(sau["user"].nunique()), "du_mau": du_mau,
                   "k_onset_that": int(kp_toan_cuc[m_te].sum()),
                   "muc_tieu_alert_moi_ngay": muc_tieu_ngay, "tran_ngay": tran_ngay,
                   "diem_md5": dau_van_tay(d_te), "co_che": co})
    return {"B": B, "ty_le_ngan_sach": ty_le, "f0": f0, "n_calib": n_calib,
            "n_test": n_test, "cooldown_ngay": cooldown_ngay,
            "n_horizon": len(ra), "horizon": ra}


# ------------------------------------------------------- 5. tai van hanh that
def tai_van_hanh_chi_tiet(df: pd.DataFrame, diem: np.ndarray,
                          k: int | None = None) -> dict:
    """★ Top-k co bien thanh mot co che canh bao dung duoc khong?

    ⚠️ `k = 581` la SO NGAY DUONG CUA CHINH TAP DANG DO — mot con so chi biet duoc khi da
    co nhan. No la THUOC DO de so sanh mo hinh, **khong phai nguong trien khai**. SOC that
    khong biet truoc ky toi co bao nhieu ngay tan cong.

    Va bao cao trung binh alert/ngay se che mat burst: phai co P50/P90/P95/P99/max va so
    ngay khong co alert nao.
    """
    k = int(k or CFG.k("dev"))
    top = np.argsort(-np.asarray(diem, dtype="float64"), kind="stable")[:k]
    y = df["y_event"].to_numpy()
    al = df.iloc[top].copy()
    al["tp"] = y[top]
    moi_ngay = sorted(df["day"].unique())
    per = al.groupby("day").size().reindex(moi_ngay, fill_value=0)
    fp = al[al["tp"] == 0].groupby("day").size().reindex(moi_ngay, fill_value=0)

    def pv(s):
        return {"trung_binh": float(s.mean()), "p50": float(s.quantile(.50)),
                "p90": float(s.quantile(.90)), "p95": float(s.quantile(.95)),
                "p99": float(s.quantile(.99)), "max": int(s.max())}

    ngan_sach = []
    for n in CFG.cac_muc_ngan_sach:      # property, khong phai method
        kk = CFG.k_ngan_sach(n, "dev")
        p = precision_at_k(diem, y, kk)
        ngan_sach.append({"alert_moi_ngay": n, "k": kk, "precision": p.ky_vong,
                          "recall_ngay": float(y[np.argsort(-diem, kind="stable")[:kk]].sum()
                                               / max(int(y.sum()), 1))})
    return {"k": k, "n_ngay_lich": len(moi_ngay),
            "alert_moi_ngay": pv(per), "fp_moi_ngay": pv(fp),
            "n_ngay_khong_alert": int((per == 0).sum()),
            "duong_cong_ngan_sach": ngan_sach}


def cot_cua_nhanh(nhom: list[str]) -> list[str]:
    """Cot STORE cua mot nhanh — dung de fit lai tien xu ly tu dau."""
    return store.cot(nhom)


# --------------------------------------------------- 6. tuong quan giua hai mo hinh
def tuong_quan_diem(df: pd.DataFrame, diem_a: np.ndarray, diem_b: np.ndarray,
                    ten_a: str = "A", ten_b: str = "B",
                    k: int | None = None) -> dict:
    """★ Hai mo hinh co tim ra nhung thu KHAC NHAU khong? — cau hoi quyet dinh cua ensemble.

    ⚠️ Spearman tren toan bo dong la chi so DE HIEU LAM o day. Voi 144.416 dong ma chi 581
    dong duong, tuong quan tong the bi chi phoi boi 99,6% dong AM — hai mo hinh co the
    tuong quan 0,9 tren toan bo ma van bat hai nhom insider hoan toan khac nhau. Nen phai
    do them BA thu, va thu thu ba moi tra loi dung cau hoi:

      - Spearman toan bo          : hai bang xep hang co giong nhau khong
      - chong lan top-k           : hai danh sach canh bao co trung nhau khong
      - **BAT DUOC GI RIENG**     : ngay duong nao chi mot ben bat duoc  <- quyet dinh

    Neu `hop` (union) khong hon `max(A, B)` thi ensemble khong mua them thong tin gi, va
    P8 phai noi thang dieu do thay vi bao mot con so ensemble dep hon do may rui.
    """
    from scipy.stats import spearmanr

    k = int(k or CFG.k("dev"))
    y = df["y_event"].to_numpy().astype(bool)
    a = np.asarray(diem_a, dtype="float64")
    b = np.asarray(diem_b, dtype="float64")
    ta = np.argsort(-a, kind="stable")[:k]
    tb = np.argsort(-b, kind="stable")[:k]
    ma = np.zeros(len(df), bool); ma[ta] = True
    mb = np.zeros(len(df), bool); mb[tb] = True

    # hop hai danh sach, cat lai con k dong theo thu hang GIUA cua tung ben (hieu chinh
    # ve phan vi truoc khi gop — cam cong thang hai thang diem khac nhau)
    from .models.co_ban import thu_hang_giua
    gop = (thu_hang_giua(a) + thu_hang_giua(b)) / 2.0
    tg = np.argsort(-gop, kind="stable")[:k]

    rieng_a = int((ma & ~mb & y).sum())
    rieng_b = int((mb & ~ma & y).sum())
    n_hop = int((ma | mb).sum())
    return {
        "k": k, "ten": [ten_a, ten_b],
        "spearman_toan_bo": float(spearmanr(a, b).statistic),
        "spearman_tren_ngay_duong": float(spearmanr(a[y], b[y]).statistic),
        "chong_lan_topk": int((ma & mb).sum()),
        "jaccard_topk": float((ma & mb).sum() / n_hop),
        "tp": {ten_a: int((ma & y).sum()), ten_b: int((mb & y).sum()),
               "chung": int((ma & mb & y).sum()),
               f"chi_{ten_a}": rieng_a, f"chi_{ten_b}": rieng_b,
               "hop": int(((ma | mb) & y).sum())},
        # ⚠️ "hop bat duoc 261,8 TP" KHONG so sanh truc tiep duoc voi "146 TP cua top-581":
        #    tap hop co kich thuoc LON HON k. Phai bao cao kem so canh bao va precision cua
        #    chinh tap hop — no la TRAN ve do bo sung tin hieu, khong phai ket qua o cung
        #    ngan sach. Cot `precision_gop_phan_vi` moi la ket qua o cung ngan sach k.
        "hop_n_canh_bao": n_hop,
        "hop_precision": float(((ma | mb) & y).sum() / n_hop),
        "precision_gop_phan_vi": float(y[tg].sum() / k),
        "insider_bat_duoc": {
            ten_a: int(df.loc[ma & y, "user"].nunique()),
            ten_b: int(df.loc[mb & y, "user"].nunique()),
            "hop": int(df.loc[(ma | mb) & y, "user"].nunique()),
        },
    }


# ---------------------------------------------------- 7. user-OOF cho ENSEMBLE
def oof_ensemble(dev: pd.DataFrame, cot_store: list[str], tao_bo_cham, k: int,
                 n_fold: int = 5, seed: int = 20260805, checkpoint=None) -> dict:
    """★ user-OOF cho ensemble — tra ve **BA** vector tren CUNG fold, CUNG o (user, day).

    ⚠️ ⚠️ VI SAO PHAI LA BA. Ban truoc chi tra `F1`, roi `chay_phan_chung` lay
    `nen = in_sample["copula"]` de cham guardrail. Tuc no so:

        Metric(F1_OOF)  −  Metric(Copula_IN-SAMPLE)      ← SAI: hai GIAO THUC khac nhau

    Copula in-sample duoc fit tren chinh nhung user dang cham, nen no lac quan mot cach co
    he thong. So voi no thi ensemble luon co ve te hon thuc te — va ket luan *"ensemble hon
    copula"* (hay *"khong hon"*) rut tu phep so do **khong co gia tri**. Phai la:

        Metric(F1_OOF)  −  Metric(Copula_OOF)            ← dung, cung fold cung o

    ⚠️ Khac `user_oof`: ham do nhan `tao_mo_hinh()` tra ve MOT `BoPhatHien`. Ensemble khong
    phai mot mo hinh — no la copula + 5 seed VAE + phep gop, va **ca ba phan** phai duoc
    dung lai trong tung fold.

    ⚠️ `tao_bo_cham` phai duoc tao voi `tra_thanh_phan=True`; diem da la PHAN VI hieu chinh
    theo train cua chinh fold nen khong duoc xep hang toan cuc lai (loi §7 muc 15).
    """
    from .danh_gia import tap_trung_canh_bao
    from .metrics import incident_recall, macro_recall

    ma = _chia_fold_phan_tang(dev, n_fold, seed)
    # ⚠️ TEN lay tu chinh dict ma `tao_bo_cham` tra ve o fold DAU, khong hardcode.
    #    Ban truoc co `TEN = ("copula", "vae", "F1")` — dung cho GD3, nhung GD5 can
    #    `{"copula", "X1", "copula+X1"}`. Hardcode o day se buoc viet ham thu hai, va hai
    #    ban song song cua cung mot bo may fold la cach chac chan de chung lech nhau.
    TEN: tuple[str, ...] = ()
    d: dict[str, np.ndarray] = {}
    chi_tiet = []
    # ⚠️ In tien do TUNG fold, khong doi den cuoi. Mot vong chay ~62 phut ma im lang thi
    #    khong phan biet duoc "dang chay" voi "treo" — va nguoi chay se giet no vi tuong hong.
    t_dau = time.time()

    # ⚠️ ⚠️ CHECKPOINT TUNG FOLD. Mot vong OOF 5 fold x 5 seed VAE mat ~90 phut GPU; neu
    #    chi ghi sau khi CA NAM fold xong thi mot lan bi giet o fold 3 lam MAT SACH. Da xay
    #    ra that. Day dung la bai hoc `p8__oof_ensemble.npz` cua GD3 da ghi ro — *"62 phut
    #    GPU khong duoc phu thuoc vao viec buoc sau co loi hay khong"* — nhung no moi chi
    #    duoc ap o TANG GOI, khong o tang nay.
    #
    # ⚠️ Resume phai CHUNG MINH checkpoint thuoc dung lat nay. Chi so fold, seed va bam
    #    hang deu vao van tay; lech mot thu la TU CHOI resume chu khong dung tam. Mot bo
    #    checkpoint lac cho duoc dung nham thi im lang va sai — §7 muc 21.
    _ck, _xong = None, set()
    if checkpoint is not None:
        import hashlib
        import pathlib
        _ck = pathlib.Path(checkpoint)
        _vt = {"n_fold": n_fold, "seed": seed, "n_o": len(dev),
               "ma_md5": hashlib.md5(ma.astype("int64").tobytes()).hexdigest()[:16],
               "hang_md5": hashlib.md5(
                   ",".join(f"{u}|{pd.Timestamp(x).date()}"
                            for u, x in zip(dev["user"], dev["day"])).encode()
               ).hexdigest()[:12]}
        if _ck.exists():
            z = np.load(_ck, allow_pickle=True)
            cu = json.loads(str(z["van_tay"]))
            if cu == _vt:
                TEN = tuple(json.loads(str(z["TEN"])))
                d = {t: z[t] for t in TEN}
                _xong = set(json.loads(str(z["fold_xong"])))
                chi_tiet = json.loads(str(z["chi_tiet"]))
                print(f"        checkpoint KHOP — bo qua {len(_xong)} fold da xong: "
                      f"{sorted(_xong)}", flush=True)
            else:
                print("        ⚠️ checkpoint KHONG khop van tay -> chay lai tu dau "
                      "(khong dung checkpoint lac cho)", flush=True)

    def _ghi_ck(f_xong: set):
        if _ck is None:
            return
        _ck.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            _ck, van_tay=json.dumps(_vt), TEN=json.dumps(list(TEN)),
            fold_xong=json.dumps(sorted(f_xong)), chi_tiet=json.dumps(chi_tiet), **d)

    for f in range(n_fold):
        if f in _xong:
            continue
        te, tr = ma == f, ma != f
        # ⚠️ KHONG dung `end=""` nua: no giu dong MO suot ca fold (~18 phut), nen tien do
        #    in tu ben trong `tao_bo_cham` (tung seed VAE) bi noi duoi vao dong do va log
        #    thanh mot khoi khong doc duoc. In het dong ngay, tien do di xuong dong duoi.
        print(f"        fold {f + 1}/{n_fold} — fit {int(tr.sum()):,} o "
              f"({int(dev.loc[tr, 'user'].nunique())} user) → cham {int(te.sum()):,} o",
              flush=True)
        t0 = time.time()
        pv = tao_bo_cham(dev[tr])(dev[te])
        assert isinstance(pv, dict), "tao_bo_cham phai tao voi `tra_thanh_phan=True`"
        if not TEN:
            TEN = tuple(pv)
            assert len(TEN) >= 2, f"can >= 2 doi tuong de co NEN ma so; nhan {TEN}"
            d = {t: np.full(len(dev), np.nan) for t in TEN}
        else:
            # ⚠️ Khoa lech giua cac fold = dang cham hai thu khac nhau roi gan cung mot ten.
            #    Im lang thi no chi hien ra o bang cuoi, khi khong con truy duoc fold nao gay ra.
            assert tuple(pv) == TEN, f"fold {f} tra khoa {tuple(pv)}, fold 0 tra {TEN}"
        xong = time.time() - t0
        con = (time.time() - t_dau) / (f + 1) * (n_fold - f - 1)
        print(f"        └─ fold {f + 1}/{n_fold} XONG — {xong / 60:.1f} phut"
              + (f"  ·  con ~{con / 60:.0f} phut" if f + 1 < n_fold else "  ·  het"),
              flush=True)
        for t in TEN:
            d[t][te] = pv[t]
        chi_tiet.append({"fold": f, "n_user_test": int(dev.loc[te, "user"].nunique()),
                         "n_o_test": int(te.sum()),
                         "n_duong_test": int(dev.loc[te, "y_event"].sum())})
        _xong.add(f)
        _ghi_ck(_xong)          # ⚠️ ghi NGAY sau moi fold, truoc khi lam gi tiep
    for t in TEN:
        assert not np.isnan(d[t]).any(), t

    def _do(x):
        p = precision_at_k(x, dev["y_event"], k)
        kp = precision_ngay_khoi_phat(dev, x)
        bat, tong = incident_recall(dev, x, k)
        mac, theo_kb = macro_recall(dev, x, k)
        tt = tap_trung_canh_bao(dev, x, k)
        n_on = int(round(kp.ky_vong * kp.k))
        return {"p_at_k": p.ky_vong, "onset_n": n_on, "onset_k": kp.k,
                "onset_ci95": list(khoang_wilson(n_on, kp.k)),
                "incident": [bat, tong], "macro_recall": mac,
                "recall_kich_ban": theo_kb,
                "top5_ty_le": tt["top5_user_chiem_ty_le"],
                "lift_role": tt["role_tap_trung_nhat_lift"],
                "diem_md5": dau_van_tay(x)}

    return {"n_fold": n_fold, "k": k, "fold": chi_tiet,
            "cung_fold": True, "cung_o": True,
            "metric": {t: _do(d[t]) for t in TEN},
            "diem": {t: d[t] for t in TEN}}
