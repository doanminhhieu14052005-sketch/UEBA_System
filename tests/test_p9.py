"""Test cua P9 — **phai xanh TRUOC khi mo nhan**.

⚠️ ⚠️ THU TU LA MOT PHAN CUA GIAO THUC. Neu chay test SAU khi mo locked test, mot test do
   se buoc sua code **sau** lan mo duy nhat — va moi con so P9 mat tu cach. Do la ly do
   `dang_ky_p9` bam `source_hashes`: sua code sau khi dang ky => dang ky het hieu luc.

Bon nhom:
  1. `chon_top_n_ngay` — pha hoa la MOT PHAN CUA CHINH SACH, khong duoc doi
  2. `A` doc lap voi `g2` — ba test DUONG, de viec quarantine flake la do KIEM CHUNG
  3. marker mot-lan — exclusive, khong phai check-then-write
  4. metric bam theo top-N/ngay, KHONG roi ve top-k toan cuc
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, phan_chung                              # noqa: E402

RA = GOC / "models" / "ket_qua"


# ════════════════════════════════════════ 1. PHA HOA
def _khung(n_user=6, n_ngay=4):
    u = [f"USR{i:03d}" for i in range(n_user)]
    d = pd.date_range("2011-01-03", periods=n_ngay, freq="D")
    return pd.DataFrame([(x, t) for t in d for x in u], columns=["user", "day"])


def test_chon_top_n_ngay_dong_diem_giu_thu_tu_dong():
    """⚠️ Quy tac lich su: dong diem -> GIU THU TU DONG (`kind='stable'`).

    Day KHONG phai chi tiet cai dat. `A` da duoc do tren development bang quy tac nay;
    doi no (vi du sang alphabet) se lam chinh sach P9 khac chinh sach da thang.
    """
    df = _khung()
    day = df["day"].to_numpy()
    diem = np.zeros(len(df))                       # DONG DIEM TOAN BO
    I = hop_nhat.chon_top_n_ngay(day, diem, 2)
    # moi ngay lay 2 o DAU TIEN theo thu tu dong
    for d in pd.unique(day):
        i = np.flatnonzero(day == d)
        assert set(I[np.isin(I, i)].tolist()) == set(i[:2].tolist())


def test_chon_top_n_ngay_tat_dinh_va_dung_ngan_sach():
    df = _khung(n_user=8, n_ngay=5)
    day = df["day"].to_numpy()
    rng = np.random.default_rng(0)
    diem = rng.integers(0, 3, len(df)).astype(float)     # nhieu o dong diem
    a = hop_nhat.chon_top_n_ngay(day, diem, 3)
    b = hop_nhat.chon_top_n_ngay(day, diem, 3)
    assert np.array_equal(a, b)                          # tat dinh
    assert len(a) == 3 * df["day"].nunique()             # dung ngan sach moi ngay


def test_tran_ngay_suy_tu_o_moi_ngay_khong_phai_so_user():
    """⚠️ `N` phai suy tu NGAN SACH TREN MOT O × so O MOI NGAY.

    Cong thuc `5 * n_user/1000` tinh co ra dung so cho dev (3) va test (2) — nhung do la
    MAY. Test nay dung mot khung ma HAI cong thuc cho HAI ket qua khac nhau.
    """
    # 1 user, 1 ngay, 4.000 o -> "theo user" cho 1; "theo o" cho 4.000*0,008515 ~ 34
    df = pd.DataFrame({"user": ["U"] * 4000,
                       "day": pd.Timestamp("2011-01-03")})
    n = hop_nhat.tran_ngay_cho_tap(df, 5)
    assert n == max(1, round(hop_nhat._ty_le_ngan_sach(5) * 4000 / 1))
    assert n != max(1, round(5 * df["user"].nunique() / 1000))


def test_mot_ham_chon_top_n_duy_nhat():
    """⚠️ Ham nay tung bi chep o BA noi. Hai ban cua mot giao thuc = chac chan lech nhau."""
    import models.bootstrap_10k as m3
    import models.p8v2_B as m2
    import models.tang12_max as m1
    for m in (m1, m2, m3):
        assert m.chon_top_n_ngay is hop_nhat.chon_top_n_ngay


# ════════════════════════════════════════ 2. A DOC LAP VOI g2
def _nhanh_A() -> list[str]:
    return json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))["nhanh"]


def test_A_khong_dung_g2__nhanh():
    """Chinh sach A khai `ca_nhan` = g3+g5 — khong co g2."""
    assert "g2" not in _nhanh_A()


def test_A_khong_dung_g2__khong_giao_cot():
    """Cot cua A giao voi cot cua g2 phai RONG.

    ⚠️ Manh hon test tren: `nhanh` la mot TUYEN BO, con day la kiem tren tap cot THAT.
    """
    from ueba import store
    cot_A = set(phan_chung.cot_cua_nhanh(_nhanh_A()))
    cot_g2 = set(store.cot_cua_nhom("g2"))
    assert cot_A and cot_g2
    assert not (cot_A & cot_g2), sorted(cot_A & cot_g2)


def test_A_khong_dung_g2__doi_g2_khong_doi_diem():
    """⚠️ Test DUONG manh nhat: doi gia tri g2 thi diem cua A KHONG DOI.

    Hai test tren kiem TEN cot; test nay kiem HANH VI. Neu duong ong lo doc g2 o dau do
    (vi du qua mot merge thua), hai test kia van xanh con test nay do.
    """
    from ueba import store
    from ueba.preprocess import TienXuLy

    cot_A = phan_chung.cot_cua_nhanh(_nhanh_A())
    d = store.nap_khong_nhan(_nhanh_A() + ["g2"], "dev").head(3000).copy()
    X0 = TienXuLy.fit(d, cot_A).ap_dung(d).to_numpy(np.float64)

    cot_g2 = [c for c in store.cot_cua_nhom("g2") if c in d.columns]
    assert cot_g2, "khung thu nghiem khong co cot g2 nao — test se vo nghia"
    rng = np.random.default_rng(0)
    for c in cot_g2:
        d[c] = rng.normal(size=len(d))
    X1 = TienXuLy.fit(d, cot_A).ap_dung(d).to_numpy(np.float64)

    assert np.array_equal(np.nan_to_num(X0), np.nan_to_num(X1)), (
        "doi gia tri g2 lam doi ma tran dau vao cua A — A KHONG doc lap voi g2")


# ════════════════════════════════════════ 3. MARKER MOT-LAN
def test_marker_exclusive_khong_phai_check_then_write(tmp_path):
    """⚠️ `open(..., 'x')` phai NEM khi tep da ton tai.

    "Kiem chua ton tai roi ghi" khong du: hai tien trinh co the cung kiem thay "chua co".
    """
    p = tmp_path / "p9_da_mo.json"
    with open(p, "x", encoding="utf-8") as f:
        json.dump({"status": "started"}, f)
    with pytest.raises(FileExistsError):
        with open(p, "x", encoding="utf-8"):
            pass


def test_p9_cham_diem_tu_choi_khi_da_mo(tmp_path, monkeypatch):
    """`p9_cham_diem.py` phai TU CHOI khi marker da ton tai va khong co `--resume`."""
    import models.p9_cham_diem as m
    monkeypatch.setattr(m, "MARKER", tmp_path / "p9_da_mo.json")
    m.MARKER.write_text(json.dumps({"status": "completed", "thoi_diem": "x"}),
                        encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["p9_cham_diem.py"])
    with pytest.raises(SystemExit) as e:
        m.main()
    assert "DA DUOC MO" in str(e.value) or "Thieu" in str(e.value)


def test_p9_cham_diem_khong_co_co_mo_lai():
    """⚠️ Khong duoc cung cap `--mo-lai` nhu mot lua chon thong thuong.

    ⚠️ Kiem CO ARGPARSE THAT, khong kiem chuoi: ban dau test nay bat chinh cau giai thich
    *"KHONG co `--mo-lai`"* trong thong bao loi va do — mot phep kiem bat dung chu thay vi
    dung HANH VI.
    """
    src = (GOC / "models" / "p9_cham_diem.py").read_text(encoding="utf-8")
    assert 'add_argument("--mo-lai"' not in src and "add_argument('--mo-lai'" not in src
    assert 'add_argument("--resume"' in src


# ════════════════════════════════════════ 4. METRIC BAM THEO top-N/ngay
def test_metric_theo_top_n_ngay_khac_top_k_toan_cuc():
    """★ Test end-to-end: dung du lieu ma top-k TOAN CUC va top-N/ngay cho KET QUA KHAC.

    ⚠️ Day la cai bay that: truyen `diem` vao mot ham roi de ham tu lay top-k toan cuc la
    mot phep DOI GIAO THUC AM THAM — con so van ra, chi la cua bai toan khac.
    """
    # ngay 1: diem rat cao; ngay 2: diem thap. Top-k toan cuc se lay HET ngay 1.
    df = pd.DataFrame({
        "user": [f"U{i}" for i in range(4)] * 2,
        "day": [pd.Timestamp("2011-01-03")] * 4 + [pd.Timestamp("2011-01-04")] * 4,
    })
    diem = np.array([0.99, 0.98, 0.97, 0.96, 0.10, 0.09, 0.08, 0.07])
    day = df["day"].to_numpy()

    I_ngay = hop_nhat.chon_top_n_ngay(day, diem, 2)          # 2 moi ngay
    I_toan_cuc = np.sort(np.argsort(-diem, kind="stable")[:4])

    assert not np.array_equal(I_ngay, I_toan_cuc), "du lieu thu nghiem chua tach duoc hai giao thuc"
    assert set(I_ngay.tolist()) == {0, 1, 4, 5}
    assert set(I_toan_cuc.tolist()) == {0, 1, 2, 3}

    # precision tinh TREN TAP CHI SO — hai giao thuc cho hai so khac nhau
    y = np.array([1, 0, 1, 1, 1, 0, 0, 0], dtype=bool)
    assert y[I_ngay].mean() != y[I_toan_cuc].mean()


def test_p9_cham_diem_khong_goi_precision_at_k_cho_ket_qua_chinh():
    """⚠️ `precision_at_k` CHI duoc dung cho benchmark phu k=385."""
    src = (GOC / "models" / "p9_cham_diem.py").read_text(encoding="utf-8")
    n = src.count("precision_at_k(")
    assert n == 1, f"`precision_at_k` xuat hien {n} lan — chi duoc dung cho benchmark phu"
    i = src.index("precision_at_k(")
    assert "benchmark_phu" in src[max(0, i - 600):i], (
        "`precision_at_k` khong nam trong khoi benchmark phu")


# ════════════════════════════════════════ 5. PROVENANCE — nguon KHONG doc nhan
def test_p9_cham_khong_doc_panel_co_nhan():
    """⚠️ ⚠️ Test schema (`khung khong co y_event`) CHUA DU — du an da mac dung loi nay:
    output sach nhung loader VAN doc `panel_full.parquet` chua nhan roi moi `drop`.

    Day kiem NGUON: chay mot tien trinh RIENG, vá `pd.read_parquet` de ghi lai moi duong
    dan da doc, roi khang dinh khong duong nao la panel co nhan.
    """
    ma = r"""
import sys, json, pathlib
sys.path.insert(0, r"{goc}")
import pandas as pd
_doc = []
_goc = pd.read_parquet
def _spy(path, *a, **k):
    _doc.append(str(path))
    return _goc(path, *a, **k)
pd.read_parquet = _spy
from ueba import store
d = store.nap_khong_nhan(["g3", "g5"], "test")
print(json.dumps({{"da_doc": _doc, "cot_nhan": [c for c in d.columns
      if c in ("y_event", "la_insider", "kich_ban", "y_window", "n_malicious")]}}))
""".format(goc=str(GOC))
    r = subprocess.run([sys.executable, "-c", ma], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["cot_nhan"] == [], out["cot_nhan"]
    xau = [p for p in out["da_doc"] if "panel" in p.lower()]
    assert not xau, f"loader khong-nhan da doc panel CO NHAN: {xau}"
