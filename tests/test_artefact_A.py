"""Test cua artefact `policy_A` — bundle co PHAI chinh sach da duoc P9 xac nhan khong.

Nam nhom:
  1. tinh tat dinh cua `VAE.diem()` — cong G0, ly do bundle phai luu trang thai RNG
  2. nghiem thu: bundle -> diem BIT-EXACT voi `p9__test.npz`
  3. ngan sach: KHONG mac dinh, va BAT BIEN voi cach chia lo
  4. cong an toan cua CLI: TU CHOI chu khong sua lang le
  5. bundle TU CHUA va toan ven (SHA256SUMS)

⚠️ Cac test can bundle se `skip` neu chua co — de bo test van chay duoc truoc khi dong bang.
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

from ueba import hop_nhat                                          # noqa: E402

RA = GOC / "models" / "ket_qua"
BUNDLE = GOC / "artefacts" / "policy_A"
can_bundle = pytest.mark.skipif(not (BUNDLE / "cau_hinh.json").exists(),
                                reason="chua chay models/dong_bang_A.py")


# ══════════════════════════════════ 1. G0 — vi sao phai luu RNG
def test_g0_da_chay_va_ghi_nhan_diem_khong_tat_dinh():
    """⚠️ `VAE.diem()` rut randn_like L=16/dong tu RNG toan cuc; manual_seed chi o `fit`.

    Test nay khoa **su that do** lai. Neu mot ngay nao do `diem` duoc lam tat dinh, test se
    do va buoc nguoi sua phai xem lai ca thiet ke bundle (rng_state.npz con can khong).
    """
    f = RA / "g0_vae.json"
    if not f.exists():
        pytest.skip("chua chay models/g0_vae_tat_dinh.py")
    g = json.loads(f.read_text(encoding="utf-8"))
    assert g["ket_luan"]["diem_tat_dinh"] is False, (
        "`diem()` gio TAT DINH — thiet ke bundle (rng_state.npz) phai duoc xem lai")
    assert g["ket_luan"]["khoi_phuc_rng_dat_bit_exact"] is True


def test_g0_diem_lech_nhung_danh_sach_alert_gan_nhu_khong_doi():
    """Con so van hanh: nhieu Monte-Carlo lam lech diem THO nhieu, nhung alert thi it.

    Ly do: diem di qua phan vi roi moi toi top-N/ngay. Ghi lai de khong ai hoang so vi
    `max|Δ|` lon ma quen nhin cai thuc su quan trong.
    """
    f = RA / "g0_vae.json"
    if not f.exists():
        pytest.skip("chua chay G0")
    g = json.loads(f.read_text(encoding="utf-8"))
    p = g["phep"]["1_goi_lai_lan_2"]
    assert p["max_lech_tho"] > 1.0, "nhieu MC bien mat — xem lai G0"
    assert p["alert_chong_lan"] > 0.95, p["alert_chong_lan"]


# ══════════════════════════════════ 2. Nghiem thu bit-exact
@can_bundle
def test_bundle_tai_dung_p9_bit_exact():
    """🔴 TIEU CHI QUYET DINH. Khong khop => bundle KHONG phai chinh sach da xac nhan."""
    f = RA / "nghiem_thu_A.json"
    if not f.exists():
        pytest.skip("chua chay models/nghiem_thu_A.py")
    n = json.loads(f.read_text(encoding="utf-8"))
    assert n["sha256sums_khop"], n["tep_lech"]
    for t, m in n["muc"].items():
        assert m["bit_exact"], f"{t}: {m['n_o_lech']:,} o lech, max|Δ| {m['max_lech']}"
    assert n["danh_sach_alert"]["giong_het"]
    assert n["dat"], n["ket_luan"]


@can_bundle
def test_bundle_thuoc_dung_dang_ky_p9():
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    dk9 = json.loads((RA / "dang_ky_p9.json").read_text(encoding="utf-8"))
    assert cf["hash_dang_ky_p9"] == dk9["hash_dang_ky"]
    assert cf["N_locked_replay"] == dk9["N_test"]


# ══════════════════════════════════ 3. Ngan sach
@can_bundle
def test_khong_co_mac_dinh_ngan_sach():
    """⚠️ Khong chon che do => TU CHOI. Mot mac dinh ngam se lam so alert doi theo cach
    nguoi ta chia tep — chinh loi da do duoc (N=2 ca lo, N=3 mot ngay rieng)."""
    r = subprocess.run([sys.executable, str(GOC / "models" / "cham_alert.py"),
                        "--bundle", str(BUNDLE), "--vao", "x.parquet", "--ra", "y.csv"],
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300)
    assert r.returncode != 0
    assert "DUNG MOT che do" in (r.stdout + r.stderr)


def test_N_khong_duoc_suy_tu_toan_lo():
    """🔴 Test nay THAY cho test sai cua ban ke hoach dau (*"doi co lat thi N doi theo"*) —
    ban do se KHOA CHINH LOI vao he thong.

    Su that da do: tren locked test, o moi ngay phan bo luong cuc (p25=17, trung vi 353),
    nen trung binh 235,8 -> N=2 con mot ngay rieng -> N=3.
    """
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    B = dk["ngan_sach_chinh_alert_moi_ngay"]
    ca_lo = pd.DataFrame({"user": ["u"] * 4000,
                          "day": pd.to_datetime(["2011-01-03"] * 3800 + ["2011-01-04"] * 200)})
    mot_ngay = ca_lo[ca_lo["day"] == "2011-01-03"]
    assert hop_nhat.tran_ngay_cho_tap(ca_lo, B) != hop_nhat.tran_ngay_cho_tap(mot_ngay, B), (
        "hai cach chia cho cung N — vi du thu nghiem chua tach duoc hai giao thuc")
    # ⇒ vi the CLI KHONG duoc dung ham nay lam mac dinh; xem `test_khong_co_mac_dinh_ngan_sach`


@can_bundle
@pytest.mark.parametrize("che_do", ["alerts", "ty-le"])
def test_bat_bien_voi_cach_chia_lo(tmp_path, che_do):
    """★ Cham mot ngay RIENG va cham no TRONG CA LO phai cho CUNG danh sach alert."""
    from ueba import store
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    d = store.nap_khong_nhan(dk["nhanh"], "dev")
    ngay = sorted(d["day"].unique())[200:203]
    lo = d[d["day"].isin(ngay)].reset_index(drop=True)
    f_lo, f_1 = tmp_path / "lo.parquet", tmp_path / "mot.parquet"
    lo.to_parquet(f_lo)
    lo[lo["day"] == ngay[1]].reset_index(drop=True).to_parquet(f_1)

    cd = ["--alerts-moi-ngay", "3"] if che_do == "alerts" else ["--che-do", "ty-le-ngay"]
    out = []
    for f in (f_lo, f_1):
        o = tmp_path / f"{f.stem}.csv"
        r = subprocess.run([sys.executable, str(GOC / "models" / "cham_alert.py"),
                            "--bundle", str(BUNDLE), "--vao", str(f), "--ra", str(o), *cd],
                           capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=1800)
        assert r.returncode == 0, r.stdout + r.stderr
        out.append(pd.read_csv(o))
    a = out[0][out[0]["day"].astype(str).str.startswith(str(pd.Timestamp(ngay[1]).date()))]
    b = out[1]
    ka = set(zip(a["user"], a["day"].astype(str)))
    kb = set(zip(b["user"], b["day"].astype(str)))
    if ka != kb:
        # ⚠️ ⚠️ Test nay FLAKE ~1/10 DUOI TAI (chay ca bo), khong tai hien duoc khi chay rieng
        #    (6/6 va 3/3 pass). Da LOAI TRU: duong cham bat bien lo tuyet doi (do truc tiep,
        #    0/553 o lech, max|Δ| = 0) · CLI tat dinh tren cung tep (4/4 hash giong) · lo ≡ rieng
        #    (4/4). Nguyen nhan CHUA XAC DINH. Thong diep duoi day de lan fail sau CO DU LIEU
        #    thay vi chi bao "hai tap khac nhau".
        ct = ["chi trong LO:  " + ", ".join(sorted(u for u, _ in ka - kb)),
              "chi khi RIENG: " + ", ".join(sorted(u for u, _ in kb - ka))]
        for ten, df in (("lo", a), ("rieng", b)):
            ct.append(f"  {ten}: " + " | ".join(
                f"{r.user} p_max={r.p_max:.12f} margin={r.margin:+.3e}"
                for r in df.itertuples()))
        raise AssertionError(f"che do {che_do} KHONG bat bien voi cach chia lo\n" + "\n".join(ct))


# ══════════════════════════════════ 4. Cong an toan
@can_bundle
@pytest.mark.parametrize("hong,cho_doi", [
    ("cot_nhan", "COT NHAN"), ("thieu_cot", "THIEU"), ("thua_cot", "THUA"),
    ("trung_khoa", "TRUNG"),
])
def test_cli_tu_choi_dau_vao_hong(tmp_path, hong, cho_doi):
    """⚠️ TU CHOI, khong `drop` va di tiep — du an da mac dung loi loader sach dau ra ma
    van doc panel co nhan."""
    from ueba import store
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    d = store.nap_khong_nhan(dk["nhanh"], "dev").head(500).copy()
    if hong == "cot_nhan":
        d["y_event"] = 0
    elif hong == "thieu_cot":
        # ⚠️ Bo mot cot CO THAT trong schema cua bundle. (Ban dau toi loc `pz_*` — tien to do
        #    khong ton tai nen `drop` rong va CLI dung khi chap nhan; test xanh vi ly do sai.)
        sc = json.loads((BUNDLE / "schema_vao.json").read_text(encoding="utf-8"))
        d = d.drop(columns=[sc["cot"][0]])
    elif hong == "thua_cot":
        d["cot_la"] = 1.0
    else:
        d = pd.concat([d, d.head(1)], ignore_index=True)
    f = tmp_path / "hong.parquet"
    d.to_parquet(f)
    r = subprocess.run([sys.executable, str(GOC / "models" / "cham_alert.py"),
                        "--bundle", str(BUNDLE), "--vao", str(f), "--ra",
                        str(tmp_path / "o.csv"), "--alerts-moi-ngay", "2"],
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode != 0, "CLI DA CHAP NHAN dau vao hong"
    assert cho_doi in (r.stdout + r.stderr)


@can_bundle
def test_cli_khong_doc_store_cua_development(tmp_path):
    """⚠️ Bundle phai TU CHUA. Thay vi doi ten thu muc store 26 GB (rui ro), va
    `store.nap` de no NEM neu bi goi."""
    from ueba import store
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    store.nap_khong_nhan(dk["nhanh"], "dev").head(400).to_parquet(tmp_path / "vao.parquet")
    ma = f'''
import sys; sys.path.insert(0, r"{GOC}")
from ueba import store
def _no(*a, **k): raise AssertionError("cham_alert DA GOI store — bundle khong tu chua")
store.nap = _no; store.nap_khong_nhan = _no; store.risk_set = _no
sys.argv = ["cham_alert.py", "--bundle", r"{BUNDLE}", "--vao", r"{tmp_path / 'vao.parquet'}",
            "--ra", r"{tmp_path / 'ra.csv'}", "--alerts-moi-ngay", "2"]
exec(open(r"{GOC / 'models' / 'cham_alert.py'}", encoding="utf-8").read())
'''
    r = subprocess.run([sys.executable, "-c", ma], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900)
    assert "DA GOI store" not in (r.stdout + r.stderr), r.stdout + r.stderr


# ══════════════════════════════════ 5. Toan ven bundle
@can_bundle
def test_sha256sums_khop_va_khong_tu_tham_chieu():
    """⚠️ `SHA256SUMS` KHONG duoc chua hash cua chinh no — doi hash lai doi noi dung, doi
    noi dung lai doi hash. Vong tu tham chieu khong bao gio on dinh."""
    import hashlib
    dong = (BUNDLE / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    ten = {d.split("  ", 1)[1] for d in dong}
    assert "SHA256SUMS" not in ten
    for d in dong:
        h, t = d.split("  ", 1)
        assert hashlib.sha256((BUNDLE / t).read_bytes()).hexdigest() == h, t


@can_bundle
def test_bundle_co_du_thanh_phan():
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    for t in ("tien_xu_ly.json", "copula.npz", "moc_diem.npz", "rng_state.npz",
              "schema_vao.json", "moi_truong.json", "SHA256SUMS", "README.md"):
        assert (BUNDLE / t).exists(), t
    for sd in cf["chinh_sach"]["vae"]["seed"]:
        assert (BUNDLE / f"vae_seed{sd}.pt").exists()
    # ⚠️ `moc_diem` la thu de quen nhat: thieu no thi diem tho khong doi duoc sang phan vi
    z = np.load(BUNDLE / "moc_diem.npz")
    assert "copula" in z.files
    for sd in cf["chinh_sach"]["vae"]["seed"]:
        assert f"vae{sd}" in z.files


@can_bundle
def test_moi_truong_va_canh_bao_du_lieu_duoc_ghi():
    """Bundle chua `moc_` = ma tran dev sau tien xu ly — bieu dien DAN XUAT tu du lieu
    huan luyen, khong phai tham so nho. Phai co canh bao."""
    mt = json.loads((BUNDLE / "moi_truong.json").read_text(encoding="utf-8"))
    for k in ("python", "torch", "git_commit", "source_hashes"):
        assert mt.get(k), k
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    assert "canh_bao_du_lieu" in cf
    assert "README.md" in (BUNDLE / "SHA256SUMS").read_text(encoding="utf-8")
