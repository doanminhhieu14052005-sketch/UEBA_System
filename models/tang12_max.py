"""Tang 1.2 — `max_percentile` co song duoi CHINH SACH VAN HANH khong?

    python models/tang12_max.py            # phan re, dung diem OOF da cache
    python models/tang12_max.py --backtest # + 4 chan troi, refit trong tung horizon (~50 phut)

⚠️ ⚠️ VI SAO PHEP NAY TON TAI. `+4,72` diem cua `max` do o `k` = 1.230 TOAN CUC. Do khong
   phai mot chinh sach van hanh: ngay hom nay khong the biet canh bao cua minh co thuoc
   top-1.230 cua ca 410 ngay hay khong. `hang_doi_theo_ngay` da ghi dung dieu do tu P8d
   (*"NGAN SACH TOAN KY KHONG PHAI CHINH SACH VAN HANH"*). Neu `+4,72` bien mat duoi
   top-N/ngay thi no la hien vat cua xep hang toan cuc, va nhanh nay dong.

⚠️ Bootstrap o day KHONG dung `bootstrap_cap_theo_user` — ham do lay top-k TOAN CUC.
   Chinh sach dang do la top-N moi NGAY, nen phai ap lai chinh sach do BEN TRONG tung
   lan tai lay mau, voi `tran` suy lai theo co mau moi (dung cong thuc cua `chay_rui_ro`).

⚠️ CO NHAN. Moi so o day tinh vao ngan sach cau hinh cua `p8e` va phai duoc khai.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import danh_gia, hop_nhat, phan_chung, store          # noqa: E402
from ueba.metrics import (incident_recall, macro_recall,        # noqa: E402
                          nhan_ngay_khoi_phat, time_to_first_alert)

RA = GOC / "models" / "ket_qua"
OUT = RA / "tang12_max.json"
N_BOOT = 1000
SEED_BOOT = 7


def tran_ngay(dev, B) -> int:
    return max(1, int(round(hop_nhat._ty_le_ngan_sach(B) * len(dev) / dev["day"].nunique())))


def chon_top_n_ngay(day: np.ndarray, diem: np.ndarray, n: int) -> np.ndarray:
    """Chinh sach: moi NGAY LICH lay `n` o diem cao nhat. Tra ve chi so vao mang goc.

    ⚠️ Dong hang -> `kind="stable"` giu thu tu hang goc, tat dinh.
    """
    t = pd.DataFrame({"_i": np.arange(len(diem)), "d": day, "s": diem})
    return np.sort(t.sort_values(["d", "s"], ascending=[True, False], kind="stable")
                   .groupby("d", sort=False).head(n)["_i"].to_numpy())


def _do(dev, idx, y, kp, kb, u, role) -> dict:
    ins_bat = set(u[idx][y[idx]])
    rec = {str(int(b)): float(np.isin(np.flatnonzero(y & (kb == b)), idx).sum()
                              / (y & (kb == b)).sum()) for b in np.unique(kb[y])}
    dem_r = pd.Series(role[idx]).value_counts()
    r0 = dem_r.index[0]
    n_duong = int(y.sum())
    a_sh = int((role[idx] == r0).sum()) / len(idx)
    d_sh = int((y & (role == r0)).sum()) / n_duong
    dem_u = pd.Series(u[idx]).value_counts()
    return {
        "n_canh_bao": int(len(idx)), "precision": float(y[idx].mean()),
        "tp": int(y[idx].sum()),
        "onset_recall_n": int(kp[idx].sum()), "onset_k": int(kp.sum()),
        "incident": [len(ins_bat), len(set(u[y]))],
        "macro_recall": float(np.mean(list(rec.values()))), "recall_kich_ban": rec,
        "top5_ty_le": float(dem_u.head(5).sum() / len(idx)),
        "role_modal": str(r0),
        "persona_excess": float(a_sh / d_sh) if d_sh else None,
        "insider_bat_duoc": sorted(ins_bat),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backtest", action="store_true",
                    help="chay them 4 chan troi voi cach gop F2 (~50 phut, refit tung horizon)")
    ap.add_argument("--backtest-copula", action="store_true",
                    help="NEN cua backtest: `copula` DON, cung 4 moc (~10 phut, khong co VAE)")
    a = ap.parse_args()

    t0 = time.time()
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    dev = store.nap(dk["nhanh"], "dev")
    z = np.load(RA / "diem" / "p8__oof_ensemble.npz")
    y = dev["y_event"].to_numpy().astype(bool)
    u = dev["user"].to_numpy()
    kb = dev["kich_ban"].to_numpy()
    day = dev["day"].to_numpy()
    kp = nhan_ngay_khoi_phat(dev)
    role = np.array([__import__("ueba.panel", fromlist=["x"]).role_tinh().get(x, "?")
                     for x in u])
    B = dk["ngan_sach_chinh_alert_moi_ngay"]
    n = tran_ngay(dev, B)

    S = {"copula": z["copula"], "vae": z["vae"],
         "max_percentile": np.maximum(z["copula"], z["vae"]),
         "mean_percentile": (z["copula"] + z["vae"]) / 2.0}
    IDX = {t: chon_top_n_ngay(day, v, n) for t, v in S.items()}

    ra: dict = {
        "loai": "co_nhan__tang_1_2",
        "chinh_sach": {"ten": "top-N moi ngay", "B": B, "tran_ngay": n,
                       "n_ngay": int(dev["day"].nunique())},
        "canh_bao": ("Do CO NHAN tren dev. Tinh vao ngan sach cau hinh cua `p8e` va phai "
                     "duoc khai. `max_percentile` da dang ky truoc 2026-08-06; cac muc khac "
                     "la doi chung."),
        "muc": {t: _do(dev, IDX[t], y, kp, kb, u, role) for t in S},
    }

    # ── 58 TP them thuoc AI, va co insider MOI khong ──────────────────────────
    ic, im = IDX["copula"], IDX["max_percentile"]
    tp_c = set(ic[y[ic]].tolist())
    tp_m = set(im[y[im]].tolist())
    them = sorted(tp_m - tp_c)
    ins_c, ins_m = set(u[ic][y[ic]]), set(u[im][y[im]])
    dem_them = pd.Series(u[them]).value_counts() if them else pd.Series(dtype=int)
    ra["quy_TP_them"] = {
        "n_tp_copula": len(tp_c), "n_tp_max": len(tp_m),
        "n_tp_them": len(them), "n_tp_mat": len(tp_c - tp_m),
        "insider_MOI": sorted(ins_m - ins_c),
        "insider_MAT": sorted(ins_c - ins_m),
        "n_insider_copula": len(ins_c), "n_insider_max": len(ins_m),
        # ⚠️ Cau hoi cua §8.2: co phai chi bat THEM NGAY cua incident `copula` DA bat?
        "tp_them_thuoc_insider_copula_DA_bat": int(
            sum(v for k_, v in dem_them.items() if k_ in ins_c)) if them else 0,
        "tp_them_thuoc_insider_copula_CHUA_bat": int(
            sum(v for k_, v in dem_them.items() if k_ not in ins_c)) if them else 0,
        "top_insider_duoc_them": {str(k_): int(v) for k_, v in dem_them.head(8).items()},
        "tp_them_theo_kich_ban": {str(int(b)): int((kb[them] == b).sum())
                                  for b in np.unique(kb[y])} if them else {},
    }

    # ── TTFA duoi CHINH SACH nay (khong phai top-k toan cuc) ──────────────────
    ra["ttfa"] = {}
    for t in ("copula", "max_percentile"):
        chon = np.zeros(len(dev), dtype=bool)
        chon[IDX[t]] = True
        d = dev.assign(_chon=chon).sort_values(["user", "day"])
        rows = []
        for uu, g in d[d["user"].isin(set(u[y]))].groupby("user"):
            g = g.reset_index(drop=True)
            dh = g.index[g["y_event"] == 1]
            du = g.index[g["_chon"] & (g["y_event"] == 1)]
            rows.append({"user": uu, "kich_ban": int(g["kich_ban"].iloc[0]),
                         "ttfa": float(du[0] - dh[0]) if len(du) else float("nan")})
        f = pd.DataFrame(rows)
        ra["ttfa"][t] = {
            "trung_vi": float(f["ttfa"].median()),
            "trung_vi_theo_kich_ban": {str(k_): float(v) for k_, v in
                                       f.groupby("kich_ban")["ttfa"].median().items()},
            "khong_phat_hien": int(f["ttfa"].isna().sum()), "n_insider": len(f),
            "phat_hien_trong_1_ngay": int((f["ttfa"] <= 1).sum()),
            "phat_hien_trong_3_ngay": int((f["ttfa"] <= 3).sum()),
            "phat_hien_trong_7_ngay": int((f["ttfa"] <= 7).sum()),
            "phat_hien_trong_14_ngay": int((f["ttfa"] <= 14).sum()),
        }

    # ── bon lan DUOI chinh sach top-N/ngay ────────────────────────────────────
    tc, tx = set(IDX["copula"].tolist()), set(chon_top_n_ngay(day, S["vae"], n).tolist())
    ra["bon_lan_duoi_chinh_sach"] = {}
    for t in ("max_percentile", "mean_percentile"):
        tt = set(IDX[t].tolist())
        d = {}
        for ten, P in (("copula_only", tt & (tc - tx)), ("challenger_only", tt & (tx - tc)),
                       ("ca_hai", tt & tc & tx), ("khong_ben_nao", tt - tc - tx)):
            if not P:
                d[ten] = {"alert": 0, "tp": 0, "fp": 0, "precision": None}
                continue
            i = np.array(sorted(P))
            tp = int(y[i].sum())
            d[ten] = {"alert": len(P), "tp": tp, "fp": len(P) - tp, "precision": tp / len(P)}
        ra["bon_lan_duoi_chinh_sach"][t] = d

    # ── paired bootstrap theo USER, ap lai CHINH SACH trong tung lan lay mau ──
    rng = np.random.default_rng(SEED_BOOT)
    us = np.array(sorted(set(u)))
    vi_tri = {x: np.flatnonzero(u == x) for x in us}
    ty_le = hop_nhat._ty_le_ngan_sach(B)
    ket = {t: [] for t in ("max_percentile", "vae", "mean_percentile")}
    for _ in range(N_BOOT):
        lay = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([vi_tri[x] for x in lay])
        dd, yy = day[idx], y[idx]
        nn = max(1, int(round(ty_le * len(idx) / len(np.unique(dd)))))
        j0 = chon_top_n_ngay(dd, S["copula"][idx], nn)
        p0 = yy[j0].mean()
        for t in ket:
            jt = chon_top_n_ngay(dd, S[t][idx], nn)
            ket[t].append(yy[jt].mean() - p0)
    ra["bootstrap_chinh_sach"] = {
        "n_lan": N_BOOT, "seed": SEED_BOOT, "don_vi": "user", "nen": "copula",
        "ghi_chu": ("Chinh sach top-N/ngay duoc AP LAI ben trong tung lan tai lay mau; "
                    "`tran` suy lai theo co mau moi. KHONG dung top-k toan cuc."),
    }
    for t, v in ket.items():
        v = np.asarray(v)
        lo, hi = np.percentile(v, [2.5, 97.5])
        ra["bootstrap_chinh_sach"][t] = {
            "quan_sat": float(ra["muc"][t]["precision"] - ra["muc"]["copula"]["precision"]),
            "trung_binh": float(v.mean()), "ci95": [float(lo), float(hi)],
            "ty_le_lan_duong": float((v > 0).mean()),
            "co_bang_chung": bool(lo > 0 or hi < 0)}

    if a.backtest:
        print("\n  backtest 4 chan troi voi cach gop F2 (max) — refit tung horizon", flush=True)
        cot = phan_chung.cot_cua_nhanh(dk["nhanh"])
        bt = dk["backtest"]
        tao_bo = hop_nhat.tao_bo_cham_ensemble(cot, seeds=tuple(dk["vae_seed"]),
                                               epochs=dk["vae_epochs"], cach="F2")
        ra["backtest_F2"] = phan_chung.backtest_van_hanh(
            dev, cot, tao_bo, B=B, f0=bt["f0"], n_calib=bt["n_calib"],
            n_test=bt["n_test"], cooldown_ngay=bt["cooldown_ngay"])

    # ⚠️ ⚠️ NEN CUA BACKTEST PHAI LA `copula`, KHONG PHAI `ensemble.json -> backtest`.
    #    Cai do la ensemble F1 — cau hinh GD5 DA LOAI. So `backtest_F2` voi no la lap lai
    #    DUNG khuyet tat ma Tang 0 muc (c) vua sua o tang rui ro: doi chieu voi mot cau
    #    hinh khong con ton tai. Chay rieng vi `chi_copula=True` khong can VAE nen re hon
    #    ~3 lan, va no la mot LUOT CHAY KHAC — khong duoc lay `chinh_sach.copula` o tren
    #    thay the, vi cai do la OOF theo user con day la cuon theo THOI GIAN.
    if a.backtest_copula:
        print("\n  backtest 4 chan troi — NEN `copula` don (khong VAE)", flush=True)
        cot = phan_chung.cot_cua_nhanh(dk["nhanh"])
        bt = dk["backtest"]
        tao_bo = hop_nhat.tao_bo_cham_ensemble(cot, seeds=tuple(dk["vae_seed"]),
                                               epochs=dk["vae_epochs"], chi_copula=True)
        ra["backtest_copula"] = phan_chung.backtest_van_hanh(
            dev, cot, tao_bo, B=B, f0=bt["f0"], n_calib=bt["n_calib"],
            n_test=bt["n_test"], cooldown_ngay=bt["cooldown_ngay"])

    # ⚠️ ⚠️ GIU LAI ket qua backtest cua luot truoc neu luot nay khong tinh lai no.
    #    `ra` duoc dung MOI moi lan chay, nen `--backtest-copula` mot minh se GHI DE mat
    #    `backtest_F2` — 33 phut GPU. Day la cung lop loi voi §7 muc 28 (mot phep kiem huy
    #    mat ket qua no dang kiem): cong cu phu tro khong duoc pha ket qua da co.
    if OUT.exists():
        cu = json.loads(OUT.read_text(encoding="utf-8"))
        for khoa in ("backtest_F2", "backtest_copula"):
            if khoa in cu and khoa not in ra:
                ra[khoa] = cu[khoa]
                print(f"  giu lai `{khoa}` cua luot truoc (khong tinh lai)", flush=True)

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n  CHINH SACH: top-{n}/ngay · {ra['chinh_sach']['n_ngay']} ngay "
          f"({time.time()-t0:.0f}s)\n")
    print(f"  {'':<17}{'alert':>7}{'prec':>8}{'onset':>8}{'incid':>8}{'macro':>8}"
          f"{'top5':>8}{'excess':>8}")
    for t, m in ra["muc"].items():
        print(f"  {t:<17}{m['n_canh_bao']:>7,}{m['precision']*100:>7.2f}%"
              f"{m['onset_recall_n']:>5}/{m['onset_k']:<2}{m['incident'][0]:>5}/"
              f"{m['incident'][1]:<2}{m['macro_recall']*100:>7.2f}%"
              f"{m['top5_ty_le']*100:>7.2f}%{m['persona_excess']:>7.2f}x")
    print()
    b = ra["bootstrap_chinh_sach"]
    for t in ("max_percentile", "vae", "mean_percentile"):
        x = b[t]
        print(f"  paired bootstrap {t:<16} {x['quan_sat']*100:+6.2f} diem  "
              f"CI95 [{x['ci95'][0]*100:+6.2f}, {x['ci95'][1]*100:+6.2f}]  "
              f"bang chung: {x['co_bang_chung']}")
    q = ra["quy_TP_them"]
    print(f"\n  TP: copula {q['n_tp_copula']} -> max {q['n_tp_max']}  "
          f"(+{q['n_tp_them']} them, -{q['n_tp_mat']} mat)")
    print(f"  insider: {q['n_insider_copula']} -> {q['n_insider_max']}   "
          f"MOI {q['insider_MOI'] or 'khong'}   MAT {q['insider_MAT'] or 'khong'}")
    print(f"  TP them thuoc insider copula DA bat  : {q['tp_them_thuoc_insider_copula_DA_bat']}")
    print(f"  TP them thuoc insider copula CHUA bat: {q['tp_them_thuoc_insider_copula_CHUA_bat']}")
    print(f"  TP them theo kich ban: {q['tp_them_theo_kich_ban']}")
    print()
    for t, v in ra["ttfa"].items():
        print(f"  TTFA {t:<16} trung vi {v['trung_vi']:.1f} ngay · khong phat hien "
              f"{v['khong_phat_hien']}/{v['n_insider']} · <=1n {v['phat_hien_trong_1_ngay']}"
              f" · <=3n {v['phat_hien_trong_3_ngay']} · <=7n {v['phat_hien_trong_7_ngay']}"
              f" · <=14n {v['phat_hien_trong_14_ngay']}")
    print(f"\n  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
