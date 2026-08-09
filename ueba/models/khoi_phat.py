"""khoi_phat.py — bien diem tho thanh diem HUONG NGAY KHOI PHAT.

Van de da do duoc (§13.4.8): kb2 chiem **89,1%** o duong va keo **45-59** ngay, nen bat ky
diem nao cham theo muc do bat thuong deu cao SUOT cuoc tan cong chu khong rieng ngay dau.
Ca **10** cot `ewma_*`/`slope_*` bat duoc **0/42** ngay khoi phat tren dev, trong khi cot
manh nhat theo R2 (`lech_mode_n_http`) cung bat **0/42**.

    diem_khoi_phat[u,t] = diem[u,t] - trung_vi(diem[u, t-W .. t-1])

Day khong phai mot mo hinh moi — no la mot phep bien doi tren diem, nen re va ap duoc cho
CA 8 mo hinh.

⚠️ ⚠️ RUI RO DA DU DOAN, DA XAY RA, VA DA SUA — doc ky truoc khi doi cach dien.

   Ngay risk-set DAU TIEN cua moi user khong co cua so qua khu -> phai dien mot gia tri.
   Ban dau toi dien HANG SO 0,0 ("chua co bang chung ve mot buoc nhay"). Cong metadata bat
   duoc ngay o luot chay dau:

       diem_khoi_phat == 0   ->   tenure == 90     584/584 o,  lap kin khoang = 1,00

   Tuc dung lop loi §13.4.10: mot gia tri DIEN VAO tai dung lai mot lat cat tenure, y het
   `slope_truot_30 == 0` tai dung dai 60-89 truoc day. Va no la 584 o = dung MOT o moi user.

   ✅ Cach sua KHONG phai noi nguong cong, ma la bo HANG SO di:

       khong co lich su ca nhan  ->  diem - TRUNG VI DEV cua chinh diem do

   Gia tri nay BIEN THIEN theo tung hang nen no khong con dinh danh duoc tenure. Va no co
   nghia van hanh that: ngay dau chua co chan dung ca nhan thi so voi DAN SO, dung nhu mot
   he thong cold-start phai lam. Trung vi duoc fit tren dev va dong bang cung ket qua, de
   khi ap len locked test o P9 khong phai uoc luong lai (R3).

   `kiem_lo_tenure()` VAN chay moi luot trong `train.py`. Neu no gan co lan nua thi bo bien
   the khoi phat va chi bao cao `p@k'` tren diem tho — KHONG duoc noi nguong cho qua.

⚠️ ⚠️ GUARD R3 — them sau vong soat ro ri 2026-08-06.

   Truoc do `nen_dan_so=None` lam ham TU tinh trung vi tren CHINH tap dang cham. Tren dev
   thi vo hai, nhung o P9 no se uoc luong lai mot transform TREN LOCKED TEST — dung dieu
   §12 cam ("moi transform chi fit tren development"). Loi hong that su khong phai dong
   `np.median` ma la chuyen no chi duoc chan bang mot loi hua trong docstring: khong co
   artefact dong bang de truyen vao, va khong co assert nao bat neu quen truyen.

   Gio: `nen_dan_so=None` chi hop le khi `df` toan `tap == "dev"`. Moi tap khac PHAI truyen
   gia tri da dong bang (`train.py` ghi no vao khoa `nen_dan_so_khoi_phat` cua tung JSON
   ket qua). Suy tap tu chinh `df` chu khong tu mot tham so rieng — tham so thi quen duoc.

Tai dung `_chung.truot_trong_user` chu khong tu viet lai `groupby().rolling().shift()`: ham
do da xu ly bug `shift` tran qua ranh gioi user (995 o sai, §14 vong 2 diem 10).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import CFG
from ..features._chung import truot_trong_user

def nen_dan_so_tu_dev(df: pd.DataFrame, diem: np.ndarray) -> float:
    """Uoc luong nen dan so — CHI tren development, roi DONG BANG (§12, R3).

    Tach thanh ham rieng de gia tri nay co mot cho duy nhat de sinh ra va mot cho duy nhat
    de ghi lai. `train.py` goi ham nay roi ghi ket qua vao JSON; P9 doc lai tu do.
    """
    _assert_la_dev(df, "uoc luong `nen_dan_so`")
    return float(np.median(np.asarray(diem, dtype="float64")))


def _assert_la_dev(df: pd.DataFrame, viec: str) -> None:
    if "tap" not in df.columns:
        return                                  # bang tong hop khong mang cot `tap`
    tap = set(pd.unique(df["tap"].dropna()))
    assert tap <= {"dev"}, (
        f"{viec} chi duoc lam tren development — dang co tap {sorted(tap)}. "
        "Voi tap khac phai TRUYEN `nen_dan_so` da dong bang tu dev (§12, quy tac R3)."
    )


def diem_khoi_phat(df: pd.DataFrame, diem: np.ndarray, cua_so: int | None = None,
                   nen_dan_so: float | None = None) -> np.ndarray:
    """`diem` cham theo hang cua `df` (phai co `user`, `day`). Tra ve cung do dai.

    `cua_so` mac dinh = `max_ngay_xu_huong` (30) — cung hang so voi dai luong xu huong dai
    nhat cua nhom 5, de hai thu noi ve cung mot khoang thoi gian.

    `nen_dan_so`: gia tri thay the khi CHUA co lich su ca nhan (ngay risk-set dau tien cua
    user). ⚠️ KHONG duoc thay bang mot hang so — xem canh bao o dau tep.

    ⚠️ De `None` = tu uoc luong tren `df`, va dieu do CHI hop le khi `df` toan `tap == dev`
    (assert o duoi). Voi locked test phai truyen gia tri da dong bang tu dev.
    """
    W = int(cua_so or CFG.max_ngay_xu_huong)
    diem = np.asarray(diem, dtype="float64")
    if nen_dan_so is None:
        _assert_la_dev(df, "uoc luong `nen_dan_so`")
        nen0 = float(np.median(diem))
    else:
        nen0 = float(nen_dan_so)
    t = pd.DataFrame({"user": df["user"].to_numpy(), "day": df["day"].to_numpy(),
                      "diem": diem, "_vt": np.arange(len(df))})   # vi tri hang GOC
    t = t.sort_values(["user", "day"], kind="mergesort")
    s = pd.Series(t["diem"].to_numpy(),
                  index=pd.MultiIndex.from_arrays([t["user"], t["day"]]))
    nen = truot_trong_user(s, W, 1, 0.50).to_numpy()
    # chua co lich su ca nhan -> so voi DAN SO, khong dien hang so (§13.4.10)
    nen = np.where(np.isnan(nen), nen0, nen)
    out = np.empty(len(df), dtype="float64")
    out[t["_vt"].to_numpy()] = t["diem"].to_numpy() - nen
    return out


def kiem_lo_tenure(df: pd.DataFrame, diem_kp: np.ndarray) -> pd.DataFrame:
    """★ Cong bat buoc: `diem_khoi_phat` co tai dung lai mot lat cat `tenure` khong?

    Tai dung dung cong da cai o P6 (`leakage.quet_loi_tat_metadata`) — lop 1 cua no KHONG
    dung nhan va KHONG co nguong do phu, dung nhu §13.4.10 chot. Tra ve cac muc bi gan co;
    rong = sach.
    """
    from ..leakage import quet_loi_tat_metadata
    from .. import panel

    meta = df[["user", "day", "tenure"]].reset_index(drop=True).copy()
    meta["role"] = meta["user"].map(panel.role_tinh())
    X = pd.DataFrame({"diem_khoi_phat": np.asarray(diem_kp, dtype="float64")})
    b = quet_loi_tat_metadata(X, meta)
    return b[(b["lap_kin_khoang"] >= 0.90) & (b["ty_le_khoang"] <= 0.90)]
