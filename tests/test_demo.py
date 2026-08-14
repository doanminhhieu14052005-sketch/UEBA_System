"""Test cua tang demo — thu se duoc CHIEU LEN MAN HINH truoc mentor.

Bon nhom:
  1. phan ra Mahalanobis CONG DUNG score, va giai thich DUNG dai luong da luu
  2. thu tu bat buoc: cham xong TRUOC, doc nhan SAU
  3. ten cot lay tu ma tran DA TIEN XU LY, khong tu `cot_cua_nhanh`
  4. tat dinh: chay lai cho JSON giong het
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

RA = GOC / "models" / "ket_qua"
BUNDLE = GOC / "artefacts" / "policy_A"
TRACE = GOC / "demo" / "trace"
can_trace = pytest.mark.skipif(not TRACE.exists() or not list(TRACE.glob("*.json")),
                               reason="chua chay models/demo_trace.py --tu-demo-ca")


def _traces():
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(TRACE.glob("*.json"))]


# ══════════════════════════════════ 1. phan ra
@can_trace
def test_phan_ra_copula_cong_dung_score():
    """🔴 Dang toan phuong `sum_j D_j (prec_ D)_j` phai CONG DUNG Mahalanobis.

    Neu khong, bang dong gop chieu len man hinh dang giai thich mot dai luong KHAC voi
    dai luong da quyet dinh canh bao.
    """
    for r in _traces():
        g = r["tang4_dong_gop"]["copula"]
        assert g["sai_so_phan_ra"] < 1e-9, f"{r['user']}: {g['sai_so_phan_ra']:.3e}"
        assert abs(g["diem_tho"] - g["tong_dong_gop"]) < 1e-9


@can_trace
def test_phan_ra_giai_thich_dung_diem_da_luu():
    """★ Phan vi tinh lai tu diem tho phai TRUNG KHIT diem da luu trong `p9__test.npz`.

    Day moi la phep kiem that: phan ra co the tu-nhat-quan ma van giai thich mot mo hinh
    KHAC voi mo hinh da sinh ra canh bao.
    """
    for r in _traces():
        g = r["tang4_dong_gop"]["copula"]
        assert g["khop_phan_vi"], (f"{r['user']}: tinh lai {g['phan_vi_tinh_lai']!r} != "
                                   f"da luu {g['phan_vi_da_luu']!r}")


@can_trace
def test_co_dong_gop_am_va_duoc_neu_ra():
    """⚠️ Dong gop AM ton tai that — mot cot co the RAT lech ma LAM GIAM diem, vi Mahalanobis
    tinh ca quan he giua cac cot. Bang chi co cot duong se day nguoi doc toi cau *"dac trung
    nay gay ra canh bao"*, ma cau do SAI voi copula."""
    for r in _traces():
        g = r["tang4_dong_gop"]["copula"]
        assert g["tong_am"] < 0, "khong con dong gop am — xem lai phan ra"
        assert g["n_cot_duong"] < g["n_cot"]
        assert g["gop_am_nhat"] and g["gop_am_nhat"][0]["dong_gop"] < 0


@can_trace
def test_vae_gop_qua_ca_nam_seed():
    """Policy dung TRUNG BINH 5 seed ⇒ giai thich cung phai gop qua ca 5, khong phai mot."""
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    for r in _traces():
        assert r["tang4_dong_gop"]["vae"]["seed"] == list(cf["chinh_sach"]["vae"]["seed"])
        assert len(r["tang4_dong_gop"]["vae"]["phan_vi_tinh_lai_tung_seed"]) == 5


