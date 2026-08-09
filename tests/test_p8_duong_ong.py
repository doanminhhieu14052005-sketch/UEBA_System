"""Test DUONG ONG cua P8 — handler → artefact → schema → hash.

⚠️ ⚠️ VI SAO FILE NAY TON TAI RIENG. `cong_hop_le_on_dinh` co test don vi XANH suot mot
vong lam viec, trong khi ca mot NHANH cua duong ong bien mat: `_duong_ong` khong he doc
`bien_doi_diem`, nen 56 ung vien logic that ra chi sinh 28 diem phan biet — va 174 test
van xanh. Test don vi kiem mot HAM; khong cai gi kiem rang ham do duoc GOI, duoc goi voi
dung tham so, va ket qua cua no di duoc toi artefact.

Bon lop o day, moi lop bit mot khoang trong khac nhau:

  1. `PHEP` (bang dieu phoi)      — moi phep co handler, moi handler goi duoc
  2. schema artefact              — khoa BAT BUOC co mat va dung kieu
  3. xuat xu                      — `hash_dang_ky` · `chuoi_bam_nguyen_ven` ·
                                    `hash_khoa_risk_set` deu duoc ghi
  4. hop dong nen guardrail       — nen la **OOF**, khong phai in-sample

⚠️ Cac test o day KHONG chay mo hinh that (khong GPU, khong nhan). Chung chay handler tren
   du lieu gia / kiem cau truc. Cai gi can GPU thi thuoc GD3–GD6, khong thuoc pytest.
"""

from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))
sys.path.insert(0, str(GOC / "models"))

import ensemble as E                                    # noqa: E402
from ueba import hop_nhat as H                           # noqa: E402


# ═══════════════════════════════════════════ 1. bang dieu phoi
def test_moi_phep_co_handler_goi_duoc():
    """`PHEP` phai la mapping THAT — khong phai mot chuoi `if` ma test doc bang tim chuoi."""
    assert isinstance(E.PHEP, dict) and E.PHEP
    for ten, h in E.PHEP.items():
        assert callable(h), f"`{ten}` khong co handler goi duoc"
        # moi handler nhan dung `(dev, cot, dk)` — sai chu ky thi `--phep all` no giua chung
        assert list(inspect.signature(h).parameters)[:3] == ["dev", "cot", "dk"], ten


def test_THU_TU_phu_kin_PHEP_va_khong_du():
    """Mot phep them vao ma quen dua vao `THU_TU` se KHONG chay o `--phep all`."""
    assert set(E.THU_TU) == set(E.PHEP), (
        f"lech: chi trong THU_TU {set(E.THU_TU) - set(E.PHEP)} · "
        f"chi trong PHEP {set(E.PHEP) - set(E.THU_TU)}")
    assert len(E.THU_TU) == len(set(E.THU_TU)), "THU_TU co phep bi lap"


def test_phep_khong_nhan_la_tap_con_va_dung_loader():
    """`tham_do` phai nam trong nhom khong-nhan, va nhom do phai dung `nap_khong_nhan`."""
    assert E.PHEP_KHONG_NHAN <= set(E.PHEP)
    assert "tham_do" in E.PHEP_KHONG_NHAN
    assert "cheo_ma_tran" not in E.PHEP_KHONG_NHAN, (
        "GD5 la buoc CO nhan — dua no vao nhom khong-nhan thi no khong doc duoc `y_event`")
    ma = inspect.getsource(E)
    assert "nap_khong_nhan" in ma


# ═══════════════════════════════════════════ 2. schema artefact
KHOA_BAT_BUOC = {
    "backtest": ("B", "n_horizon", "horizon"),
    "chinh": ("k_ngan_sach", "chenh_lech_cap", "dat_guardrail"),
    "rui_ro": ("q", "tran_ngay", "dang"),
    "phan_chung": ("k", "oof_ensemble", "nen_guardrail", "tai_van_hanh"),
    "tham_do": ("ung_vien", "fit_runtime"),
    "cheo_ma_tran": ("X1", "guardrail", "ablation"),
}


def test_khoa_bat_buoc_khop_ten_phep():
    assert set(KHOA_BAT_BUOC) == set(E.PHEP), (
        "danh sach khoa bat buoc lech khoi `PHEP` — them phep moi thi phai khai o day")


