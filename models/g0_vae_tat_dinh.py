"""G0 — `VAE.diem()` co TAT DINH khong? **Cong chan truoc khi dong goi chinh sach A.**

    python models/g0_vae_tat_dinh.py        # ~5 phut GPU, KHONG NHAN

⚠️ ⚠️ VI SAO CONG NAY TON TAI. Ke hoach dong goi A dat ba tieu chi nghiem thu cung luc:
   (a) bundle cham lai test cho diem BIT-EXACT voi `p9__test.npz`
   (b) bat bien voi cach chia lo
   (c) CPU cho cung danh sach alert
   Ca ba deu gia dinh `diem()` la mot ham TAT DINH cua (model, X). No KHONG phai:

     `tai_tao.py::diem` rut `torch.randn_like(mu)` **L=16 lan moi dong** (Monte-Carlo
     reconstruction probability), va `torch.manual_seed` chi duoc goi trong `fit`
     (`tai_tao.py:115`), KHONG trong `diem`.

⚠️ P9 VAN DUNG. No bit-exact vi moi tien trinh chay LAI TOAN BO CHUOI (seed -> fit -> cham
   theo dung thu tu), nen trang thai RNG luc cham giong het. Dieu no CHUA BAO GIO chung minh
   la *"nap model da luu roi cham"* cho cung diem — ma do moi la thu bundle can.

★ Con so quan trong nhat cua tep nay KHONG phai `max|Δ|` tren thang diem tho, ma la **do
  chong lan DANH SACH ALERT**: diem lech 6 don vi co the chi doi vai alert sau khi qua phan vi
  va top-N/ngay. Chinh sach song hay chet o do, khong o thang tho.
"""

from __future__ import annotations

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
from ueba.models import tao                                       # noqa: E402
from ueba.models.co_ban import thu_hang_giua                      # noqa: E402
from ueba.preprocess import TienXuLy                              # noqa: E402

RA = GOC / "models" / "ket_qua"
OUT = RA / "g0_vae.json"


def _alert(day, diem, moc, n):
    """Duong ong THAT: diem tho -> phan vi (theo moc FIT) -> top-N/ngay."""
    return set(hop_nhat.chon_top_n_ngay(day, thu_hang_giua(diem, moc=moc), n).tolist())


