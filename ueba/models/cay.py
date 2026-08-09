"""cay.py — Isolation Forest. Boc sklearn, doi dau de theo quy uoc "cao = bat thuong".

IForest o day khong phai "giu lai cho giong phase 1" — no co ly do ly thuyet rieng:

  - Cat theo TRUC (axis-parallel), moi lan cat chi nhin MOT cot. Nen no khong bi benh
    98,4%/1,6% cua ho khoang cach: mot cot phuong sai nho van co co hoi duoc chon lam truc
    cat y het cot phuong sai lon.
  - Trong ADBench (Han et al. 2022, 30 dataset bang) IForest la baseline ben nhat — khong
    thang tuyet doi nhung hiem khi tham hai. Voi mot bai toan chua ai chay bao gio, do la
    thu ta can o vi tri doi chung.

⚠️ Nhung IForest **khong** bat bien hoan toan voi phep bien doi don dieu: diem cat duoc lay
   NGAU NHIEN DEU tren khoang [min, max] cua cot, nen doi sang thu hang se doi phan phoi
   cua cac lat cat. Do la ly do no VAN duoc chay tren ca hai ma tran thay vi bi coi la
   "bat bien nen khoi chay".
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from .co_ban import BoPhatHien


class IForest(BoPhatHien):
    ten, ho, can_rank = "iforest", "cdf", False

    def __init__(self, n_cay: int = 256, max_mau: int = 256, seed: int = 20260805):
        self.n_cay, self.max_mau, self.seed = int(n_cay), int(max_mau), int(seed)

    def sieu_tham_so(self) -> dict:
        return {"n_estimators": self.n_cay, "max_samples": self.max_mau, "seed": self.seed}

    def fit(self, X: np.ndarray) -> "IForest":
        self.m_ = IsolationForest(
            n_estimators=self.n_cay, max_samples=self.max_mau,
            random_state=self.seed, n_jobs=-1,
        ).fit(X)
        return self

    def diem(self, X: np.ndarray) -> np.ndarray:
        # ⚠️ sklearn: score_samples CANG THAP CANG BAT THUONG -> doi dau cho dung quy uoc
        return -self.m_.score_samples(X)
