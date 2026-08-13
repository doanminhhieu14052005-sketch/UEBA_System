"""P8-v2 cau hinh **B** — `max(copula_goc, vae_rank)` duoi top-N/ngay.

    python models/p8v2_B.py            # OOF 5 fold x 5 seed  (~2-4 gio GPU)

⚠️ ⚠️ CHI CHAY SAU KHI `dang_ky_p8e.json` TON TAI. Script tu chan neu chua co — dang ky
   phai ra TRUOC khi nhin bat ky con so co nhan nao cua B (§P8-0, va la ly do ca chuoi
   bam ton tai).

★ ABLATION MOT BIEN. So voi A (`max(copula_goc, vae_goc)`), chi DUNG MOT thu doi:
  **ma tran dau vao cua VAE: `goc` -> `rank`**. Giu nguyen dac trung · fold theo user ·
  5 seed · epoch · hieu chinh output ve phan vi · ngan sach · cach danh gia.

⚠️ `copula` KHONG doi ma tran. Ly do co that chu khong phai tien nghi: copula Gauss =
   `Phi^-1` cua THU HANG BIEN, nen `rank(rank(x)) = rank(x)` — doi ma tran cho no la mot
   phep KHONG LAM GI (Spearman 0,9946-0,9991 tren ca 4 to hop, §7 muc 39). Doi ca hai se
   lam ablation khong con MOT bien.

⚠️ Cham theo HOP DONG VAN HANH (p8e §hop_dong_van_hanh), KHONG phai bo 7 rao cua `k`
   toan cuc — bo do CHI co hieu luc o tang benchmark, va duoi top-N/ngay chinh `copula`
   truot 2/7 cua no.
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

from ueba import danh_gia, hop_nhat, phan_chung, store          # noqa: E402
from ueba.metrics import (bootstrap_cap_theo_user,              # noqa: E402
                          incident_recall, macro_recall,
                          nhan_ngay_khoi_phat)

RA = GOC / "models" / "ket_qua"
OUT = RA / "p8v2_B.json"
CK = RA / "diem" / "p8v2_B__oof.npz"
CK_FOLD = RA / "diem" / "p8v2_B__oof_dang_chay.npz"    # checkpoint TUNG FOLD, xem `main`


def chon_top_n_ngay(day: np.ndarray, diem: np.ndarray, n: int) -> np.ndarray:
    """Top-`n` moi ngay lich. Dong hang -> chi so nho hon truoc (tat dinh)."""
    ra = []
    for d in np.unique(day):
        i = np.flatnonzero(day == d)
        ra.append(i[np.argsort(-diem[i], kind="stable")[:n]])
    return np.sort(np.concatenate(ra))


def _cham(dev, idx, y, kb, kp, u) -> dict:
    tt = danh_gia.tap_trung_canh_bao(dev, _diem_gia(len(dev), idx), len(idx))
    bat, tong = incident_recall(dev, _diem_gia(len(dev), idx), len(idx))
    mac, theo_kb = macro_recall(dev, _diem_gia(len(dev), idx), len(idx))
    return {"n_canh_bao": len(idx), "precision": float(y[idx].mean()),
            "tp": int(y[idx].sum()),
            "onset_operational_recall": int(kp[idx].sum()), "onset_k": int(kp.sum()),
            "incident": [bat, tong], "macro_recall": mac, "recall_kich_ban": theo_kb,
            "top5_ty_le": float(tt["top5_user_chiem_ty_le"]),
            "role_modal": str(tt["role_tap_trung_nhat"]),
            "lift_role": float(tt["role_tap_trung_nhat_lift"])}


def _diem_gia(n: int, idx: np.ndarray) -> np.ndarray:
    """Vector diem gia dat 1 tai `idx` — de dung lai `tap_trung_canh_bao`/`incident_recall`
    von nhan (diem, k) chu khong nhan mot danh sach chi so."""
    d = np.zeros(n)
    d[idx] = 1.0
    # ⚠️ pha hoa TAT DINH theo chi so, de top-k lay dung `idx` chu khong lay ngau nhien
    d[idx] += np.linspace(1e-6, 0, len(idx))
    return d


def main() -> int:
    if not (RA / "dang_ky_p8e.json").exists():
        raise SystemExit(
            "⛔ Chua co dang_ky_p8e.json. Chay `python models/ensemble.py --dang-ky-p8e` "
            "TRUOC — dang ky phai ra truoc khi nhin bat ky con so co nhan nao cua B.")
    p8e = json.loads((RA / "dang_ky_p8e.json").read_text(encoding="utf-8"))
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))

    t0 = time.time()
    dev = store.nap(dk["nhanh"], "dev")
    cot = phan_chung.cot_cua_nhanh(dk["nhanh"])
    y = dev["y_event"].to_numpy().astype(bool)
    kb = dev["kich_ban"].to_numpy()
    u = dev["user"].to_numpy()
    day = dev["day"].to_numpy()
    kp = nhan_ngay_khoi_phat(dev)
    B = dk["ngan_sach_chinh_alert_moi_ngay"]
    n = max(1, int(round(hop_nhat._ty_le_ngan_sach(B) * len(dev) / dev["day"].nunique())))
    print(f"  P8-v2 cau hinh B — max(copula_goc, vae_rank), top-{n}/ngay")
    print(f"  dang ky p8e {p8e['hash_dang_ky'][:16]}…  ·  {len(dev):,} o  ·  {len(cot)} cot\n")

    # ── OOF 5 fold: VAE tren ma tran RANK, copula tren GOC ────────────────
    tao_bo = hop_nhat.tao_bo_cham_ensemble(
        cot, seeds=tuple(dk["vae_seed"]), epochs=dk["vae_epochs"],
        cach="F2", tra_thanh_phan=True, ma_tran_vae="rank")
    # ⚠️ `checkpoint` ghi NGAY sau tung fold. Vong nay ~90 phut GPU va da bi giet giua
    #    fold 3/5 mot lan, mat sach — vi ban truoc chi ghi sau khi ca nam fold xong.
    #    Chay lai script se TU DONG bo qua cac fold da xong neu van tay khop.
    oof = phan_chung.oof_ensemble(dev, cot, tao_bo, k=dk["k_ngan_sach_dev"],
                                  n_fold=dk["oof"]["n_fold"], checkpoint=CK_FOLD)
    d = oof["diem"]
    np.savez_compressed(CK, **{t: v for t, v in d.items()})
    print(f"\n  checkpoint -> {CK.name}  ({time.time()-t0:.0f}s)")

    ra = {"loai": "p8v2_cau_hinh_B", "hash_dang_ky_p8e": p8e["hash_dang_ky"],
          "chinh_sach": {"ten": "top-N moi ngay", "B": B, "tran_ngay": n,
                         "n_ngay": int(dev["day"].nunique())},
          "ma_tran_vae": "rank", "ma_tran_copula": "goc",
          "n_fold": oof["n_fold"], "fold": oof["fold"], "muc": {}}

    # ── cham duoi CHINH SACH VAN HANH ────────────────────────────────────
    IDX = {t: chon_top_n_ngay(day, d[t], n) for t in ("copula", "vae", "F1")}
    ten_hien = {"copula": "copula", "vae": "vae_rank", "F1": "max(copula,vae_rank)"}
    for t, idx in IDX.items():
        ra["muc"][ten_hien[t]] = _cham(dev, idx, y, kb, kp, u)

    # ── bootstrap: AP LAI chinh sach trong tung luot tai lay mau ─────────
    # ⚠️ `bootstrap_cap_theo_user` lay top-k TOAN CUC nen KHONG dung duoc o day.
    rng = np.random.default_rng(7)
    us = pd.unique(u)
    chi = {x: np.flatnonzero(u == x) for x in us}
    boot = {t: [] for t in ("vae", "F1")}
    for _ in range(1000):
        lay = rng.choice(us, size=len(us), replace=True)
        i = np.concatenate([chi[x] for x in lay])
        dd, yy = day[i], y[i]
        nn = max(1, int(round(hop_nhat._ty_le_ngan_sach(B) * len(i)
                              / max(len(np.unique(dd)), 1))))
        j0 = chon_top_n_ngay(dd, d["copula"][i], nn)
        p0 = yy[j0].mean()
        for t in boot:
            jt = chon_top_n_ngay(dd, d[t][i], nn)
            boot[t].append(yy[jt].mean() - p0)
    ra["bootstrap_chinh_sach"] = {"n_lan": 1000, "seed": 7, "don_vi": "user", "nen": "copula"}
    for t, v in boot.items():
        v = np.asarray(v)
        lo, hi = float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))
        ra["bootstrap_chinh_sach"][ten_hien[t]] = {
            "quan_sat": float(ra["muc"][ten_hien[t]]["precision"]
                              - ra["muc"]["copula"]["precision"]),
            "ci95": [lo, hi], "co_bang_chung": bool(lo > 0 or hi < 0)}

    # ── CHAM HOP DONG VAN HANH — 5 muc, doc THANG tu p8e ─────────────────
    hv = p8e["hop_dong_van_hanh"]
    nen = ra["muc"]["copula"]
    ung = ra["muc"]["max(copula,vae_rank)"]
    truot = []
    if ung["precision"] <= nen["precision"]:
        truot.append("1_primary")
    if ung["incident"][0] < nen["incident"][0] - hv["2_incident_recall"]["bien_suy_giam_toi_da"]:
        truot.append("2_incident_recall")
    if (ung["onset_operational_recall"] < nen["onset_operational_recall"]
            - hv["3_onset_operational_recall"]["bien_suy_giam_toi_da"]):
        truot.append("3_onset_operational_recall")
    ra["cham_hop_dong_van_hanh"] = {
        "nguon_luat": "dang_ky_p8e.json -> hop_dong_van_hanh",
        "dat": not truot, "truot": truot,
        "ghi_chu": ("Muc 4 (macro, kb1/kb2/kb3) va muc 5 (top5, persona_excess) la BAO CAO, "
                    "KHONG phai cong — xem `muc`."),
    }

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n  {'':<24}{'prec':>8}{'onset_op':>10}{'incid':>8}{'macro':>8}{'top5':>8}")
    for t, m in ra["muc"].items():
        print(f"  {t:<24}{m['precision']*100:>7.2f}%"
              f"{m['onset_operational_recall']:>7}/{m['onset_k']:<2}"
              f"{m['incident'][0]:>6}/{m['incident'][1]:<2}"
              f"{m['macro_recall']*100:>7.2f}%{m['top5_ty_le']*100:>7.2f}%")
    print()
    for t in ("vae_rank", "max(copula,vae_rank)"):
        b = ra["bootstrap_chinh_sach"][t]
        print(f"  bootstrap {t:<24} {b['quan_sat']*100:+6.2f} diem  "
              f"CI95 [{b['ci95'][0]*100:+6.2f}, {b['ci95'][1]*100:+6.2f}]  "
              f"bang chung: {b['co_bang_chung']}")
    c = ra["cham_hop_dong_van_hanh"]
    print(f"\n  >>> HOP DONG VAN HANH: dat={c['dat']}   truot={c['truot'] or 'khong'}")
    print(f"\n  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