# ══════════════════════════════════ 2. cham truoc, nhan sau
def test_ham_cham_khong_nhan_y_event():
    """🔴 Cuong che bang CAU TRUC, khong bang loi hua trong tai lieu.

    `_tang0.._tang4` khong duoc DOC `y_event`/`kich_ban`/`la_insider`; chi `_tang5_nhan` moi
    duoc — va no goi CUOI CUNG.

    ⚠️ ⚠️ Ban dau test nay dem chuoi trong ma nguon va no BAT PHAI CHINH DOCSTRING giai thich
    quy tac. Day la lan THU HAI du an mac loi *"test khop van xuoi giai thich"* (lan truoc:
    `assert "--mo-lai" not in src` bat phai thong diep loi). Nay dung `ast` — chi xet
    **hang chuoi that su nam trong than ham**, khong xet docstring va chu thich.
    """
    import ast
    src = (GOC / "models" / "demo_trace.py").read_text(encoding="utf-8")
    cay = ast.parse(src)
    CAM = {"y_event", "kich_ban", "la_insider", "n_malicious", "y_window"}
    CHAM = ("_tang0", "_tang1", "_tang23", "_gop_copula", "_gop_vae")

    for f in [n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef)]:
        if not f.name.startswith(CHAM):
            continue
        than = list(ast.walk(f))
        # bo docstring khoi pham vi xet
        doc = ast.get_docstring(f) or ""
        chuoi = {n.value for n in than
                 if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value != doc}
        assert not (chuoi & CAM), f"`{f.name}` doc nhan: {sorted(chuoi & CAM)}"
        # va khong duoc goi `store.nap` (CO NHAN); chi `nap_khong_nhan`
        goi = {ast.unparse(n.func) for n in than if isinstance(n, ast.Call)}
        assert "store.nap" not in goi, f"`{f.name}` goi store.nap (CO NHAN)"
        assert "nhan_ngay_khoi_phat" not in goi, f"`{f.name}` goi nhan_ngay_khoi_phat"

    # va `_tang5_nhan` PHAI la ham duy nhat doc nhan — neu khong, quy tac nay vo nghia
    t5 = next(n for n in ast.walk(cay)
              if isinstance(n, ast.FunctionDef) and n.name == "_tang5_nhan")
    c5 = {n.value for n in ast.walk(t5)
          if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    assert c5 & CAM, "_tang5_nhan khong doc nhan — quy tac tang 5 khong con y nghia"


@can_trace
def test_tang5_ghi_ro_la_mo_ta():
    for r in _traces():
        assert "mo ta" in r["tang5_nhan"]["ghi_chu"].lower()
        if not r["tang5_nhan"]["y_event"]:
            # ⚠️ *khong co nhan doc hai* KHONG dong nghia *chac chan lanh*
            assert r["tang5_nhan"]["nhan_FP_duoc_phep"]


# ══════════════════════════════════ 3. ten cot
def test_ten_cot_lay_tu_ma_tran_da_tien_xu_ly():
    """🔴 Tien xu ly bo 53 -> 42 cot. Dung `cot_cua_nhanh` de danh nhan dong gop se cho ten
    SAI ma van trong rat hop ly — da mac dung loi nay khi dung script."""
    from ueba import phan_chung, store
    from ueba.preprocess import TienXuLy
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    s = TienXuLy.doc(BUNDLE / "tien_xu_ly.json")
    d = store.nap_khong_nhan(cf["chinh_sach"]["nhanh"], "test").head(30)
    sau = list(s.ap_dung(d).columns)
    truoc = list(phan_chung.cot_cua_nhanh(cf["chinh_sach"]["nhanh"]))
    assert len(sau) < len(truoc), "tien xu ly khong con bo cot — xem lai cach danh ten"
    assert sau != truoc
    src = (GOC / "models" / "demo_trace.py").read_text(encoding="utf-8")
    assert "cot = list(Xdf.columns)" in src


@can_trace
def test_ten_cot_trong_trace_deu_co_that():
    from ueba import store
    from ueba.preprocess import TienXuLy
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    s = TienXuLy.doc(BUNDLE / "tien_xu_ly.json")
    d = store.nap_khong_nhan(cf["chinh_sach"]["nhanh"], "test").head(30)
    hop_le = set(s.ap_dung(d).columns)
    for r in _traces():
        for x in r["tang4_dong_gop"]["copula"]["gop_lon_nhat"]:
            assert x["cot"] in hop_le, x["cot"]
        for x in r["tang4_dong_gop"]["vae"]["gop_lon_nhat"]:
            assert x["cot"] in hop_le, x["cot"]


# ══════════════════════════════════ 4. tat dinh
@can_trace
@pytest.mark.slow
def test_chay_lai_cho_json_giong_het(tmp_path):
    """⚠️ Loi da mac: `set(c) - set(uu)` co thu tu lap KHAC NHAU GIUA CAC TIEN TRINH, nen khi
    hai cot cung |gia tri| thi hai lan chay chon ra hai cot khac nhau."""
    import hashlib
    truoc = {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in sorted(TRACE.glob("*.json"))}
    r = subprocess.run([sys.executable, str(GOC / "models" / "demo_trace.py"), "--tu-demo-ca", "--tat-ca"],
                       cwd=GOC, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=3600)
    assert r.returncode == 0, r.stdout + r.stderr
    sau = {f.name: hashlib.md5(f.read_bytes()).hexdigest() for f in sorted(TRACE.glob("*.json"))}
    assert truoc == sau, "chay lai cho JSON KHAC — co nguon khong tat dinh"


# ══════════════════════════════════ 5. ca demo
@can_trace
def test_ca_demo_khop_voi_demo_ca_json():
    d = json.loads((RA / "demo_ca.json").read_text(encoding="utf-8"))
    nd, N = d["ngay_demo"], d["N"]
    theo = {(x["user"], x["ngay"]): x for x in nd["bang_top"]}
    for r in _traces():
        k = (r["user"], r["ngay"])
        if k not in theo:
            continue
        t = r["tang23_diem_va_vi_tri"]
        assert t["hang_trong_ngay"] == theo[k]["hang_trong_ngay"]
        assert t["p_max"] == theo[k]["p_max"]
        assert t["duoc_phat"] == (theo[k]["hang_trong_ngay"] <= N)


@can_trace
def test_hash_hang_khop_lat_da_dang_ky():
    for r in _traces():
        assert r["tang23_diem_va_vi_tri"]["hash_hang_khop"]


# ══════════════════════════════════ 6. output terminal phai an toan
@pytest.mark.parametrize("script,tham_so", [
    ("demo_chon_ca.py", []),
    ("nghiem_thu_A.py", []),
    ("demo_trace.py", ["--tu-demo-ca"]),
])
@can_trace
def test_output_thuan_ascii_va_duoi_76_cot(script, tham_so):
    """🔴 Output nay duoc CHIEU TRUOC MENTOR. No phai THUAN ASCII.

    ⚠️ ⚠️ LOI DA GAP THAT: bang bi "lap" khi chay tren PowerShell. Nguyen nhan KHONG phai do
    dai dong ma la **emoji co variation selector** — `⚠️` = U+26A0 + U+FE0F, tuc HAI code
    point, ma console ve **0 hoac 1 cot**. Python va terminal dem khac nhau -> lech vi tri
    con tro -> terminal ve lai cac manh da in.

    Va gioi han 76 cot vi terminal mac dinh 80 cot; dong sat bien gap dong lam lech them.

    ⇒ Emoji duoc phep o **chu thich ma nguon** va trong **tai lieu .md**, KHONG BAO GIO
      trong `print()`.
    """
    r = subprocess.run([sys.executable, str(GOC / "models" / script), *tham_so],
                       cwd=GOC, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=3600)
    assert r.returncode == 0, r.stdout + r.stderr
    la = sorted({c for c in r.stdout if ord(c) > 126})
    assert not la, f"{script} in ky tu ngoai ASCII: {la}"
    qua = [(i, len(l)) for i, l in enumerate(r.stdout.splitlines(), 1) if len(l) > 76]
    assert not qua, f"{script} co dong vuot 76 cot: {qua[:5]}"
