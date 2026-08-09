"""co_ban.py — giao dien chung cho moi bo phat hien, va MA TRAN THU HANG.

Hai thu o day, va thu thu hai moi la ly do tep nay ton tai.

1. `BoPhatHien` — giao dien toi thieu: `fit(X)` roi `diem(X)`. Quy uoc **DIEM CAO = BAT
   THUONG HON** cho MOI mo hinh, khong co ngoai le. sklearn di nguoc quy uoc nay o
   `score_samples` (cang thap cang bat thuong) nen cac lop boc phai doi dau — cho no vao
   mot cho duy nhat de khong ai phai nho.

2. `MaTranThuHang` — ⚠️ day la cau tra loi cho mot van de DA DO DUOC, khong phai mot tuy
   chon cho vui:

       59 cot `rz_*`/dem (robust-z winsorize [-10,10])  ->  98,4% tong phuong sai
       29 cot nhi phan + thu hang [0,1]                 ->   1,6%

   Dong gop cua mot cot vao khoang cach Euclid ti le voi PHUONG SAI cua no. Nen moi mo
   hinh dua tren khoang cach (kNN, LOF, OC-SVM RBF, Mahalanobis) — va ca VAE neu dung loss
   MSE tran — nhin thay 88 cot nhung THUC CHAT chi dung 59. Cot phuong sai THAP NHAT toan
   ma tran la `phan_vi_n_http` (0,00127), ma audit R2 do duoc lift **9,60x** trong noi bo
   insider: tin hieu THAT bi gan trong so ~0,002% cua khoang cach.

   Day KHONG phai loi cua §12 — winsorize [-10,10] da cuu effective dimension tu 2,38 len
   10,83. No la RANG BUOC KHI CHON MO HINH. Cach tra loi la chay MOI mo hinh tren CA HAI
   ma tran roi doc chenh lech, thay vi tranh luan bang loi.

   ⚠️ Va no KHONG duoc sua `features/tien_xu_ly.json` — artefact do da dong bang o P6.
   `MaTranThuHang` la mot artefact RIENG, fit rieng, ghi rieng.

⚠️ ⚠️ KET QUA SO BO DA LAT NGUOC KY VONG CUA CHINH TOI — doc truoc khi dien giai.
   Do tren dev (nguong 9,33%): doi sang thu hang lam MOI mo hinh TE DI, khong phai tot len.

       pca     33,91% -> 12,56%      ecod  14,46% -> 12,91%
       hbos     6,02% ->  3,96%      knn   12,39% -> 10,84%

   Va gia thuyet thay the dau tien cua toi ("cot phuong sai lon chinh la cot nhieu tin hieu,
   nen can bang lai lam loang tin hieu") cung SAI: Spearman giua phuong sai cot va p@581
   rieng cua cot do la **-0,05**, tuc khong lien quan. `n_events_chuan_truot` co phuong sai
   lon nhat nhung p@581 rieng chi 6,88%; `troi_dat_n_attachments` phuong sai thu ba, p@581
   chi 0,52%.

   Gia thuyet con lai (CHUA kiem duoc, phai ghi la gia thuyet): phep doi thu hang xoa
   thong tin DO LON cua duoi. Voi phat hien bat thuong, "lech 3 lan IQR" khac han "lech 10
   lan IQR", ma thu hang nen ca hai ve gan 1,0. HBOS ro nhat: bin theo tan suat bang nhau
   tren du lieu da thanh (gan) deu thi moi bin co mat do nhu nhau -> gan het tin hieu.

   -> Ket luan van hanh: `--rank` GIU LAI trong bo cong cu vi no la mot phep DO da tra loi
      duoc mot cau hoi that, nhung nhanh CHINH la ma tran GOC. Khong duoc bo `--rank` di roi
      im lang, vi khi do bao cao se mat mot ket qua am co gia tri.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import FEATURES

OUT_RANK = FEATURES / "ma_tran_thu_hang.json"


class BoPhatHien:
    """Giao dien toi thieu. DIEM CAO = BAT THUONG HON, khong ngoai le."""

    ten: str = "?"
    ho: str = "?"          # cdf_cay | tai_tao | khoang_cach
    can_rank: bool = False  # True neu mo hinh NHAY voi thang do (de `--list` noi ro)

    def fit(self, X: np.ndarray) -> "BoPhatHien":
        raise NotImplementedError

    def diem(self, X: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def sieu_tham_so(self) -> dict:
        """Ghi vao JSON ket qua de tai lap duoc."""
        return {}

    def fit_diem(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).diem(X)


def thu_hang_giua(x: np.ndarray, moc: np.ndarray | None = None) -> np.ndarray:
    """Thu hang GIUA cua `x` trong `moc` (mac dinh: trong chinh no), tra ve [0, 1].

    ⚠️ Dung DUNG quy uoc cua §5.1b va cua nhom 4 (`rank(method="average")`):

        [(W < x).mean() + (W <= x).mean()] / 2

    Ban `(W <= x).mean()` KHONG duoc dung: voi kenh hang so no kich tran 1,00 moi ngay —
    do la loi da mac o v3, `phan_vi_n_http` bang 1,00 o 99,2% o. Thu hang giua cho kenh
    hang so dung 0,50.
    """
    m = x if moc is None else moc
    m = np.sort(m[~np.isnan(m)])
    if m.size == 0:
        return np.full(x.shape, 0.5)
    lo = np.searchsorted(m, x, side="left")
    hi = np.searchsorted(m, x, side="right")
    return (lo + hi) / (2.0 * m.size)


def dau_van_tay(diem: np.ndarray, n_chu: int = 12) -> str:
    """★ Van tay cua MOT VECTOR DIEM — de "hai lan chay ra hai so" tu to cao nguyen nhan.

    ⚠️ Ly do ton tai (vong soat 2026-08-06). `MODEL-PLAN` §6.4 tung ghi rang moc rolling
    dau cho **19,45 / 20,06 / 20,36%** qua ba lan chay va goi do la *"bien dong khong tai
    lap duoc"*, xep thanh viec chan P9. Do lai thi ba con so la **ba cach dung ma tran**
    khac nhau (44 / 43 / 42 cot), khong phai mot phep chay ba lan:

        nghiem ngat, refit tien xu ly tai moc      44 cot  ->  19,45%   (64/329)
        fit 88 cot roi loc                         43 cot  ->  20,36%   (67/329)
        nghiem ngat nhung KHONG refit tien xu ly   42 cot  ->  27,05%   (89/329)

    Ban nghiem ngat tai lap **bit-chinh-xac 7/7 lan** — ke ca sau khi da chay `xao_ngay`
    200 hoan vi, `user_oof` 5 fold, va nap torch + chay VAE tren GPU trong cung tien trinh.

    Bai hoc khong phai "phai dieu tra ky hon" ma la: neu moi JSON ket qua deu mang
    `diem_md5` + `n_cot`, thi hai con so khac nhau lo ra la hai ma tran khac nhau NGAY LAP
    TUC. Mot vong dieu tra doi lay 12 ky tu.

    Chuan hoa ve `float64` C-contiguous truoc khi bam: cung gia tri ma khac dtype hay khac
    bo cuc bo nho thi khong duoc ra hai van tay.
    """
    import hashlib

    a = np.ascontiguousarray(np.asarray(diem, dtype="float64"))
    return hashlib.md5(a.tobytes()).hexdigest()[:n_chu]


def dau_van_tay_cot(cot, n_chu: int = 8) -> str:
    """Van tay cua DANH SACH COT — di kem `dau_van_tay` de tra loi cau hoi thu hai.

    `diem_md5` khac nhau moi noi "hai lan chay ra hai ket qua"; `cot_md5` noi **tai sao**:
    hai duong ong dung hai ma tran khac nhau. Giu nguyen THU TU vi thu tu cot cung la mot
    phan cua ma tran.
    """
    import hashlib

    return hashlib.md5(",".join(map(str, cot)).encode()).hexdigest()[:n_chu]


@dataclass
class MaTranThuHang:
    """Bien MOI cot thanh thu hang giua trong [0,1]. Fit tren dev, dong bang.

    Sau phep bien doi nay moi cot co phuong sai <= 1/12 va cung do lon — tuc 88 cot dong
    gop NGANG NHAU vao khoang cach. Do chinh la bien so ta muon do.
    """

    cot: list[str] = field(default_factory=list)
    moc: dict[str, list[float]] = field(default_factory=dict)   # gia tri dev da sort
    n_fit: int = 0

    @classmethod
    def fit(cls, dev: pd.DataFrame) -> "MaTranThuHang":
        """⚠️ CHI fit tren development — cung quy tac R3 nhu `TienXuLy.fit`."""
        s = cls(cot=list(dev.columns), n_fit=len(dev))
        for c in dev.columns:
            v = dev[c].to_numpy(dtype="float64")
            v = np.sort(v[~np.isnan(v)])
            # nen moc: voi cot roi rac (nhi phan, dem nho) luu het la phi pham
            s.moc[c] = np.unique(v).tolist() if np.unique(v).size <= 512 else \
                np.quantile(v, np.linspace(0, 1, 1024)).tolist()
        return s

    def ap_dung(self, X: pd.DataFrame) -> pd.DataFrame:
        assert list(X.columns) == self.cot, "thu tu cot lech so voi ban da fit"
        ra = {}
        for c in self.cot:
            ra[c] = thu_hang_giua(X[c].to_numpy(dtype="float64"),
                                  np.asarray(self.moc[c], dtype="float64"))
        return pd.DataFrame(ra, index=X.index)

    def ghi(self, p: Path = OUT_RANK) -> Path:
        p.write_text(json.dumps(self.__dict__, ensure_ascii=False), encoding="utf-8")
        return p

    @classmethod
    def doc(cls, p: Path = OUT_RANK) -> "MaTranThuHang":
        assert p.exists(), f"thieu {p} — chay `python models/train.py --chuan-bi`"
        return cls(**json.loads(p.read_text(encoding="utf-8")))


def chuan_bi_rank(dev: pd.DataFrame) -> MaTranThuHang:
    s = MaTranThuHang.fit(dev)
    s.ghi()
    return s
