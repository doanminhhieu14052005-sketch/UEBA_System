"""models - 8 bo phat hien, 4 ho + DAGMM.

Chon theo LY THUYET tren chinh ma tran nay, khong theo "bon thuat toan co san tu phase 1".
Moi ho tra loi mot cau hoi rieng:

    cdf          ECOD . HBOS . COPULA . IFOREST   tuong tac giua dac trung co mang tin hieu?
    tai_tao      PCA  . VAE  . DAGMM              phi tuyen co mua duoc gi khong?
    khoang_cach  KNN  . LOF                        mat can bang phuong sai 98,4%/1,6% co hai?

`can_rank = True` nghia la mo hinh NHAY voi thang do -> ket qua tren ma tran goc va ma
tran thu hang se khac nhau, va chenh lech do CHINH LA phep do. `can_rank = False` nghia
la mo hinh (gan) bat bien -> chay `--rank` chu yeu de xac nhan bat bien do.
"""

from __future__ import annotations

from .cay import IForest
from .cdf import HBOS, ECOD, CopulaGauss
from .co_ban import BoPhatHien, MaTranThuHang, chuan_bi_rank, thu_hang_giua
from .dagmm import DAGMM
from .khoang_cach import LOF, KNNDistance
from .tai_tao import VAE, PCARecon

# ten -> (factory, mo ta ngan, uoc tinh thoi gian tren 144k x 88)
DANG_KY: dict[str, tuple] = {
    "ecod":    (ECOD,        "CDF thuc nghiem, KHONG sieu tham so", "~1 giay"),
    "hbos":    (HBOS,        "histogram doc lap tung cot (chan doan)", "~1 giay"),
    "copula":  (CopulaGauss, "copula Gauss: normal-score + Mahalanobis", "~10 giay"),
    "iforest": (IForest,     "Isolation Forest 256 cay", "~3 giay"),
    "pca":     (PCARecon,    "sai so tai tao 17 PC (doi chung tuyen tinh)", "~1 giay"),
    "vae":     (VAE,         "VAE latent 16, reconstruction probability (GPU)", "~2-4 phut"),
    "dagmm":   (DAGMM,       "DAGMM latent 4, mixture GMM 4 (GPU/CPU)", "~1 phut"),
    "knn":     (KNNDistance, "khoang cach toi lang gieng thu 20", "~30 giay"),
    "lof":     (LOF,         "Local Outlier Factor k=20", "~1 phut"),
}

DANH_SACH = list(DANG_KY)


def tao(ten: str, **kw) -> BoPhatHien:
    assert ten in DANG_KY, f"khong co mo hinh `{ten}` - co: {DANH_SACH}"
    return DANG_KY[ten][0](**kw)


__all__ = ["DANG_KY", "DANH_SACH", "tao", "BoPhatHien", "MaTranThuHang",
           "chuan_bi_rank", "thu_hang_giua", "DAGMM"]
