"""Duong `p@k` theo k — *"dau bang"* co that su tot hon khong, va cua AI.

    python models/dinh_bang.py            # ghi models/ket_qua/dinh_bang.json

⚠️ ⚠️ DAY LA **CHAN DOAN**, KHONG PHAI MOT THI NGHIEM DA DANG KY.
   Cau hoi khoi nguon: *"trong SOC that, analyst uu tien dau bang, nen chon mo hinh xep hang
   dau bang tot nhat"*. De tra loi phai quet NHIEU gia tri `k` — va quet nhieu `k` roi chon
   mot `k` de ket luan chinh la **chon theo ket qua**. Nen tep nay:
     · KHONG duoc dung de thang cap bat cu cau hinh nao;
     · MOI con so trong day phai duoc KHAI trong dang ky ke tiep, vi chung DA BI NHIN;
     · `k` cua hop dong do luong van la 966 / 581 / 385 (`PROBLEM-DEFINITION.md`), khong doi.

⚠️ Dung diem OOF DA CACHE (`p8__oof_ensemble.npz`) — da la phan vi hieu chinh theo train cua
   TUNG fold, nen sap xep truc tiep va **khong duoc xep hang toan cuc lai** (§7 muc 15).

⚠️ `_cham_guardrail` duoc IMPORT tu `models.ensemble`, khong chep lai. Chep lai thi mot ngay
   nao do hai ban se lech nhau va tai lieu se noi khac duong ong — dung lop loi §7 muc 14.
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

from ueba import danh_gia, store                              # noqa: E402
from ueba.metrics import (bootstrap_cap_theo_user,            # noqa: E402
                          nhan_ngay_khoi_phat)

RA = GOC / "models" / "ket_qua"
NPZ = RA / "diem" / "p8__oof_ensemble.npz"
SIDE = RA / "diem" / "p8__oof_ensemble.json"
OUT = RA / "dinh_bang.json"

# ⚠️ Danh sach `k` chot TRONG CODE, khong nhan tham so dong lenh — de khong ai lang le doi
#    luoi quet cho ra ket luan mong muon. Ba moc cua hop dong (966/581/385) nam trong day.
K_QUET = (25, 50, 100, 200, 385, 581, 966, 1230, 2000)
TEN = ("copula", "vae", "F1")
N_BOOT = 1000
SEED_BOOT = 7


def _do(dev, diem, k, kp, y, u) -> dict:
    idx = np.argsort(-np.asarray(diem), kind="stable")[:k]
    tt = danh_gia.tap_trung_canh_bao(dev, diem, k)
    kb = dev["kich_ban"].to_numpy()
    return {
        "p_at_k": float(y[idx].mean()),
        # ⚠️ ⚠️ TEN NAY PHAI LA `onset_recall_n`, KHONG duoc dat la `onset_n`.
        #    `onset_n` cua guardrail da dang ky (`phan_chung.oof_ensemble.metric`) la
        #    **precision@42**: lay top-42 O, dem may o la ngay khoi phat -> copula 9/42.
        #    Cai duoi day la **recall**: trong 42 ngay khoi phat, may ngay lot top-`k`
        #    -> tai k=1230 la 42/42. Dat trung ten mot lan thi bang guardrail se in ra
        #    42/42 thay vi 9/42 va KHONG AI THAY. `ensemble.py` da ghi dung canh bao nay
        #    o cuoi `chay_rui_ro`; tep nay van suyt mac lai.
        "onset_recall_n": int(kp[idx].sum()),
        "n_user": int(len(set(u[idx]))),
        "n_insider": int(len(set(u[idx][y[idx]]))),
        "top5_ty_le": float(tt["top5_user_chiem_ty_le"]),
        "lift_role": float(tt["role_tap_trung_nhat_lift"]),
        "role_tap_trung_nhat": str(tt["role_tap_trung_nhat"]),
        "recall_kich_ban": {str(int(b)): float(
            np.isin(np.flatnonzero(y & (kb == b)), idx).sum() / (y & (kb == b)).sum())
            for b in np.unique(kb[y])},
    }


def main() -> int:
    from models.ensemble import _cham_guardrail

    t0 = time.time()
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    side = json.loads(SIDE.read_text(encoding="utf-8"))
    z = np.load(NPZ)
    dev = store.nap(dk["nhanh"], "dev")
    assert len(dev) == side["n_o"] == len(z["copula"]), "lat du lieu khong khop sidecar"

    y = dev["y_event"].to_numpy().astype(bool)
    u = dev["user"].to_numpy()
    kp = nhan_ngay_khoi_phat(dev)

    ra: dict = {
        "loai": "chan_doan_KHONG_dang_ky",
        "canh_bao": ("Quet nhieu `k`. KHONG duoc dung de thang cap. Moi so o day DA BI NHIN "
                     "va phai duoc khai trong dang ky ke tiep."),
        "nguon_diem": {"tep": NPZ.name, "sidecar": side},
        "k_hop_dong": {"toan_bo": 966, "dev": 581, "test_khoa": 385,
                       "nguon": "docs/PROBLEM-DEFINITION.md — KHONG doi"},
        "k_quet": list(K_QUET), "n_boot": N_BOOT, "seed_boot": SEED_BOOT,
        "k_onset": int(kp.sum()), "n_o": len(dev), "n_duong": int(y.sum()),
        "duong": {}, "bootstrap_cap": {},
    }

    for k in K_QUET:
        ra["duong"][str(k)] = {t: _do(dev, z[t], k, kp, y, u) for t in TEN}
        ra["bootstrap_cap"][str(k)] = {}
        for t in ("vae", "F1"):
            r = bootstrap_cap_theo_user(dev, z["copula"], z[t], k,
                                        n_lan=N_BOOT, seed=SEED_BOOT)
            ra["bootstrap_cap"][str(k)][t] = {
                "chenh_p_at_k": float(r["quan_sat"]), "ci95": [float(x) for x in r["ci95"]],
                "co_bang_chung": bool(r["co_bang_chung"])}
        print(f"  k = {k:>5,} xong ({time.time()-t0:.0f}s)", flush=True)

    # ── dao dau: dem so lan chenh `F1 - copula` doi dau khi k tang ──────────
    #    ⚠️ Day la con so PHAN BAC chinh cua tep nay. Mot loi the co that thi khong doi dau.
    d = [ra["bootstrap_cap"][str(k)]["F1"]["chenh_p_at_k"] for k in K_QUET]
    dv = [ra["bootstrap_cap"][str(k)]["vae"]["chenh_p_at_k"] for k in K_QUET]
    ra["on_dinh_dau"] = {
        "F1_tru_copula": {
            "n_doi_dau": int(sum(1 for a, b in zip(d, d[1:]) if a * b < 0)),
            "n_k_co_bang_chung": sum(
                ra["bootstrap_cap"][str(k)]["F1"]["co_bang_chung"] for k in K_QUET),
            "n_k": len(K_QUET)},
        "vae_tru_copula": {
            "n_doi_dau": int(sum(1 for a, b in zip(dv, dv[1:]) if a * b < 0)),
            "n_k_co_bang_chung": sum(
                ra["bootstrap_cap"][str(k)]["vae"]["co_bang_chung"] for k in K_QUET),
            "n_k": len(K_QUET)},
    }

    # ── guardrail tai `k` NGAN SACH cua hop dong, cham bang CHINH ham cua duong ong ──
    kc = dk["k_ngan_sach_dev"]
    M = json.loads((RA / "ensemble.json").read_text(encoding="utf-8")
                   )["phan_chung"]["oof_ensemble"]["metric"]
    ra["guardrail_oof"] = {
        "k": kc, "nen": "copula_OOF", "nguong": dk["guardrail"],
        # ⚠️ Chep NGUYEN metric da dang ky vao day de bao cao doc TU DAY, khong doc tu
        #    `duong` — hai nguon dung hai dinh nghia `onset` (xem canh bao trong `_do`).
        "metric_dang_ky": {t: M[t] for t in TEN},
        "nguon_metric": "ensemble.json -> phan_chung.oof_ensemble.metric",
    }
    for t in ("vae", "F1"):
        ra["guardrail_oof"][t] = _cham_guardrail(
            {"copula": M["copula"], "ensemble_F1": M[t]}, dk["guardrail"])
    # ⚠️ Chan cung: hai dinh nghia `onset` phai KHAC nhau o k ngan sach. Neu chung bang
    #    nhau nghia la mot trong hai da bi thay bang cai kia luc nao do.
    assert (ra["duong"][str(kc)]["copula"]["onset_recall_n"]
            != M["copula"]["onset_n"]), (
        "onset_recall_n trung onset_n — mot trong hai dinh nghia da bi thay the")

    # ── vi sao `F1` khong thua huong the manh cua `vae`: cong AND cua trung binh dieu hoa ──
    kc_i = {t: np.argsort(-z[t], kind="stable")[:kc] for t in TEN}
    ra["chong_lan_top_k"] = {
        "k": kc,
        "vae_rieng_khong_vao_F1": int(len(set(kc_i["vae"].tolist())
                                          - set(kc_i["F1"].tolist()))),
        "trong_do_la_duong": int(y[list(set(kc_i["vae"].tolist())
                                        - set(kc_i["F1"].tolist()))].sum()),
        "copula_rieng_khong_vao_F1": int(len(set(kc_i["copula"].tolist())
                                             - set(kc_i["F1"].tolist()))),
        "F1_giao_ca_hai": int(len(set(kc_i["F1"].tolist()) & set(kc_i["copula"].tolist())
                                  & set(kc_i["vae"].tolist()))),
        "ghi_chu": ("Trung binh dieu hoa cao chi khi CA HAI cao -> cong AND. O nao chi `vae` "
                    "thay thi bi dap. Do la co che khien `F1` giu phan DON canh bao (vung hai "
                    "mo hinh dong y) ma mat phan `vae` tim rieng."),
    }

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)")
    print(f"  F1-copula doi dau {ra['on_dinh_dau']['F1_tru_copula']['n_doi_dau']} lan, "
          f"co bang chung o {ra['on_dinh_dau']['F1_tru_copula']['n_k_co_bang_chung']}"
          f"/{len(K_QUET)} moc k")
    print(f"  vae-copula doi dau {ra['on_dinh_dau']['vae_tru_copula']['n_doi_dau']} lan, "
          f"co bang chung o {ra['on_dinh_dau']['vae_tru_copula']['n_k_co_bang_chung']}"
          f"/{len(K_QUET)} moc k")
    for t in ("vae", "F1"):
        g = ra["guardrail_oof"][t]
        print(f"  guardrail {t:>4}: dat={g['dat']}  truot={g['truot'] or 'khong'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
