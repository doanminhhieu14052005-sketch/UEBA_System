"""Lan vet MOT o `(user, ngay)` qua sau tang -> `demo/trace/*.json`.

    python models/demo_trace.py --tu-demo-ca        # 3 ca cua demo_ca.json
    python models/demo_trace.py --user JGT0221 --ngay 2010-07-15

⚠️ ⚠️ THU TU BAT BUOC: cham xong TRUOC, doc nhan SAU. `_tang0..._tang4` deu KHONG nhan
   `y_event`; nhan nap o `_tang5_nhan()` goi cuoi cung. Cung ky luat hai-tien-trinh cua P9.

⚠️ ⚠️ TEN COT PHAI LAY TU `s.ap_dung(df).columns`, **KHONG** tu `phan_chung.cot_cua_nhanh`.
   Tien xu ly bo 53 -> 42 cot, nen hai danh sach LECH NHAU tu cot bi bo dau tien tro di.
   Ban dau toi dung `cot_cua_nhanh` va bang dong gop in ra ten SAI ma van trong rat hop ly
   (`lech_mode_n_device_disconnect` thay vi `n_cap_kenh_cung_bat_thuong`). Co `assert` khoa
   lai ben duoi.

⚠️ TANG 2/3 **DOC TU ARTEFACT**, khong tinh lai — vi `VAE.diem()` khong tat dinh (cong G0):
   cham mot dong rieng rut chuoi RNG khac voi cham ca ma tran, nen `p_vae` tinh lai se lech.
   Chi TANG 4 (phan ra) moi tinh lai, va no la phep GIAI THICH chu khong phai phep cham.

⚠️ Tang 0 chi dung DEM GOP tu `panel_full` — khong ten mien, khong ten tep (R1, va lenh
   khong mo URL nao tu dataset).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import panel, phan_chung, store                          # noqa: E402
from ueba.metrics import nhan_ngay_khoi_phat                       # noqa: E402
from ueba.models.co_ban import thu_hang_giua                       # noqa: E402

RA = GOC / "models" / "ket_qua"
BUNDLE = GOC / "artefacts" / "policy_A"
OUT = GOC / "demo" / "trace"
KENH = ("n_logon_logon", "n_logon_logoff", "n_device_connect", "n_device_disconnect",
        "n_file", "n_email", "n_email_external", "n_attachments", "email_bytes",
        "n_http", "n_domain")
SO_NGAY_NEO = 60

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


# ══════════════════════════════════════════════ nap (KHONG NHAN)
def _nap():
    from ueba.models import tao
    from ueba.preprocess import TienXuLy

    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    s = TienXuLy.doc(BUNDLE / "tien_xu_ly.json")
    z = np.load(BUNDLE / "copula.npz")
    mc = tao("copula")
    mc.moc_, mc.tam_, mc.prec_ = z["moc_"], z["tam_"], z["prec_"]
    df = store.nap_khong_nhan(cf["chinh_sach"]["nhanh"], "test")
    assert not (set(df.columns) & {"y_event", "kich_ban", "la_insider"}), "lo nhan vao duong cham"
    Xdf = s.ap_dung(df)

    # ⚠️ KHOA BAI HOC: hai danh sach nay KHAC nhau. Neu mot ngay chung bang nhau thi phai
    #    xem lai — co the tien xu ly da ngung bo cot, va cach danh nhan cot phai kiem lai.
    assert len(Xdf.columns) != len(phan_chung.cot_cua_nhanh(cf["chinh_sach"]["nhanh"])), (
        "cot_cua_nhanh va cot sau tien xu ly gio BANG NHAU - xem lai cach danh ten dong gop")
    return cf, s, mc, df, Xdf


# ══════════════════════════════════════════════ tang 0
def _tang0(df: pd.DataFrame, user: str, ngay: str) -> dict:
    """Hanh vi DA TONG HOP theo user-ngay. ⚠️ KHONG phai log tho — `panel_full` da gop san."""
    pf = panel.ngay_lam_viec()
    ng = pd.Timestamp(ngay)
    o = pf[(pf["user"] == user) & (pf["day"] == ng)]
    assert len(o) == 1, f"khong tim thay {user} {ngay} trong ngay lam viec"
    o = o.iloc[0]
    neo = pf[(pf["user"] == user) & (pf["tenure"] < SO_NGAY_NEO)]
    ban = pf[pf["day"] == ng]
    r = panel.role_tinh()
    vai = r.get(user, "?")
    dong = ban[ban["user"].map(lambda u: r.get(u, "?")) == vai]

    ra = {"user": user, "ngay": ngay, "role": str(vai), "tenure": int(o["tenure"]),
          "n_ngay_neo": int(len(neo)), "n_dong_nghiep_cung_role_hom_do": int(len(dong)),
          "ghi_chu": ("Hanh vi DA TONG HOP theo (user, ngay) - khong phai log tho. Chi dem "
                      "gop; khong ten mien, khong ten tep (quy tac R1)."),
          "kenh": {}}
    for k in KENH:
        v, nb, nd = float(o[k]), float(neo[k].median()), float(dong[k].median())
        ra["kenh"][k] = {"ngay_nay": v, "neo_cua_chinh_user": nb, "trung_vi_role": nd,
                         "lan_so_voi_neo": (v / nb) if nb else None}
    return ra


# ══════════════════════════════════════════════ tang 1
def _tang1(Xdf: pd.DataFrame, i: int, cot_gop: list[str]) -> dict:
    """Vai feature tieu bieu theo HO, lay gia tri DA TIEN XU LY cua chinh o do."""
    ho = {"cá nhân": ("rz_", "phan_vi_", "lech_mode_", "chua_tung_thay_"),
          "peer / trôi dạt": ("troi_dat_", "pz_", "nhom_"),
          "xu hướng": ("ewma_", "slope_", "so_ngay_lien_tiep_"),
          "đa kênh": ("n_kenh", "n_cap_kenh", "n_events_chuan")}
    ra = {}
    for ten, tien in ho.items():
        c = [x for x in Xdf.columns if x.startswith(tien)]
        # uu tien cot co trong top dong gop, roi toi cot lech nhat
        uu = [x for x in cot_gop if x in c][:2]
        # ⚠️ ⚠️ KHONG dung `set(c) - set(uu)`: thu tu lap cua `set` KHAC NHAU GIUA CAC TIEN
        #    TRINH (hash randomization cua chuoi), nen khi hai cot cung |gia tri| thi hai lan
        #    chay chon ra hai cot khac nhau. Da do duoc: `lech_mode_n_device_disconnect` va
        #    `lech_mode_n_email` cung bang 2,0 -> JSON lech giua hai lan chay.
        #    Giu thu tu cua `Xdf.columns`, va pha hoa bang TEN COT.
        con = sorted((x for x in c if x not in uu),
                     key=lambda x: (-abs(float(Xdf.iloc[i][x])), x))[:2]
        ra[ten] = {x: float(Xdf.iloc[i][x]) for x in uu + con}
    return ra


# ══════════════════════════════════════════════ tang 2 + 3 (DOC ARTEFACT)
def _tang23(cf: dict, df: pd.DataFrame, i: int) -> dict:
    from ueba import hop_nhat
    z = np.load(RA / "diem" / "p9__test.npz")
    pc, pv, pm = z["copula"], z["vae"], z["max_percentile"]
    N = cf["N_locked_replay"]
    day = df["day"].to_numpy()
    j = np.flatnonzero(day == day[i])
    thu = j[np.argsort(-pm[j], kind="stable")]
    hang = int(np.flatnonzero(thu == i)[0]) + 1
    bien = float(pm[thu[N]]) if len(thu) > N else float("nan")
    return {
        "nguon": ("DOC TU `p9__test.npz`, khong tinh lai - `VAE.diem()` khong tat dinh nen "
                  "cham mot dong rieng se cho so khac (cong G0)."),
        "p_copula": float(pc[i]), "p_vae": float(pv[i]), "p_max": float(pm[i]),
        "model_quyet_dinh": ("both" if pc[i] == pv[i] else "copula" if pc[i] > pv[i] else "vae"),
        "y_nghia_p": ("Phan vi so voi phan phoi diem tren TAP FIT. KHONG phai xac suat tan cong: "
                      "p = 1 chi nghia la cao hon gan nhu toan bo tap fit."),
        "hang_trong_ngay": hang, "n_o_trong_ngay": int(len(j)), "N": N,
        "diem_vi_tri_N+1": bien, "margin": float(pm[i]) - bien,
        "duoc_phat": hang <= N,
        "hash_hang_khop": hop_nhat.hash_hang(df) == cf["hash_hang"]["test"],
    }


# ══════════════════════════════════════════════ tang 4 — phan ra
def _gop_copula(mc, Xdf: pd.DataFrame, i: int, moc: np.ndarray, p_luu: float) -> dict:
    """Phan ra dang toan phuong: score = sum_j D_j * (prec_ @ D)_j. CHINH XAC, khong xap xi."""
    X = Xdf.to_numpy(np.float64)
    D = mc._chuan_tac(X[i:i + 1]) - mc.tam_
    gop = (D @ mc.prec_)[0] * D[0]
    raw = float(mc.diem(X[i:i + 1])[0])
    assert abs(raw - gop.sum()) < 1e-9, f"phan ra KHONG cong dung score: {abs(raw-gop.sum()):.3e}"
    pct = float(thu_hang_giua(np.array([raw]), moc=moc)[0])
    cot = list(Xdf.columns)
    o = np.argsort(-gop, kind="stable")
    return {
        "cong_thuc": "Mahalanobis = sum_j D_j * (prec_ @ D)_j  (dang toan phuong, cong dung tong)",
        "diem_tho": raw, "tong_dong_gop": float(gop.sum()),
        "sai_so_phan_ra": float(abs(raw - gop.sum())),
        "phan_vi_tinh_lai": pct, "phan_vi_da_luu": p_luu, "khop_phan_vi": pct == p_luu,
        "tong_duong": float(gop[gop > 0].sum()), "tong_am": float(gop[gop < 0].sum()),
        "n_cot_duong": int((gop > 0).sum()), "n_cot": len(cot),
        "gop_lon_nhat": [{"cot": cot[j], "dong_gop": float(gop[j]), "z": float(D[0][j])}
                         for j in o[:8]],
        "gop_am_nhat": [{"cot": cot[j], "dong_gop": float(gop[j]), "z": float(D[0][j])}
                        for j in o[-3:][::-1]],
        "canh_bao": ("Goi la DONG GOP VAO DIEM BAT THUONG, khong phai nguyen nhan tan cong. "
                     "Mot cot co the RAT lech (z lon) ma dong gop AM, vi Mahalanobis tinh ca "
                     "quan he giua cac cot."),
    }


def _gop_vae(cf: dict, Xdf: pd.DataFrame, i: int, moc: np.lib.npyio.NpzFile,
             p_luu: float) -> dict:
    """Sai so tai tao da chuan hoa, GOP QUA CA 5 SEED cua policy."""
    import torch

    from ueba.models import tao
    X = Xdf.to_numpy(np.float64)
    seeds = cf["chinh_sach"]["vae"]["seed"]
    cot = list(Xdf.columns)
    tich = np.zeros(len(cot))
    pct_seed = []
    for sd in seeds:
        d = torch.load(BUNDLE / f"vae_seed{sd}.pt", map_location="cpu", weights_only=False)
        m = tao("vae", epochs=d["epochs_toi_da"], seed=sd)
        m.ghi_log, m.thiet_bi_ = False, "cpu"
        m.net_ = m._dung_mang(d["kien_truc"]["n_cot"])
        m.net_.load_state_dict(d["state_dict"])
        m.net_.eval()
        torch.manual_seed(sd)                    # ⚠️ co dinh de tai lap phep GIAI THICH
        xb = torch.from_numpy(X[i:i + 1].astype("float32"))
        with torch.no_grad():
            mu, logvar = m.net_(xb)
            lv = m.net_.logvar_x.clamp(-8, 8)
            acc = torch.zeros(1, len(cot))
            for _ in range(m.L):
                z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)
                acc += (xb - m.net_.dec(z)) ** 2 / torch.exp(lv)
            theo_cot = (acc / m.L).numpy()[0]
        tich += theo_cot
        # ⚠️ diem THUC cua model con cong 0,5*lv (hang so theo dong) — cong vao de doi phan vi
        raw = float(0.5 * (lv.numpy() + theo_cot).sum())
        pct_seed.append(float(thu_hang_giua(np.array([raw]), moc=moc[f"vae{sd}"])[0]))
    tb = tich / len(seeds)
    o = np.argsort(-tb, kind="stable")
    return {
        "cong_thuc": "(x - x_hat)^2 / exp(logvar_x), trung binh qua L mau va qua ca 5 seed",
        "da_bo": ("So hang 0,5*logvar_x cua NLL bi BO khoi bang vi no HANG SO THEO DONG - no "
                  "khong giai thich duoc vi sao O NAY diem cao."),
        "seed": list(seeds),
        "phan_vi_tinh_lai_tung_seed": pct_seed,
        "phan_vi_tinh_lai_trung_binh": float(np.mean(pct_seed)),
        "phan_vi_da_luu": p_luu,
        "gop_lon_nhat": [{"cot": cot[j], "sai_so_chuan_hoa": float(tb[j])} for j in o[:8]],
        "canh_bao": ("`p_vae` la TRUNG BINH CUA PHAN VI, ma phan vi la bien doi HANG don dieu "
                     "cua NLL tho. Dong gop theo cot song trong khong gian NLL nen chung KHONG "
                     "cong tuyen tinh len trung binh phan vi - bang nay giai thich NLL THO. "
                     "Va no la uoc luong Monte-Carlo (L mau), chay tren CPU voi seed co dinh, "
                     "nen phan vi tinh lai co the lech nhe so voi phan vi da luu."),
    }


# ══════════════════════════════════════════════ tang 5 — NHAN, GOI CUOI CUNG
def _tang5_nhan(cf: dict, user: str, ngay: str) -> dict:
    """⚠️ CHI goi SAU khi tang 0-4 xong. Thuan MO TA."""
    t = store.nap(cf["chinh_sach"]["nhanh"], "test")
    kp = nhan_ngay_khoi_phat(t)
    j = np.flatnonzero((t["user"].to_numpy() == user)
                       & (t["day"].to_numpy() == np.datetime64(ngay)))[0]
    y = bool(t["y_event"].to_numpy()[j])
    return {"y_event": y, "kich_ban": int(t["kich_ban"].to_numpy()[j]) if y else None,
            "ngay_khoi_phat": bool(kp[j]), "la_insider": bool(t["la_insider"].to_numpy()[j]),
            "ghi_chu": ("Nhan doc SAU khi cham xong, thuan mo ta. Test da mo dung mot lan o P9; "
                        "day KHONG phai mot phep danh gia moi."),
            "nhan_FP_duoc_phep": ["bat thuong nhung khong co trong ground truth",
                                  "co the la hanh vi hop le",
                                  "co dau hieu artefact cua simulator",
                                  "khong du bang chung ket luan"] if not y else None}


# ══════════════════════════════════════════════ in
def _in(r: dict) -> None:
    t0, t23 = r["tang0_hanh_vi"], r["tang23_diem_va_vi_tri"]
    print(f"\n{'='*72}\n  {r['user']}  {r['ngay']}  {t0['role'][:22]}  (tenure {t0['tenure']})\n{'='*72}")
    print("\nTANG 0 - hanh vi DA TONG HOP theo user-ngay (khong phai log tho)")
    print(f"  {'kenh':<22} {'ngay nay':>10} {'neo user':>10} {'tv role':>9} {'x neo':>7}")
    for k, v in t0["kenh"].items():
        ln = f"{v['lan_so_voi_neo']:.1f}x" if v["lan_so_voi_neo"] else "-"
        print(f"  {k:<22} {v['ngay_nay']:>10,.0f} {v['neo_cua_chinh_user']:>10,.0f} "
              f"{v['trung_vi_role']:>9,.0f} {ln:>7}")
    print(f"\nTANG 2 - diem  (doc tu artefact)")
    print(f"  p_copula {t23['p_copula']:.6f}   p_vae {t23['p_vae']:.6f}   "
          f"p_max {t23['p_max']:.6f}   -> {t23['model_quyet_dinh']}")
    print(f"   phan vi so voi tap fit, KHONG phai xac suat")
    print(f"\nTANG 3 - vi tri trong ngay")
    print(f"  hang {t23['hang_trong_ngay']}/{t23['n_o_trong_ngay']}  |  ngan sach N={t23['N']}")
    print(f"  diem vi tri N+1 {t23['diem_vi_tri_N+1']:.6f}  |  margin {t23['margin']:+.6f}")
    print(f"  -> {' DUOC PHAT' if t23['duoc_phat'] else ' KHONG duoc phat'}")
    g = r["tang4_dong_gop"]["copula"]
    print(f"\nTANG 4 - dong gop vao diem bat thuong  (copula, Mahalanobis {g['diem_tho']:.1f})")
    print(f"  duong {g['tong_duong']:+.1f} | am {g['tong_am']:+.1f} | "
          f"{g['n_cot_duong']}/{g['n_cot']} cot duong | sai so phan ra {g['sai_so_phan_ra']:.1e}")
    for x in g["gop_lon_nhat"][:6]:
        print(f"    {x['cot'][:36]:<36} {x['dong_gop']:>+9.1f}  z={x['z']:+.2f}")
    am = g["gop_am_nhat"][0]
    print(f"  dong gop AM lon nhat: {am['cot'][:34]} {am['dong_gop']:+.1f} (z={am['z']:+.2f})")
    print("     -> mot cot rat lech ma LAM GIAM diem")
    v = r["tang4_dong_gop"]["vae"]
    print(f"\n  vae - sai so tai tao chuan hoa, gop {len(v['seed'])} seed:")
    for x in v["gop_lon_nhat"][:5]:
        print(f"    {x['cot'][:36]:<36} {x['sai_so_chuan_hoa']:>9.3f}")
    n = r["tang5_nhan"]
    # ⚠️ ASCII thuan — xem chu thich dau tep ve loi terminal ve lai.
    nh = (f"KB{n['kich_ban']}" + (" - NGAY KHOI PHAT" if n["ngay_khoi_phat"] else "")
          ) if n["y_event"] else "KHONG co nhan doc hai"
    print(f"\nTANG 5 - nhan (doc sau cung):  {nh}\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user")
    ap.add_argument("--ngay")
    ap.add_argument("--tu-demo-ca", action="store_true",
                    help="lan vet ca CHINH cua demo_ca.json (mac dinh: chi 1 ca)")
    # ⚠️ MAC DINH CHI MOT CA. Ba ca la ~140 dong = 5 man hinh cuon tren console 80x30, va
    #    cuon nhieu la luc terminal ve lai vung scrollback -> nguoi dung thay bang "bi lap".
    #    Demo chi can MOT ca o phut 1:40-3:40; ca gioi han xem rieng bang `--ca`.
    ap.add_argument("--ca", choices=["TP_hang1", "FN_bi_cat", "FP_diem_cao_nhat"],
                    default="TP_hang1", help="chon ca khi dung --tu-demo-ca")
    ap.add_argument("--tat-ca", action="store_true", help="in ca ba ca (output dai)")
    a = ap.parse_args()

    cf, s, mc, df, Xdf = _nap()
    moc = np.load(BUNDLE / "moc_diem.npz")
    OUT.mkdir(parents=True, exist_ok=True)

    if a.tu_demo_ca:
        d = json.loads((RA / "demo_ca.json").read_text(encoding="utf-8"))
        nd = d["ngay_demo"]
        ca = [(nd["bang_top"][0], "TP_hang1"), (nd["bang_top"][d["N"]], "FN_bi_cat"),
              (d["chin_ca"]["FP"]["diem_cao_nhat"], "FP_diem_cao_nhat")]
        ds = [(x["user"], x["ngay"], t) for x, t in ca]
        if not a.tat_ca:
            ds = [x for x in ds if x[2] == a.ca]
    else:
        if not (a.user and a.ngay):
            raise SystemExit(" can --user va --ngay, hoac --tu-demo-ca")
        ds = [(a.user, a.ngay, "tu_chon")]

    u_, d_ = df["user"].to_numpy(), df["day"].to_numpy()
    for user, ngay, nhan in ds:
        k = np.flatnonzero((u_ == user) & (d_ == np.datetime64(ngay)))
        if not len(k):
            print(f"   bo qua {user} {ngay} - khong co trong tap test")
            continue
        i = int(k[0])
        t23 = _tang23(cf, df, i)
        gc = _gop_copula(mc, Xdf, i, moc["copula"], t23["p_copula"])
        gv = _gop_vae(cf, Xdf, i, moc, t23["p_vae"])
        cot_gop = [x["cot"] for x in gc["gop_lon_nhat"]]
        r = {"loai": "demo_trace", "nhan_ca": nhan, "user": user, "ngay": ngay,
             "tang0_hanh_vi": _tang0(df, user, ngay),
             "tang1_feature": _tang1(Xdf, i, cot_gop),
             "tang23_diem_va_vi_tri": t23,
             "tang4_dong_gop": {"copula": gc, "vae": gv},
             "tang5_nhan": _tang5_nhan(cf, user, ngay)}          # ⚠️ NHAN, cuoi cung
        f = OUT / f"{nhan}__{user}__{ngay}.json"
        f.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        _in(r)
        print(f"  -> {f.relative_to(GOC)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
