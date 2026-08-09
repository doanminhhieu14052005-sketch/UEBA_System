"""config.py — MOT nguon su that duy nhat cho moi hang so cua phase 2.

Nguyen tac: KHONG hardcode so o day. Moi con so doc tu JSON do probe sinh ra —
cung nguon ma `check_doc.py` dung de canh tai lieu. Nho vay:

    doi hop dong  ->  doi JSON  ->  ma VA tai lieu cung doi

Neu hardcode, ma va tai lieu se troi khoi nhau ma khong ai biet.

Cach dung:
    from ueba.config import CFG
    CFG.burn_in_danh_gia   # 90  <- loc danh gia
    CFG.so_ngay_neo        # 60  <- vung neo tham chieu
    CFG.tran("dev")        # 0.0776...  <- moc phai vuot cua development
    CFG.k("test")          # 385
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

# --------------------------------------------------------------- duong dan
PHASE2 = Path(__file__).resolve().parent.parent
TASKS = PHASE2.parent
DATA = TASKS / "data" / "CERT-r4.2"
PQ = DATA / "parquet"
DS = PHASE2 / "dataset_selection"
FEATURES = PHASE2 / "features"
STORE = FEATURES / "store"
DOCS = PHASE2 / "docs"

PANEL_FULL = PQ / "panel_full.parquet"
LDAP = PQ / "ldap.parquet"
SPLIT_CSV = DS / "split_users.csv"
MANIFEST_CSV = FEATURES / "feature_manifest.csv"

# thu vien dung chung tu giai doan truoc (VAE, unify_score)
ALGORITHMS_COMMON = TASKS.parent / "Algorithms" / "_common"

# --------------------------------------------------- cac kenh hanh vi goc
# 11 cot dem co san trong panel_full.parquet
COUNTS = ["n_logon_logon", "n_logon_logoff", "n_device_connect", "n_device_disconnect",
          "n_file", "n_email", "email_bytes", "n_attachments", "n_email_external",
          "n_http", "n_domain"]

# 5 nguon su kien (dung cho n_kenh_hoat_dong o nhom 5)
NGUON = ["logon", "device", "file", "email", "http"]

# duoi tep — pham tru TONG QUAT, duoc phep (R1); da do: doc 1,68% · exe 1,26%
EXT = ["doc", "pdf", "txt", "jpg", "zip", "exe"]

# khung gio hanh chinh — ngoai khung nay tinh la "ngoai gio"
GIO_BAT_DAU, GIO_KET_THUC = 7, 18


def _doc(p: Path) -> dict:
    if not p.exists():
        raise FileNotFoundError(f"thieu {p} — chay probe tuong ung truoc")
    return json.loads(p.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Config:
    """Doc lai tu JSON moi lan khoi tao — khong cache giua cac phien."""

    @cached_property
    def problem(self) -> dict:
        return _doc(DS / "problem_def.json")

    @cached_property
    def design(self) -> dict:
        return _doc(DS / "feature_design.json")

    # --------------------------------------------------- BON tham so lich su
    # ⚠️ Truoc P6 chi co MOT ten `burn_in` lam hai viec khac han nhau: loc danh gia o
    #    `panel.risk_set` VA vung neo tham chieu o g3/g5. Chung tinh co bang nhau (60)
    #    vi §5.2 THUA HUONG con so chu khong tu chon. Hau qua: doi mot cai la vo tinh
    #    doi cai kia. Da tach han va bo ten cu.
    #
    # ⚠️ `tenure` danh so TU 0 -> `tenure >= 90` nghia la da co du 90 ngay lam viec
    #    truoc do, tuc bat dau cham tu quan sat lam viec THU 91.

    @property
    def burn_in_danh_gia(self) -> int:
        """Tu ngay nao mot dong DU LICH SU de duoc cham diem (90).

        Ly do la CAU TRUC, khong phai vi "mat 0 ngay duong" (do la lap luan dua tren
        nhan, R3 cam): mot dac trung xu huong 30 ngay can 60 ngay dung baseline roi 30
        ngay nua quan sat xu huong. Cham tu ngay 60 thi 30 ngay dau khong tinh duoc, va
        gia tri DIEN VAO tai dung dai tenure 60-89 — do duoc, luat `slope_truot_30 == 0`
        cho precision 98,78% va recall 100%.
        """
        return int(self.problem["chung"]["burn_in_danh_gia"])

    @property
    def so_ngay_neo(self) -> int:
        """Doan hanh vi dau lam CHAN DUNG THAM CHIEU co dinh (60) — §5.2.

        KHONG tang theo `burn_in_danh_gia`: khong co ly do ly thuyet nao bat vung neo
        phai dai them chi vi thoi diem bat dau cham diem lui ve sau.
        """
        return int(self.problem["chung"]["so_ngay_neo"])

    @property
    def cua_so(self) -> int:
        """Cua so truot cho baseline ca nhan, tinh bang ngay lam viec (60)."""
        return int(self.design["iqr_zero"]["cua_so"])

    @property
    def max_ngay_xu_huong(self) -> int:
        """Cua so xu huong dai nhat (30) — `slope_*_30`."""
        return int(self.problem["chung"]["max_ngay_xu_huong"])

    def assert_bat_bien_lich_su(self) -> None:
        """`burn_in_danh_gia >= so_ngay_neo + max_ngay_xu_huong`.

        Vi pham bat bien nay se sinh lai dau van tay tenure: co dong duoc cham diem ma
        dac trung xu huong chua tinh duoc, phai dien, va gia tri dien tai dung lai dai
        tenure do. Goi trong `panel.risk_set` de khong ai doi mot tham so roi quen cai kia.
        """
        assert self.burn_in_danh_gia >= self.so_ngay_neo + self.max_ngay_xu_huong, (
            f"burn_in_danh_gia={self.burn_in_danh_gia} < so_ngay_neo={self.so_ngay_neo}"
            f" + max_ngay_xu_huong={self.max_ngay_xu_huong} — se sinh dau van tay tenure"
        )

    @property
    def min_peer_size(self) -> int:
        """Nhom `role` phai co it nhat bao nhieu nguoi (tru chinh minh) moi dung thuan (5)."""
        return int(self.design["iqr_zero_peer"]["min_peer_size"])

    @property
    def m0(self) -> int:
        """Sieu tham so shrinkage cua nhom 4: `w = n/(n + m0)` (§6.3).

        ⚠️ Khac `min_peer_size`: doi `m0` la doi 12/19 cot cua nhom 4 nen PHAI dung lai
        store; doi `min_peer_size` chi doi cot `nhom_qua_nho`.
        """
        return int(self.design["shrinkage"]["m0"])

    @property
    def n_ngay_lich(self) -> int:
        return int(self.problem["chung"]["n_ngay_lich"])

    # -------------------------------------------------- moc theo TUNG TAP
    # ⚠️ BA con so cho BA viec, khong duoc dung lan nhau:
    #    toan_bo 8,59% chi MO TA · dev 7,76% de CHON · test 10,23% de PHAN
    def _lop(self, tap: str, lop: str = "A") -> dict:
        assert tap in ("toan_bo", "dev", "test"), tap
        return self.problem["lop"][lop][tap]

    def k(self, tap: str = "toan_bo", lop: str = "A") -> int:
        """So ngay duong cua tap — cung la k mac dinh cho precision@k."""
        return int(self._lop(tap, lop)["k"])

    def tran(self, tap: str = "toan_bo", lop: str = "A") -> float:
        """Tran ro ri persona = MOC PHAI VUOT cua chinh tap do."""
        return float(self._lop(tap, lop)["tran_persona"])

    def nen(self, tap: str = "toan_bo", lop: str = "A") -> float:
        return float(self._lop(tap, lop)["ty_le_nen"])

    def n_o(self, tap: str = "toan_bo", lop: str = "A") -> int:
        return int(self._lop(tap, lop)["n_o"])

    @property
    def nguong_r2(self) -> float:
        """Cong dieu tra R2 chay TREN DEVELOPMENT -> dung tran cua dev (7,76%)."""
        return self.tran("dev")

    # ------------------------------------------------------------ lop B
    @property
    def lead_time_B(self) -> int:
        """So ngay HR bao truoc, chot L = 60 (giu 100% ngay duong, nen cao nhat)."""
        tot = max((x for x in self.problem["lop_B_lead_time"] if x["L"] != "oracle"),
                  key=lambda x: x["ty_le_nen"])
        return int(tot["L"])

    # ------------------------------------------------------- ngan sach
    def k_ngan_sach(self, canh_bao_moi_ngay: int, tap: str = "toan_bo") -> int:
        """k tuong ung mot muc ngan sach, DA CHUAN HOA theo dan so cua tap.

        Be nguyen k cua toan to chuc vao test se phong dai 2,5 lan.
        """
        for x in self.problem["ngan_sach"]:
            if x["canh_bao_moi_ngay_toan_bo"] == canh_bao_moi_ngay:
                return int(x["chuan_hoa"][tap]["k"])
        raise KeyError(f"chua do muc ngan sach {canh_bao_moi_ngay} canh bao/ngay")

    @property
    def cac_muc_ngan_sach(self) -> list[int]:
        return [x["canh_bao_moi_ngay_toan_bo"] for x in self.problem["ngan_sach"]]

    # ----------------------------------------------------- danh sach cam
    @property
    def chuoi_cam(self) -> list[str]:
        """CHI dung cho audit ngoai tuyen — khong bao gio vao duong sinh feature."""
        return ["wikileaks.org", "www.refog.com", "keylog", "sabatoge", "isreal"]


CFG = Config()
