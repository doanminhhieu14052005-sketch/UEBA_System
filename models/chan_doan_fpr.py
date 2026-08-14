"""Chan doan: FP den TU DAU, va giam FPR bang cach nao -> `models/ket_qua/chan_doan_fpr.json`.

    python models/chan_doan_fpr.py          # ~5 phut

⚠️ CHAY TREN DEVELOPMENT, dung diem OOF da co. Thuan CHAN DOAN — khong chon cau hinh nao,
   khong dat nguong moi, khong dung locked test.

Bon phep do, moi phep tra loi mot cau:

  ①  "Giam FPR" nghia la gi duoi top-N/ngay?          -> duong cong ngan sach
  ②  Diem co bi lech theo SO CHIEU SONG cua user?      -> loi hieu chuan
  ③  FP co phai o "bat thuong toan cuc, binh thuong
     voi chinh user" khong?                            -> phan vi trong-user
  ④  Cau truc phu thuoc rieng cua user co gay FP?      -> va NHIEU cua phep do do

⚠️ ⚠️ Phep ④ la mot bai hoc ve NHIEU: tuong quan tho cho -0,72 (nguoc chieu gia thuyet),
   nhung `lech_phu_thuoc` tuong quan -0,98 voi SO COT SONG — no do MUC DO SUY BIEN chu khong
   do cau truc. Kiem soat roi thi dau DOI NGUOC. Nghich ly Simpson.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, phan_chung, store                       # noqa: E402
from ueba.metrics import nhan_ngay_khoi_phat                       # noqa: E402
from ueba.models import tao                                        # noqa: E402
from ueba.preprocess import TienXuLy                               # noqa: E402

RA = GOC / "models" / "ket_qua"
OUT = RA / "chan_doan_fpr.json"
SEED = 20260814

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


def _cdf_trai(A, M):
    R = np.empty_like(A)
    for j in range(A.shape[1]):
        m = np.sort(M[:, j])
        R[:, j] = (np.searchsorted(m, A[:, j], "left")
                   + np.searchsorted(m, A[:, j], "right")) / (2.0 * len(m))
    return R


def main() -> int:
    t0 = time.time()
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    dev = store.nap(dk["nhanh"], "dev")
    cot = phan_chung.cot_cua_nhanh(dk["nhanh"])
    Xdf = TienXuLy.fit(dev, cot).ap_dung(dev)
    X = Xdf.to_numpy(np.float64)
    u, day = dev["user"].to_numpy(), dev["day"].to_numpy()
    y = dev["y_event"].to_numpy().astype(bool)
    ins = dev["la_insider"].to_numpy().astype(bool)
    kp = nhan_ngay_khoi_phat(dev)
    z = np.load(RA / "diem" / "p8__oof_ensemble.npz")
    A = np.maximum(z["copula"], z["vae"])
    n_am = int((~y).sum())

    ra = {
        "loai": "chan_doan_fpr__DEVELOPMENT__mo_ta",
        "canh_bao": ("Chay tren DEVELOPMENT voi diem OOF da co. Thuan chan doan: KHONG chon "
                     "cau hinh, KHONG dat nguong moi, KHONG dung locked test."),
        "co_mau": {"n_o": len(y), "n_duong": int(y.sum()), "n_am": n_am,
                   "n_user": int(len(np.unique(u))), "n_ngay": int(len(np.unique(day))),
                   "n_cot": X.shape[1]},
    }

    # ══ ① duong cong ngan sach ══════════════════════════════════════════
    print("\n  [1/4] duong cong ngan sach", flush=True)
    bang = []
    for N in (1, 2, 3, 4, 5):
        I = hop_nhat.chon_top_n_ngay(day, A, N)
        tp, fp = int(y[I].sum()), int((~y[I]).sum())
        bang.append({
            "N": N, "n_alert": int(len(I)), "tp": tp, "fp": fp,
            "precision": float(y[I].mean()), "fpr_co_dien": fp / n_am,
            "incident": [len({x for x in u[I][y[I]]}), int(len(set(u[y])))],
            "onset": [int(kp[I].sum()), int(kp.sum())]})
    for i in range(1, len(bang)):
        bang[i]["fp_them_moi_tp_them"] = float(
            (bang[i]["fp"] - bang[i - 1]["fp"]) / max(bang[i]["tp"] - bang[i - 1]["tp"], 1))
    ra["1_duong_cong_ngan_sach"] = {
        "chinh_sach": "A = max(copula, vae), OOF 5 fold",
        "bang": bang,
        "y_nghia": ("Duoi top-N/ngay so alert la HANG SO theo cau tao. Nen FPR co dien "
                    "(FP/tong am) chi chay trong mot dai rat hep va KHONG phai truc dieu "
                    "khien duoc. Tang precision o CUNG N chi doi FP lay TP 1:1 — tai analyst "
                    "khong doi. Cach DUY NHAT giam SO FP that su la giam N."),
    }
    # diem goi: N nho nhat van giu nguyen incident VA onset cua N dang dung
    N0 = dk["ngan_sach_chinh_alert_moi_ngay"] and 3
    hien = next(b for b in bang if b["N"] == 3)
    goi = None
    for b in bang:
        if b["N"] < 3 and b["incident"] == hien["incident"] and b["onset"] == hien["onset"]:
            goi = b
            break
    if goi:
        ra["1_duong_cong_ngan_sach"]["diem_goi"] = {
            "N_hien_tai": 3, "N_goi": goi["N"],
            "fp_giam": hien["fp"] - goi["fp"],
            "fp_giam_ty_le": (hien["fp"] - goi["fp"]) / hien["fp"],
            "tp_mat": hien["tp"] - goi["tp"],
            "precision_tang_diem": (goi["precision"] - hien["precision"]) * 100,
            "incident_khong_doi": True, "onset_khong_doi": True,
            "ghi_chu": ("TP mat deu la NGAY LAP LAI cua incident da bat — incident recall va "
                        "onset khong suy giam mot don vi nao.")}

    # ══ ② loi hieu chuan theo so chieu song ═════════════════════════════
    print("  [2/4] hieu chuan theo so chieu song", flush=True)
    k_u = {}
    for uu in np.unique(u):
        j = np.flatnonzero(u == uu)
        k_u[uu] = int((X[j].std(0) > 1e-9).sum())
    k = np.array([k_u[x] for x in u])
    tho = tao("copula").fit(X).diem(X)          # ⚠️ IN-SAMPLE — chi de do HINH DANG
    g = pd.DataFrame({"k": k, "tho": tho}).groupby("k").agg(
        n_o=("tho", "size"), tho_tv=("tho", "median"))
    g = g[g["n_o"] >= 500]
    rho_k, p_k = stats.spearmanr(g.index, g["tho_tv"])
    I3 = hop_nhat.chon_top_n_ngay(day, A, 3)
    ra["2_hieu_chuan_theo_so_chieu"] = {
        "n_cot_toan_bo": X.shape[1],
        "n_cot_song_trung_vi": int(np.median(list(k_u.values()))),
        "rho_k_va_diem_tho": float(rho_k), "p": float(p_k),
        "bang": [{"k": int(a), "n_o": int(r["n_o"]), "diem_tho_trung_vi": float(r["tho_tv"])}
                 for a, r in g.iterrows()],
        "k_trung_vi_cua_alert": float(np.median(k[I3])),
        "k_trung_vi_dan_so": float(np.median(k)),
        "y_nghia": ("Mahalanobis tinh tren DU cot, nhung mot user dien hinh chi co mot phan "
                    "so cot thuc su bien thien. User nhieu chieu song duoc diem cao hon MOT "
                    "CACH HE THONG, bat ke co bat thuong hay khong. `thu_hang_giua` chuyen "
                    "sang phan vi TOAN CUC nen bao toan thu tu — khong sua duoc dieu do. "
                    "Day la LOI HIEU CHUAN, khong phai phat hien ve hanh vi."),
        "canh_bao_do": ("`diem_tho` o day tinh IN-SAMPLE (fit toan dev roi cham chinh no) — "
                        "chi dung de do HINH DANG cua quan he k <-> diem. KHONG duoc dung de "
                        "so precision voi bat ky cau hinh OOF nao; do lac quan in-sample cua "
                        "`copula` da do duoc la +0,65 diem."),
    }

    # ══ ③ FP co 'binh thuong voi chinh user' khong? ═════════════════════
    print("  [3/4] phan vi trong-user cua alert", flush=True)
    pv_user = np.empty(len(A))
    for uu in np.unique(u):
        j = np.flatnonzero(u == uu)
        pv_user[j] = pd.Series(A[j]).rank(pct=True, method="average").to_numpy()
    tp_i = np.array([i for i in I3 if y[i]])
    fp_i = np.array([i for i in I3 if not y[i]])
    loc = []
    for q in (0.80, 0.90, 0.95, 0.98):
        keep = np.array([i for i in I3 if pv_user[i] >= q])
        if len(keep):
            loc.append({"q": q, "n_alert": int(len(keep)), "tp": int(y[keep].sum()),
                        "precision": float(y[keep].mean()),
                        "tp_mat": int(y[I3].sum() - y[keep].sum())})
    ra["3_phan_vi_trong_user"] = {
        "tp_trung_vi": float(np.median(pv_user[tp_i])),
        "fp_trung_vi": float(np.median(pv_user[fp_i])),
        "fp_duoi_0_50_ty_le": float((pv_user[fp_i] < 0.50).mean()),
        "loc_theo_q": loc,
        "precision_nen": float(y[I3].mean()),
        "ket_luan": ("BAC BO phien ban don gian cua gia thuyet. FP con CUC DOAN HON TP so voi "
                     "chinh lich su cua ho. Ly do: tang feature DA ca nhan hoa tung cot, nen "
                     "lay phan vi trong-user cua mot diem von da ca nhan la mot phep gan don "
                     "dieu lap lai — khong them thong tin."),
    }

    # ══ ④ cau truc phu thuoc rieng — va NHIEU cua phep do ══════════════
    print("  [4/4] cau truc phu thuoc rieng tung user", flush=True)
    Z = stats.norm.ppf(np.clip(_cdf_trai(X, X), 1e-6, 1 - 1e-6))
    C0 = np.corrcoef(Z, rowvar=False)
    iu = np.triu_indices(Z.shape[1], k=1)
    dem = pd.Series(u).value_counts()
    lanh = [x for x in dem[dem >= 150].index if not ins[u == x][0]]
    r = []
    for uu in lanh:
        j = np.flatnonzero(u == uu)
        with np.errstate(invalid="ignore", divide="ignore"):
            Cu = np.corrcoef(Z[j], rowvar=False)
        d = np.abs(Cu[iu] - C0[iu])
        hl = np.isfinite(d)
        if not hl.any():
            continue
        r.append({"n_ngay": len(j), "k": k_u[uu], "lech": float(d[hl].mean()),
                  "n_alert": sum(1 for i in j if i in set(I3.tolist()))})
    df = pd.DataFrame(r)
    df["fp100"] = df["n_alert"] / df["n_ngay"] * 100
    rho_tho, p_tho = stats.spearmanr(df["lech"], df["fp100"])
    rho_nhieu, _ = stats.spearmanr(df["lech"], df["k"])
    rho_k_fp, p_k_fp = stats.spearmanr(df["k"], df["fp100"])
    theo_k = []
    for kk, gg in df.groupby("k"):
        if len(gg) < 25:
            continue
        rr, pp = stats.spearmanr(gg["lech"], gg["fp100"])
        if np.isfinite(rr):
            theo_k.append({"k": int(kk), "n_user": int(len(gg)),
                           "rho": float(rr), "p": float(pp)})
    ra["4_cau_truc_phu_thuoc"] = {
        "n_user_lanh": int(len(df)),
        "rho_tho_lech_va_fp": float(rho_tho), "p_tho": float(p_tho),
        "rho_lech_va_so_cot_song": float(rho_nhieu),
        "rho_so_cot_song_va_fp": float(rho_k_fp), "p_k_fp": float(p_k_fp),
        "sau_khi_kiem_soat_k": theo_k,
        "ket_luan": ("Tuong quan THO nguoc chieu gia thuyet, NHUNG `lech` tuong quan gan hoan "
                     "toan voi SO COT SONG — no do MUC DO SUY BIEN chu khong do cau truc. "
                     "Kiem soat theo so cot song thi dau DOI NGUOC sang duong o mot so nhom. "
                     "Nghich ly Simpson. Ket luan dung: co che CO THAT nhung YEU va KHONG "
                     "NHAT QUAN; yeu to manh hon nhieu la SO COT SONG."),
    }

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