@pytest.mark.skipif(not E.OUT.exists(), reason="chua co artefact — chay `--phep …` truoc")
def test_artefact_du_khoa_va_co_xuat_xu():
    """Artefact ton tai thi phai DU khoa va KHONG rong. Test da tung bo lot ca mot nhanh."""
    S = json.loads(E.OUT.read_text(encoding="utf-8"))
    for ten in ("hash_dang_ky", "chuoi_bam_nguyen_ven"):
        assert ten in S, f"artefact thieu xuat xu `{ten}`"
    assert "hash_khoa_risk_set" in S, (
        "artefact khong ghi bam cua `khoa_risk_set.parquet` — hai lan chay cung "
        "`hash_dang_ky` van co the doc hai bo khoa khac nhau ma khong gi chi ra")
    # ⚠️ `None` duoc chap nhan cho cac phep chay TRUOC khi truong nay ton tai. Dien bam
    #    cua tep HIEN TAI vao do se la xuat xu bia ra chu khong phai xuat xu do duoc.
    for phep, khoa in KHOA_BAT_BUOC.items():
        if phep not in S:
            continue                       # phep chua chay — khong phai loi cua test nay
        assert S[phep], f"`{phep}` da chay nhung artefact RONG"
        thieu = [k for k in khoa if k not in S[phep]]
        assert not thieu, f"`{phep}` thieu khoa {thieu}"


@pytest.mark.skipif(not E.OUT.exists(), reason="chua co artefact")
def test_nen_guardrail_la_OOF_khong_phai_in_sample():
    """★ So `Metric(F1_OOF) − Metric(Copula_IN-SAMPLE)` la so hai GIAO THUC khac nhau.

    Copula in-sample duoc fit tren chinh nhung user dang cham nen lac quan co he thong;
    ket luan *"ensemble hon copula"* (hay *"khong hon"*) rut tu phep so do khong co gia tri.
    """
    S = json.loads(E.OUT.read_text(encoding="utf-8"))
    pc = S.get("phan_chung")
    if not pc:
        pytest.skip("`--phep phan_chung` chua chay")
    assert pc["nen_guardrail"] == "copula_OOF", pc["nen_guardrail"]
    o = pc["oof_ensemble"]
    assert o.get("cung_fold") and o.get("cung_o")
    assert set(o["metric"]) == {"copula", "vae", "F1"}, (
        "OOF phai tra CA BA doi tuong tren cung fold — mot minh F1 thi khong co nen de so")
    assert "guardrail" in o["metric"]["F1"] and "guardrail" not in o["metric"]["copula"]
    assert "guardrail" not in pc["in_sample"]["F1"], (
        "bang in-sample la CHAN DOAN — dinh guardrail vao no la moi de trich nham")
    assert "tai_van_hanh_in_sample" not in pc, (
        "ten cu goi nham chieu: diem la OOF, cai in-sample la CACH CHON NGUONG")
    assert pc["tai_van_hanh_OOF_toan_cuc_chan_doan"]["nguon"].startswith("diem OOF")
    assert pc["tai_van_hanh"]["nguon"].startswith("backtest_van_hanh"), (
        "tai van hanh phai den tu backtest CUON: top-k tren toan dev chon nguong SAU KHI "
        "da thay diem cua tuong lai, nen con so tai sinh ra tu do la cua mot he thong "
        "khong ton tai duoc")


@pytest.mark.skipif(not E.OUT.exists(), reason="chua co artefact")
def test_ablation_khong_bao_gio_thang_cap():
    """Bon dong ablation la CHAN DOAN. Thieu khoa nay, bang ablation lai thanh mot vong
    tim cau hinh bang nhan — dung dieu R3 cam."""
    S = json.loads(E.OUT.read_text(encoding="utf-8"))
    cm = S.get("cheo_ma_tran")
    if not cm:
        pytest.skip("`--phep cheo_ma_tran` chua chay")
    assert len(cm["ablation"]) == 4, "dang ky §1.3 khoa DUNG bon dong"
    for ten, r in cm["ablation"].items():
        assert r["eligible_for_promotion"] is False, ten
        assert r["ly_do_khong_thang_cap"]
    tot_nhat = max(cm["ablation"].values(), key=lambda r: r["p_at_k"])
    assert cm["X1"] == S["tham_do"]["greedy"]["X1"], (
        f"ung vien chinh bi thay sau khi thay so ablation "
        f"(dong dep nhat: {tot_nhat['candidate_id']})")