def main() -> int:
    import torch

    t0 = time.time()
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    d = store.nap_khong_nhan(dk["nhanh"], "dev")
    cot = phan_chung.cot_cua_nhanh(dk["nhanh"])
    X = TienXuLy.fit(d, cot).ap_dung(d).to_numpy(np.float64)
    day = d["day"].to_numpy()
    N = hop_nhat.tran_ngay_cho_tap(d, dk["ngan_sach_chinh_alert_moi_ngay"])
    cuda = torch.cuda.is_available()
    print(f"\n  G0 — tinh tat dinh cua VAE.diem()   ·  {len(d):,} o  ·  top-{N}/ngay  "
          f"·  CUDA {cuda}\n", flush=True)

    # ⚠️ Dung DUNG cau hinh san xuat (1 seed) — co che RNG khong phu thuoc so seed, nhung
    #    lay epochs/latent that de con so nay noi ve chinh mo hinh se duoc dong goi.
    m = tao("vae", epochs=dk["vae_epochs"], seed=dk["vae_seed"][0])
    m.ghi_log = False
    m.fit(X, user=d["user"].to_numpy())
    print(f"  fit xong ({time.time()-t0:.0f}s)\n", flush=True)

    ra: dict = {
        "loai": "g0_tinh_tat_dinh_vae__khong_nhan",
        "canh_bao": ("`diem()` rut randn_like L=16 lan/dong tu RNG toan cuc; manual_seed chi "
                     "goi trong `fit`. Ba tieu chi nghiem thu cua bundle deu gia dinh `diem` "
                     "tat dinh — no khong phai."),
        "n_o": len(d), "tran_ngay": N, "cuda": bool(cuda),
        "vae": {"seed": dk["vae_seed"][0], "epochs": dk["vae_epochs"], "L": m.L,
                "thiet_bi": str(m.thiet_bi_)},
        "phep": {},
    }

    # moc de doi phan vi — dung CUNG mot moc cho moi phep, de chi co `diem` bien thien
    st_cpu = torch.get_rng_state()
    st_cuda = torch.cuda.get_rng_state_all() if cuda else None
    moc = m.diem(X)
    A0 = _alert(day, moc, moc, N)

    def ghi(ten, b, ghi_chu=""):
        chung = _alert(day, b, moc, N)
        ra["phep"][ten] = {
            "bit_exact": bool(np.array_equal(moc, b)),
            "max_lech_tho": float(np.abs(moc - b).max()),
            "spearman": float(spearmanr(moc, b).statistic),
            "alert_chong_lan": len(A0 & chung) / max(len(A0), 1),
            "n_alert": [len(A0), len(chung)],
            "ghi_chu": ghi_chu,
        }
        x = ra["phep"][ten]
        print(f"  {ten:<34} bit-exact {str(x['bit_exact']):<5}  max|Δ| {x['max_lech_tho']:8.4f}"
              f"  rho {x['spearman']:.6f}  alert trung {x['alert_chong_lan']*100:6.2f}%",
              flush=True)

    ghi("1_goi_lai_lan_2", m.diem(X), "cung X, cung thu tu, cung lo")

    p = np.random.default_rng(0).permutation(len(X))
    inv = np.empty_like(p)
    inv[p] = np.arange(len(p))
    ghi("2_dao_thu_tu_dong", m.diem(X[p])[inv], "dao dong roi dua ve vi tri cu")

    ghi("3_doi_co_lo", np.concatenate([m.diem(X[i:i + 5000]) for i in range(0, len(X), 5000)]),
        "lo 5000 thay vi 8192")

    ghi("4_cham_tung_ngay_rieng",
        np.concatenate([m.diem(X[day == u]) for u in np.unique(day)])[
            np.argsort(np.argsort(day, kind="stable"), kind="stable")],
        "cham tung ngay mot — dung hinh dang chay online")

    # ── HAI CACH SUA ─────────────────────────────────────────────────────
    torch.set_rng_state(st_cpu)
    if cuda:
        torch.cuda.set_rng_state_all(st_cuda)
    ghi("5_SUA_khoi_phuc_RNG_state", m.diem(X),
        "luu get_rng_state truoc khi cham, khoi phuc, cham lai")

    torch.manual_seed(20260814)
    e1 = m.diem(X)
    torch.manual_seed(20260814)
    e2 = m.diem(X)
    ra["phep"]["6_SUA_manual_seed_co_dinh"] = {
        "bit_exact_giua_hai_lan": bool(np.array_equal(e1, e2)),
        "max_lech_tho_giua_hai_lan": float(np.abs(e1 - e2).max()),
        "so_voi_ban_goc": {"max_lech_tho": float(np.abs(moc - e1).max()),
                           "spearman": float(spearmanr(moc, e1).statistic),
                           "alert_chong_lan": len(A0 & _alert(day, e1, moc, N)) / max(len(A0), 1)},
        "ghi_chu": ("manual_seed truoc moi lan cham -> tat dinh GIUA CAC LAN GOI, nhung la "
                    "mot CHUOI MAU KHAC nen KHONG tai dung duoc P9."),
    }
    x = ra["phep"]["6_SUA_manual_seed_co_dinh"]
    print(f"  {'6_SUA_manual_seed_co_dinh':<34} bit-exact {str(x['bit_exact_giua_hai_lan']):<5}"
          f"  (so voi goc: max|Δ| {x['so_voi_ban_goc']['max_lech_tho']:.4f}"
          f"  alert trung {x['so_voi_ban_goc']['alert_chong_lan']*100:.2f}%)", flush=True)

    ok_rng = ra["phep"]["5_SUA_khoi_phuc_RNG_state"]["bit_exact"]
    ok_seed = ra["phep"]["6_SUA_manual_seed_co_dinh"]["bit_exact_giua_hai_lan"]
    ra["ket_luan"] = {
        "diem_tat_dinh": ra["phep"]["1_goi_lai_lan_2"]["bit_exact"],
        "khoi_phuc_rng_dat_bit_exact": bool(ok_rng),
        "manual_seed_tat_dinh_giua_cac_lan": bool(ok_seed),
        "thiet_ke_bat_buoc": (
            "locked-replay: bundle phai luu TRANG THAI RNG bat ngay truoc tung `diem`, va "
            "cham voi CUNG thu tu dong + CUNG co lo. Che do van hanh: manual_seed theo NGAY "
            "+ sap user trong ngay -> bat bien lo, nhung la chuoi mau KHAC nen P9 KHONG xac "
            "nhan che do do."),
        "cpu_khong_tai_dung_duoc_P9": (
            "randn_like tren CUDA dung RNG cua CUDA; CPU co chuoi khac. Bundle CAN CUDA de "
            "locked-replay. Tren CPU van chay va van tat dinh, nhung cho danh sach alert KHAC."),
    }
    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  >>> diem() tat dinh: {ra['ket_luan']['diem_tat_dinh']}   ·   "
          f"khoi phuc RNG dat bit-exact: {ok_rng}")
    print(f"  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
