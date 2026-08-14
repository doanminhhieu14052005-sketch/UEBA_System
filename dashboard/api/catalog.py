from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ModelSpec:
    key: str
    name: str
    family: str
    phase: str
    description: str
    signal: str
    p7_result: str | None = None
    p9_result: str | None = None
    p9_scores: str | None = None
    recommendation: str = "Đang theo dõi"


MODEL_SPECS: tuple[ModelSpec, ...] = (
    ModelSpec(
        "iforest", "Isolation Forest", "Cây cô lập", "P7",
        "Cô lập nhanh các user-ngày hiếm bằng độ dài đường đi trong rừng cây ngẫu nhiên.",
        "Tổ hợp giá trị hành vi hiếm", "iforest__goc__c1__day_du.json",
        recommendation="Baseline ổn định",
    ),
    ModelSpec(
        "copula", "Gaussian Copula", "Phụ thuộc đa biến", "P7",
        "Chuẩn hoá CDF từng feature rồi chấm khoảng cách Mahalanobis có shrinkage trong không gian phụ thuộc.",
        "Tổ hợp quan hệ giữa các feature", "copula__goc__c1__ca_nhan.json",
        recommendation="Ứng viên ensemble chính",
    ),
    ModelSpec(
        "ecod", "ECOD", "Đuôi phân phối", "P7",
        "Chấm mức hiếm ở các đuôi phân phối thực nghiệm của từng feature mà không cần siêu tham số.",
        "Lệch đuôi đơn biến", "ecod__goc__c1__day_du.json",
        recommendation="Ứng viên bổ sung tín hiệu",
    ),
    ModelSpec(
        "lof", "Local Outlier Factor (LOF)", "Mật độ cục bộ", "P7",
        "So sánh mật độ lân cận để phát hiện user-ngày thưa hơn cụm hành vi xung quanh.",
        "Mật độ hành vi cục bộ", "lof__goc__c1__day_du.json",
        recommendation="Đối chứng mật độ",
    ),
    ModelSpec(
        "ocsvm", "One-Class SVM", "Biên chuẩn", "P7",
        "Học biên của hành vi bình thường và gắn cờ các điểm nằm ngoài biên đó.",
        "Khoảng cách tới biên bình thường", recommendation="Chờ train",
    ),
    ModelSpec(
        "vae", "Variational Auto-Encoder", "Tái tạo phi tuyến", "P7",
        "Học phân phối hành vi chuẩn; xác suất tái tạo thấp biểu thị một bất thường.",
        "Sai số / xác suất tái tạo", "vae__goc__c1__day_du.json",
        recommendation="Ứng viên mạnh",
    ),
    ModelSpec(
        "dagmm", "DAGMM", "Tái tạo + Mật độ GMM", "P7",
        "Kết hợp autoencoder với Gaussian Mixture Model trên latent space: phát hiện các user-ngày có lỗi tái tạo cao VÀ mật độ thấp trong không gian hành vi nén.",
        "Energy dưới GMM trên latent + lỗi tái tạo", "dagmm__goc__c1__ca_nhan__aggregate.json",
        recommendation="Đang chờ aggregate 5 seed",
    ),
    ModelSpec(
        "lstm_vae", "LSTM-VAE", "Chuỗi thời gian", "P9",
        "Mô hình hoá diễn biến hành vi theo cửa sổ thời gian trước khi chấm điểm tái tạo.",
        "Lệch khỏi chuỗi hành vi gần đây", p9_result="lstm_vae__dev__danh_gia.json",
        p9_scores="lstm_vae__dev.parquet", recommendation="Ứng viên mạnh",
    ),
    ModelSpec(
        "vgae", "Variational Graph Auto-Encoder", "Đồ thị", "P9",
        "Học cấu trúc quan hệ user–thiết bị–domain để nhận ra liên kết bất thường.",
        "Quan hệ đồ thị bất thường", p9_result="vgae__dev__danh_gia.json",
        p9_scores="vgae__dev.parquet", recommendation="Chờ train",
    ),
    ModelSpec(
        "stl", "STL Seasonal-Trend", "Mùa vụ", "P9",
        "Tách xu hướng và mùa vụ; phần dư lớn được xem là tín hiệu bất thường thời gian.",
        "Phần dư mùa vụ", p9_result="stl__dev__danh_gia.json",
        p9_scores="stl__dev.parquet", recommendation="Không đề xuất nếu metric thấp",
    ),
)

MODEL_BY_KEY = {spec.key: spec for spec in MODEL_SPECS}


@dataclass(frozen=True)
class DataSourceSpec:
    """A CERT r4.2 input family consumed by the existing data pipeline."""

    key: str
    name: str
    raw_label: str
    raw_relative: str
    parquet_relative: str
    description: str
    usage: str


# These seven inputs are the sources enumerated by the existing CERT builder
# (`models/build_cert_p9_data.py`) and dataset-selection summary.  They are
# intentionally catalogued here instead of changing that shared research code.
DATA_SOURCE_SPECS: tuple[DataSourceSpec, ...] = (
    DataSourceSpec(
        "logon", "Logon", "logon.csv", "logon.csv", "logon.parquet",
        "Sự kiện đăng nhập và đăng xuất trên máy trạm.",
        "Giờ hoạt động, logon ngoài giờ và máy đăng nhập.",
    ),
    DataSourceSpec(
        "device", "Device", "device.csv", "device.csv", "device.parquet",
        "Kết nối và ngắt thiết bị rời/USB.",
        "Tần suất thiết bị và hoạt động ngoài giờ.",
    ),
    DataSourceSpec(
        "file", "File", "file.csv", "file.csv", "file.parquet",
        "Thao tác tệp và phần mở rộng tệp.",
        "Khối lượng truy cập tệp và kiểu tệp nhạy cảm.",
    ),
    DataSourceSpec(
        "email", "Email", "email.csv", "email.csv", "email.parquet",
        "Gửi/nhận thư, người nhận ngoài tổ chức và tệp đính kèm.",
        "Lưu lượng email, email ngoài tổ chức và attachment.",
    ),
    DataSourceSpec(
        "http", "HTTP", "http.csv", "http.csv", "http",
        "Truy cập web, URL và domain.",
        "Tần suất web, domain và dấu hiệu truy cập mới.",
    ),
    DataSourceSpec(
        "ldap", "LDAP", "LDAP/ (18 tệp)", "LDAP", "ldap.parquet",
        "Ảnh chụp danh tính, vai trò và đơn vị tổ chức theo thời điểm.",
        "Ngữ cảnh người dùng, role và peer group; không phải score hành vi.",
    ),
    DataSourceSpec(
        "psychometric", "Psychometric", "psychometric.csv", "psychometric.csv", "psychometric.parquet",
        "Thuộc tính tâm lý mô phỏng trong bộ CERT.",
        "Ngữ cảnh nghiên cứu; không đại diện cho nguồn production thông thường.",
    ),
)


def p7_result_path(root: Path, spec: ModelSpec) -> Path | None:
    return root / "models" / "ket_qua" / spec.p7_result if spec.p7_result else None


def p9_result_path(root: Path, spec: ModelSpec) -> Path | None:
    return root / "models" / "ket_qua" / "p9" / spec.p9_result if spec.p9_result else None


def p9_score_path(root: Path, spec: ModelSpec) -> Path | None:
    return root / "models" / "ket_qua" / "p9" / spec.p9_scores if spec.p9_scores else None
