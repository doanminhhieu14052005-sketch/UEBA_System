"""Bootstrap **10.000** luot cho ca A lan B — chay SAU khi `dang_ky_p8e.json` da chot.

    python models/bootstrap_10k.py

⚠️ ⚠️ TRINH TU LA MOT PHAN CUA PHEP KIEM. Ban 1.000 luot da BI NHIN va da duoc khai
   trong `p8e`. Ban 10.000 chay SAU khi dang ky chot, va **khong duoc sua luat thang**
   du ket qua the nao. Neu 10.000 lat nguoc 1.000 thi do la mot KET QUA phai bao cao,
   khong phai mot ly do de chinh nguong.

⚠️ Vi sao can 10.000: 1.000 luot cho p-value qua tho o duoi bien Holm. Ho promotable
   chi co 2 phan tu (A, B) nen nguong Holm nho nhat la 0,05/2 = 0,025 — van can do phan
   giai tot hon 1/1000.

★ Kem theo mot phep kiem MIEN PHI cho thu dang chan P9: vector `copula` cua lat A va
  cua lat B duoc sinh o HAI TIEN TRINH KHAC NHAU, cung seed, cung phan bo fold. Neu
  chung khong trung khop bit-chinh-xac thi do chinh la "cong ① khong tai lap giua hai
  tien trinh" (§7 muc 32) — do duoc o day mien phi, tren mot doi tuong cu the.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, store                          # noqa: E402

RA = GOC / "models" / "ket_qua"
OUT = RA / "bootstrap_10k.json"
N_LAN = 10_000
SEED = 7


def chon_top_n_ngay(day: np.ndarray, diem: np.ndarray, n: int) -> np.ndarray:
    ra = []
    for d in np.unique(day):
        i = np.flatnonzero(day == d)
        ra.append(i[np.argsort(-diem[i], kind="stable")[:n]])
    return np.sort(np.concatenate(ra))


def main() -> int:
    p8e_f = RA / "dang_ky_p8e.json"
    if not p8e_f.exists():
        raise SystemExit("⛔ Chua co dang_ky_p8e.json.")
    p8e = json.loads(p8e_f.read_text(encoding="utf-8"))
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))

    t0 = time.time()
    dev = store.nap(dk["nhanh"], "dev")
    y = dev["y_event"].to_numpy().astype(bool)
    u = dev["user"].to_numpy()
    day = dev["day"].to_numpy()
    B = dk["ngan_sach_chinh_alert_moi_ngay"]
    n = max(1, int(round(hop_nhat._ty_le_ngan_sach(B) * len(dev) / dev["day"].nunique())))

    zA = np.load(RA / "diem" / "p8__oof_ensemble.npz")       # vae tren ma tran GOC
    zB = np.load(RA / "diem" / "p8v2_B__oof.npz")            # vae tren ma tran RANK

    # ── phep kiem mien phi: `copula` cua hai tien trinh co trung khop khong ──
    cA, cB = zA["copula"], zB["copula"]
    khop = bool(np.array_equal(cA, cB))
    lech = int((cA != cB).sum())
    tl = {"trung_khop_bit_chinh_xac": khop, "n_o_lech": lech,
          "ty_le_o_lech": lech / len(cA),
          "max_abs_lech": float(np.max(np.abs(cA - cB))),
          "spearman": float(pd.Series(cA).corr(pd.Series(cB), method="spearman")),
          "ghi_chu": ("`copula` cua lat A va lat B sinh o HAI TIEN TRINH khac nhau, cung "
                      "seed, cung phan bo fold. Lech = bang chung truc tiep cho §7 muc 32.")}
    print(f"  ── tai lap giua hai tien trinh (`copula` cua A vs cua B) ──")
    print(f"     trung khop bit-chinh-xac: {khop}   ·   o lech: {lech:,}/{len(cA):,}"
          f"   ·   Spearman {tl['spearman']:.9f}\n", flush=True)

    S = {"copula": cA,
         "A_max(copula,vae_goc)": np.maximum(cA, zA["vae"]),
         "vae_goc": zA["vae"],
         "B_max(copula,vae_rank)": np.maximum(cB, zB["vae"]),
         "vae_rank": zB["vae"]}
    # ⚠️ `B_max` dung `cB` — copula CUA CHINH LAT B. Neu lay `cA` thi ta dang tron hai
    #    luot chay, va bat ky chenh lech nao giua hai tien trinh se bi gan nham cho `rank`.

    quan_sat, IDX = {}, {}
    for t, v in S.items():
        IDX[t] = chon_top_n_ngay(day, v, n)
        quan_sat[t] = float(y[IDX[t]].mean())

    rng = np.random.default_rng(SEED)
    us = pd.unique(u)
    chi = {x: np.flatnonzero(u == x) for x in us}
    ten = [t for t in S if t != "copula"]
    boot = {t: np.empty(N_LAN) for t in ten}
    moc = max(1, N_LAN // 20)
    for it in range(N_LAN):
        lay = rng.choice(us, size=len(us), replace=True)
        i = np.concatenate([chi[x] for x in lay])
        dd, yy = day[i], y[i]
        nn = max(1, int(round(hop_nhat._ty_le_ngan_sach(B) * len(i)
                              / max(len(np.unique(dd)), 1))))
        p0 = yy[chon_top_n_ngay(dd, S["copula"][i], nn)].mean()
        for t in ten:
            boot[t][it] = yy[chon_top_n_ngay(dd, S[t][i], nn)].mean() - p0
        if (it + 1) % moc == 0:
            tb = (time.time() - t0) / (it + 1)
            print(f"     {it + 1:>6,}/{N_LAN:,} luot  ·  con ~{tb * (N_LAN - it - 1) / 60:.0f} phut",
                  flush=True)

    ra = {"loai": "bootstrap_10k_sau_dang_ky", "hash_dang_ky_p8e": p8e["hash_dang_ky"],
          "n_lan": N_LAN, "seed": SEED, "don_vi": "user", "nen": "copula",
          "chinh_sach": {"ten": "top-N moi ngay", "B": B, "tran_ngay": n},
          "canh_bao": ("Ban 1.000 luot DA BI NHIN va da khai trong p8e. Ban nay chay SAU "
                       "khi dang ky chot; KHONG duoc sua luat thang du ket qua the nao."),
          "tai_lap_hai_tien_trinh": tl,
          "precision": quan_sat, "muc": {}}
    for t in ten:
        v = boot[t]
        lo, hi = float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))
        # p-value hai phia, dua tren ti le luot doi dau
        p2 = 2 * min((v <= 0).mean(), (v >= 0).mean())
        ra["muc"][t] = {"quan_sat": quan_sat[t] - quan_sat["copula"],
                        "trung_binh_boot": float(v.mean()), "ci95": [lo, hi],
                        "p_hai_phia": float(min(p2, 1.0)),
                        "ty_le_luot_duong": float((v > 0).mean()),
                        "co_bang_chung": bool(lo > 0 or hi < 0)}

    # ── Holm tren ho promotable (A, B) — chi hai chinh sach hoan chinh ──
    ho = ["A_max(copula,vae_goc)", "B_max(copula,vae_rank)"]
    xs = sorted(ho, key=lambda t: ra["muc"][t]["p_hai_phia"])
    holm, bac = {}, True
    for r, t in enumerate(xs):
        ng = 0.05 / (len(ho) - r)
        ok = bac and ra["muc"][t]["p_hai_phia"] < ng
        bac = ok
        holm[t] = {"hang": r + 1, "p": ra["muc"][t]["p_hai_phia"],
                   "nguong_holm": ng, "bac_bo_H0": bool(ok)}
    ra["holm"] = {"ho": ho, "alpha": 0.05, "ket_qua": holm,
                  "ghi_chu": ("Ho chi gom CHINH SACH HOAN CHINH promotable. `vae_goc` va "
                              "`vae_rank` don la CHAN DOAN, khong vao ho, khong thang cap.")}

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  {'chinh sach':<26}{'prec':>8}{'chenh':>8}{'CI95':>22}{'p':>10}  bang chung")
    print("  " + "-" * 80)
    for t in ten:
        m = ra["muc"][t]
        print(f"  {t:<26}{quan_sat[t]*100:>7.2f}%{m['quan_sat']*100:>+8.2f}"
              f"   [{m['ci95'][0]*100:+6.2f}, {m['ci95'][1]*100:+6.2f}]"
              f"{m['p_hai_phia']:>10.4f}  {m['co_bang_chung']}")
    print(f"\n  HOLM tren ho {ho}:")
    for t, h in holm.items():
        print(f"     {t:<26} hang {h['hang']}  p {h['p']:.4f}  < {h['nguong_holm']:.4f}?"
              f"  bac bo H0: {h['bac_bo_H0']}")
    print(f"\n  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
