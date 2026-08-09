"""cdf.py — ho CDF/phan phoi: ECOD, HBOS, Copula Gauss. Tu cai, khong dung `pyod`.

Vi sao tu cai chu khong lay thu vien: ca ba deu 20-40 dong, va nguyen tac cua du an la
"moi so phai tai lap duoc va doc duoc tung dong". Mot detector hop den lam viec truy nguoc
mot ket qua bat thuong tro nen bat kha thi — ma o de tai nay ket qua bat thuong la chuyen
DA XAY RA nhieu lan (§14).

★ BA MO HINH NAY LA MOT PHEP DO, KHONG PHAI BA UNG VIEN. Chung khac nhau O DUNG MOT DIEM —
gia dinh ve phu thuoc giua cac cot:

    HBOS    cac cot DOC LAP hoan toan          tich mat do bien
    ECOD    cac cot DOC LAP, nhung nhin DUOI   tich xac suat duoi bien
    COPULA  co PHU THUOC, mo hinh bang copula  Mahalanobis tren diem chuan hoa chuan tac

  -> HBOS ~ ECOD ~ COPULA  =>  tuong tac giua cac dac trung KHONG mang tin hieu.
     COPULA tach han  =>  tuong tac CO mang tin hieu, va P8 phai co mo hinh bat duoc no.

⚠️ **Sai lech co chu y so voi ke hoach.** Ke hoach ghi cap chan doan la "HBOS <-> COPOD".
   Khi cai toi doi: **COPOD (Li 2020) va ECOD (Li 2022) gan nhu la MOT thuat toan** — cung
   nhom tac gia, ECOD la ban ke nhiem, ca hai deu lay tich CDF bien roi max theo ba huong.
   Chay ca hai se cho hai duong gan trung nhau va KHONG tra loi duoc cau hoi ve phu thuoc.
   Nen o vi tri "mo hinh co phu thuoc" toi dung **copula Gauss** (diem chuan hoa chuan tac
   + Mahalanobis co shrinkage): no THUC SU uoc luong ma tran tuong quan giua 88 cot.
   Doi ten thanh `copula` chu khong giu ten `copod`, vi goi mot thu la COPOD trong khi cai
   thu khac la sai su that ve phuong phap.

⚠️ **Mot bat bien toi tuyen bo SAI trong ke hoach, da do va sua lai.**
   Ke hoach ghi: *"ECOD(goc) phai cho diem TRUNG KHIT ECOD(rank), vi CDF thuc nghiem chinh
   la thu hang"*. Do duoc: **khong trung khit** (14,46% vs 12,91% tren dev). Ly do cu the:

     - thanh phan DUOI TRAI va DUOI PHAI thi bat bien that: Spearman **0,99995** / **0,99999**
       (chenh nho con lai la do quy uoc hoa — `MaTranThuHang` dung THU HANG GIUA theo §5.1b,
       con `_cdf_trai` dung `P(X <= x)`);
     - nhung thanh phan **theo skew** thi KHONG: Spearman chi **0,777**, vi **16/88** cot
       DOI DAU skew sau khi doi sang thu hang.

   Va ly do 16 cot doi dau moi la dieu dang ghi: phep doi thu hang chi lam PHANG phan phoi
   voi cot LIEN TUC. Ma tran nay co 13 cot nhi phan va nhieu cot dem roi rac — hoa nhieu den
   muc hinh dang bien SONG SOT qua phep doi (phuong sai trung vi sau khi doi la 0,0383 chu
   khong phai 1/12 = 0,0833 nhu phan phoi deu). Cot nao gan nguong doi dau thi lat.

   -> Bat bien duoc khoa trong `tests/test_p7_models.py` la ban DUNG: hai thanh phan duoi
      bat bien voi Spearman >= 0,999, khong phai ca ECOD bang nhau tuyet doi.
"""

from __future__ import annotations

import numpy as np
from scipy import stats
from sklearn.covariance import LedoitWolf

from .co_ban import BoPhatHien

EPS = 1e-12


def _cdf_trai(X: np.ndarray, moc: np.ndarray) -> np.ndarray:
    """P(X <= x) uoc luong bang CDF thuc nghiem cua `moc`, tung cot."""
    ra = np.empty(X.shape, dtype="float64")
    for j in range(X.shape[1]):
        m = np.sort(moc[:, j])
        ra[:, j] = np.searchsorted(m, X[:, j], side="right") / (m.size + 1.0)
    return np.clip(ra, EPS, 1 - EPS)


