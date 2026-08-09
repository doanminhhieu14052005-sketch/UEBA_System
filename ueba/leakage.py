"""leakage.py — cong dieu tra R2 va phep kiem chong ro ri thoi gian.

R2 KHONG phai may phat hien ro ri. Mot dac trung hanh vi that hoan toan co the vuot
nguong — va do co the chinh la thu ta muon tim. No la cong DIEU TRA.

Hai quy tac bat doi xung (FEATURE-PLAN.md §2):

    BO  mot dac trung  ->  van phai quyet tren DEVELOPMENT
    GIU mot dac trung  ->  bat buoc chi tren DEVELOPMENT

Lap luan cu "bo thi dung duoc toan bo du lieu vi bo chi lam ket qua te di" la SAI:
nhin diem test roi bo mot dac trung nhieu se lam diem test TANG — van la toi uu theo test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import CFG
from .manifest import huong
from .metrics import precision_at_k


def cong_r2(df: pd.DataFrame, cot: str, huong_khai_bao: str | None = None) -> dict:
    """Do mot dac trung don le TREN DEVELOPMENT, theo dung huong DA KHAI BAO TRUOC.

    Khong duoc chon huong tot nhat SAU khi thay nhan — huong lay tu manifest.
    """
    assert set(df["tap"].unique()) <= {"dev"}, (
        "cong R2 chi duoc chay tren development — day la quy tac R3"
    )
    h = huong_khai_bao or huong(cot)
    x = df[cot].astype(float).fillna(0).values
    y = df["y_event"].values
    k = CFG.k("dev")

    diem = {"cao": x, "thap": -x, "hai_phia": np.abs(x - np.nanmedian(x)), "-": x}[h]
    p = precision_at_k(diem, y, k)
    fire = x >= 1 if h == "cao" else None
    return {
        "cot": cot, "huong": h, "k": k,
        "precision_bi_quan": p.bi_quan, "precision_ky_vong": p.ky_vong,
        "precision_lac_quan": p.lac_quan, "n_dong_hang": p.n_dong_hang,
        "lift": p.ky_vong / CFG.nen("dev"),
        "nguong": CFG.nguong_r2,
        "dieu_tra": bool(p.ky_vong > CFG.nguong_r2),
        "luat_precision": float(y[fire].mean()) if fire is not None and fire.any() else None,
        "luat_n_o": int(fire.sum()) if fire is not None else None,
    }


def quet_r2(df: pd.DataFrame, cot: list[str]) -> pd.DataFrame:
    """Chay cong R2 cho ca mot nhom, tra bang da sap theo muc do dang ngo.

    ⚠️ Bo qua cot khai `huong_bat_thuong = "-"`. Do la co PHU TRO (`scale_zero_*`,
    `nhom_qua_nho`, `trong_so_shrinkage`) — chung mo ta trang thai cua phep tinh chu
    khong phai hanh vi, nen "huong bat thuong" khong co nghia voi chung. Truoc day
    `cong_r2` anh xa `"-" -> x`, tuc VAN cham chung nhu huong "cao" ma khong ai khai bao
    dieu do — mot quyet dinh ngam, dung loai thu R2 sinh ra de chan.
    """
    ra = pd.DataFrame([cong_r2(df, c) for c in cot if huong(c) != "-"])
    return ra.sort_values("precision_ky_vong", ascending=False).reset_index(drop=True)


# ==================================================================== ro ri thoi gian
#
# ⚠️ Bai hoc dat nhat cua P0-P5 (phat hien khi ra soat truoc P6): ham nay ton tai tu P0
# nhung CHUA TUNG DUOC GOI, va neu goi hoi do no se BAO XANH GIA. Ly do: `build(luoi)`
# cua g2-g5 khi ay bo qua tham so `luoi` va tu goi `panel.ngay_lam_viec()` — doc lai
# panel tu dia qua lru_cache. Truyen ban da xao vao khong doi duoc gi.
#
# => Dieu kien de phep kiem nay CO THAT: moi builder phai lay du lieu TU THAM SO
#    (`_chung.ngay_lam_viec_tu`) va cho tiem nguon su kien tho (`nguon=`).
#
# Hai phep kiem, manh dan:
#    XAO  giu nguyen so hang, hoan vi gia tri cac ngay > t   -> re, de doc
#    CAT  bo han moi ngay > t roi dung lai                    -> manh hon, bat duoc ca
#         truong hop dac trung dung thong ke TOAN CUC (vd phan vi ca ky)


def so_lech_truoc_ngay_cat(goc: pd.DataFrame, moi: pd.DataFrame, ngay_cat,
                           cot_bo_qua: tuple[str, ...] = ()) -> pd.DataFrame:
    """So hai ban dac trung o cac hang `day <= ngay_cat`. Tra bang cot bi lech.

    NaN == NaN duoc coi la BANG NHAU — "khong tinh duoc" cung la mot ket qua on dinh.
    """
    kh = ["user", "day"]
    a = goc[goc["day"] <= ngay_cat].set_index(kh).sort_index()
    b = moi[moi["day"] <= ngay_cat].set_index(kh).sort_index()
    assert a.index.equals(b.index), (
        f"hai ban khac tap (user, ngay) truoc ngay cat: {len(a)} vs {len(b)}"
    )
    lech = []
    for c in a.columns:
        if c in cot_bo_qua:
            continue
        x, y = a[c], b[c]
        n = int((~((x == y) | (x.isna() & y.isna()))).sum())
        if n:
            lech.append({"cot": c, "so_o_bi_doi": n})
    return pd.DataFrame(lech, columns=["cot", "so_o_bi_doi"])


def xao_sau_ngay(luoi: pd.DataFrame, ngay_cat, seed: int = 0) -> pd.DataFrame:
    """Hoan vi gia tri cua MOI hang sau `ngay_cat`; so hang va khoa giu nguyen."""
    xao = luoi.copy()
    sau = (xao["day"] > ngay_cat).to_numpy()
    rng = np.random.default_rng(seed)
    doi = [c for c in xao.columns if c not in ("user", "day", "vang_mat")]
    hv = rng.permutation(int(sau.sum()))
    xao.loc[sau, doi] = xao.loc[sau, doi].to_numpy()[hv]
    return xao


def kiem_khong_dung_tuong_lai(dung_ham, luoi: pd.DataFrame, ngay_cat,
                              cot_bo_qua: tuple[str, ...] = (),
                              seed: int = 0) -> pd.DataFrame:
    """Phep XAO: xao du lieu sau `ngay_cat` khong duoc lam doi dac trung truoc do.

    `dung_ham(luoi) -> DataFrame` co cot `user`, `day`.

    ⚠️ **`cot_bo_qua` mac dinh la RONG, va phai giu nhu vay.** Ban docstring cu ghi
    *"nhom 4 (peer) dung du lieu nguoi khac CUNG NGAY nen mien tru"* — cau do lam nguoi
    doc (ke ca toi, o vong soat 2026-08-06) tuong nhom 4 dang duoc mien. **Khong.** Moi
    cho goi deu truyen rong, va `g4` **qua duoc phep kiem nay**: xao du lieu SAU ngay cat
    khong the doi thong ke peer cua cac ngay TRUOC do, vi peer duoc gom theo `(role, ngay)`.
    Mien tru nhom 4 o day se lam test `test_nhom_4_...` **rong ruot** ma van xanh.
    Tinh chat "doc du lieu nguoi khac" duoc kiem bang mot phep RIENG:
    `kiem_khong_dung_nguoi_khac` o duoi.
    """
    return so_lech_truoc_ngay_cat(
        dung_ham(luoi), dung_ham(xao_sau_ngay(luoi, ngay_cat, seed)),
        ngay_cat, cot_bo_qua)


# ------------------------------------------------------- ro ri CHEO USER (cung ngay)
#
# ⚠️ Lop kiem thu ba, them 2026-08-06. Hai lop cu deu hoi ve THOI GIAN ("co dung ngay
#    > t khong"). Khong lop nao hoi ve KHONG GIAN: *"dac trung cua user u co phu thuoc
#    hanh vi cua user khac khong"* — va do la tinh chat quyet dinh xem mot nhom co the
#    tinh doc lap tung nguoi hay khong (nhiem cheo dev <-> test, va kha nang trien khai
#    cho mot user don le).
#
#    Truoc do tinh chat nay chi ton tai duoi dang mot cau trong docstring. Gio no la cot
#    `dung_du_lieu_nguoi_khac` cua manifest, va ham duoi day KIEM khai bao do co dung
#    khong — theo CA HAI CHIEU, vi mot phep kiem chi bat duoc mot chieu thi vo dung:
#      khai "khong" ma doi  -> khai bao SAI (co ro ri cheo user khong ai biet)
#      khai "co"   ma khong doi -> khai bao SAI (hoac builder bo qua peer that)


def xao_nguoi_khac_cung_ngay(luoi: pd.DataFrame, user_giu: str,
                             seed: int = 0) -> pd.DataFrame:
    """Hoan vi gia tri giua CAC USER KHAC trong TUNG ngay; `user_giu` giu nguyen.

    Doi xung voi `xao_sau_ngay`: o do ta co dinh qua khu va pha tuong lai; o day ta co
    dinh mot nguoi va pha nhung nguoi con lai. So hang, khoa va toan bo dong cua
    `user_giu` khong doi.
    """
    xao = luoi.copy()
    doi = [c for c in xao.columns if c not in ("user", "day", "vang_mat")]
    rng = np.random.default_rng(seed)
    khac = (xao["user"] != user_giu).to_numpy()
    V = xao.loc[khac, doi].to_numpy()
    ngay = xao.loc[khac, "day"].to_numpy()
    for d in np.unique(ngay):
        m = np.flatnonzero(ngay == d)
        if m.size > 1:
            V[m] = V[rng.permutation(m)]
    xao.loc[khac, doi] = V
    return xao


def kiem_khong_dung_nguoi_khac(dung_ham, luoi: pd.DataFrame, user_giu: str,
                               seed: int = 0) -> pd.DataFrame:
    """Cot nao cua `user_giu` bi doi khi xao hanh vi cua NGUOI KHAC trong cung ngay.

    Tra ve bang cot bi doi — doi chieu voi khai bao `dung_du_lieu_nguoi_khac` cua manifest
    (`tests/test_p6_tuong_lai.py` lam viec doi chieu do, theo ca hai chieu).
    """
    a = dung_ham(luoi)
    b = dung_ham(xao_nguoi_khac_cung_ngay(luoi, user_giu, seed))
    kh = ["user", "day"]
    a = a[a["user"] == user_giu].set_index(kh).sort_index()
    b = b[b["user"] == user_giu].set_index(kh).sort_index()
    assert a.index.equals(b.index), (len(a), len(b))
    lech = []
    for c in a.columns:
        x, y = a[c], b[c]
        n = int((~((x == y) | (x.isna() & y.isna()))).sum())
        if n:
            lech.append({"cot": c, "so_o_bi_doi": n})
    return pd.DataFrame(lech, columns=["cot", "so_o_bi_doi"])


# ============================================================== loi tat metadata
#
# ⚠️ Cong R2 chi bat dac trung co precision CAO. No mu hoan toan voi dac trung "chac
#    chan am" — va do chinh la lo hong da lam lot `thieu_lich_su`:
#
#        thieu_lich_su == (60 <= tenure <= 89)      0 o lech, P(y=1) = 0
#
#    Manifest cung khong bat duoc, vi cot do duoc SINH TRONG preprocess chu khong phai
#    cot cua feature store — no di vong qua allowlist. Thu duy nhat chan duoc no la §9,
#    mot quy tac viet bang tieng Viet. Cong nay bien quy tac do thanh phep do.
#
# Ba lop, theo dung thu tu:
#   1. TAI DUNG METADATA CAM  — KHONG dung nhan, KHONG nguong do phu. Mot cot bi cam vi
#      no tai dung lai `tenure`/`user`/`role`, KHONG phai vi vung do tinh co khong co
#      ngay duong. Dat nguoc lai la lay nhan lam tieu chi hop le cua dac trung.
#   2. MUC NGHIEM TRONG        — dung nhan, CHI TREN DEV, va chi de xep uu tien dieu tra.
#   3. QUET MA TRAN CUOI CUNG  — chay tren dau ra cua preprocess, khong phai tren store.
#
# ⚠️ Khong co nguong do phu o lop 1. Nguong 1% ma toi de xuat luc dau se bo sot
#    `ewma_truot_7 == 0`: phu 0,36% nhung tai dung mot nhom tenure voi precision 100%.

VI_TAT = ("== 0", "== dien", "<= p05", ">= p95")


def _support(x: np.ndarray, vi: str, dien: float | None) -> np.ndarray:
    if vi == "== 0":
        return x == 0
    if vi == "== dien":
        return x == dien if dien is not None else np.zeros(len(x), bool)
    if vi == "<= p05":
        return x <= np.nanpercentile(x, 5)
    return x >= np.nanpercentile(x, 95)


def quet_loi_tat_metadata(X: pd.DataFrame, meta: pd.DataFrame,
                          dien: dict[str, float] | None = None,
                          y: np.ndarray | None = None,
                          nguong_f1: float = 0.90,
                          nguong_khoang: float = 0.90) -> pd.DataFrame:
    """Cot nao (qua mot vi tat don gian) TAI DUNG duoc `tenure` / `user` / `role`?

    `X`    ma tran CUOI CUNG dua vao mo hinh (sau preprocess), khong phai feature store.
    `meta` cung so dong, co `tenure` va (neu co) `user`, `role`.
    `y`    tuy chon — CHI de bao muc nghiem trong, khong tham gia quyet dinh hop le.

    Voi `tenure`: lay khoang lien tuc [min, max] cua chinh tap ho tro, roi doi HAI dieu
    cung luc — tap ho tro LAP KIN khoang do (>= nguong) VA khoang do la mot LAT CAT HEP
    cua dai tenure (<= nguong_khoang). Thieu dieu thu hai thi moi vi tat phu gan het so
    dong deu bi gan co mot cach tam thuong.
    Voi `user`/`role`: doi ca ti le tap trung LAN lift so voi ti trong dan so.
    """
    dien = dien or {}
    n = len(X)
    ra = []
    for c in X.columns:
        x = X[c].to_numpy(dtype="float64")
        for vi in VI_TAT:
            s = _support(x, vi, dien.get(c))
            ns = int(s.sum())
            if ns == 0 or ns == n:
                continue
            t = meta["tenure"].to_numpy()
            lo, hi = t[s].min(), t[s].max()
            trong = (t >= lo) & (t <= hi)
            n_khoang = max(int(trong.sum()), 1)
            # ⚠️ Chi "precision cao" thoi thi VO NGHIA: mot vi tat phu 99,8% so dong se
            #    co khoang tenure trai het dai, nen no lap kin khoang do mot cach tam
            #    thuong. Phai doi HAI dieu cung luc: tap ho tro LAP KIN khoang, VA khoang
            #    do la mot LAT CAT HEP cua dai tenure.
            lap_kin = ns / n_khoang
            ty_le_khoang = n_khoang / n
            d = {"cot": c, "vi_tat": vi, "n_ho_tro": ns, "ty_le": ns / n,
                 "tenure_tu": int(lo), "tenure_den": int(hi),
                 "lap_kin_khoang": float(lap_kin), "ty_le_khoang": float(ty_le_khoang)}
            tai_dung_tenure = lap_kin >= nguong_f1 and ty_le_khoang <= nguong_khoang
            tai_dung_dinh_danh = False
            for k in ("user", "role"):
                if k in meta.columns:
                    trong_ho = meta.loc[s, k].value_counts(normalize=True)
                    toan_bo = meta[k].value_counts(normalize=True)
                    ten = trong_ho.index[0]
                    lift = float(trong_ho.iloc[0] / toan_bo.get(ten, 1.0))
                    d[f"lift_mot_{k}"] = lift
                    tai_dung_dinh_danh |= (trong_ho.iloc[0] >= nguong_f1 and lift >= 2.0)
            if y is not None:
                # ⚠️ CHI de xep uu tien dieu tra — khong tham gia quyet dinh hop le
                d["n_duong"] = int(y[s].sum())
                d["ty_le_duong"] = float(y[s].mean())
            d["gan_co"] = bool(tai_dung_tenure or tai_dung_dinh_danh)
            ra.append(d)
    b = pd.DataFrame(ra)
    return b.sort_values(["gan_co", "lap_kin_khoang"], ascending=False).reset_index(drop=True)


def kiem_cat_du_lieu(dung_ham, luoi: pd.DataFrame, ngay_cat,
                     cot_bo_qua: tuple[str, ...] = ()) -> pd.DataFrame:
    """Phep CAT: bo han moi ngay > `ngay_cat` roi dung lai — manh hon phep xao.

    Phep xao giu nguyen phan phoi bien nen mot dac trung dung thong ke toan cuc (vd
    "phan vi cua x trong ca ky") van co the lot. Phep cat thi khong.
    """
    return so_lech_truoc_ngay_cat(
        dung_ham(luoi), dung_ham(luoi[luoi["day"] <= ngay_cat].copy()),
        ngay_cat, cot_bo_qua)
