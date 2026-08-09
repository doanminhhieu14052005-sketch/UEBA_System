"""danh_gia.py — CONG MO RONG cho P7. Nhung phep do ma `precision@k` khong tra loi duoc.

Ly do ton tai cua tep nay khong phai "bao cao cho day du". No la mot phep do CU THE da bat
duoc mot ket qua sai ngay o lan chay thu dau tien:

    PCA-recon tren ma tran goc:  p@581 = 33,91%  — gap 3,6 lan tran persona dev (9,33%)
                                 p@k' khoi phat  =  0,00%  — bat duoc 0/42 ngay khoi phat
                                 5 user chiem 70/581 canh bao, mot user bi bao 17 ngay

  Neu chi bao cao `precision@k`, PCA se duoc trinh nhu mo hinh tot nhat cua P7. Ma no khong
  dinh vi duoc MOT ngay khoi phat nao — no phat hien "cuoc tan cong dang dien ra", dung
  che do hong ma §13.4.8 da canh bao. Trong SOC that, canh bao sau khi du lieu da ra ngoai
  gan nhu vo gia tri.

Ba phep do o day, moi cai tra loi mot cau khac nhau:

    tap_trung_canh_bao   canh bao don vao vai NGUOI hay trai deu theo NGAY?
                         -> neu don vao nguoi thi mo hinh dang hoc PERSONA (rui ro 75,7%),
                            khong hoc hanh vi. §2 R2 la cong DON BIEN nen no khong bat duoc
                            dieu nay; phai do o tang mo hinh.
    goc_thoi_gian_cuon   huan luyen tren qua khu, cham diem tuong lai — con dung khong?
                         -> split theo USER tra loi "dung duoc cho nguoi chua thay khong";
                            no KHONG tra loi "moi dac trung co that su chi dung qua khu
                            khong". Hai tang, khong thay nhau duoc.
    bang_day_du          gop `metrics.bao_cao_day_du` + p@k' khoi phat + hai cai tren
"""

from __future__ import annotations

import collections

import numpy as np
import pandas as pd

from . import panel
from .config import CFG
from .metrics import bao_cao_day_du, precision_at_k, precision_ngay_khoi_phat


def _top_k(diem: np.ndarray, k: int) -> np.ndarray:
    return np.argsort(-np.asarray(diem, dtype="float64"), kind="stable")[:k]


def tap_trung_canh_bao(df: pd.DataFrame, diem: np.ndarray, k: int) -> dict:
    """Top-k canh bao don vao bao nhieu user / role, va don den muc nao.

    ⚠️ Doc ket qua the nao: `ty_le_user_bi_cham` THAP + `top5_user_chiem` CAO nghia la mo
    hinh dang xep hang NGUOI chu khong xep hang NGAY. Do la chinh xac hinh dang cua ro ri
    persona 75,7% ma toan bo hop dong do luong sinh ra de chan.

    Khong co nguong cung o day: con so nay de DOC va so sanh giua cac mo hinh, khong phai
    de tu dong loai. Dat nguong cung se thanh mot quyet dinh dua tren nhan bi giau di.
    """
    idx = _top_k(diem, k)
    u = df["user"].to_numpy()[idx]
    role = panel.role_tinh()
    r = np.array([role.get(x, "?") for x in u])

    dem_u = collections.Counter(u)
    n_user_tap = df["user"].nunique()
    top5 = sum(sorted(dem_u.values(), reverse=True)[:5])
    dem_r = collections.Counter(r)
    # lift cua role tap trung nhat so voi ti trong dan so cua chinh role do
    r_all = np.array([role.get(x, "?") for x in df["user"].to_numpy()])
    ten_r, n_r = dem_r.most_common(1)[0]
    lift_role = (n_r / k) / max((r_all == ten_r).mean(), 1e-12)

    return {
        "k": int(k),
        "n_user_bi_cham": len(dem_u),
        "n_user_trong_tap": int(n_user_tap),
        "ty_le_user_bi_cham": len(dem_u) / n_user_tap,
        "canh_bao_nhieu_nhat_mot_user": int(max(dem_u.values())),
        "top5_user_chiem": int(top5),
        "top5_user_chiem_ty_le": top5 / k,
        "role_tap_trung_nhat": str(ten_r),
        "role_tap_trung_nhat_n": int(n_r),
        "role_tap_trung_nhat_lift": float(lift_role),
    }


