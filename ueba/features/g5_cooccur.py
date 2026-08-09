"""g5_cooccur.py — nhom 5: dong hien da kenh (16 cot).

Nhom nay tra loi mot cau hoi ma nhom 1-4 khong tra loi duoc: *nhieu kenh cung la thuong
mot luc* co phai la mot tin hieu rieng khong — chu khong phai mot kenh nao do la manh.

━━ Ba chot ky thuat, deu tu vong phan bien (FEATURE-PLAN.md §7) ━━

1. ⚠️ `n_events` THO KHONG DUNG DUOC — 86,8% la HTTP:

       n_http 86,8% · n_email 8,0% · n_logon_logon 1,4% · n_file 1,4%
       n_logon_logoff 1,2% · n_device_connect 0,6% · n_device_disconnect 0,6%

   EWMA/slope tren `n_events` tho chi la EWMA/slope cua HTTP, sau khi doi ten. Nen

       n_events_chuan = Σ_kenh (phan vi cua kenh do trong lich su ca nhan)   ∈ [0, 7]

   moi kenh dong gop dung mot don vi, khong kenh nao at kenh nao.

2. ⚠️ `>` CHU KHONG `>=`. Voi kenh hang so, P95 bang dung gia tri co dinh — dung `>=`
   thi MOI ngay binh thuong deu thanh "bat thuong". Ma 7/7 kenh gop thanh `n_events`
   chinh la 7 kenh thoai hoa cua che do 🅑 (IQR ca nhan = 0 o 78-99,7% so o), nen day
   khong phai truong hop hiem — day la truong hop PHO BIEN.

3. ⚠️ XU HUONG TINH TREN CA HAI BASELINE. Cua so truot bi kb2 lam ban y het nhu o §5.2:
   trung binh 13,9/60 ngay trong cua so cua mot ngay duong kb2 lai chinh la ngay tan cong,
   ma kb2 chiem 89,1% o duong. Trong mot cuoc tan cong dai, hanh vi cao tro thanh "binh
   thuong moi" -> phan vi truot tut ve 0,5 va xu huong TAT dung luc can no nhat.
   Baseline neo (tenure 1-60) khong the bi the.

   => moi cot xu huong (ewma ×3, slope ×2, chuoi tang) co DU ca hai ban: `_truot` va `_neo`.
      Hai cot cung ngay (`n_kenh_hoat_dong`, `n_cap_kenh_cung_bat_thuong`) chi dung ban
      truot: chung mo ta HOM NAY chu khong phai xu huong, va o dau nhiem baseline chi lam
      chung KHO kich hoat hon — lech ve phia bo sot, khong ve phia bao gia.

━━ Ranh gioi da tu dat ra (FEATURE-PLAN.md §7.3) ━━

"Dang nhap may cap tren -> cam USB -> gui email hang loat" chinh la mo ta **kich ban 3**
trong `answers/scenarios.txt`. Thiet ke dac trung theo hinh dang kich ban da biet la doc
dap an o tang truu tuong cao hon — dung loi ma R1 sinh ra de chan, chi khac la o tang to
hop thay vi tang chuoi ky tu. Nen nhom 5 chi dem `n_cap_kenh_cung_bat_thuong` (bao nhieu
cap, KHONG quan tam cap nao) va cac dai luong xu huong. To hop theo kien thuc threat di
vao nhanh rieng — nhom 6, bao cao tach.

⚠️ Rang buoc thoi gian: `ewma_*` va `slope_*` chi doc ngay `< t` (dung manifest). Rieng
`so_ngay_lien_tiep_tang` CO tinh hom nay — no la trang thai ma hom nay tham gia, khong
phai baseline de so sanh. Ca hai deu khong cham ngay nao `> t`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from ..config import CFG, NGUON
from ..manifest import assert_cot_hop_le, cot_cua_nhom
from ._chung import KHOA, cua_so_ca_nhan, ngay_lam_viec_tu

# 7 kenh gop thanh n_events — LAY TU SO DO, khong go tay
KENH = list(CFG.design["n_events_thanh_phan"])

# 5 nguon su kien goc; mot nguon co the sinh nhieu kenh (logon/logoff, connect/disconnect)
NGUON_KENH = {
    "logon": ["n_logon_logon", "n_logon_logoff"],
    "device": ["n_device_connect", "n_device_disconnect"],
    "file": ["n_file"],
    "email": ["n_email"],
    "http": ["n_http"],
}

SPAN_EWMA = (7, 14, 30)
SPAN_SLOPE = (7, 30)
MIN_NEO = 30        # vung neo phai co it nhat bao nhieu ngay moi tinh duoc phan vi

assert set(NGUON_KENH) == set(NGUON), "5 nguon lech voi config.NGUON"
assert sorted(c for v in NGUON_KENH.values() for c in v) == sorted(KENH), (
    "7 kenh gop thanh n_events lech voi anh xa nguon -> mot kenh bi bo quen"
)


def _phan_vi_neo(lv: pd.DataFrame, cot: list[str], burn_in: int) -> pd.DataFrame:
    """Phan vi cua hom nay trong VUNG NEO (tenure < burn_in) cua chinh user.

    CUNG dinh nghia thu hang giua voi ban truot (`_chung.cua_so_ca_nhan`) nen hai ban so
    sanh truc tiep duoc: searchsorted "left" cho `<`, "right" cho `<=`, lay trung binh.

    ⚠️ Voi rieng cac hang tenure < burn_in, vung neo chua ca ngay tuong lai cua chinh
    hang do. Nhung hang deu bi che thanh NaN o cuoi ham: chung nam ngoai risk set, va
    de nguyen thi phep kiem xao du lieu tuong lai (P6) se bao dong dung.
    """
    ra = {f"phan_vi_neo_{c}": np.full(len(lv), np.nan) for c in cot}

    for _, g in lv.groupby("user", sort=False):
        loc = g.index.values                        # lv da reset_index -> chi so = vi tri
        neo = g[g["tenure"] < burn_in]
        for c in cot:
            base = np.sort(neo[c].to_numpy(dtype="float64"))
            if len(base) < MIN_NEO:
                continue
            x = g[c].to_numpy(dtype="float64")
            ra[f"phan_vi_neo_{c}"][loc] = (
                np.searchsorted(base, x, side="left")
                + np.searchsorted(base, x, side="right")) / (2 * len(base))

    return pd.DataFrame(ra, index=lv.index)


def _do_doc(y: np.ndarray, n: int) -> np.ndarray:
    """Do doc hoi quy tuyen tinh tren `n` ngay LIEN TRUOC t (khong gom hom nay).

    x co dinh la 0..n-1 nen mau so la hang so; do doc thanh mot bo loc tuyen tinh:

        slope = Σ (i - x̄)·y_i / Σ (i - x̄)²

    Nhan tich vo huong voi sliding_window_view -> khong vong lap, va NaN tu dong lan ra
    (dung: chua du lich su thi khong co do doc).
    """
    i = np.arange(n, dtype="float64")
    w = (i - i.mean()) / ((i - i.mean()) ** 2).sum()

    truoc = np.empty_like(y)
    truoc[0] = np.nan
    truoc[1:] = y[:-1]                      # chi ngay < t

    ra = np.full(len(y), np.nan)
    if len(truoc) >= n:
        ra[n - 1:] = sliding_window_view(truoc, n) @ w
    return ra


def build(luoi: pd.DataFrame) -> pd.DataFrame:
    # TU THAM SO, khong doc lai tu dia — xem _chung.ngay_lam_viec_tu
    lv = ngay_lam_viec_tu(luoi).reset_index(drop=True)
    phu = pd.DataFrame(index=lv.index)

    # ------------------------------------------------ cung ngay, khong can lich su
    phu["n_kenh_hoat_dong"] = sum(
        (lv[ke].sum(axis=1) > 0).astype("int8") for ke in NGUON_KENH.values()
    )

    # --------------------------------------------- phan vi tung kenh, hai baseline
    truot = cua_so_ca_nhan(lv, KENH, CFG.cua_so, can=("phan_vi", "vuot_p95"))
    neo = _phan_vi_neo(lv, KENH, CFG.so_ngay_neo)

    # ngoai risk set thi khong co ban truot -> che ban neo cho khop, hai ban so sanh duoc
    chua_du = truot[[f"phan_vi_{c}" for c in KENH]].isna().any(axis=1)
    neo[chua_du.values] = np.nan

    # ⚠️ min_count: thieu MOT kenh la NaN, khong duoc coi nhu 0 roi cong tiep
    chuan = {
        "truot": truot[[f"phan_vi_{c}" for c in KENH]].sum(axis=1, min_count=len(KENH)),
        "neo": neo[[f"phan_vi_neo_{c}" for c in KENH]].sum(axis=1, min_count=len(KENH)),
    }
    for b, s in chuan.items():
        phu[f"n_events_chuan_{b}"] = s

    # ----------------------------------- so cap kenh cung vuot han P95 ca nhan (>)
    m = truot[[f"vuot_p95_{c}" for c in KENH]].sum(axis=1, min_count=len(KENH))
    phu["n_cap_kenh_cung_bat_thuong"] = m * (m - 1) / 2

    # ------------------------------------------------------- xu huong, ca hai ban
    user = lv["user"].values
    for b, s in chuan.items():
        truoc = s.groupby(user).shift(1)                 # chi ngay < t
        for n in SPAN_EWMA:
            phu[f"ewma_{b}_{n}"] = (
                truoc.groupby(user).ewm(span=n, min_periods=1).mean().droplevel(0)
            )
        for n in SPAN_SLOPE:
            do_doc = np.full(len(s), np.nan)
            for _, g in s.groupby(user, sort=False):
                do_doc[g.index.values] = _do_doc(g.to_numpy(dtype="float64"), n)
            phu[f"slope_{b}_{n}"] = do_doc

        # chuoi ngay tang lien tiep — CO tinh hom nay (trang thai, khong phai baseline)
        tang = s > s.groupby(user).shift(1)
        phu[f"so_ngay_lien_tiep_tang_{b}"] = (
            tang.groupby([user, (~tang).cumsum().values]).cumsum().where(s.notna())
        )

    ghep = pd.concat([lv[KHOA], phu], axis=1)
    out = luoi[KHOA].merge(ghep, on=KHOA, how="left")
    out["n_kenh_hoat_dong"] = out["n_kenh_hoat_dong"].fillna(0).astype("int8")

    assert len(out) == len(luoi), (len(out), len(luoi))
    assert not np.isinf(out.select_dtypes("number").to_numpy(dtype="float64",
                                                             na_value=0.0)).any()
    assert_cot_hop_le(out, nhom="g5")
    return out[KHOA + cot_cua_nhom("g5")]
