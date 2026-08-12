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
                          nhan_ngay_khoi_phat, precision_at_k)
from ueba.models.co_ban import dau_van_tay                    # noqa: E402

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


def toan_tu_gop(p_c: np.ndarray, p_x: np.ndarray) -> dict:
    """Nam toan tu hop nhat tren HAI vector phan vi da hieu chinh.

    ⚠️ `F1` la `mean` — TRUNG BINH CONG, khong phai trung binh dieu hoa va khong phai
       cong AND. Ten hien thi tu nay la `mean_percentile` / `max_percentile`.
    ⚠️ `min`/`product` la CHAN DOAN, KHONG duoc thang cap: chung chua tung duoc dang ky.
       `max` (= `F2`) THI CO — dang ky truoc lam gia thuyet P10' ngay 2026-08-06.
    """
    return {"copula": p_c, "vae": p_x,
            "mean_percentile": (p_c + p_x) / 2.0,
            "max_percentile": np.maximum(p_c, p_x),
            "min_percentile": np.minimum(p_c, p_x),
            "product": p_c * p_x}


DANG_KY_TRUOC = {"copula", "vae", "mean_percentile", "max_percentile"}


def bon_lan(diem, p_c, p_x, k, y, kb) -> dict:
    """Phan ra top-k thanh BON lan, kem `alert` · `TP` · `FP` · `precision` moi lan.

    ⚠️ ⚠️ LAN THU TU (`khong_ben_nao`) BI THIEU O BAN DAU va do la mot thieu sot THAT:
       mot o co the KHONG thuoc top-k cua mo hinh nao ma van duoc ensemble nang vao. So
       hoc tu bay: `mean` co 306 TP nhung 51+40+211 = 302 -> thieu 4; `min` 290 nhung
       41+30+211 = 282 -> thieu 8.
       Do duoc thi lan do la CONG THOAT PRECISION: `min` tieu 113/1.230 suat (9,2% ngan
       sach) o precision 7,1% — DUOI ca nen `copula` 24,72%. Dem TP ma khong dem SUAT DA
       TIEU thi khong thay chi phi nay, va khong thiet ke duoc quota cho E1/E2.
    """
    t = set(np.argsort(-np.asarray(diem), kind="stable")[:k].tolist())
    tc = set(np.argsort(-p_c, kind="stable")[:k].tolist())
    tx = set(np.argsort(-p_x, kind="stable")[:k].tolist())
    ra = {}
    for ten, S in (("copula_only", t & (tc - tx)), ("challenger_only", t & (tx - tc)),
                   ("ca_hai", t & tc & tx), ("khong_ben_nao", t - tc - tx)):
        if not S:
            ra[ten] = {"alert": 0, "tp": 0, "fp": 0, "precision": None, "theo_kich_ban": {}}
            continue
        i = np.array(sorted(S))
        tp = int(y[i].sum())
        ra[ten] = {"alert": len(S), "tp": tp, "fp": len(S) - tp,
                   "precision": tp / len(S),
                   "theo_kich_ban": {str(int(b)): int(((kb[i] == b) & y[i]).sum())
                                     for b in np.unique(kb[y]) if ((kb[i] == b) & y[i]).sum()}}
    ra["tong_alert"] = sum(v["alert"] for v in ra.values() if isinstance(v, dict))
    ra["tong_tp"] = sum(v["tp"] for v in ra.values() if isinstance(v, dict) and "tp" in v)
    return ra


HO_TRO_O_DUONG_MIN = 20        # role phai co >= 20 o duong moi vao RAO
HO_TRO_TY_TRONG_MIN = 0.01     # ... va >= 1,0% o dev