def goc_thoi_gian_cuon(df: pd.DataFrame, X: np.ndarray, tao_mo_hinh,
                       n_goc: int = 4, k: int | None = None) -> dict:
    """Rolling-origin BEN TRONG development: fit tren `day <= t0`, cham tren `t0 < day`.

    ⚠️ Day la tang kiem THU HAI, khong thay the split theo user. Split theo user tra loi
    *"mo hinh dung duoc cho nguoi chua tung thay khong"*; phep nay tra loi *"mo hinh co that
    su chi dung qua khu khong"*. Mot dac trung ro ri thoi gian se qua duoc tang mot va gay
    o tang hai.

    `tao_mo_hinh()` phai tra ve mot `BoPhatHien` MOI moi lan goi — khong duoc dung lai
    instance da fit, neu khong ta do chinh mo hinh cu tren du lieu moi.
    """
    ngay = np.sort(df["day"].unique())
    moc = [ngay[int(len(ngay) * f)] for f in np.linspace(0.5, 0.9, n_goc)]
    ra = []
    bo_qua = []
    for t0 in moc:
        tr = (df["day"] <= t0).to_numpy()
        te = ~tr
        n_duong = int(df.loc[te, "y_event"].sum())
        # ⚠️ Nguong 5 (ban dau) qua long: voi k = 5, `precision@5` chi nhan duoc 0% / 20% /
        #    40% ... — mot bac 20 diem, tuc con so vo nghia. Moc thu tu cua dev roi dung
        #    vao truong hop do (k = 5) va cho 0,00%, keo ca `min` cua bang xuong. Doi 30.
        if te.sum() < 1000 or n_duong < 30:
            bo_qua.append({"moc": str(pd.Timestamp(t0).date()), "n_duong": n_duong})
            continue
        m = tao_mo_hinh().fit(X[tr])
        d = m.diem(X[te])
        sau = df.loc[te]
        kk = int(k or sau["y_event"].sum())
        p = precision_at_k(d, sau["y_event"], kk)
        ra.append({"moc": str(pd.Timestamp(t0).date()), "n_train": int(tr.sum()),
                   "n_test": int(te.sum()), "k": kk,
                   "precision": p.ky_vong, "n_duong": int(sau["y_event"].sum())})
    if not ra:
        return {"goc": [], "bo_qua": bo_qua,
                "ghi_chu": "khong moc nao co du 30 ngay duong o phan sau"}
    v = [x["precision"] for x in ra]
    return {"goc": ra, "bo_qua": bo_qua, "trung_vi": float(np.median(v)),
            "min": float(np.min(v)), "max": float(np.max(v))}


def bang_day_du(df: pd.DataFrame, diem: np.ndarray, k: int | None = None,
                boot: bool = True) -> dict:
    """Gop tat ca: bon tang metric §13.1 + p@k' khoi phat + tap trung canh bao."""
    kk = int(k or CFG.k("dev"))
    ra = bao_cao_day_du(df, diem, kk, boot=boot)
    kp = precision_ngay_khoi_phat(df, diem)
    ra["precision_khoi_phat"] = {
        "k_phay": kp.k, "bi_quan": kp.bi_quan, "ky_vong": kp.ky_vong,
        "lac_quan": kp.lac_quan, "n_dong_hang": kp.n_dong_hang,
    }
    ra["tap_trung_canh_bao"] = tap_trung_canh_bao(df, diem, kk)
    return ra
