"""Truc `goc | rank` — no lam gi cho `copula`, va no lam gi cho `vae`?

    python models/truc_rank.py          # ghi models/ket_qua/truc_rank.json  (~25 phut GPU)

⚠️ ⚠️ CHAY O TIEN TRINH **KHONG NHAN**. Nap qua `store.nap_khong_nhan`, do bang
   `hop_nhat.tap_trung_khong_nhan`. **KHONG** do `lift_role` — no can `panel.role_tinh()`,
   tuc phai nap bang CO NHAN; docstring cua `tap_trung_khong_nhan` da cam dua no vao cong
   nay. Muon `lift_role` thi phai sang buoc co nhan va phai dang ky truoc.

⚠️ Day la mot phep **SANG**, khong phai mot thi nghiem thang cap. No tra loi dung mot cau:
   *"`rank` co go duoc benh DON canh bao cua `vae` khong?"* — va cau do khong can nhan.

★ Hai gia thuyet duoc kiem cung luc:

  (1) `copula/rank` ≡ `copula/goc` **theo cau tao**. Copula Gauss = diem chuan tac `Phi^-1`
      cua THU HANG BIEN + Mahalanobis, tuc no DA la mot phep doi thu hang; bôi them
      `MaTranThuHang` la `rank(rank(x)) = rank(x)`. Neu dung, thi dong ablation `→ rank`
      (+0,73 diem o k=1.230 ≈ 9 o) **khong phai** mot cai thien mo hinh ma la nhieu do
      QUY UOC DONG HANG — `cdf.py` da ghi manh moi nay tu P7.

  (2) `vae/rank` la O TRONG cua bang. GD4 do truc nay tren 7 mo hinh **khong co `vae`**
      (`vae_mien_cong_1`). Ma `co_ban.MaTranThuHang` sinh ra chinh vi 59 cot `rz_*` chiem
      98,4% phuong sai, va docstring cua no liet ke ro *"va ca VAE neu dung loss MSE tran"*.
      Tuc `vae` LA mo hinh ma phep doi nay duoc thiet ke de cuu, va no dang truot cong vi
      dung cai benh do.

⚠️ Lat cat dung **y het GD4** (phan vi 0,40/0,70/0,78) de so sanh duoc voi `gd4_top5_4A.csv`.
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

from ueba import hop_nhat, phan_chung, store                       # noqa: E402
from ueba.hop_nhat import k_cho_pham_vi, tap_trung_khong_nhan      # noqa: E402

RA = GOC / "models" / "ket_qua"
OUT = RA / "truc_rank.json"
SEED = (1, 2, 3, 4, 5)


def _canh(d_goc, d_rank, probe, k, nguong) -> dict:
    from scipy.stats import spearmanr
    t_g = tap_trung_khong_nhan(probe, d_goc, k, nguong)
    t_r = tap_trung_khong_nhan(probe, d_rank, k, nguong)
    s_g = set(np.argsort(-d_goc, kind="stable")[:k].tolist())
    s_r = set(np.argsort(-d_rank, kind="stable")[:k].tolist())
    return {
        "spearman": float(spearmanr(d_goc, d_rank).statistic),
        "top_k_trung": len(s_g & s_r), "k": int(k),
        "top_k_trung_ty_le": len(s_g & s_r) / k,
        "top5_goc": float(t_g["top5_user_chiem_ty_le"]),
        "top5_rank": float(t_r["top5_user_chiem_ty_le"]),
        "dat_goc": bool(t_g["dat"]), "dat_rank": bool(t_r["dat"]),
        "n_user_goc": int(t_g["n_user_bi_cham"]), "n_user_rank": int(t_r["n_user_bi_cham"]),
    }


def main() -> int:
    t0 = time.time()
    b = json.loads((RA / "dang_ky_p8b.json").read_text(encoding="utf-8"))
    ng = b["cong_hop_le_on_dinh"]
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))

    kn = store.nap_khong_nhan(["g1", "g2", "g3", "g4", "g5"], "dev")
    assert not (set(hop_nhat.COT_CAM_THAM_DO) & set(kn.columns)), "bang co cot nhan"
    assert "role" not in kn.columns, "bang co `role` — lift_role khong duoc do o day"

    ngay = np.sort(kn["day"].unique())
    n = len(ngay)
    c1, c2, c3 = ngay[int(n * 0.40)], ngay[int(n * 0.70)], ngay[int(n * 0.78)]
    fit = pd.concat([kn[kn["day"] <= c1], kn[(kn["day"] > c1) & (kn["day"] <= c2)]],
                    ignore_index=True)
    hist = kn[(kn["day"] > c2) & (kn["day"] <= c3)]
    probe = kn[kn["day"] > c3]
    k5 = k_cho_pham_vi(5, len(probe))

    ra: dict = {
        "loai": "sang_KHONG_NHAN",
        "muc_dich": ("Truc `goc|rank`: (1) `copula/rank` co khac `copula/goc` khong; "
                     "(2) `rank` co go duoc benh don canh bao cua `vae` khong."),
        "khong_do": {"lift_role": ("can `panel.role_tinh()` -> phai nap bang CO NHAN. "
                                   "`tap_trung_khong_nhan` cam dua no vao cong nay.")},
        "lat_cat": {"nguon": "y het GD4 — phan vi 0,40/0,70/0,78",
                    "fit": len(fit), "history": len(hist), "probe": len(probe), "k_B5": k5},
        "nguong_top5": ng["top5_max"], "vae_seed": list(SEED),
        "vae_epochs": dk["vae_epochs"], "copula": {}, "vae": {},
    }

    # ── gia thuyet (1): copula — 4 to hop, moi to hop mot lan goc + mot lan rank ──
    for nhanh, nhom in (("ca_nhan", ["g3", "g5"]),
                        ("day_du", ["g1", "g2", "g3", "g4", "g5"])):
        cot = phan_chung.cot_cua_nhanh(nhom)
        for bd in ("tho", "khoi_phat"):
            d = {mt: hop_nhat.NhomDuongOng("copula", mt, cot, 1).duong_ong(bd)(fit)(hist, probe)
                 for mt in ("goc", "rank")}
            ra["copula"][f"{nhanh}/{bd}"] = _canh(d["goc"], d["rank"], probe, k5,
                                                  ng["top5_max"])
            print(f"  copula/{nhanh}/{bd} xong ({time.time()-t0:.0f}s)", flush=True)

    # ── gia thuyet (2): vae — 5 seed, gop rồi mới đo (nhu cau hinh san xuat) ──
    cot = phan_chung.cot_cua_nhanh(["g3", "g5"])
    for bd in ("tho", "khoi_phat"):
        diem, theo_seed = {}, {}
        for mt in ("goc", "rank"):
            nh = hop_nhat.NhomDuongOng("vae", mt, cot, len(SEED))
            # ⚠️ `NhomDuongOng` da chay du `n_seed` va gop ben trong — day la duong ong
            #    GIONG HET cau hinh san xuat, khong phai mot bien the viet rieng cho phep do.
            diem[mt] = nh.duong_ong(bd)(fit)(hist, probe)
            print(f"  vae/{mt}/{bd} ({len(SEED)} seed) xong ({time.time()-t0:.0f}s)",
                  flush=True)
            t = tap_trung_khong_nhan(probe, diem[mt], k5, ng["top5_max"])
            theo_seed[mt] = float(t["top5_user_chiem_ty_le"])
        ra["vae"][f"ca_nhan/{bd}"] = _canh(diem["goc"], diem["rank"], probe, k5,
                                           ng["top5_max"])

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    print(f"  {'':<22}{'Spearman':>10}{'trung top-k':>13}{'top5 goc':>10}"
          f"{'top5 rank':>11}   cong (<= {ng['top5_max']})")
    for mh in ("copula", "vae"):
        for ten, r in ra[mh].items():
            print(f"  {mh + '/' + ten:<22}{r['spearman']:10.6f}"
                  f"{r['top_k_trung']:>8}/{r['k']:<4}{r['top5_goc']:10.4f}"
                  f"{r['top5_rank']:11.4f}   "
                  f"{'DAT' if r['dat_goc'] else 'truot'} -> "
                  f"{'DAT' if r['dat_rank'] else 'truot'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