class ECOD(BoPhatHien):
    """Empirical-CDF Outlier Detection (Li et al. 2022).

    Diem = tong -log xac suat duoi tung chieu, lay huong theo DO LECH (skew) cua chieu do,
    roi lay max cua ba ban (trai / phai / theo skew) — dung theo bai bao.

    ★ KHONG CO SIEU THAM SO. Do khong chi la tien nghi: ngan sach R3 chi cho **3 vong tinh
    chinh** cho ca P7, va moi vong tinh chinh la mot lan nhin vao nhan. Mot mo hinh khong
    can tinh chinh thi khong tieu mot dong nao cua ngan sach do.

    Bat bien voi moi phep bien doi don dieu tung cot -> ca 88 cot dong gop ngang nhau,
    khong dinh benh 98,4%/1,6% cua ho khoang cach (xem `co_ban.MaTranThuHang`).
    """

    ten, ho, can_rank = "ecod", "cdf", False

    def fit(self, X: np.ndarray) -> "ECOD":
        self.moc_ = np.asarray(X, dtype="float64")
        self.skew_ = stats.skew(self.moc_, axis=0, bias=False)
        return self

    def diem(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype="float64")
        d_trai = -np.log(_cdf_trai(X, self.moc_))
        d_phai = -np.log(_cdf_trai(-X, -self.moc_))
        theo_skew = np.where(self.skew_ > 0, d_phai, d_trai)
        return np.maximum.reduce([d_trai.sum(1), d_phai.sum(1), theo_skew.sum(1)])


class HBOS(BoPhatHien):
    """Histogram-Based Outlier Score (Goldstein & Dengel 2012).

    Gia dinh cac cot DOC LAP HOAN TOAN: diem = tong -log(mat do bien). Khong dung de thang
    — dung lam CHAN DOAN (xem dau tep).

    ⚠️ Bin theo TAN SUAT BANG NHAU (quantile) chu khong theo do rong bang nhau: 792/930 user
    lanh co `n_http` HANG SO, nen bin deu se don gan het khoi luong vao mot o va bien mat do
    thanh vo nghia — dung loai loi ma §5.1 sinh ra de tranh.
    """

    ten, ho, can_rank = "hbos", "cdf", False

    def __init__(self, n_bin: int = 50):
        self.n_bin = int(n_bin)

    def sieu_tham_so(self) -> dict:
        return {"n_bin": self.n_bin}

    def fit(self, X: np.ndarray) -> "HBOS":
        X = np.asarray(X, dtype="float64")
        self.canh_, self.mat_do_ = [], []
        for j in range(X.shape[1]):
            v = X[:, j]
            canh = np.unique(np.quantile(v, np.linspace(0, 1, self.n_bin + 1)))
            if canh.size < 2:                       # cot gan nhu hang so
                canh = np.array([v.min() - 1e-9, v.max() + 1e-9])
            dem, _ = np.histogram(v, bins=canh)
            md = dem / (dem.sum() * np.maximum(np.diff(canh), EPS))   # MAT DO, khong phai tan so
            self.canh_.append(canh)
            self.mat_do_.append(md / max(md.max(), EPS))
        return self

    def diem(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype="float64")
        s = np.zeros(len(X))
        for j in range(X.shape[1]):
            canh, md = self.canh_[j], self.mat_do_[j]
            i = np.clip(np.digitize(X[:, j], canh[1:-1]), 0, md.size - 1)
            s += -np.log(md[i] + EPS)
        return s


class CopulaGauss(BoPhatHien):
    """Copula Gauss: diem chuan hoa chuan tac tung cot, roi Mahalanobis.

    Hai buoc, va buoc mot moi la diem quan trong:

      1. Moi cot -> `Phi^-1(CDF thuc nghiem)`. Sau buoc nay moi cot co CUNG phan phoi bien
         (chuan tac), nen phuong sai 98,4%/1,6% BIEN MAT — thong tin con lai giua cac cot
         chi con la CAU TRUC PHU THUOC. Do chinh la dinh nghia cua copula.
      2. Mahalanobis voi hiep phuong sai uoc luong bang **Ledoit-Wolf shrinkage**. Khong
         dung `np.cov` tran: 88 chieu tren du lieu co 17 PC dat 90% phuong sai thi ma tran
         gan suy bien, nghich dao se noi.

    Vi buoc 1 xoa het khac biet thang do, mo hinh nay **bat bien voi ma tran rank** — chay
    `--rank` cho ket qua y het. Do la mot bat bien co the kiem, khong phai mot gia dinh.
    """

    ten, ho, can_rank = "copula", "cdf", False

    def fit(self, X: np.ndarray) -> "CopulaGauss":
        self.moc_ = np.asarray(X, dtype="float64")
        Z = self._chuan_tac(self.moc_)
        self.tam_ = Z.mean(0)
        self.prec_ = np.linalg.pinv(LedoitWolf(assume_centered=False).fit(Z).covariance_)
        return self

    def _chuan_tac(self, X: np.ndarray) -> np.ndarray:
        return stats.norm.ppf(_cdf_trai(np.asarray(X, dtype="float64"), self.moc_))

    def diem(self, X: np.ndarray) -> np.ndarray:
        D = self._chuan_tac(X) - self.tam_
        return np.einsum("ij,jk,ik->i", D, self.prec_, D)   # Mahalanobis binh phuong
