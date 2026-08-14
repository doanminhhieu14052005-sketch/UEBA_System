"""Giai thich ket qua P9 — **KHONG phai P10**.

    python models/p9_error_analysis.py      # ~2 phut, CO NHAN, tren DEVELOPMENT

⚠️ ⚠️ TEN. `P10` DA duoc dinh nghia la nhanh onset-only §11b (dong bang 2026-08-05). Dat ten
   phan tich loi la P10 se lam hong vet kiem toan. §11b duoc **HOAN**, khong bi thay the.

⚠️ CHAY TREN DEVELOPMENT. Locked test da mo dung mot lan; doc lai alert cua no de *giai
   thich* khong phai la *chon*, nhung ranh gioi mo dan khi dao sau. Dev rong hon (42 insider,
   581 o duong so voi 28 va 385). Phan test chi trich lai so DA CO trong `p9.json`.

★ KHONG di kham pha lai thu da biet. `p9.json` da cho: +30 TP = KB1 +2 · KB2 +28 · KB3 0; va
  vi ca hai deu bat 28/28 insider nen TOAN BO TP them la ngay bo sung cua incident `copula`
  DA bat. Bon cau con lai moi dang hoi:

    1. A them nhung ngay thuoc GIAI DOAN NAO cua kb2 — dau, giua hay cuoi chien dich?
    2. VAE nhan ra LOAI BIEN DONG NAO ma `copula` bo qua?
    3. +30 TP doi lay NHUNG FP NAO bi loai?
    4. VI SAO A mat mot onset so voi `copula`?

⚠️ QUY TAC CHON VI DU DANG KY TRUOC (§3.4 cua ke hoach): moi loai lay dung ba ca theo quy tac
   CO DINH — **diem cao nhat** · **gan bien N/N+1 nhat** · **mot ca rut bang seed co dinh**.
   Khong tu chon "ba ca dep": chin vi du chi de MINH HOA, bang tong hop moi la bang chung.

⚠️ KHONG mo URL nao tu dataset (README CERT: ten mien sinh ngau nhien co the tro toi trang
   doc hai). Nam chuoi cua hau chi dung audit ngoai tuyen.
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

from ueba import hop_nhat, panel, phan_chung, store               # noqa: E402
from ueba.metrics import nhan_ngay_khoi_phat                      # noqa: E402

RA = GOC / "models" / "ket_qua"
OUT = RA / "p9_error_analysis.json"
SEED_VI_DU = 20260814


def _giai_doan(g: pd.DataFrame) -> pd.Series:
    """Vi tri tuong doi cua ngay duong trong chien dich cua chinh user do: [0, 1]."""
    d = g.loc[g["y_event"] == 1, "day"]
    if len(d) <= 1:
        return pd.Series(0.0, index=d.index)
    return (d - d.min()).dt.days / max((d.max() - d.min()).days, 1)


def main() -> int:
    t0 = time.time()
    dk = json.loads((RA / "dang_ky_p8.json").read_text(encoding="utf-8"))
    dev = store.nap(dk["nhanh"], "dev")
    z = np.load(RA / "diem" / "p8__oof_ensemble.npz")
    y = dev["y_event"].to_numpy().astype(bool)
    u = dev["user"].to_numpy()
    kb = dev["kich_ban"].to_numpy()
    day = dev["day"].to_numpy()
    kp = nhan_ngay_khoi_phat(dev)
    r = panel.role_tinh()
    role = np.array([r.get(x, "?") for x in u])
    N = hop_nhat.tran_ngay_cho_tap(dev, dk["ngan_sach_chinh_alert_moi_ngay"])

    S = {"copula": z["copula"], "vae": z["vae"],
         "max_percentile": np.maximum(z["copula"], z["vae"])}
    I = {t: hop_nhat.chon_top_n_ngay(day, v, N) for t, v in S.items()}
    Ic, Im = set(I["copula"].tolist()), set(I["max_percentile"].tolist())

    tp_c, tp_m = {i for i in Ic if y[i]}, {i for i in Im if y[i]}
    fp_c, fp_m = Ic - tp_c, Im - tp_m
    them, mat = sorted(tp_m - tp_c), sorted(tp_c - tp_m)
    fp_moi, fp_bo = sorted(fp_m - fp_c), sorted(fp_c - fp_m)

    ra: dict = {
        "loai": "p9_error_analysis__tren_DEVELOPMENT",
        "canh_bao": ("Chay tren DEV (42 insider, 581 o duong). Locked test da mo dung mot lan; "
                     "phan test chi trich so DA CO trong p9.json. KHONG phai P10 — P10 la "
                     "nhanh onset-only §11b, duoc HOAN chu khong bi thay the."),
        "chinh_sach": {"N": N, "n_ngay": int(dev["day"].nunique())},
        "quy_tac_chon_vi_du": ("dang ky truoc: diem cao nhat · gan bien N/N+1 nhat · mot ca "
                               f"rut bang seed {SEED_VI_DU}. Chin vi du chi MINH HOA."),
        "tong_quan": {
            "n_alert": len(Ic), "tp_copula": len(tp_c), "tp_max": len(tp_m),
            "tp_them": len(them), "tp_mat": len(mat),
            "fp_moi": len(fp_moi), "fp_bo": len(fp_bo),
        },
    }

    # ── CAU 1: TP them thuoc giai doan nao cua chien dich ────────────────
    gd = {}
    for i in them:
        g = dev[dev["user"] == u[i]]
        d0 = g.loc[g["y_event"] == 1, "day"]
        if len(d0) > 1:
            gd[i] = (pd.Timestamp(day[i]) - d0.min()).days / max((d0.max() - d0.min()).days, 1)
    v = np.array(list(gd.values()))
    ra["cau_1_giai_doan_kb2"] = {
        "n_do_duoc": len(v),
        "trung_vi_vi_tri_tuong_doi": float(np.median(v)) if len(v) else None,
        "phan_bo_ba_phan": {
            "dau_0_33": int((v <= 1 / 3).sum()), "giua_33_67": int(((v > 1 / 3) & (v <= 2 / 3)).sum()),
            "cuoi_67_100": int((v > 2 / 3).sum())} if len(v) else {},
        "dien_giai": ("0 = ngay duong dau tien cua chinh user do, 1 = ngay cuoi. Cho biet A "
                      "bat them o DAU chien dich (co gia tri van hanh) hay o CUOI (it hon)."),
    }

    # ── CAU 2: VAE thay loai bien dong nao ──────────────────────────────
    cot = phan_chung.cot_cua_nhanh(dk["nhanh"])
    from ueba.preprocess import TienXuLy
    X = TienXuLy.fit(dev, cot).ap_dung(dev).to_numpy(np.float64)
    nen = np.asarray(them, dtype=int)
    khac = np.array(sorted(tp_c & tp_m), dtype=int)
    if len(nen) and len(khac):
        d_ = X[nen].mean(0) - X[khac].mean(0)
        top = np.argsort(-np.abs(d_))[:10]
        ra["cau_2_vae_thay_gi"] = {
            "phuong_phap": ("so trung binh dac trung (da tien xu ly) cua TP A THEM duoc so voi "
                            "TP ca hai cung bat. ⚠️ Day la MO TA tuong quan, KHONG phai quy "
                            "nhan qua — diem copula la Mahalanobis tren quan he nhieu cot."),
            "cot_lech_nhat": [{"cot": cot[j], "chenh_trung_binh": float(d_[j])} for j in top],
        }

    # ── CAU 3: doi lay FP nao ────────────────────────────────────────────
    ra["cau_3_doi_lay_gi"] = {
        "fp_bi_loai": len(fp_bo), "fp_moi_them": len(fp_moi),
        "fp_bo_theo_role": dict(pd.Series(role[fp_bo]).value_counts().head(6)) if fp_bo else {},
        "fp_moi_theo_role": dict(pd.Series(role[fp_moi]).value_counts().head(6)) if fp_moi else {},
        "net_fp": len(fp_moi) - len(fp_bo),
    }

    # ── CAU 4: vi sao mat onset ──────────────────────────────────────────
    on_c = {i for i in Ic if kp[i]}
    on_m = {i for i in Im if kp[i]}
    mat_on = sorted(on_c - on_m)
    ct = []
    for i in mat_on:
        d_ = day == day[i]
        thu = np.flatnonzero(d_)[np.argsort(-S["max_percentile"][d_], kind="stable")]
        ct.append({"user": str(u[i]), "day": str(pd.Timestamp(day[i]).date()),
                   "kich_ban": int(kb[i]),
                   "hang_theo_max": int(np.flatnonzero(thu == i)[0]) + 1, "N": N,
                   "p_copula": float(S["copula"][i]), "p_vae": float(S["vae"][i]),
                   "p_max": float(S["max_percentile"][i]),
                   "dien_giai": ("VAE cham THAP hon copula o o nay nen `max` khong nang duoc, "
                                 "va no bi day khoi top-N boi o khac trong CUNG NGAY"
                                 if S["vae"][i] < S["copula"][i] else "khac")})
    ra["cau_4_onset_bi_mat"] = {"n": len(mat_on), "onset_copula": len(on_c),
                                "onset_max": len(on_m), "chi_tiet": ct}

    # ── phan ra: kich ban · role · tenure · bon lan ──────────────────────
    ten = dev["tenure"].to_numpy() if "tenure" in dev.columns else np.zeros(len(dev))
    ra["phan_ra"] = {
        "tp_them_theo_kich_ban": {str(int(b)): int((kb[them] == b).sum())
                                  for b in np.unique(kb[y])} if them else {},
        "tp_them_theo_role": dict(pd.Series(role[them]).value_counts().head(8)) if them else {},
        "tp_them_theo_tenure": {
            "trung_vi": float(np.median(ten[them])) if them else None,
            "trung_vi_tat_ca_o_duong": float(np.median(ten[y]))},
    }
    tx = set(hop_nhat.chon_top_n_ngay(day, S["vae"], N).tolist())
    ra["bon_lan"] = {}
    for nhan, P in (("copula_only", Im & (Ic - tx)), ("challenger_only", Im & (tx - Ic)),
                    ("ca_hai", Im & Ic & tx), ("khong_ben_nao", Im - Ic - tx)):
        i = np.array(sorted(P), dtype=int)
        ra["bon_lan"][nhan] = {
            "alert": len(P), "tp": int(y[i].sum()) if len(i) else 0,
            "precision": float(y[i].mean()) if len(i) else None}

    # ── chin vi du theo QUY TAC DA DANG KY ───────────────────────────────
    rng = np.random.default_rng(SEED_VI_DU)
    bien = {}
    for d_ in np.unique(day):
        j = np.flatnonzero(day == d_)
        thu = j[np.argsort(-S["max_percentile"][j], kind="stable")]
        bien[d_] = S["max_percentile"][thu[N]] if len(thu) > N else np.nan

    def ba_ca(tap, ten_loai):
        t_ = np.array(sorted(tap), dtype=int)
        if not len(t_):
            return []
        mg = np.array([abs(S["max_percentile"][i] - bien[day[i]]) for i in t_])
        chon = {"diem_cao_nhat": int(t_[np.argmax(S["max_percentile"][t_])]),
                "gan_bien_nhat": int(t_[np.nanargmin(mg)]),
                "rut_ngau_nhien": int(rng.choice(t_))}
        return [{"quy_tac": k, "user": str(u[i]), "day": str(pd.Timestamp(day[i]).date()),
                 "kich_ban": int(kb[i]) if y[i] else None, "role": str(role[i]),
                 "y_event": bool(y[i]), "ngay_khoi_phat": bool(kp[i]),
                 "p_copula": float(S["copula"][i]), "p_vae": float(S["vae"][i]),
                 "p_max": float(S["max_percentile"][i]),
                 "model_quyet_dinh": "copula" if S["copula"][i] >= S["vae"][i] else "vae",
                 "margin_so_voi_N+1": float(S["max_percentile"][i] - bien[day[i]]),
                 "loai": ten_loai} for k, i in chon.items()]

    fn = {i for i in np.flatnonzero(y) if i not in Im}
    ra["vi_du"] = {"TP": ba_ca(tp_m, "TP"), "FP": ba_ca(fp_m, "FP"), "FN": ba_ca(fn, "FN")}
    ra["nhan_FP_duoc_phep"] = [
        "bat thuong nhung khong co trong ground truth", "co the la hanh vi hop le",
        "co dau hieu artefact cua simulator", "khong du bang chung ket luan"]
    ra["ghi_chu_nhan_FP"] = ("*Khong co nhan doc hai* KHONG dong nghia *chac chan lanh*, va "
                            "cang KHONG dong nghia *dataset gan thieu nhan*.")

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    tq = ra["tong_quan"]
    print(f"\n  TP {tq['tp_copula']} -> {tq['tp_max']}  (+{tq['tp_them']} them, -{tq['tp_mat']} mat)")
    print(f"  FP: bo {tq['fp_bo']} · them moi {tq['fp_moi']} · net {ra['cau_3_doi_lay_gi']['net_fp']:+d}")
    g1 = ra["cau_1_giai_doan_kb2"]
    print(f"  giai doan chien dich cua TP them: {g1['phan_bo_ba_phan']}  (trung vi "
          f"{g1['trung_vi_vi_tri_tuong_doi']:.2f})" if g1["n_do_duoc"] else "")
    print(f"  onset mat: {ra['cau_4_onset_bi_mat']['n']}  "
          f"({ra['cau_4_onset_bi_mat']['onset_copula']} -> {ra['cau_4_onset_bi_mat']['onset_max']})")
    print(f"  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
