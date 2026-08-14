"""Nghiem thu bundle `artefacts/policy_A/` — no co PHAI chinh sach da duoc P9 xac nhan khong?

    python models/nghiem_thu_A.py           # ~2 phut, KHONG NHAN

🔴 TIEU CHI QUYET DINH:

    bundle cham lai locked test  ==  `p9__test.npz`  BIT-EXACT

   Khong khop => thu duoc dong goi KHONG phai chinh sach da xac nhan, va moi tuyen bo dua
   tren P9 khong ap dung cho no.

⚠️ Day KHONG phai mo locked test lan hai: `p9__test.npz` la artefact **khong nhan**; so hai
   vector diem voi nhau khong dung toi `y_event`. Tien trinh nay khong bao gio nap nhan.

⚠️ Vi `VAE.diem()` khong tat dinh (cong G0), phep nghiem thu nay chi co the dat neu bundle
   khoi phuc **dung trang thai RNG** da bat trong `dong_bang_A.py`, va cham voi **cung thu
   tu dong** + **cung co lo**. Do la ly do `rng_state.npz` ton tai.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, phan_chung, store                      # noqa: E402
from ueba.models.co_ban import thu_hang_giua                      # noqa: E402

RA = GOC / "models" / "ket_qua"
BUNDLE = GOC / "artefacts" / "policy_A"
OUT = RA / "nghiem_thu_A.json"

# ⚠️ Console Windows mac dinh cp1252 — `Δ` lam vo `print` SAU KHI da cham xong 2 phut GPU.
for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                             # noqa: BLE001
        pass


def nap_bundle():
    """Nap bundle -> (TienXuLy, copula, {seed: VAE}, moc, cau_hinh, rng)."""
    import torch

    from ueba.models import tao
    from ueba.preprocess import TienXuLy

    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    s = TienXuLy.doc(BUNDLE / "tien_xu_ly.json")

    z = np.load(BUNDLE / "copula.npz")
    mc = tao("copula")
    mc.moc_, mc.tam_, mc.prec_ = z["moc_"], z["tam_"], z["prec_"]

    mv = {}
    for sd in cf["chinh_sach"]["vae"]["seed"]:
        d = torch.load(BUNDLE / f"vae_seed{sd}.pt", map_location="cpu", weights_only=False)
        m = tao("vae", epochs=d["epochs_toi_da"], seed=sd)
        m.ghi_log = False
        m.thiet_bi_ = "cuda" if torch.cuda.is_available() else "cpu"
        # ⚠️ dung lai chinh ham dung mang cua lop de kien truc khong the lech
        m.net_ = m._dung_mang(d["kien_truc"]["n_cot"]).to(m.thiet_bi_)
        m.net_.load_state_dict(d["state_dict"])
        m.net_.eval()
        mv[sd] = m

    moc = np.load(BUNDLE / "moc_diem.npz")
    rng = np.load(BUNDLE / "rng_state.npz")
    return s, mc, mv, moc, cf, rng


def cham_locked_replay(df, s, mc, mv, moc, cf, rng):
    """Cham DUNG hinh dang cua P9: khoi phuc RNG -> copula -> 5 VAE theo thu tu seed."""
    import torch

    X = s.ap_dung(df).to_numpy(np.float64)
    pv = {"copula": thu_hang_giua(mc.diem(X), moc=moc["copula"])}

    # ⚠️ ⚠️ Khoi phuc trang thai RNG da bat NGAY SAU chuoi fit trong `dong_bang_A.py`.
    #    Do dung la trang thai ma `cham()` cua P9 nhin thay khi bat dau. Thieu buoc nay thi
    #    diem VAE se khac (cong G0).
    torch.set_rng_state(torch.tensor(rng["cpu_truoc_cham"], dtype=torch.uint8))
    if "cuda_truoc_cham" in rng.files and torch.cuda.is_available():
        torch.cuda.set_rng_state_all(
            [torch.tensor(x, dtype=torch.uint8) for x in rng["cuda_truoc_cham"]])

    seeds = cf["chinh_sach"]["vae"]["seed"]
    pv["vae"] = np.mean([thu_hang_giua(mv[sd].diem(X), moc=moc[f"vae{sd}"]) for sd in seeds],
                        axis=0)
    pv["max_percentile"] = np.maximum(pv["copula"], pv["vae"])
    return pv


def main() -> int:
    t0 = time.time()
    if not BUNDLE.exists():
        raise SystemExit("⛔ Chua co bundle. Chay `python models/dong_bang_A.py` TRUOC.")
    dk9 = json.loads((RA / "dang_ky_p9.json").read_text(encoding="utf-8"))
    goc = np.load(RA / "diem" / "p9__test.npz")
    side = json.loads((RA / "diem" / "p9__test.json").read_text(encoding="utf-8"))

    print(f"\n  NGHIEM THU bundle policy_A   |   KHONG NHAN\n", flush=True)

    # ── SHA256SUMS phai khop ─────────────────────────────────────────────
    ok_sha, sai = True, []
    for dong in (BUNDLE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h, ten = dong.split("  ", 1)
        p = BUNDLE / ten
        if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != h:
            ok_sha, _ = False, sai.append(ten)
    print(f"  SHA256SUMS: {'KHOP' if ok_sha else 'LECH ' + str(sai)}", flush=True)

    s, mc, mv, moc, cf, rng = nap_bundle()
    assert cf["hash_dang_ky_p9"] == dk9["hash_dang_ky"], "bundle thuoc dang ky KHAC"

    tst = store.nap_khong_nhan(cf["chinh_sach"]["nhanh"], "test")
    assert hop_nhat.hash_hang(tst) == cf["hash_hang"]["test"], "hash_hang test lech"
    pv = cham_locked_replay(tst, s, mc, mv, moc, cf, rng)

    ra = {"loai": "nghiem_thu_bundle_A__khong_nhan",
          "phien_ban_bundle": cf["phien_ban_bundle"],
          "hash_dang_ky_p9": cf["hash_dang_ky_p9"],
          "sha256sums_khop": ok_sha, "tep_lech": sai, "muc": {}}
    tat_ca = ok_sha
    for t in ("copula", "vae", "max_percentile"):
        a, b = goc[t], pv[t]
        m = {"bit_exact": bool(np.array_equal(a, b)),
             "n_o_lech": int((a != b).sum()),
             "max_lech": float(np.abs(a - b).max()),
             "md5_goc": side["diem_md5"][t],
             "md5_bundle": hashlib.md5(b.tobytes()).hexdigest()[:16]}
        m["md5_khop"] = bool(m["md5_goc"] == m["md5_bundle"])
        ra["muc"][t] = m
        tat_ca &= m["bit_exact"]
        print(f"  {t:<15} bit-exact {str(m['bit_exact']):<5} o lech {m['n_o_lech']:>6,}"
              f" max|d| {m['max_lech']:.6f} md5 {'KHOP' if m['md5_khop'] else 'LECH'}",
              flush=True)

    # ── danh sach alert co giong khong (con so van hanh) ─────────────────
    N = cf["N_locked_replay"]
    day = tst["day"].to_numpy()
    A = set(hop_nhat.chon_top_n_ngay(day, goc["max_percentile"], N).tolist())
    B = set(hop_nhat.chon_top_n_ngay(day, pv["max_percentile"], N).tolist())
    ra["danh_sach_alert"] = {"N": N, "n_goc": len(A), "n_bundle": len(B),
                             "giong_het": bool(A == B),
                             "chong_lan": len(A & B) / max(len(A), 1)}
    # ⚠️ Tach lam hai dong: terminal 80 cot, va day la output chieu truoc mentor. Mot dong
    #    vuot bien gap dong se lam terminal ve lai va sinh ra cac manh lap.
    print(f"\n  danh sach alert (top-{N}/ngay): {len(A):,} vs {len(B):,}")
    print(f"  giong het: {A == B}  |  chong lan {len(A & B)/max(len(A),1)*100:.2f}%")

    ra["dat"] = bool(tat_ca and A == B)
    ra["ket_luan"] = (
        "DAT - bundle la ban tai dung DUNG chinh sach da duoc P9 xac nhan."
        if ra["dat"] else
        "KHONG DAT - thu duoc dong goi KHONG phai chinh sach da xac nhan. Moi tuyen bo dua "
        "tren P9 KHONG ap dung cho bundle nay.")
    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  >>> {ra['ket_luan']}")
    print(f"  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0 if ra["dat"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