def persona_excess(dev, diem, k, y, role) -> dict:
    """`alert_share_r / attack_share_r` — thay `lift_role`, vi mau so phai la TI LE TAN
    CONG chu khong phai DAN SO.

    ⚠️ `lift_role` hien tai chia cho ti trong DAN SO cua role. Nhung `ITAdmin` co
       attack lift **2,24x** — tan cong THAT SU dong o do (toan bo 6 insider kb3 nam
       trong ITAdmin). Nen `vae` bi ghi 5,55x so voi tran 2,0x la so sanh sai mau so;
       con so dung la 5,55 / 2,24 = **2,48x**.
    ⚠️ Role co 0 o duong -> mau so 0 -> excess KHONG XAC DINH. Khong duoc coi la vo cung
       va khong duoc lam tron; tach thanh mot dai luong rieng CHI BAO CAO.
    ⚠️ Role qua nho (AdministrativeStaff: 0,1% o dev, attack lift 52x) dao dong qua manh
       -> chi bao cao, khong vao rao. Do la ly do co nguong ho tro.
    """
    idx = np.argsort(-np.asarray(diem), kind="stable")[:k]
    ra_role = role[idx]
    n_duong = int(y.sum())
    theo_role, khong_tan_cong = {}, 0
    for r in sorted(set(role)):
        n_al = int((ra_role == r).sum())
        n_du = int((y & (role == r)).sum())
        if n_al == 0 and n_du == 0:
            continue
        if n_du == 0:
            khong_tan_cong += n_al
            theo_role[r] = {"alert": n_al, "alert_share": n_al / k, "o_duong": 0,
                            "attack_share": 0.0, "excess": None,
                            "du_ho_tro": False, "ly_do": "khong co o duong"}
            continue
        a_sh, d_sh = n_al / k, n_du / n_duong
        theo_role[r] = {
            "alert": n_al, "alert_share": a_sh, "o_duong": n_du, "attack_share": d_sh,
            "excess": a_sh / d_sh,
            "du_ho_tro": bool(n_du >= HO_TRO_O_DUONG_MIN
                              and (role == r).mean() >= HO_TRO_TY_TRONG_MIN)}
    # RAO ap cho role duoc CANH BAO NHIEU NHAT (nhat quan voi `lift_role` dung most_common)
    modal = max(theo_role, key=lambda r: theo_role[r]["alert"]) if theo_role else None
    co_ht = {r: v for r, v in theo_role.items() if v["du_ho_tro"] and v["excess"] is not None}
    return {
        "role_modal": modal,
        "excess_modal": theo_role[modal]["excess"] if modal else None,
        "modal_du_ho_tro": theo_role[modal]["du_ho_tro"] if modal else None,
        "excess_lon_nhat_co_ho_tro": (max(co_ht.values(), key=lambda v: v["excess"])["excess"]
                                      if co_ht else None),
        "role_excess_lon_nhat": (max(co_ht, key=lambda r: co_ht[r]["excess"])
                                 if co_ht else None),
        "alert_vao_role_khong_tan_cong": khong_tan_cong,
        "ty_le_alert_role_khong_tan_cong": khong_tan_cong / k,
        "nguong_ho_tro": {"o_duong_min": HO_TRO_O_DUONG_MIN,
                          "ty_trong_min": HO_TRO_TY_TRONG_MIN},
        "theo_role": theo_role,
    }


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

    # ══ TOAN TU HOP NHAT — 7 rao + phan ra BON lan + persona excess ═══════════
    from ueba import panel
    from ueba.metrics import (incident_recall, macro_recall,  # noqa: PLC0415
                              precision_ngay_khoi_phat)

    kc = dk["k_ngan_sach_dev"]
    kb = dev["kich_ban"].to_numpy()
    role = np.array([panel.role_tinh().get(x, "?") for x in u])
    G = toan_tu_gop(z["copula"], z["vae"])
    nen = None
    ra["toan_tu"] = {"k": kc, "dang_ky_truoc": sorted(DANG_KY_TRUOC),
                     "ghi_chu": ("`F1` = `mean_percentile` = trung binh CONG. `max_percentile` "
                                 "(= `F2`) da dang ky truoc 2026-08-06; `min`/`product` thi "
                                 "KHONG — chung la chan doan, khong duoc thang cap."),
                     "muc": {}}
    for ten, v in G.items():
        p = precision_at_k(v, dev["y_event"], kc).ky_vong
        kpr = precision_ngay_khoi_phat(dev, v)
        bat, tong = incident_recall(dev, v, kc)
        mac, theo_kb = macro_recall(dev, v, kc)
        tt = danh_gia.tap_trung_canh_bao(dev, v, kc)
        if nen is None:
            nen = (p, theo_kb)
        m = {"p_at_k": float(p), "onset_n": int(round(kpr.ky_vong * kpr.k)),
             "onset_k": int(kpr.k), "incident": [int(bat), int(tong)],
             "macro_recall": float(mac), "recall_kich_ban": theo_kb,
             "top5_ty_le": float(tt["top5_user_chiem_ty_le"]),
             "lift_role": float(tt["role_tap_trung_nhat_lift"]),
             "role_tap_trung_nhat": str(tt["role_tap_trung_nhat"]),
             "persona_excess": persona_excess(dev, v, kc, y, role),
             "eligible_for_promotion": bool(ten in DANG_KY_TRUOC),
             "diem_md5": dau_van_tay(v)}
        if ten not in ("copula", "vae"):
            m["bon_lan"] = bon_lan(v, z["copula"], z["vae"], kc, y, kb)
        ra["toan_tu"]["muc"][ten] = m

    # ── nen persona: attack lift theo role — MAU SO dung cho `persona_excess` ──
    n_duong = int(y.sum())
    ra["nen_persona"] = {"n_o": len(dev), "n_duong": n_duong, "theo_role": {}}
    for r in sorted(set(role)):
        m_r = role == r
        nd = int((y & m_r).sum())
        ra["nen_persona"]["theo_role"][r] = {
            "ty_trong_dev": float(m_r.mean()), "o_duong": nd,
            "attack_lift": float((nd / n_duong) / m_r.mean()) if nd else 0.0,
            "n_insider": int(len(set(u[y & m_r]))),
            "insider_theo_kich_ban": {str(int(b)): int(len(set(u[y & m_r & (kb == b)])))
                                      for b in np.unique(kb[y]) if (y & m_r & (kb == b)).sum()},
        }

    # ── contamination: BA con so, khong phai mot ───────────────────────────────
    #    ⚠️ Ban truoc noi "dataset 7% insider" de lap luan ve rui ro Deep SVDD — SAI ~18x.
    #       Objective one-class nhin (2), khong nhin (1).
    m_ins = np.isin(u, list(set(u[y])))
    ra["contamination"] = {
        "ghi_chu": ("(1) thuc the va (2) nhan ngay KHAC NHAU ~18 lan. Objective one-class "
                    "nhin (2). Rui ro cua (3) la khac: hypersphere hoc PERSONA insider nhu "
                    "binh thuong -> GIAM phat hien, khong phai tang FP."),
        "toan_dev": {
            "n_o": len(dev), "n_user": int(len(set(u))),
            "1_thuc_the": float(len(set(u[y])) / len(set(u))),
            "2_nhan_ngay": float(y.mean()),
            "3_o_thuoc_insider": float(m_ins.mean()),
            "3b_o_insider_ngay_lanh": float((m_ins & ~y).mean())},
    }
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
