"""manifest.py — cuong che quy tac R1 duoi dang ALLOWLIST.

FEATURE-PLAN.md §2: phat bieu "duoc tinh thong ke gop" van qua rong. Vi du
"dem so tu khoa la trong email" nghe nhu thong ke gop nhung co the vo tinh hoc dung
`sabatoge` / `isreal` — van la cua hau.

    Feature builder CHI duoc tao cot da co trong feature_manifest.csv.
    Cot nao khong co trong manifest thi ASSERT FAIL, khong phai canh bao.

Tu duy: khong chi cam "feature xau"; chi cho phep feature da duoc mo ta truoc.
"""

from __future__ import annotations

import functools

import pandas as pd

from .config import MANIFEST_CSV

COT_BAT_BUOC = ["ten", "nhom", "nhanh", "truong_tho_duoc_doc", "phep_bien_doi",
                "giu_danh_tinh", "dung_du_lieu_tuong_lai", "dung_du_lieu_nguoi_khac",
                "huong_bat_thuong"]

NHOM_HOP_LE = {"g1", "g2", "g3", "g4", "g5", "g6", "khoa"}
HUONG_HOP_LE = {"cao", "thap", "hai_phia", "-"}
CO_KHONG = {"co", "khong"}

# §8: ket qua chinh thuc CHI la nhanh chinh (nhom 1-5). Nhanh tham do (nhom 6,
# threat-informed) bao cao BANG RIENG, khong bao gio tron. Truong nay la co che thao tac
# cua quy tac do — thieu no thi viec tach nhanh phai lam bang tay theo `nhom`, de sai.
NHANH_HOP_LE = {"chinh", "tham_do"}


@functools.lru_cache(maxsize=1)
def manifest() -> pd.DataFrame:
    if not MANIFEST_CSV.exists():
        raise FileNotFoundError(
            f"thieu {MANIFEST_CSV} — manifest phai viet TRUOC build_features.py"
        )
    m = pd.read_csv(MANIFEST_CSV)
    thieu = [c for c in COT_BAT_BUOC if c not in m.columns]
    assert not thieu, f"manifest thieu cot bat buoc: {thieu}"
    assert m["ten"].is_unique, (
        f"ten cot bi trung trong manifest: "
        f"{sorted(m.loc[m['ten'].duplicated(), 'ten'])}"
    )
    sai = set(m["nhom"]) - NHOM_HOP_LE
    assert not sai, f"nhom khong hop le: {sai}"
    sai = set(m["huong_bat_thuong"]) - HUONG_HOP_LE
    assert not sai, f"huong khong hop le: {sai}"
    sai = set(m["nhanh"]) - NHANH_HOP_LE
    assert not sai, f"nhanh khong hop le: {sai}"
    xau = m[(m["nhom"] == "g6") & (m["nhanh"] != "tham_do")]
    assert xau.empty, (
        f"nhom 6 phai thuoc nhanh tham do (§8): {list(xau['ten'])}"
    )

    # R1 duoi dang khang dinh may kiem duoc: khong cot nao duoc giu danh tinh
    # hoac dung du lieu tuong lai.
    xau = m[m["giu_danh_tinh"].astype(str).str.lower() == "co"]
    assert xau.empty, f"vi pham R1 — cot giu danh tinh: {list(xau['ten'])}"
    xau = m[m["dung_du_lieu_tuong_lai"].astype(str).str.lower() == "co"]
    assert xau.empty, f"vi pham chong ro ri thoi gian: {list(xau['ten'])}"

    # ⚠️ `dung_du_lieu_nguoi_khac` — them 2026-08-06 sau vong soat ro ri.
    #
    #    KHAC voi hai truong tren: day KHONG phai mot lenh cam. Doc du lieu nguoi khac
    #    CUNG NGAY la hop le khi van hanh — nhom dong cap chinh la co che giam FP chinh.
    #    Van de la truoc day tinh chat do **khong duoc khai bao o dau**, nen no khong
    #    assert duoc va khong kiem ke duoc. Hai cong chong ro ri cu chi hoi ve THOI GIAN
    #    ("co dung ngay > t khong"); khong cai nao hoi ve KHONG GIAN.
    #
    #    ⚠️ Va truong nay KHONG duoc dung lam danh sach mien tru cho phep kiem thoi gian.
    #    Nhom 4 **qua duoc** phep kiem do (xao ngay > t khong doi thong ke peer cua ngay
    #    < t, vi peer gom theo `(role, ngay)`) — mien tru no se lam test hoa rong ma van
    #    xanh. No duoc kiem bang mot phep RIENG: `leakage.kiem_khong_dung_nguoi_khac`,
    #    doi chieu theo CA HAI CHIEU voi khai bao o day.
    sai = set(m["dung_du_lieu_nguoi_khac"].astype(str).str.lower()) - CO_KHONG
    assert not sai, f"dung_du_lieu_nguoi_khac chi nhan co/khong, dang co: {sai}"
    return m


def cot_doc_nguoi_khac() -> tuple[str, ...]:
    """Cot KHAI BAO la co doc du lieu user khac cung ngay (hien tai: 19 cot cua nhom 4)."""
    m = manifest()
    return tuple(m.loc[m["dung_du_lieu_nguoi_khac"].astype(str).str.lower() == "co", "ten"])


def cot_cua_nhom(nhom: str) -> list[str]:
    m = manifest()
    return list(m.loc[m["nhom"] == nhom, "ten"])


def huong(ten: str) -> str:
    """Huong bat thuong DA KHAI BAO TRUOC — cong R2 khong duoc chon huong sau khi thay nhan."""
    m = manifest().set_index("ten")
    assert ten in m.index, f"{ten} khong co trong manifest"
    return str(m.loc[ten, "huong_bat_thuong"])


KHOA = {"user", "day", "tenure", "tap", "y_event", "kich_ban", "la_insider", "role"}


def assert_cot_hop_le(df: pd.DataFrame, nhom: str | None = None) -> None:
    """Moi cot cua df phai nam trong manifest (hoac la cot khoa). FAIL chu khong canh bao."""
    cho_phep = set(manifest()["ten"]) | KHOA
    la = [c for c in df.columns if c not in cho_phep]
    assert not la, (
        f"{len(la)} cot KHONG co trong feature_manifest.csv: {la[:10]}\n"
        "R1 la allowlist — them dong vao manifest truoc, khong sua assert nay."
    )
    if nhom is not None:
        can = set(cot_cua_nhom(nhom))
        thieu = can - set(df.columns)
        assert not thieu, f"nhom {nhom} thieu cot da khai bao trong manifest: {sorted(thieu)}"
