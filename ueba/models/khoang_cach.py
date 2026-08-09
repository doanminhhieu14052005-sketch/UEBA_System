"""khoang_cach.py — kNN-distance va LOF. Ho nay ton tai de KIEM MOT GIA THUYET.

Gia thuyet (do duoc, xem `co_ban.MaTranThuHang`): 59 cot chiem 98,4% phuong sai, nen moi
mo hinh dua tren khoang cach Euclid thuc chat chi dung 59/88 cot — bo qua ca ho
`chua_tung_thay_*`, co `khong_co_su_kien`, va `phan_vi_n_http` (cot phuong sai thap nhat,
nhung audit R2 do duoc lift 9,60x trong noi bo insider).

Neu gia thuyet dung thi `--rank` phai lam hai mo hinh nay TOT LEN RO RET. Neu no khong doi
gi thi gia thuyet sai va ta phai noi thang dieu do. Day la ly do chung o trong danh sach,
khong phai vi "cho du bo bon thuat toan cu".

Hai dieu da KIEM va BAC BO truoc khi viet tep nay:
  1. "Hanh vi nen tat dinh -> nhieu dong trung lap -> k-distance = 0 -> LOF vo"
     -> **0/144.416** dong trung lap, ke ca khi chi nhin 59 cot scaled. Cac cot rz/percentile
        lien tuc lam moi dong phan biet. Ca hai chay duoc.
  2. "LOF/kNN qua dat tren 144k dong"
     -> LOF tren 20.000 dong mat **0,5 s**; kNN k=20 tren toan bo mat **23 s**.

⚠️ `LocalOutlierFactor` phai dat `novelty=False` va dung `fit_predict` roi doc
   `negative_outlier_factor_`: o che do novelty no TU LOAI diem khoi hang xom cua chinh no,
   nhung ta muon cham diem chinh tap da fit (transductive), dung nhu bai bao goc.
"""

from __future__ import annotations

import numpy as np
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors

from .co_ban import BoPhatHien


class KNNDistance(BoPhatHien):
    """Diem = khoang cach toi lang gieng thu k. Don gian, mot sieu tham so.

    Trong ADBench, kNN-distance thuong xep tren ca LOF tren du lieu bang — vi gia dinh cua
    no yeu hon: chi can "bat thuong thi xa moi nguoi", khong can "mat do cuc bo".
    """

    ten, ho, can_rank = "knn", "khoang_cach", True

    def __init__(self, k: int = 20):
        self.k = int(k)

    def sieu_tham_so(self) -> dict:
        return {"k": self.k}

    def fit(self, X: np.ndarray) -> "KNNDistance":
        self.m_ = NearestNeighbors(n_neighbors=self.k + 1, n_jobs=-1).fit(X)
        self.X_ = np.asarray(X, dtype="float64")
        return self

    def diem(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype="float64")
        d, _ = self.m_.kneighbors(X)
        # neu cham chinh tap da fit thi cot 0 la chinh no (khoang cach 0) -> bo di
        cung_tap = X.shape == self.X_.shape and np.array_equal(X, self.X_)
        return d[:, -1] if cung_tap else d[:, self.k - 1]


class LOF(BoPhatHien):
    """Local Outlier Factor. Gia dinh MAT DO CUC BO — gia dinh manh nhat trong ca 8 mo hinh.

    ⚠️ Ky vong ly thuyet: yeu tren dataset nay. Mat do cuc bo can "hang xom cua toi dac hon
    toi" moi co nghia, ma 792/930 user lanh co hanh vi hang so nen cac cum lanh cuc ky dac
    va deu — LOF se coi gan nhu moi thu la binh thuong. Ta van chay de co SO chu khong chi
    co lap luan.
    """

    ten, ho, can_rank = "lof", "khoang_cach", True

    def __init__(self, k: int = 20):
        self.k = int(k)

    def sieu_tham_so(self) -> dict:
        return {"n_neighbors": self.k}

    def fit(self, X: np.ndarray) -> "LOF":
        self.X_ = np.asarray(X, dtype="float64")
        self.m_ = LocalOutlierFactor(n_neighbors=self.k, n_jobs=-1, novelty=False)
        self.m_.fit_predict(self.X_)
        return self

    def diem(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype="float64")
        assert X.shape == self.X_.shape and np.array_equal(X, self.X_), (
            "LOF o che do transductive chi cham duoc CHINH tap da fit — muon cham tap khac "
            "thi phai fit lai voi novelty=True, va do la mot mo hinh KHAC"
        )
        return -self.m_.negative_outlier_factor_
