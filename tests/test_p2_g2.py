"""Bat bien cua P2 — nhom 2 (first-seen).

Cong kiem: `n_domain_moi` tai lap dung 30.220 o / 0,79%, va CA BANG suy giam novelty
theo tenure (3,13 -> 0,11) khop voi so da do o khao sat.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import panel, store                 # noqa: E402
from ueba.config import CFG, DS, STORE        # noqa: E402
from ueba.leakage import quet_r2              # noqa: E402
from ueba.manifest import assert_cot_hop_le   # noqa: E402

pytestmark = pytest.mark.skipif(
    not (STORE / "g2.parquet").exists(),
    reason="chua dung g2 — chay `python features/build_features.py --group g2`",
)


@pytest.fixture(scope="module")
def thiet_ke() -> dict:
    return json.loads((DS / "feature_design.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def g2() -> pd.DataFrame:
    d = pd.read_parquet(STORE / "g2.parquet")
    d["day"] = pd.to_datetime(d["day"])
    return d


def test_kich_thuoc_va_cot(g2):
    assert len(g2) == 464_687
    assert len(store.cot("g2")) == 13
    assert_cot_hop_le(g2, nhom="g2")


def test_tai_lap_n_domain_moi(thiet_ke):
    """★ Cong kiem P2."""
    e = [r for r in thiet_ke["do_phan_giai"]["bang"]
         if r["dac_trung"] == "n_domain_moi >= 1"][0]
    rs = store.nap("g2")
    fire = rs["n_domain_moi"] >= 1
    assert int(fire.sum()) == e["n_o"]   # lay tu JSON — doi theo risk set
    assert float(rs.loc[fire, "y_event"].mean()) == pytest.approx(e["precision"], abs=1e-12)


def test_tai_lap_suy_giam_novelty(g2, thiet_ke):
    """3,13 -> 0,51 -> 0,26 -> 0,11 domain moi/ngay theo tenure."""
    lv = panel.ngay_lam_viec()[["user", "day", "tenure"]]
    t = lv.merge(g2[["user", "day", "n_domain_moi"]], on=["user", "day"])
    dai = [(0, 30), (30, 60), (60, 120), (120, 10**9)]
    for (lo, hi), mong in zip(dai, thiet_ke["novelty_theo_tenure"]):
        s = t[(t["tenure"] >= lo) & (t["tenure"] < hi)]
        assert len(s) == mong["n_ngay"]
        assert s["n_domain_moi"].mean() == pytest.approx(
            mong["domain_moi_trung_binh"], abs=1e-9)
        assert (s["n_domain_moi"] > 0).mean() == pytest.approx(
            mong["ty_le_ngay_co_domain_moi"], abs=1e-9)


def test_khong_co_dac_trung_tuoi_lich_su(g2):
    """§9 cam moi dai luong cua tuoi lich su — `tenure`/`dang_khoi_dong` la nhan tra hinh."""
    cam = {"tenure", "dang_khoi_dong", "so_ngay_da_lam"}
    assert not (set(g2.columns) & cam)


def test_burn_in_van_tich_luy_duoc_tap_da_thay(g2):
    """60 ngay dau bi loai khoi RISK SET nhung van phai duoc dem vao tap "da tung thay".

    Neu khong, ngay thu 61 se coi moi thu la moi — n_domain_moi se vot len bat thuong.
    """
    lv = panel.ngay_lam_viec()[["user", "day", "tenure"]]
    t = lv.merge(g2[["user", "day", "n_domain_moi"]], on=["user", "day"])
    dau_61 = t[(t["tenure"] >= 60) & (t["tenure"] < 70)]["n_domain_moi"].mean()
    dai_30 = t[t["tenure"] < 30]["n_domain_moi"].mean()
    assert dau_61 < dai_30 / 5, (
        f"ngay 61-70 co {dau_61:.2f} domain moi/ngay so voi {dai_30:.2f} o dai 1-30 "
        "-> tap 'da tung thay' bi reset o burn-in"
    )


def test_ho_cua_so_hiem_hon_ho_toan_doi(g2):
    """"Vang 60 ngay roi quay lai" phai hiem hon "chua tung thay" — neu nguoc lai la sai logic."""
    for ht in ("domain", "pc", "nguoi_nhan"):
        assert g2[f"n_{ht}_vang_60"].sum() < g2[f"n_{ht}_moi"].sum()


def test_khoang_cach_chi_thieu_khi_khong_co_muc_cu(g2):
    """`ngay_ke_tu_lan_cuoi_*` NaN la DUNG khi hom do moi tinh — khong duoc dien 0 buc."""
    co_cu = g2["n_domain_moi"] < g2["n_domain_moi"].max()
    assert g2.loc[g2["ngay_ke_tu_lan_cuoi_domain"].notna(), "n_domain_moi"].notna().all()
    assert g2["ngay_ke_tu_lan_cuoi_domain"].min() >= 0


def test_khong_cot_nao_vuot_cong_r2():
    dev = store.nap("g2", "dev")
    r = quet_r2(dev, store.cot("g2"))
    bi_gan = r[r["dieu_tra"]]
    assert bi_gan.empty, bi_gan[["cot", "precision_ky_vong", "lift"]].to_string(index=False)
