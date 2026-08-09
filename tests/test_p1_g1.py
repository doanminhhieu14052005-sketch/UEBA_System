"""Bat bien cua P1 — nhom 1 (dem/tan suat).

Cong kiem: g1 phai TAI LAP dung bang do phan giai da do o buoc 5 khao sat, va khong cot
nao vuot cong R2 tren development.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ueba import store                        # noqa: E402
from ueba.config import CFG, DS, STORE        # noqa: E402
from ueba.leakage import quet_r2              # noqa: E402
from ueba.manifest import assert_cot_hop_le   # noqa: E402

pytestmark = pytest.mark.skipif(
    not (STORE / "g1.parquet").exists(),
    reason="chua dung g1 — chay `python features/build_features.py --group g1`",
)


@pytest.fixture(scope="module")
def g1() -> pd.DataFrame:
    return pd.read_parquet(STORE / "g1.parquet")


@pytest.fixture(scope="module")
def dev() -> pd.DataFrame:
    return store.nap("g1", "dev")


def test_dung_tren_luoi_day_du(g1):
    """Feature store nam tren 464.687 dong, KHONG phai 270.775 — nhom 3 can luoi day du."""
    assert len(g1) == 464_687
    assert g1[["user", "day"]].duplicated().sum() == 0


def test_du_24_cot_va_khong_cot_la(g1):
    assert len(store.cot("g1")) == 24
    assert_cot_hop_le(g1, nhom="g1")


def test_ghep_vao_risk_set_khong_mat_dong():
    for tap in (None, "dev", "test"):
        df = store.nap("g1", tap)
        assert len(df) == CFG.n_o(tap or "toan_bo")


def test_tai_lap_bang_do_phan_giai():
    """★ Cong kiem P1: `ext = doc` 1,68% va `ext = exe` 1,26% — khop tuyet doi voi probe."""
    mong = {r["dac_trung"]: r for r in
            json.loads((DS / "feature_design.json").read_text(encoding="utf-8"))
            ["do_phan_giai"]["bang"]}
    rs = store.nap("g1")
    for ten, cot in [("ext = doc", "n_file_doc"), ("ext = exe", "n_file_exe")]:
        fire = rs[cot] >= 1
        assert int(fire.sum()) == mong[ten]["n_o"]
        assert float(rs.loc[fire, "y_event"].mean()) == pytest.approx(
            mong[ten]["precision"], abs=1e-12)


def test_khong_cot_nao_vuot_cong_r2(dev):
    """Khong cot nao cua g1 duoc vuot nguong R2 — neu vuot phai audit va ghi vao tai lieu."""
    r = quet_r2(dev, store.cot("g1"))
    bi_gan = r[r["dieu_tra"]]
    assert bi_gan.empty, (
        "cot vuot cong R2, phai tra loi 5 cau hoi audit:\n"
        + bi_gan[["cot", "precision_ky_vong", "lift"]].to_string(index=False)
    )


def test_cong_r2_tu_choi_chay_ngoai_dev():
    """R3: moi quyet dinh dua tren nhan chi duoc dung development."""
    te = store.nap("g1", "test")
    with pytest.raises(AssertionError, match="development"):
        quet_r2(te, ["n_file_exe"])


def test_gio_chi_thieu_o_ngay_khong_co_logon(g1):
    """gio_logon_dau NaN la DUNG khi hom do khong co logon — khong duoc dien 0 buc."""
    from ueba import panel
    lv = panel.luoi_day_du()[["user", "day", "n_logon_logon"]]
    m = g1[["user", "day", "gio_logon_dau"]].merge(lv, on=["user", "day"])
    assert m.loc[m["n_logon_logon"] > 0, "gio_logon_dau"].notna().all()
    assert m.loc[m["n_logon_logon"] == 0, "gio_logon_dau"].isna().all()


def test_dem_khong_am_va_khong_vo_cung(g1):
    import numpy as np
    so = g1.select_dtypes("number")
    assert not np.isinf(so.to_numpy(dtype="float64", na_value=0.0)).any()
    dem = [c for c in so.columns if c.startswith("n_") or c == "email_bytes"]
    assert (so[dem] >= 0).all().all()
