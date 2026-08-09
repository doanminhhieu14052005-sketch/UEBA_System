"""kiem_chung.py — chay NAM phep kiem phan chung tren cau hinh da chot o P7c.

    conda activate tf-gpu
    cd E:\\VIN_SOC\\Tasks\\phase2-ueba
    python models/kiem_chung.py                    # ca 5 phep, ghi kiem_chung.json
    python models/kiem_chung.py --phep xao,khoang  # chay le

Muc tieu la lam ket luan `copula`/`ca_nhan` DO. Neu no khong do sau nam phep nay thi moi
sang P8. Neu do, ta biet som — do la thu re nhat mua duoc o giai doan nay.

⚠️ Cau hinh duoc DANG KY TRUOC va khong doi trong tep nay: `copula` · nhanh `ca_nhan`
   (g3+g5) · contamination ① · ma tran goc. Khong co vong lap thu nhieu cau hinh o day —
   do la co y, xem §6 cua MODEL-PLAN.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                       # pragma: no cover
        pass

from ueba import phan_chung, store                                  # noqa: E402
from ueba.config import CFG                                          # noqa: E402
from ueba.metrics import precision_at_k, precision_ngay_khoi_phat    # noqa: E402
from ueba.models import tao                                          # noqa: E402
from ueba.models.co_ban import thu_hang_giua                         # noqa: E402
from ueba.preprocess import TienXuLy                                 # noqa: E402

RA = Path(__file__).resolve().parent / "ket_qua"
OUT = RA / "kiem_chung.json"

MO_HINH = "copula"
NHANH_CHOT = ["g3", "g5"]        # `ca_nhan`
NHOM_DAY_DU = ["g1", "g2", "g3", "g4", "g5"]


def _moi():
    return tao(MO_HINH)


def _tong_hop_seed_theo_nhanh(nhanh=("day_du", "ca_nhan")) -> dict:
    """Gom cac luot `train.py --model vae --seed s` thanh trung binh ± do lech theo nhanh.

    ⚠️ Ly do ton tai (vong soat 2026-08-06). Bang §6.7 cua MODEL-PLAN in bon cap so
    (24,51 ± 4,02 · 29,36 ± 5,06 · 10,48 ± 6,21 · 4,29 ± 1,06) tinh tay tu 10 tep JSON
    rieng le. Chung DUNG — tinh lai khop tuyet doi — nhung khong JSON tong hop nao giu
    chung, nen `check_doc` khong canh duoc: sau nay lech di se khong co gi bao.

    ⚠️ Cac luot nay chay qua `train.py`, tuc duong ong **fit 88 cot roi loc**. Khong so
    truc tiep duoc voi `vae_seed_nghiem_ngat` (fit thang tren cot cua nhanh) — day la
    dung loi so lech ma tran ma §6.0 cam. Ghi `ma_tran` vao ket qua de nhac dieu do.
    """
    ra = {}
    for nh in nhanh:
        ps, os_ = [], []
        for p in sorted(RA.glob(f"vae__goc__c1__{nh}__s*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))["diem_tho"]
            ps.append(d["precision_at_k"]["ky_vong"])
            os_.append(d["precision_khoi_phat"]["ky_vong"])
        if len(ps) < 2:
            continue
        a, b = np.array(ps), np.array(os_)
        ra[nh] = {"n_seed": len(ps), "ma_tran": "loc_tu_88",
                  "p_at_k_tb": float(a.mean()), "p_at_k_sd": float(a.std(ddof=1)),
                  "p_at_k_min": float(a.min()), "p_at_k_max": float(a.max()),
                  "onset_tb": float(b.mean()), "onset_sd": float(b.std(ddof=1)),
                  "onset_min": float(b.min()), "onset_max": float(b.max())}
    return ra


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phep", default="all",
                    help="xao,khoang,oof,cuon,tai,seed,tuongquan  (mac dinh: all)")
    ap.add_argument("--n-fold", type=int, default=5)
    ap.add_argument("--n-lap-oof", type=int, default=5)
    ap.add_argument("--n-lan-xao", type=int, default=200)
    ap.add_argument("--seed-vae", default="1,2,3,4,5")
    a = ap.parse_args()
    TAT_CA = {"xao", "khoang", "oof", "cuon", "tai", "seed", "tuongquan"}
    phep = TAT_CA if a.phep == "all" else {x.strip() for x in a.phep.split(",")}
    la_day_du = phep == TAT_CA

    RA.mkdir(parents=True, exist_ok=True)
    dev = store.nap(NHOM_DAY_DU, "dev")
    cot_store = phan_chung.cot_cua_nhanh(NHANH_CHOT)
    k = CFG.k("dev")

    print(f"\n  KIEM CHUNG — {MO_HINH} · nhanh ca_nhan (g3+g5) · contamination ①")
    print(f"  dev {len(dev):,} o · k={k} · nguong {CFG.tran('dev')*100:.2f}% "
          f"· nen {CFG.nen('dev')*100:.4f}%")

    # ban NGHIEM NGAT: fit tien xu ly tu dau tren dung cot cua nhanh (khong loc tu 88 cot)
    X_ng, s_ng = phan_chung._ma_tran(dev, cot_store)
    d_ng = _moi().fit(X_ng).diem(X_ng)
    p_ng = precision_at_k(d_ng, dev["y_event"], k)
    kp_ng = precision_ngay_khoi_phat(dev, d_ng)

    # ban DANG DUNG trong tai lieu: fit 88 cot roi loc lay cot cua nhanh
    s88 = TienXuLy.doc()
    cot88 = [c for c in s88.cot
             if c in store.cot(NHANH_CHOT) or c not in store.cot(NHOM_DAY_DU)]
    X_loc = s88.ap_dung(dev)[cot88].to_numpy(np.float64)
    d_loc = _moi().fit(X_loc).diem(X_loc)
    p_loc = precision_at_k(d_loc, dev["y_event"], k)

    print(f"\n  ⚠️ HAI CACH DUNG MA TRAN cua cung mot nhanh:")
    print(f"     fit 88 cot roi LOC   : {X_loc.shape[1]:3} cot  p@{k} = {p_loc.ky_vong*100:6.2f}%"
          f"   <- so dang dung trong tai lieu")
    print(f"     fit TU DAU tren nhanh: {X_ng.shape[1]:3} cot  p@{k} = {p_ng.ky_vong*100:6.2f}%"
          f"   <- ban nghiem ngat")
    print(f"     -> moi phep kiem duoi day dung ban NGHIEM NGAT")

    # ⚠️ ĐỌC JSON CŨ RỒI CẬP NHẬT ĐÚNG KHOÁ, khong ghi de. Ban dau `--phep xao` se xoa sach
    #    oof/cuon/tai khoi artefact — mot lenh chay le lam mat ket qua cua lenh truoc, va
    #    khong ai biet cho toi khi `check_doc` do. Chay le gio chi cap nhat phan cua no.
    S: dict = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    S.update({"cau_hinh": {"mo_hinh": MO_HINH, "nhanh": "ca_nhan",
                            "nhom": NHANH_CHOT, "contamination": 1},
               "moc": {"k_dev": k, "nguong_dev": CFG.tran("dev"),
                       "nen_dev": CFG.nen("dev"), "n_o_dev": CFG.n_o("dev")},
               "ma_tran": {"loc_tu_88": {"n_cot": int(X_loc.shape[1]),
                                         "precision": p_loc.ky_vong},
                           "nghiem_ngat": {"n_cot": int(X_ng.shape[1]),
                                           "precision": p_ng.ky_vong,
                                           "onset": kp_ng.ky_vong}}})
    t0 = time.time()

    if "xao" in phep:
        print(f"\n  ① XAO NGAY TRONG USER ({a.n_lan_xao} lan) — tin hieu o NGAY hay o AI?", flush=True)
        r = phan_chung.xao_ngay_trong_user(dev, d_ng, k, a.n_lan_xao)
        S["xao_ngay"] = r
        print(f"     that {r['precision_that']*100:6.2f}%   xao {r['precision_xao_tb']*100:6.2f}% "
              f"[{r['precision_xao_ci95'][0]*100:.2f} .. {r['precision_xao_ci95'][1]*100:.2f}]")
        print(f"     -> {r['ty_le_tin_hieu_ngay']*100:.1f}% precision KHONG giai thich duoc bang persona")

    if "khoang" in phep:
        print("\n  ② CANH BAO THEO KHOANG CACH TOI NGAY TAN CONG DAU", flush=True)
        r = phan_chung.canh_bao_theo_khoang_cach(dev, d_ng, k)
        S["khoang_cach"] = r
        for x in r["theo_khoang"]:
            if x["ty_le_canh_bao"] is not None:
                print(f"     {x['khoang']:>7} ngay truoc  {x['n_o']:6,} o  "
                      f"canh bao {x['ty_le_canh_bao']*100:6.3f}%  ({x['n_canh_bao']})")
        print(f"     {'user lanh':>12}  {r['n_o_user_lanh']:6,} o  "
              f"canh bao {r['ty_le_canh_bao_user_lanh']*100:6.3f}%")

    if "oof" in phep:
        print(f"\n  ③ USER-OOF {a.n_fold} fold × {a.n_lap_oof} lan chia "
              f"(phan tang theo kich ban · refit tien xu ly · hieu chinh phan vi)", flush=True)
        r = phan_chung.user_oof(dev, cot_store, _moi, a.n_fold, n_lap=a.n_lap_oof)
        S["user_oof"] = r
        print(f"     p@{k} THO (ghep thang)      = {r['precision_tho_tb']*100:6.2f}%  "
              f"<- ban cu, KHONG dung lam so chinh")
        print(f"     p@{k} HIEU CHINH ★          = {r['precision_at_k']*100:6.2f}%  "
              f"[{r['precision_hieu_chinh_min']*100:.2f} .. {r['precision_hieu_chinh_max']*100:.2f}]"
              f" qua {r['n_lap']} lan chia")
        print(f"     onset {r['precision_khoi_phat']*100:.2f}%   "
              f"inc {r['incident'][0]}/{r['incident'][1]}   macro {r['macro_recall']*100:.2f}%")
        print(f"     (in-sample nghiem ngat de doi chieu: {p_ng.ky_vong*100:.2f}%)")

    if "cuon" in phep:
        print("\n  ④ ROLLING-ORIGIN NGHIEM NGAT tren nhanh ca_nhan", flush=True)
        r = phan_chung.cuon_nghiem_ngat(dev, cot_store, _moi)
        S["cuon_nghiem_ngat"] = r
        for g in r.get("goc", []):
            lo, hi = g["onset_ci95"]
            print(f"     moc {g['moc']}  train {g['n_train']:7,}  test {g['n_test']:7,}"
                  f"  k={g['k']:3}  p@k {g['precision']*100:6.2f}%")
            # ⚠️ KHONG in ti le onset tran trui: mau chi 5-22 nen mot con so mot minh
            #    se bi doc thanh xu huong. Luon kem `n_bat/k'` va khoang Wilson.
            print(f"        onset {g['onset']*100:5.2f}%  ({g['n_onset_bat']}/{g['k_onset']})"
                  f"  CI95 [{lo*100:.1f} .. {hi*100:.1f}]"
                  f"   | nhan tu-suy-tren-lat-cat: k'={g['k_onset_lat_cat']} "
                  f"({g['onset_lat_cat']*100:.2f}%) -> {g['n_nhan_gia']} NHAN GIA")
        for b in r.get("bo_qua", []):
            print(f"     moc {b['moc']}  BO QUA — {b['n_duong']} ngay duong (< 30)")
        if r.get("goc"):
            print(f"     trung vi {r['trung_vi']*100:.2f}%  min {r['min']*100:.2f}%  "
                  f"max {r['max']*100:.2f}%")
        om = r.get("onset_muon") or {}
        if om:
            print(f"\n     PHAN TACH — {om['k_onset_muon']} ngay khoi phat MUON "
                  f"(sau {om['moc_cham']}), cham bang CA BA mo hinh:")
            for x in om["theo_mo_hinh"]:
                print(f"       mo hinh huan luyen den {x['mo_hinh_huan_luyen_den']} "
                      f"(train {x['n_train']:7,}) -> {x['n_bat']}/{x['k_onset']}  "
                      f"CI95 [{x['ci95'][0]*100:.1f} .. {x['ci95'][1]*100:.1f}]")
            print("       => " + ("CA BA BANG NHAU — khong phai suy giam theo thoi gian, "
                                  "ma la tap muc tieu co lai thanh nhung ca ai cung truot"
                                  if om["tat_ca_bang_nhau"] else
                                  "KHAC NHAU — suy giam theo thoi gian co the la THAT"))

    if "tai" in phep:
        print("\n  ⑤ TAI VAN HANH — top-k co dung duoc trong SOC khong?", flush=True)
        r = phan_chung.tai_van_hanh_chi_tiet(dev, d_ng, k)
        S["tai_van_hanh"] = r
        al, f = r["alert_moi_ngay"], r["fp_moi_ngay"]
        print(f"     alert/ngay  tb {al['trung_binh']:.2f}  P50 {al['p50']:.0f}  "
              f"P90 {al['p90']:.0f}  P95 {al['p95']:.0f}  P99 {al['p99']:.0f}  max {al['max']}")
        print(f"     FP/ngay     tb {f['trung_binh']:.2f}  P95 {f['p95']:.0f}  max {f['max']}")
        print(f"     ngay khong co alert nao: {r['n_ngay_khong_alert']}/{r['n_ngay_lich']}")
        print("     duong cong ngan sach (nguong dung duoc that su):")
        for x in r["duong_cong_ngan_sach"]:
            print(f"       {x['alert_moi_ngay']:2} alert/ngay -> k={x['k']:5}  "
                  f"precision {x['precision']*100:6.2f}%  recall ngay {x['recall_ngay']*100:6.2f}%")

    # ---------------------------------------------- ⑥ VAE nhieu seed + ⑦ tuong quan
    seeds = [int(x) for x in a.seed_vae.split(",")]
    DIEM = RA / "diem"
    DIEM.mkdir(parents=True, exist_ok=True)
    np.save(DIEM / "copula__ca_nhan.npy", d_ng)

    def _diem_vae(s: int) -> np.ndarray:
        """Fit VAE bang DUNG ma tran nghiem ngat ma copula dung — neu khong thi phep so
        sanh khong con apples-to-apples. Cache lai vi moi lan fit mat ~4 phut."""
        p = DIEM / f"vae__ca_nhan__s{s}.npy"
        if p.exists():
            return np.load(p)
        m = tao("vae", epochs=1000, seed=s)
        m.ghi_log = False
        m.fit(X_ng, user=dev["user"].to_numpy())
        d = m.diem(X_ng)
        np.save(p, d)
        return d

    if "seed" in phep or "tuongquan" in phep:
        print(f"\n  ⑥ VAE qua {len(seeds)} seed (ma tran nghiem ngat)", flush=True)
        dv = {s: _diem_vae(s) for s in seeds}
        v = np.array([[precision_at_k(dv[s], dev["y_event"], k).ky_vong,
                       precision_ngay_khoi_phat(dev, dv[s]).ky_vong] for s in seeds])
        S["vae_seed_nghiem_ngat"] = {
            "n_seed": len(seeds),
            "p_at_k_tb": float(v[:, 0].mean()), "p_at_k_sd": float(v[:, 0].std(ddof=1)),
            "onset_tb": float(v[:, 1].mean()), "onset_sd": float(v[:, 1].std(ddof=1))}
        print(f"     p@k {v[:,0].mean()*100:.2f}% ±{v[:,0].std(ddof=1)*100:.2f}   "
              f"onset {v[:,1].mean()*100:.2f}% ±{v[:,1].std(ddof=1)*100:.2f}")
        S["vae_seed_theo_nhanh"] = _tong_hop_seed_theo_nhanh()

    if "tuongquan" in phep:
        print("\n  ⑦ TUONG QUAN copula ↔ VAE — ensemble co dang lam khong?", flush=True)
        # ★ ENSEMBLE DUNG CACH: trung binh PHAN VI cua ca 5 VAE thanh MOT tin hieu, roi
        #   moi ghep voi copula. Ban dau ghep copula voi TUNG seed roi trung binh METRIC —
        #   do la "hieu nang trung binh cua mot ensemble 2 mo hinh", KHONG phai ensemble
        #   cua 5 seed. Trung binh score giam nhieu seed; trung binh metric thi khong.
        vae_ens = np.mean([thu_hang_giua(dv[s]) for s in seeds], axis=0)
        r = phan_chung.tuong_quan_diem(dev, d_ng, vae_ens, "copula", "vae")
        gop = (thu_hang_giua(d_ng) + vae_ens) / 2.0
        r["gop"] = {"p_at_k": precision_at_k(gop, dev["y_event"], k).ky_vong,
                    "onset": precision_ngay_khoi_phat(dev, gop).ky_vong}
        r["copula"] = {"p_at_k": p_ng.ky_vong, "onset": kp_ng.ky_vong}
        S["tuong_quan"] = r
        t2 = r["tp"]
        print(f"     Spearman toan bo {r['spearman_toan_bo']:.4f}  |  "
              f"chi tren ngay duong {r['spearman_tren_ngay_duong']:.4f}")
        print(f"     top-{k}: chong lan {r['chong_lan_topk']}  Jaccard {r['jaccard_topk']:.3f}")
        print(f"     TP: copula {t2['copula']} · vae-ens {t2['vae']} · hop {t2['hop']} "
              f"tren {r['hop_n_canh_bao']} canh bao (precision hop {r['hop_precision']*100:.2f}%)")
        print(f"     GOP cung ngan sach k={k}: p@k {r['gop']['p_at_k']*100:.2f}%  "
              f"onset {r['gop']['onset']*100:.2f}%   "
              f"(copula: {p_ng.ky_vong*100:.2f}% / {kp_ng.ky_vong*100:.2f}%)")

    OUT.write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  XONG trong {time.time()-t0:.0f}s — da ghi {OUT.name}"
          f"{'' if la_day_du else '  (chay LE — chi cap nhat phan da chay)'}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
