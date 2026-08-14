"""P9 tien trinh 1/2 — CHAM locked test. **KHONG BAO GIO CHAM NHAN.**

    python models/p9_cham.py

⚠️ ⚠️ TIEN TRINH NAY CHAY LAI DUOC BAO NHIEU LAN CUNG DUOC. No khong doc nhan, nen no
   khong "tieu" lan mo locked test. Do la ly do P9 duoc tach lam HAI tien trinh: mot loi
   ky thuat giua chung (OOM, mat dien, teardown phien) khong duoc pha mat lan mo duy nhat.

⚠️ Neu gop lam mot tien trinh thi loi hua *"khong nhin nhan truoc"* chi la mot QUY UOC.
   Tach ra thi no thanh mot tinh chat CUONG CHE DUOC: tien trinh nay nap qua
   `store.nap_khong_nhan`, von chi doc `khoa_risk_set.parquet` (user·day·tenure·tap) +
   feature store, va **tu choi** neu artefact khoa chua co thay vi lazy sang panel co nhan.

★ Chinh sach A (dang_ky_p9 -> chinh_sach_duy_nhat):
     fit TienXuLy + copula + 5 seed VAE tren **DEV**
     -> cham **TEST**, hieu chinh phan vi theo moc = diem tren chinh tap FIT
     -> gop `max_percentile`
   Top-N/ngay va moi metric la viec cua tien trinh 2.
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

RA = GOC / "models" / "ket_qua"
DK9 = RA / "dang_ky_p9.json"
OUT = RA / "diem" / "p9__test.npz"
SIDE = RA / "diem" / "p9__test.json"


def _bam_nguon(dk9: dict) -> dict:
    """Bam lai dung danh sach tep ma dang ky da bam."""
    return {t: (hashlib.md5((GOC / t).read_bytes()).hexdigest()[:16]
                if (GOC / t).exists() else None)
            for t in dk9["source_hashes"]}


def main() -> int:
    if not DK9.exists():
        raise SystemExit(
            "⛔ Chua co dang_ky_p9.json. Chay `python models/ensemble.py --dang-ky-p9` "
            "TRUOC — dang ky phai ra truoc khi cham locked test.")
    dk9 = json.loads(DK9.read_text(encoding="utf-8"))
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    cs = dk9["chinh_sach_duy_nhat"]

    # ⚠️ ⚠️ Dang ky bam DUNG doan code se chay. Neu mot tep tren duong thuc thi doi sau
    #    khi dang ky, thi con so P9 khong con thuoc ve dang ky do -> phai tao MAT MOI.
    nay = _bam_nguon(dk9)
    lech = {t: (dk9["source_hashes"][t], nay[t])
            for t in nay if dk9["source_hashes"][t] != nay[t]}
    if lech:
        raise SystemExit(
            "⛔ SOURCE HASH LECH so voi dang_ky_p9 — dang ky da HET HIEU LUC:\n"
            + "\n".join(f"     {t}: dang ky {a} -> hien tai {b}" for t, (a, b) in lech.items())
            + "\n   Tao MAT DANG KY MOI (`--dang-ky-p9`) truoc khi cham. KHONG sua dang ky cu.")

    t0 = time.time()
    print(f"\n  P9 tien trinh 1/2 — CHAM locked test  ·  KHONG NHAN")
    print(f"  dang ky p9 {dk9['hash_dang_ky'][:16]}…  ·  source_hashes KHOP "
          f"({len(nay)} tep)\n")

    # ── nap KHONG NHAN ────────────────────────────────────────────────────
    fit = store.nap_khong_nhan(cs["nhanh"], "dev")
    tst = store.nap_khong_nhan(cs["nhanh"], "test")
    cot = phan_chung.cot_cua_nhanh(cs["nhanh"])

    # ⚠️ Lop chan thu hai: `nap_khong_nhan` da tu assert, nhung mot lop nua o day la re.
    CAM = ("y_event", "la_insider", "kich_ban", "y_window", "n_malicious")
    for ten, d in (("fit/dev", fit), ("test", tst)):
        xau = set(d.columns) & set(CAM)
        assert not xau, f"{ten} mang cot NHAN: {sorted(xau)}"

    # ⚠️ PHA HOA la mot phan cua chinh sach. Thu tu dong phai khop dung ban da dang ky —
    #    neu khong thi `chon_top_n_ngay` (kind='stable') se chon khac o cac o dong diem.
    for tap, d in (("dev", fit), ("test", tst)):
        h = hop_nhat.hash_hang(d)
        mong = dk9["so_lieu"][tap]["hash_hang"]
        assert h == mong, (
            f"hash_hang cua {tap} LECH: {h} != {mong} da dang ky. Thu tu dong doi nghia la "
            f"quy tac pha hoa doi, tuc chinh sach doi.")
    print(f"  fit  {len(fit):>8,} o (dev)   ·   cham {len(tst):>8,} o (test)   ·   "
          f"{len(cot)} cot   ·   hash_hang KHOP\n")

    # ── fit tren DEV, cham TEST ───────────────────────────────────────────
    tao_bo = hop_nhat.tao_bo_cham_ensemble(
        cot, seeds=tuple(cs["vae"]["seed"]), epochs=cs["vae"]["epochs"],
        cach="F2", tra_thanh_phan=True, ma_tran_vae=cs["vae"]["ma_tran"])
    pv = tao_bo(fit)(tst)

    # ⚠️ ⚠️ BAY DAT TEN. `tao_bo_cham_ensemble` tra khoa "F1" **hardcode**, bat ke `cach`
    #    (`hop_nhat.py`). Voi `cach="F2"` thi pv["F1"] CHINH LA `max_percentile`. Giu ten
    #    "F1" trong artefact P9 se lap lai dung loi ma `P8-V2.md` §1.2 dang ke.
    assert set(pv) == {"copula", "vae", "F1"}, sorted(pv)
    diem = {"copula": pv["copula"], "vae": pv["vae"], "max_percentile": pv["F1"]}
    assert np.allclose(diem["max_percentile"],
                       np.maximum(diem["copula"], diem["vae"])), (
        "khoa 'F1' KHONG phai max — kiem lai `cach` truyen vao tao_bo_cham_ensemble")

    for t, v in diem.items():
        assert np.isfinite(v).all(), t
        assert v.min() >= 0 and v.max() <= 1, (t, float(v.min()), float(v.max()))

    # ── ghi kem KHOA (user, day) — de tien trinh 2 JOIN, khong dua vi tri mang ──
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        OUT,
        user=tst["user"].to_numpy().astype(str),
        day=tst["day"].dt.strftime("%Y-%m-%d").to_numpy().astype(str),
        **diem)

    van_tay = {
        "loai": "p9_diem_test__khong_nhan",
        "hash_dang_ky_p9": dk9["hash_dang_ky"],
        "source_hashes": nay,
        "hash_hang_test": dk9["so_lieu"]["test"]["hash_hang"],
        "n_o": len(tst), "N_test": dk9["N_test"],
        "khoa": ["user", "day"],
        "diem_md5": {t: hashlib.md5(v.tobytes()).hexdigest()[:16] for t, v in diem.items()},
        "anh_xa_ten": {"max_percentile": "khoa 'F1' cua tao_bo_cham_ensemble voi cach='F2'"},
        "thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "giay": round(time.time() - t0, 1),
    }
    SIDE.write_text(json.dumps(van_tay, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"  {'diem':<18}{'min':>8}{'trung vi':>10}{'max':>8}   md5")
    for t, v in diem.items():
        print(f"  {t:<18}{v.min():>8.4f}{np.median(v):>10.4f}{v.max():>8.4f}   "
              f"{van_tay['diem_md5'][t]}")
    print(f"\n  -> {OUT.relative_to(GOC)}  +  {SIDE.name}   ({time.time()-t0:.0f}s)")
    print(f"  ⚠️ CHUA cham diem. Buoc sau: `python models/p9_cham_diem.py` — DUNG MOT LAN.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
