"""P9 tien trinh 2/2 — MO NHAN va cham diem. **CHAY DUNG MOT LAN.**

    python models/p9_cham_diem.py
    python models/p9_cham_diem.py --resume     # chi khi lan truoc chet giua chung

⚠️ ⚠️ DAY LA LAN MO LOCKED TEST DUY NHAT CUA CA DU AN. Sau khi chay: khong chinh model,
   khong doi nguong, khong doi luat thang, khong mo lan hai. `dang_ky_p9.stop_rule` da
   khai truoc ca ba ket cuc — ket qua chi viec roi vao mot trong ba.

⚠️ MARKER PHAI LA `create-new-exclusive`, khong phai "kiem chua ton tai roi ghi": hai
   tien trinh co the cung kiem thay "chua co" roi cung ghi. Dung `open(..., "x")`.

⚠️ MARKER GHI TRUOC KHI NAP NHAN. Neu ghi sau, mot lan chet giua chung se de lai trang
   thai "lan mo DA xay ra nhung he thong tuong chua" — va lan chay ke tiep se mo nhan
   THEM MOT LAN nua ma khong ai biet.

⚠️ JOIN theo (user, day), KHONG dua vi tri mang. Vi tri mang trung nhau chi vi hai loader
   tinh co cung thu tu; mot thay doi nho o loader se lam diem gan sai nhan trong im lang.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import danh_gia, hop_nhat, panel, store                 # noqa: E402
from ueba.metrics import (nhan_ngay_khoi_phat, precision_at_k)    # noqa: E402

RA = GOC / "models" / "ket_qua"
DK9 = RA / "dang_ky_p9.json"
DIEM = RA / "diem" / "p9__test.npz"
SIDE = RA / "diem" / "p9__test.json"
MARKER = RA / "p9_da_mo.json"
OUT = RA / "p9.json"


def _ghi_atomic(p: Path, o: dict) -> None:
    """Ghi qua tep tam roi `replace` — khong de lai tep JSON cut giua chung."""
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def _tao_marker_exclusive(o: dict) -> None:
    """⚠️ `open(..., 'x')` — LOI neu tep da ton tai. Day la diem cuong che 'mot lan'."""
    with open(MARKER, "x", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def _cham_tren_chi_so(df, I, y, kb, u, kp, role) -> dict:
    """⚠️ ⚠️ MOI chi so tinh TREN CHINH `I` — tap chi so ma chinh sach top-N/ngay da chon.

    KHONG truyen `diem` vao mot ham roi de ham tu lay top-k TOAN CUC: do la mot phep DOI
    GIAO THUC AM THAM. Chi benchmark phu k=385 moi duoc dung `precision_at_k`.
    """
    n = len(I)
    ins_bat = set(u[I][y[I]])
    rec = {str(int(b)): float(np.isin(np.flatnonzero(y & (kb == b)), I).sum()
                              / max((y & (kb == b)).sum(), 1))
           for b in np.unique(kb[y])}
    dem_u = pd.Series(u[I]).value_counts()
    dem_r = pd.Series(role[I]).value_counts()
    r0 = str(dem_r.index[0])
    a_sh = float((role[I] == r0).sum()) / n
    d_sh = float((y & (role == r0)).sum()) / max(int(y.sum()), 1)
    return {
        "n_canh_bao": n, "precision": float(y[I].mean()), "tp": int(y[I].sum()),
        "fp": int(n - y[I].sum()),
        "onset_operational_recall": int(kp[I].sum()), "onset_k": int(kp.sum()),
        "incident": [len(ins_bat), len(set(u[y]))],
        "macro_recall": float(np.mean(list(rec.values()))), "recall_kich_ban": rec,
        "top5_ty_le": float(dem_u.head(5).sum() / n),
        "n_user_bi_cham": int(dem_u.size),
        "role_modal": r0, "alert_share_role_modal": a_sh, "attack_share_role_modal": d_sh,
        "persona_excess": (a_sh / d_sh) if d_sh else None,
        "insider_bat_duoc": sorted(ins_bat),
    }


def _ttfa(df, I, y, u) -> dict:
    chon = np.zeros(len(df), dtype=bool)
    chon[I] = True
    d = df.assign(_chon=chon).sort_values(["user", "day"])
    rows = []
    for uu, g in d[d["user"].isin(set(u[y]))].groupby("user"):
        g = g.reset_index(drop=True)
        dh = g.index[g["y_event"] == 1]
        du = g.index[g["_chon"] & (g["y_event"] == 1)]
        rows.append({"user": uu, "kich_ban": int(g["kich_ban"].iloc[0]),
                     "ttfa": float(du[0] - dh[0]) if len(du) else float("nan")})
    f = pd.DataFrame(rows)
    return {"trung_vi": float(f["ttfa"].median()), "n_insider": len(f),
            "khong_phat_hien": int(f["ttfa"].isna().sum()),
            "trong_1_ngay": int((f["ttfa"] <= 1).sum()),
            "trong_3_ngay": int((f["ttfa"] <= 3).sum()),
            "trong_7_ngay": int((f["ttfa"] <= 7).sum()),
            "trong_14_ngay": int((f["ttfa"] <= 14).sum()),
            "trung_vi_theo_kich_ban": {str(k): float(v) for k, v in
                                       f.groupby("kich_ban")["ttfa"].median().items()}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--resume", action="store_true",
                    help="chi dung khi lan truoc chet giua chung; TOAN BO hash phai khop")
    a = ap.parse_args()

    if not DK9.exists() or not DIEM.exists() or not SIDE.exists():
        raise SystemExit("⛔ Thieu dang_ky_p9.json / p9__test.npz / sidecar. "
                         "Chay `--dang-ky-p9` roi `p9_cham.py` TRUOC.")
    dk9 = json.loads(DK9.read_text(encoding="utf-8"))
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    side = json.loads(SIDE.read_text(encoding="utf-8"))

    # ── 1. XAC MINH TRUOC KHI CHAM VAO BAT CU THU GI ─────────────────────
    assert side["hash_dang_ky_p9"] == dk9["hash_dang_ky"], "sidecar thuoc dang ky KHAC"
    assert side["hash_hang_test"] == dk9["so_lieu"]["test"]["hash_hang"], "hash_hang lech"
    nay = {t: (hashlib.md5((GOC / t).read_bytes()).hexdigest()[:16]
               if (GOC / t).exists() else None) for t in dk9["source_hashes"]}
    lech = {t: (dk9["source_hashes"][t], nay[t])
            for t in nay if dk9["source_hashes"][t] != nay[t]}
    if lech:
        raise SystemExit(
            "⛔ SOURCE HASH LECH so voi dang_ky_p9 — dang ky HET HIEU LUC:\n"
            + "\n".join(f"     {t}: {x} -> {y_}" for t, (x, y_) in lech.items())
            + "\n   Tao MAT DANG KY MOI truoc khi mo nhan.")

    z = np.load(DIEM, allow_pickle=False)
    for t, m in side["diem_md5"].items():
        assert hashlib.md5(z[t].tobytes()).hexdigest()[:16] == m, f"diem_md5 lech: {t}"

    # ── 2. MARKER — EXCLUSIVE, GHI TRUOC KHI NAP NHAN ────────────────────
    van_tay_mo = {
        "status": "started",
        "thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "hash_dang_ky_p9": dk9["hash_dang_ky"],
        "hash_score_artefact": side["diem_md5"],
        "hash_hang_test": side["hash_hang_test"],
        "source_hashes": nay,
        "tien_trinh": f"pid {os.getpid()} · {os.environ.get('USERNAME', '?')}",
    }
    if MARKER.exists():
        cu = json.loads(MARKER.read_text(encoding="utf-8"))
        if not a.resume:
            raise SystemExit(
                f"⛔ LOCKED TEST DA DUOC MO ({cu.get('status')}, {cu.get('thoi_diem')}).\n"
                "   P9 chay DUNG MOT LAN. Neu lan truoc chet giua chung, dung `--resume` "
                "— va chi chay duoc khi TOAN BO hash cu khop.\n"
                "   KHONG co `--mo-lai`: mo lai that su = VI PHAM GIAO THUC, phai ghi vao "
                "artefact va docs/P9.md.")
        for k in ("hash_dang_ky_p9", "hash_score_artefact", "hash_hang_test", "source_hashes"):
            if cu.get(k) != van_tay_mo[k]:
                raise SystemExit(
                    f"⛔ `--resume` nhung `{k}` KHAC lan truoc. Khong duoc thay model, diem "
                    f"hay dang ky roi resume — do la mo lan hai tra hinh.")
        if cu.get("status") == "completed":
            raise SystemExit("⛔ Lan truoc da HOAN TAT. Khong co gi de resume.")
        print(f"  ⚠️ --resume: tiep tuc lan mo dang do ({cu['thoi_diem']}), hash KHOP\n")
    else:
        _tao_marker_exclusive(van_tay_mo)
        print(f"\n  ══ MARKER 'started' da ghi. TU DAY MOI NAP NHAN. ══\n")

    t0 = time.time()
    # ── 3. ---------- CHI TU DAY MOI NAP NHAN ----------------------------
    tst = store.nap(dk["nhanh"], "test")
    assert hop_nhat.hash_hang(tst) == side["hash_hang_test"], "hash_hang test lech sau khi nap"

    # JOIN theo (user, day) — KHONG dua vi tri mang
    kh = pd.DataFrame({"user": z["user"].astype(str),
                       "day": pd.to_datetime(z["day"].astype(str))})
    for t in ("copula", "vae", "max_percentile"):
        kh[t] = z[t]
    g = tst[["user", "day"]].merge(kh, on=["user", "day"], how="left", validate="one_to_one")
    assert len(g) == len(tst), (len(g), len(tst))
    for t in ("copula", "vae", "max_percentile"):
        assert g[t].notna().all(), f"{t}: co dong khong join duoc"
    S = {t: g[t].to_numpy() for t in ("copula", "vae", "max_percentile")}

    y = tst["y_event"].to_numpy().astype(bool)
    u = tst["user"].to_numpy()
    kb = tst["kich_ban"].to_numpy()
    day = tst["day"].to_numpy()
    kp = nhan_ngay_khoi_phat(tst)
    r = panel.role_tinh()
    role = np.array([r.get(x, "?") for x in u])
    N = dk9["N_test"]
    k_bm = dk9["benchmark_phu"]["k"]

    print(f"  test {len(tst):,} o · {len(set(u))} user · {int(y.sum())} o duong · "
          f"{len(set(u[y]))} insider · N_test = {N}\n")

    # ── 4. CHAM — moi chi so tren tap chi so da chon ─────────────────────
    IDX = {t: hop_nhat.chon_top_n_ngay(day, v, N) for t, v in S.items()}
    ra = {
        "loai": "p9_locked_test__mo_mot_lan",
        "hash_dang_ky_p9": dk9["hash_dang_ky"],
        "hash_score_artefact": side["diem_md5"],
        "chinh_sach": {"ten": "top-N moi ngay", "N_test": N,
                       "n_ngay": int(tst["day"].nunique()), "n_o": len(tst)},
        "co_mau_test": {"n_o": len(tst), "n_user": int(len(set(u))),
                        "n_o_duong": int(y.sum()), "n_insider": int(len(set(u[y]))),
                        "n_ngay_khoi_phat": int(kp.sum())},
        "muc": {t: _cham_tren_chi_so(tst, I, y, kb, u, kp, role) for t, I in IDX.items()},
        "ttfa": {t: _ttfa(tst, IDX[t], y, u) for t in ("copula", "max_percentile")},
    }

    # benchmark phu — CHI cho nay moi dung top-k TOAN CUC
    ra["benchmark_phu_k_toan_cuc"] = {
        "k": k_bm, "tran_persona_test": 0.1317,
        "ghi_chu": "KHONG phai ket qua chinh — giu so sanh voi hop dong cu",
        **{t: float(precision_at_k(v, tst["y_event"], k_bm).ky_vong) for t, v in S.items()},
    }

    # ── 5. bootstrap 10.000 — chinh sach AP LAI trong tung luot ──────────
    bt = dk9["bootstrap"]
    rng = np.random.default_rng(bt["seed"])
    us = pd.unique(u)
    chi = {x: np.flatnonzero(u == x) for x in us}
    B = dk["ngan_sach_chinh_alert_moi_ngay"]
    ten_boot = [t for t in S if t != "copula"]
    boot = {t: np.empty(bt["n_lan"]) for t in ten_boot}
    moc = max(1, bt["n_lan"] // 10)
    for it in range(bt["n_lan"]):
        lay = rng.choice(us, size=len(us), replace=True)
        i = np.concatenate([chi[x] for x in lay])
        dd, yy = day[i], y[i]
        nn = max(1, int(round(hop_nhat._ty_le_ngan_sach(B) * len(i)
                              / max(len(np.unique(dd)), 1))))
        p0 = yy[hop_nhat.chon_top_n_ngay(dd, S["copula"][i], nn)].mean()
        for t in ten_boot:
            boot[t][it] = yy[hop_nhat.chon_top_n_ngay(dd, S[t][i], nn)].mean() - p0
        if (it + 1) % moc == 0:
            tb = (time.time() - t0) / (it + 1)
            print(f"     bootstrap {it+1:>6,}/{bt['n_lan']:,}  ·  con ~"
                  f"{tb*(bt['n_lan']-it-1)/60:.0f} phut", flush=True)

    ra["bootstrap"] = {"n_lan": bt["n_lan"], "seed": bt["seed"], "don_vi": "user",
                       "nen": "copula", "ghi_chu": bt["ghi_chu"]}
    for t in ten_boot:
        v = boot[t]
        lo, hi = float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))
        p2 = 2 * min((v <= 0).mean(), (v >= 0).mean())
        ra["bootstrap"][t] = {
            "quan_sat": float(ra["muc"][t]["precision"] - ra["muc"]["copula"]["precision"]),
            "trung_binh_boot": float(v.mean()), "ci95": [lo, hi],
            "p_hai_phia": float(min(p2, 1.0)),
            "co_bang_chung": bool(lo > 0 or hi < 0)}

    # ── 6. STOP RULE — doc THANG tu dang ky, khong dien giai lai ─────────
    b = ra["bootstrap"]["max_percentile"]
    sr = dk9["stop_rule"]
    if b["quan_sat"] > 0 and b["co_bang_chung"]:
        nhanh, ket = "chenh_duong_va_CI_loai_0", sr["chenh_duong_va_CI_loai_0"]
    elif b["quan_sat"] > 0:
        nhanh, ket = "chenh_duong_nhung_CI_chua_0", sr["chenh_duong_nhung_CI_chua_0"]
    else:
        nhanh, ket = "chenh_am_hoac_bang_0", sr["chenh_am_hoac_bang_0"]
    ra["stop_rule_ap_dung"] = {"nhanh": nhanh, "ket_luan": ket,
                               "nguon_luat": "dang_ky_p9.json -> stop_rule",
                               "rang_buoc": sr["moi_ket_cuc"]}
    ra["vi_pham_giao_thuc"] = False

    _ghi_atomic(OUT, ra)

    # ── 7. marker -> completed ───────────────────────────────────────────
    van_tay_mo |= {"status": "completed",
                   "thoi_diem_xong": time.strftime("%Y-%m-%dT%H:%M:%S"),
                   "hash_p9_json": hashlib.md5(OUT.read_bytes()).hexdigest()[:16]}
    _ghi_atomic(MARKER, van_tay_mo)

    # ── in ───────────────────────────────────────────────────────────────
    print(f"\n  {'chinh sach':<18}{'prec':>8}{'onset_op':>10}{'incid':>8}{'macro':>8}"
          f"{'top5':>8}{'excess':>9}")
    for t, m in ra["muc"].items():
        pe = m["persona_excess"]
        print(f"  {t:<18}{m['precision']*100:>7.2f}%"
              f"{m['onset_operational_recall']:>7}/{m['onset_k']:<2}"
              f"{m['incident'][0]:>6}/{m['incident'][1]:<2}{m['macro_recall']*100:>7.2f}%"
              f"{m['top5_ty_le']*100:>7.2f}%{(pe if pe else float('nan')):>8.2f}x")
    print()
    for t in ten_boot:
        x = ra["bootstrap"][t]
        print(f"  bootstrap {t:<16}{x['quan_sat']*100:+6.2f} diem  "
              f"CI95 [{x['ci95'][0]*100:+6.2f}, {x['ci95'][1]*100:+6.2f}]  "
              f"p {x['p_hai_phia']:.4f}  bang chung {x['co_bang_chung']}")
    print(f"\n  >>> STOP RULE: {nhanh}")
    print(f"      {ket}")
    print(f"\n  -> {OUT.relative_to(GOC)}   marker: completed   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
