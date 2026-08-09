"""Bat bien cua §13.4 — kiem ke store da dung (P1-P5).

Khac cac test P1-P5 o cho: chung kiem TUNG NHOM luc vua dung xong, con o day kiem
nhung phat bieu chi dung duoc khi nhin CA STORE — tong so cot, cot chet, cong thuc LOO.

`store_summary.json` la thu duoc trich dan trong tai lieu, nen no phai khop voi store
that. Neu ai do dung lai mot nhom ma quen chay `audit_store.py`, test nay gay.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import store                                 # noqa: E402
from ueba.config import STORE                          # noqa: E402
from ueba.manifest import cot_cua_nhom, manifest       # noqa: E402

SUMMARY = STORE.parent / "store_summary.json"
NHOM = ["g1", "g2", "g3", "g4", "g5"]

pytestmark = pytest.mark.skipif(
    not SUMMARY.exists(),
    reason="chua co store_summary.json — chay `python features/audit_store.py`",
)


@pytest.fixture(scope="module")
def S() -> dict:
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_kiem_ke_khop_manifest(S):
    """Tai lieu §0 va §13.4.1 trich thang tu day — phai khop manifest, khong duoc troi."""
    assert S["kiem_ke"]["theo_nhom"] == {n: len(cot_cua_nhom(n)) for n in NHOM}
    assert S["kiem_ke"]["tong"] == sum(len(cot_cua_nhom(n)) for n in NHOM)
    assert S["kiem_ke"]["tong_manifest"] == len(manifest())


def test_cot_chet_van_dung_chet(S):
    """★ §13.4.3: 4 cot duoi 0,1% do phu, trong do 1 cot hang so tuyet doi.

    §12 phai loai chung TRUOC khi scale — cot hang so lam RobustScaler chia cho 0.
    """
    rs = store.nap(["g3"])           # ca 4 cot chet deu o nhom 3
    for r in S["do_phu"]["cot_chet"]:
        assert r["nhom"] == "g3", "cot chet moi xuat hien ngoai g3 — cap nhat test nay"
        do = float((rs[r["cot"]].fillna(0) != 0).mean())
        assert do == pytest.approx(r["ty_le_khac_0"], abs=1e-12), r["cot"]
        assert do < S["do_phu"]["nguong_chet"]
    assert S["do_phu"]["n_cot_hang_so"] == 1
    assert rs["scale_zero_email_bytes"].nunique() == 1


def test_cong_thuc_loo_dung_1_tren_2n():
    """★ §13.4.4: trung binh |p_LOO - p_non| trong nhom n nguoi = 1/(2n) DUNG BANG.

    Chung minh: Σ thu hang trung binh luon = n(n+1)/2 du co bao nhieu o hoa, nen
    Σ|r - n| = n² - n(n+1)/2 = n(n-1)/2, chia n(n-1) roi trung binh n o -> 1/(2n).

    Kiem tren ca gia tri phan biet lan gia tri hoa het — hai cuc cua bai toan.
    """
    for n in (2, 3, 5, 10, 47):
        for x in (np.arange(n, dtype="float64"), np.zeros(n)):
            df = pd.DataFrame({"g": ["A"] * n, "x": x})
            r = df.groupby("g")["x"].rank(method="average")
            lech = ((r - 1) / (n - 1) - r / n).abs().mean()
            assert lech == pytest.approx(1 / (2 * n), abs=1e-12), (n, x)


def test_loo_khong_phu_thuoc_kenh(S):
    """He qua cua cong thuc: khong can do lai LOO cho tung dac trung o cac phase sau."""
    assert S["leave_one_out"]["cong_thuc"]["giong_nhau_moi_kenh"]
    assert S["leave_one_out"]["cong_thuc"]["lech_toi_da_so_voi_1_tren_2n"] < 1e-12


def test_g3_g4_khong_co_o_nan_nao_trong_risk_set(S):
    """§13.4.7: burn-in 60 ngay dam bao du lich su cho cua so truot — 0 NaN, khong xap xi."""
    for n in ("g3", "g4"):
        assert S["thieu_lich_su"][n]["ty_le_nan_cao_nhat"] == 0.0
        assert S["thieu_lich_su"][n]["n_o_duong_mat"] == 0


def test_o_duong_thieu_chi_o_nhom_khong_co_baseline(S):
    """38 o duong thieu gia tri, TAT CA o g1/g2 — do la "su kien khong xay ra",
    khong phai "chua du lich su". §12 phai phan biet hai loai."""
    mat = {n: S["thieu_lich_su"][n]["n_o_duong_mat"] for n in NHOM}
    assert mat["g3"] == mat["g4"] == mat["g5"] == 0
    assert S["thieu_lich_su"]["hop"]["n_o_duong_thieu"] == 36


def test_du_thua_van_con_do_va_chua_ai_bo(S):
    """§12 noi 'Spearman > 0,95 -> giu mot'. Chua lam — test nay la loi nhac o P6/P7.

    Khi da xu ly, sua test thanh kiem danh sach cap bi loai da duoc ghi lai.
    """
    T = S["du_thua"]
    assert T["nguong"] == 0.95
    assert T["n_cap_vuot_nguong"] == 17, (
        "so cap du thua doi -> phai cap nhat §13.4.6 va chay lai check_doc.py"
    )
    tat_ca = {c for x in T["cap"] for c in (x["a"], x["b"])}
    assert tat_ca <= set(manifest()["ten"])
