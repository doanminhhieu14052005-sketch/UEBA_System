"""Cham alert bang chinh sach **A** da dong bang. CLI van hanh.

    python models/cham_alert.py --bundle artefacts/policy_A --vao <parquet> \\
           --che-do locked-replay --ra alerts.csv
    python models/cham_alert.py --bundle artefacts/policy_A --vao <parquet> \\
           --alerts-moi-ngay 3 --ra alerts.csv
    python models/cham_alert.py --bundle artefacts/policy_A --vao <parquet> \\
           --che-do ty-le-ngay --ra alerts.csv

⚠️ ⚠️ KHONG CO MAC DINH cho ngan sach. Khong chon che do thi **bao loi**, khong doan.

★ VI SAO BA CHE DO — mot loi that da duoc do:
  `tran = round(ty_le_tren_mot_o × n_o / n_ngay)` phu thuoc CACH CHIA LO. Tren locked test,
  o moi ngay co phan bo **luong cuc**: p25 = 17 o (vung burn-in doc len), trung vi 353.
  Trung binh 235,8 nam giua hai cum va khong mo ta ngay nao.
     cham CA 411 ngay        -> N = 2   (P9 dung so nay)
     cham RIENG mot ngay     -> N = 3   ← cung ngay, cung diem, khac ket qua
  Do la hanh vi khong chap nhan duoc voi mot he thong van hanh.

  | che do            | N                                   | P9 xac nhan? |
  |-------------------|-------------------------------------|--------------|
  | locked-replay     | doc tu bundle (=2) + assert hash    | CO           |
  | alerts-moi-ngay K | hang so nguoi van hanh dat          | khong        |
  | ty-le-ngay        | N_d = max(1, round(r × o cua ngay d))| KHONG        |

⚠️ `ty-le-ngay` bat bien voi lo, nhung la **quy tac trien khai mo rong** — P9 chi xac nhan
   **top-2/ngay co dinh tren cua so test**.

⚠️ ⚠️ PHA HOA. P9 dung *"giu thu tu dong risk set"*. Voi mot tep moi, thu tu dong **tuy y**
   nen quy tac do KHONG XAC DINH. `locked-replay` assert `hash_hang` nen giu dung thu tu.
   Che do van hanh **sap (user, day)** va ghi ro da sap; CLI dem so o **dong diem o bien N**
   de biet quy tac nay co that su anh huong gi khong.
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

from ueba import hop_nhat                                          # noqa: E402
from ueba.models.co_ban import thu_hang_giua                       # noqa: E402

COT_NHAN = ("y_event", "la_insider", "kich_ban", "y_window", "n_malicious")

# ⚠️ Console Windows mac dinh cp1252 — mot ky tu `⚠`/`Δ` lam vo `print` SAU KHI da cham xong.
for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                             # noqa: BLE001
        pass


def _tu_choi(dieu_kien: bool, thong_diep: str) -> None:
    """⚠️ TU CHOI, khong canh bao va di tiep. Mot canh bao bi bo qua thi bang khong co."""
    if dieu_kien:
        raise SystemExit(f"⛔ {thong_diep}")


def nap_bundle(bundle: Path, thiet_bi: str | None = None):
    import torch

    from ueba.models import tao
    from ueba.preprocess import TienXuLy

    cf = json.loads((bundle / "cau_hinh.json").read_text(encoding="utf-8"))
    sc = json.loads((bundle / "schema_vao.json").read_text(encoding="utf-8"))
    s = TienXuLy.doc(bundle / "tien_xu_ly.json")
    z = np.load(bundle / "copula.npz")
    mc = tao("copula")
    mc.moc_, mc.tam_, mc.prec_ = z["moc_"], z["tam_"], z["prec_"]
    dev = thiet_bi or ("cuda" if torch.cuda.is_available() else "cpu")
    mv = {}
    for sd in cf["chinh_sach"]["vae"]["seed"]:
        d = torch.load(bundle / f"vae_seed{sd}.pt", map_location="cpu", weights_only=False)
        m = tao("vae", epochs=d["epochs_toi_da"], seed=sd)
        m.ghi_log = False
        m.thiet_bi_ = dev
        m.net_ = m._dung_mang(d["kien_truc"]["n_cot"]).to(dev)
        m.net_.load_state_dict(d["state_dict"])
        m.net_.eval()
        mv[sd] = m
    return s, mc, mv, np.load(bundle / "moc_diem.npz"), cf, sc


def kiem_dau_vao(df: pd.DataFrame, sc: dict) -> None:
    """Sau cong an toan. TU CHOI chu khong sua lang le."""
    xau = sorted(set(df.columns) & set(COT_NHAN))
    _tu_choi(bool(xau), f"dau vao mang COT NHAN {xau}. Day la bo cham, khong duoc thay nhan. "
                        "(KHONG drop — du an da mac loi loader sach dau ra ma van doc nhan.)")
    _tu_choi(not {"user", "day"} <= set(df.columns), "thieu khoa `user` hoac `day`")
    thieu = [c for c in sc["cot"] if c not in df.columns]
    _tu_choi(bool(thieu), f"THIEU {len(thieu)} cot dac trung: {thieu[:6]}…")
    thua = [c for c in df.columns if c not in sc["cot"] and c not in ("user", "day", "tenure", "tap")]
    _tu_choi(bool(thua), f"THUA {len(thua)} cot khong co trong schema: {thua[:6]}…")
    n_trung = int(df.duplicated(["user", "day"]).sum())
    _tu_choi(n_trung > 0, f"{n_trung:,} dong TRUNG khoa (user, day)")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True, type=Path)
    ap.add_argument("--vao", required=True, type=Path, help="parquet feature store")
    ap.add_argument("--ra", required=True, type=Path)
    ap.add_argument("--che-do", choices=["locked-replay", "ty-le-ngay"])
    ap.add_argument("--alerts-moi-ngay", type=int)
    ap.add_argument("--thiet-bi", choices=["cuda", "cpu"])
    a = ap.parse_args()

    # ⚠️ Bat buoc chon dung MOT che do ngan sach. Mot mac dinh ngam o day se lam he thong
    #    phat ra so alert khac nhau tuy cach nguoi ta chia tep — chinh loi da do duoc.
    n_chon = sum(x is not None for x in (a.che_do, a.alerts_moi_ngay))
    _tu_choi(n_chon != 1,
             "phai chon DUNG MOT che do ngan sach: --che-do locked-replay | "
             "--alerts-moi-ngay K | --che-do ty-le-ngay.  KHONG co mac dinh.")

    t0 = time.time()
    s, mc, mv, moc, cf, sc = nap_bundle(a.bundle, a.thiet_bi)
    df = pd.read_parquet(a.vao)
    df["day"] = pd.to_datetime(df["day"])
    kiem_dau_vao(df, sc)

    da_sap = False
    if a.che_do == "locked-replay":
        h = hop_nhat.hash_hang(df)
        _tu_choi(h != cf["hash_hang"]["test"] and h != cf["hash_hang"]["dev"],
                 f"`locked-replay` nhung hash_hang {h} khong khop dev/test da dang ky. "
                 "Che do nay CHI de tai dung P9 tren dung lat da dang ky.")
    else:
        # ⚠️ Thu tu dong cua mot tep moi la TUY Y, ma pha hoa cua P9 lai la "giu thu tu dong".
        #    Sap (user, day) de tat dinh; ghi ro da sap.
        df = df.sort_values(["user", "day"], kind="stable").reset_index(drop=True)
        da_sap = True

    X = s.ap_dung(df).to_numpy(np.float64)
    _tu_choi(not np.isfinite(X).all(),
             f"{int((~np.isfinite(X)).sum()):,} gia tri NaN/Inf SAU tien xu ly")

    import torch
    pv = {"copula": thu_hang_giua(mc.diem(X), moc=moc["copula"])}
    seeds = cf["chinh_sach"]["vae"]["seed"]
    if a.che_do == "locked-replay":
        rng = np.load(a.bundle / "rng_state.npz")
        torch.set_rng_state(torch.tensor(rng["cpu_truoc_cham"], dtype=torch.uint8))
        if "cuda_truoc_cham" in rng.files and torch.cuda.is_available():
            torch.cuda.set_rng_state_all(
                [torch.tensor(x, dtype=torch.uint8) for x in rng["cuda_truoc_cham"]])
        pv["vae"] = np.mean([thu_hang_giua(mv[sd].diem(X), moc=moc[f"vae{sd}"])
                             for sd in seeds], axis=0)
    else:
        # ⚠️ Che do van hanh: seed CO DINH THEO NGAY -> bat bien voi cach chia lo va voi thu
        #    tu dong. Nhung day la CHUOI MAU KHAC voi P9 => phan mo rong, P9 KHONG xac nhan.
        day = df["day"].to_numpy()
        pv["vae"] = np.zeros(len(df))
        for d in np.unique(day):
            m_ = day == d
            acc = np.zeros(int(m_.sum()))
            for sd in seeds:
                torch.manual_seed(int(pd.Timestamp(d).toordinal()) * 1000 + sd)
                if torch.cuda.is_available():
                    torch.cuda.manual_seed_all(int(pd.Timestamp(d).toordinal()) * 1000 + sd)
                acc += thu_hang_giua(mv[sd].diem(X[m_]), moc=moc[f"vae{sd}"])
            pv["vae"][m_] = acc / len(seeds)
    pv["max_percentile"] = np.maximum(pv["copula"], pv["vae"])

    # ── ngan sach ────────────────────────────────────────────────────────
    day = df["day"].to_numpy()
    if a.alerts_moi_ngay is not None:
        N_d = {d: int(a.alerts_moi_ngay) for d in np.unique(day)}
        ten_cd = f"alerts-moi-ngay={a.alerts_moi_ngay}"
    elif a.che_do == "locked-replay":
        N_d = {d: int(cf["N_locked_replay"]) for d in np.unique(day)}
        ten_cd = f"locked-replay (N={cf['N_locked_replay']})"
    else:
        r = cf["ty_le_ngan_sach_tren_mot_o"]
        N_d = {d: max(1, int(round(r * int((day == d).sum())))) for d in np.unique(day)}
        ten_cd = "ty-le-ngay"

    chon, bien = [], []
    for d in np.unique(day):
        i = np.flatnonzero(day == d)
        thu = i[np.argsort(-pv["max_percentile"][i], kind="stable")]
        n = min(N_d[d], len(thu))
        chon.append(thu[:n])
        # ⚠️ diem cua vi tri N+1 — margin, cho analyst biet alert nay sat bien den dau
        bien.append(pv["max_percentile"][thu[n]] if len(thu) > n else np.nan)
    bien = dict(zip(np.unique(day), bien))
    I = np.sort(np.concatenate(chon))

    ra = pd.DataFrame({
        "user": df["user"].to_numpy()[I], "day": df["day"].to_numpy()[I],
        "p_copula": pv["copula"][I], "p_vae": pv["vae"][I],
        "p_max": pv["max_percentile"][I],
    })
    ra["model_quyet_dinh"] = np.where(pv["copula"][I] >= pv["vae"][I], "copula", "vae")
    ra["hang_trong_ngay"] = ra.groupby("day")["p_max"].rank(ascending=False,
                                                            method="first").astype(int)
    ra["diem_vi_tri_N+1"] = [bien[d] for d in ra["day"].to_numpy()]
    ra["margin"] = ra["p_max"] - ra["diem_vi_tri_N+1"]
    ra = ra.sort_values(["day", "hang_trong_ngay"]).reset_index(drop=True)
    a.ra.parent.mkdir(parents=True, exist_ok=True)
    ra.to_csv(a.ra, index=False)

    n_hoa = int((ra["margin"].abs() < 1e-12).sum())
    print(f"\n  che do        {ten_cd}")
    print(f"  thiet bi      {mv[seeds[0]].thiet_bi_}"
          + ("   ⚠️ CPU: KHONG tai dung duoc P9 (RNG CUDA khac RNG CPU)"
             if mv[seeds[0]].thiet_bi_ == "cpu" else ""))
    print(f"  da sap dong   {da_sap}" + ("   (thu tu tep vao la tuy y nen phai sap)" if da_sap else ""))
    print(f"  vao           {len(df):,} o · {df['day'].nunique()} ngay")
    print(f"  ra            {len(ra):,} alert · copula {int((ra['model_quyet_dinh']=='copula').sum()):,}"
          f" · vae {int((ra['model_quyet_dinh']=='vae').sum()):,}")
    print(f"  dong diem o bien N: {n_hoa}"
          + ("   (quy tac pha hoa co anh huong that)" if n_hoa else "   (khong o nao — pha hoa khong anh huong)"))
    print(f"  -> {a.ra}   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
