"""P9 buoc 7 — chinh sach A co TAI LAP duoc giua hai tien trinh khong? **KHONG NHAN.**

    python models/p9_tai_lap.py

⚠️ ⚠️ CHAY SAU KHI `dang_ky_p9.json` DA GHI. Tolerance phai duoc KHOA TRUOC khi do —
   neu do truoc roi mo dat nguong thi phep kiem khong con y nghia gi.

★ Vi sao can. §7 muc 45 da chung minh **`copula`** trung bit-chinh-xac qua hai tien trinh.
  Nhung **`vae` chua bao gio duoc kiem** — va VAE tren GPU moi la cho co the lech (cuDNN
  autotune, atomics, kernel khong tat dinh). Neu hai luot cho hai danh sach alert khac
  nhau dang ke thi ket qua P9 phu thuoc vao **luot ngau nhien nao duoc dung**.

⚠️ Phep kiem chay tren **DEV** (`_diem_toan_dev` — fit toan bo tren dev roi cham dev), dung
  hinh dang cua P9 (fit toan bo tren dev), chi khac la cham dev thay vi test. **Khong dung
  test** — test chi duoc cham dung mot lan, o `p9_cham.py`.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, phan_chung, store                      # noqa: E402

RA = GOC / "models" / "ket_qua"
DK9 = RA / "dang_ky_p9.json"
OUT = RA / "tai_lap_A.json"


def _cham_mot_luot(fit, cot, cs) -> dict:
    tao_bo = hop_nhat.tao_bo_cham_ensemble(
        cot, seeds=tuple(cs["vae"]["seed"]), epochs=cs["vae"]["epochs"],
        cach="F2", tra_thanh_phan=True, ma_tran_vae=cs["vae"]["ma_tran"])
    pv = tao_bo(fit)(fit)
    return {"copula": pv["copula"], "vae": pv["vae"], "max_percentile": pv["F1"]}


def main() -> int:
    if not DK9.exists():
        raise SystemExit("⛔ Chua co dang_ky_p9.json — tolerance phai duoc KHOA TRUOC khi do.")
    dk9 = json.loads(DK9.read_text(encoding="utf-8"))
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    cs, tol = dk9["chinh_sach_duy_nhat"], dk9["tolerance_tai_lap"]

    t0 = time.time()
    fit = store.nap_khong_nhan(cs["nhanh"], "dev")
    cot = phan_chung.cot_cua_nhanh(cs["nhanh"])
    day = fit["day"].to_numpy()
    N = dk9["so_lieu"]["dev"]["tran_ngay"]
    assert hop_nhat.hash_hang(fit) == dk9["so_lieu"]["dev"]["hash_hang"], "hash_hang dev lech"

    print(f"\n  P9 buoc 7 — TAI LAP chinh sach A, hai luot, KHONG NHAN")
    print(f"  dang ky p9 {dk9['hash_dang_ky'][:16]}…  ·  {len(fit):,} o  ·  top-{N}/ngay\n")
    print(f"  tolerance da khoa: Spearman >= {tol['spearman_toi_thieu']}  ·  overlap >= "
          f"{tol['overlap_top_n_toi_thieu']*100:.1f}%  ·  ngay khac <= "
          f"{tol['ty_le_ngay_khac_toi_da']*100:.0f}%  ·  max|Δ| <= {tol['max_lech_phan_vi']}\n")

    L = []
    for i in (1, 2):
        print(f"     luot {i}/2 …", flush=True)
        L.append(_cham_mot_luot(fit, cot, cs))
        print(f"     luot {i}/2 xong ({time.time()-t0:.0f}s)", flush=True)

    ra = {"loai": "p9_tai_lap_A__khong_nhan", "hash_dang_ky_p9": dk9["hash_dang_ky"],
          "n_o": len(fit), "tran_ngay": N, "tolerance": tol, "muc": {}}
    dat_tat_ca = True
    for t in ("copula", "vae", "max_percentile"):
        a, b = L[0][t], L[1][t]
        Ia = hop_nhat.chon_top_n_ngay(day, a, N)
        Ib = hop_nhat.chon_top_n_ngay(day, b, N)
        sa, sb = set(Ia.tolist()), set(Ib.tolist())
        # ⚠️ overlap = |I1 ∩ I2| / |I1| — hai luot cung ngan sach nen mau so bang nhau
        ov = len(sa & sb) / max(len(sa), 1)
        # so NGAY co danh sach alert khac nhau
        da = pd.Series(day[Ia]).astype(str)
        db = pd.Series(day[Ib]).astype(str)
        ngay_khac = sum(
            1 for d in pd.unique(np.concatenate([da.to_numpy(), db.to_numpy()]))
            if set(Ia[da.to_numpy() == d].tolist()) != set(Ib[db.to_numpy() == d].tolist()))
        n_ngay = int(pd.Series(day).nunique())
        m = {
            "bit_exact": bool(np.array_equal(a, b)),
            "n_o_lech": int((a != b).sum()),
            "spearman": float(spearmanr(a, b).statistic),
            "max_lech": float(np.max(np.abs(a - b))),
            "overlap_top_n": ov, "n_top_n": len(sa),
            "n_ngay_khac": ngay_khac, "ty_le_ngay_khac": ngay_khac / n_ngay,
            "md5": [hashlib.md5(a.tobytes()).hexdigest()[:16],
                    hashlib.md5(b.tobytes()).hexdigest()[:16]],
        }
        m["dat"] = bool(
            m["bit_exact"] or (
                m["spearman"] >= tol["spearman_toi_thieu"]
                and m["overlap_top_n"] >= tol["overlap_top_n_toi_thieu"]
                and m["ty_le_ngay_khac"] <= tol["ty_le_ngay_khac_toi_da"]
                and m["max_lech"] <= tol["max_lech_phan_vi"]))
        ra["muc"][t] = m
        dat_tat_ca &= m["dat"]

    # ⚠️ Chi `max_percentile` la CHINH SACH; hai cai kia la thanh phan. Nhung neu mot thanh
    #    phan lech thi chinh sach cung khong dang tin — nen ket luan lay theo TAT CA.
    ra["ket_luan"] = {
        "dat": bool(dat_tat_ca),
        "luat": tol["luat"],
        "hanh_dong": (
            "bit_exact -> chay P9" if all(ra["muc"][t]["bit_exact"] for t in ra["muc"])
            else ("dat toan bo tolerance -> chay P9 VA bao do lech trong docs/P9.md"
                  if dat_tat_ca else
                  "CHAN P9. Sua tinh tat dinh, tao MAT DANG KY MOI, chay lai.")),
    }
    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n  {'':<18}{'bit-exact':>11}{'o lech':>9}{'Spearman':>12}{'overlap':>10}"
          f"{'ngay khac':>11}{'max|Δ|':>10}   dat")
    for t, m in ra["muc"].items():
        print(f"  {t:<18}{str(m['bit_exact']):>11}{m['n_o_lech']:>9,}"
              f"{m['spearman']:>12.9f}{m['overlap_top_n']*100:>9.2f}%"
              f"{m['n_ngay_khac']:>6}/{n_ngay:<4}{m['max_lech']:>10.6f}   {m['dat']}")
    print(f"\n  >>> {ra['ket_luan']['hanh_dong']}")
    print(f"\n  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0 if dat_tat_ca else 1


if __name__ == "__main__":
    raise SystemExit(main())