# ═══════════════════════════════════════════ 3. mot lan fit cho hai bien the
def test_nhom_duong_ong_dung_chung_mot_lan_fit():
    """★ Dang ky ghi *"`tho` va `khoi_phat` dung chung mot lan fit"*, va `n_cau_hinh_fit = 44`
    duoc tinh TU cam ket do. Neu moi bien the tu fit lay thi con so 44 tren giay sai gap doi
    so voi thuc te — va cai assert cu **dem so ung vien** nen khong bao gio bat duoc."""
    rng = np.random.default_rng(0)
    ngay = pd.date_range("2010-01-04", periods=30, freq="D")
    df = pd.DataFrame([{"user": f"U{i:02d}", "day": d, "tap": "dev"}
                       for i in range(40) for d in ngay])
    cot = ["a", "b", "c"]
    for c in cot:
        df[c] = rng.normal(size=len(df))

    # ⚠️ `iforest` chu khong `copula`: chinh mo hinh NGAU NHIEN moi lam lo ra khac biet
    #    giua "so lat du lieu" va "so loi goi `.fit()`" — voi n_seed = 1 hai so trung nhau
    #    nen mot bo dem sai van xanh.
    nhom = H.NhomDuongOng("iforest", "goc", cot, n_seed=3)
    f_tho = nhom.duong_ong("tho")
    f_kp = nhom.duong_ong("khoi_phat")

    cat = ngay[20]
    fit_df = df[df["day"] <= cat].reset_index(drop=True)
    hist = df[(df["day"] > cat) & (df["day"] <= ngay[25])].reset_index(drop=True)
    probe = df[df["day"] > ngay[25]].reset_index(drop=True)

    d1 = f_tho(fit_df)(hist, probe)
    assert (nhom.n_base_fit_moi, nhom.n_base_dung_lai) == (1, 0)
    # ⚠️ Bo dem tang MO HINH phai dem `.fit()`, khong dem lat du lieu: voi n_seed = 3 thi
    #    mot cache miss goi `.fit()` BA lan. Bo dem cu chi len 1 — dung cung mot benh voi
    #    cai `assert` no sinh ra de thay the.
    assert nhom.n_detector_fit_moi == 3, nhom.bo_dem()
    d2 = f_kp(fit_df)(hist, probe)
    assert nhom.n_base_fit_moi == 1, "bien the thu hai fit lai — dang ky bi vi pham"
    assert (nhom.n_base_dung_lai, nhom.n_detector_fit_tiet_kiem) == (1, 3), nhom.bo_dem()
    nhom.kiem_chia_se(n_bien_the=2)

    # ⚠️ Dung chung fit KHONG duoc lam hai bien the ra cung mot diem — do la dung loi cu
    #    (`_duong_ong` khong doc `bien_doi_diem`) quay lai duoi mot hinh thuc khac.
    assert not np.allclose(d1, d2), (
        "`tho` va `khoi_phat` sinh CUNG mot diem — truc `khoi_phat` khong duoc kiem gi ca")

    # lat fit KHAC noi dung thi phai fit that, khong duoc an nham cache
    fit2 = df[df["day"] <= ngay[18]].reset_index(drop=True)
    f_tho(fit2)
    assert nhom.n_base_fit_moi == 2, "cache tra nham ket qua cua mot lat fit khac"

    # ★★ CUNG `(user, day)`, KHAC gia tri dac trung ⇒ phai la lat KHAC.
    #    `hash_hang` chi bam `user|day` nen dung no lam khoa cache se cho hai bang nay
    #    TRUNG khoa, va cache tra ve mot `base` khop tren DU LIEU KHAC — loi im lang,
    #    khong exception, khong NaN, chi la mot mo hinh sai duoc dung nhu mot mo hinh dung.
    fit3 = fit_df.copy()
    fit3[cot] = rng.normal(size=(len(fit3), len(cot))) * 7 + 3
    assert H.hash_hang(fit3) == H.hash_hang(fit_df), "tien de cua phep kiem nay hong"
    assert H.hash_lat_du_lieu(fit3, cot) != H.hash_lat_du_lieu(fit_df, cot)
    f_tho(fit3)
    assert nhom.n_base_fit_moi == 3, (
        "khoa cache khong bam noi dung dac trung — hai lat khac du lieu bi coi la mot")

    nhom.xoa_cache()
    assert not nhom._cache


def test_tao_duong_ong_ung_vien_van_tuong_duong_nhom():
    """Ham cu la uy quyen mong — hai duong phai cho CUNG diem, neu khong thi mot trong hai
    nhanh dang chay mot phien ban khac va khong ai biet."""
    rng = np.random.default_rng(1)
    ngay = pd.date_range("2010-01-04", periods=24, freq="D")
    df = pd.DataFrame([{"user": f"U{i:02d}", "day": d, "tap": "dev"}
                       for i in range(30) for d in ngay])
    cot = ["a", "b"]
    for c in cot:
        df[c] = rng.normal(size=len(df))
    fit_df = df[df["day"] <= ngay[15]].reset_index(drop=True)
    hist = df[(df["day"] > ngay[15]) & (df["day"] <= ngay[19])].reset_index(drop=True)
    probe = df[df["day"] > ngay[19]].reset_index(drop=True)
    for bd in ("tho", "khoi_phat"):
        a = H.tao_duong_ong_ung_vien("copula", "rank", bd, cot, 1)(fit_df)(hist, probe)
        b = H.NhomDuongOng("copula", "rank", cot, 1).duong_ong(bd)(fit_df)(hist, probe)
        assert np.allclose(a, b), bd
