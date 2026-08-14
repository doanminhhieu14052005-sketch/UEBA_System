"""train.py — CLI huan luyen P7. NGUOI CHAY LA USER, khong phai Claude.

    conda activate tf-gpu
    cd E:\\VIN_SOC\\Tasks\\phase2-ueba

    python models/train.py --list                 # 8 mo hinh + uoc tinh thoi gian
    python models/train.py --model ecod           # thu mot cai truoc
    python models/train.py --all                  # 16 luot (8 mo hinh x 2 ma tran)
    python models/train.py --model vae --epochs 300 --beta 2
    python models/train.py --all --force          # chay lai ca nhung luot da co
    python models/report.py                       # bang so sanh

Moi luot ghi mot JSON vao `models/ket_qua/`. Luot da co thi BO QUA (tru `--force`), nen
dung giua chung roi chay tiep duoc — khong mat gi.

★ BON GUARDRAIL CUONG CHE BANG CODE, khong bang loi nhac:

  R3   `--tap test` bi CHAN CUNG. Locked test mo dung mot lan o P9, va khong phai o day.
  So   Moi `k`, nguong, mau so doc tu `CFG` — khong hang so nao go tay trong tep nay.
  Vong Toi da 3 vong tinh chinh (`so_vong.json`). Vong thu 4 bi TU CHOI.
  Tenure Bien the `--khoi-phat` bi quet bang `quet_loi_tat_metadata` moi luot; bi gan co
         thi luot do ghi `khoi_phat_bi_gan_co` va KHONG bao cao p@k' cua no.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# ⚠️ Console Windows mac dinh cp1252 -> `⛔`/`§`/`★` in ra thanh `⛔` va `�`.
# User doc log nay de ra quyet dinh, nen no phai doc duoc.
for _luong in (sys.stdout, sys.stderr):
    try:
        _luong.reconfigure(encoding="utf-8")
    except Exception:                       # pragma: no cover — luong khong phai TextIO
        pass

from ueba import store                                          # noqa: E402
from ueba.config import CFG                                     # noqa: E402
from ueba.danh_gia import bang_day_du                            # noqa: E402
from ueba.models import DANG_KY, DANH_SACH, MaTranThuHang, tao   # noqa: E402
from ueba.models.co_ban import dau_van_tay, dau_van_tay_cot      # noqa: E402
from ueba.models.khoi_phat import (diem_khoi_phat, kiem_lo_tenure,  # noqa: E402
                                   nen_dan_so_tu_dev)
from ueba.preprocess import TienXuLy                            # noqa: E402

NHOM = ["g1", "g2", "g3", "g4", "g5"]
RA = Path(__file__).resolve().parent / "ket_qua"
SO_VONG = RA / "so_vong.json"
TOI_DA_VONG = 3

# ba nhanh dac trung — §P7b, BAT BUOC chu khong tuy chon:
# R2 la cong DON BIEN, "g1 bi gan co 0/24" KHONG suy ra duoc mo hinh se khong hoc persona
# tu TO HOP cac cot. Chi co chay ba nhanh moi tra loi duoc.
NHANH = {
    "day_du": NHOM,                       # ca 5 nhom
    "phan_du": ["g2", "g3", "g5"],        # bo g1 (dem tuyet doi) va g4 (peer) -> con phan du
    "ca_nhan": ["g3", "g5"],              # chi so voi chinh minh
    # ⚠️ Hai nhanh duoi day DANG KY TRUOC de tra loi DUNG MOT cau hoi, khong phai de tim
    #    cau hinh dep hon: `day_du -> phan_du` bo DONG THOI g1 va g4, nen khong the quy
    #    chenh lech cho rieng nhom nao. Hai nhanh nay tach hai bien do ra:
    #        g1_ca_nhan = ca_nhan + g1   -> them lai RIENG g1
    #        g4_ca_nhan = ca_nhan + g4   -> them lai RIENG g4
    #    Huong doc khai bao TRUOC: nhom nao lam `p@k` GIAM va `lift_role` TANG so voi
    #    `ca_nhan` thi nhom do la nguon gay hai. Khong duoc doc nguoc lai sau khi thay so.
    "g1_ca_nhan": ["g1", "g3", "g5"],
    "g4_ca_nhan": ["g3", "g4", "g5"],
}


def _bang_dev(nhom: list[str]):
    """Ma tran cua mot NHANH dac trung.

    ⚠️ `TienXuLy` sinh them cot `khong_co_su_kien` — no KHONG co trong feature store (§12
    buoc ③ tao no tu mat na NaN). Loc thang theo `store.cot(nhom)` se lam mat cot do va
    nhanh `day_du` chi con 87/88 cot. Nen phai giu lai cac cot do preprocess sinh ra.
    """
    dev = store.nap(NHOM, "dev")
    s = TienXuLy.doc()
    Z = s.ap_dung(dev)
    sinh_boi_preprocess = [c for c in s.cot if c not in store.cot(NHOM)]
    cot = [c for c in s.cot if c in store.cot(nhom) or c in sinh_boi_preprocess]
    if nhom == NHOM:
        assert len(cot) == len(s.cot), f"nhanh day_du phai co du {len(s.cot)} cot"
    return dev, Z[cot]


def _loc_contamination(dev: pd.DataFrame, Z: pd.DataFrame, che_do: int, mo_hinh):
    """§8c — ba bien the gia dinh ve tap huan luyen. Tra ve mat na hang dung de FIT.

    ⚠️ Ca ba deu KHONG dung `y_event`. Bien the 2 loai theo diem cua chinh mo hinh (vong
    lap), bien the 3 loai theo `tenure` — khong cai nao nhin nhan.

    ⚠️ ⚠️ BIEN THE 3 DA PHAI DINH NGHIA LAI, va ly do dang ghi lai:

      §8c (viet o vong 3, khi burn-in con la 60) chot bien the 3 la *"fit tren vung neo
      tenure 1-60"*. Sau khi vong 6 nang `burn_in_danh_gia` len 90, risk set BAT DAU tu
      tenure 90 — nen `tenure < 60` chon ra **0 dong** va bien the 3 tro thanh BAT KHA THI.
      Khong ai bat duoc dieu do, ke ca khi toi sua chinh §8c o dau P7: no chay tron tru cho
      den luc `LedoitWolf` nem "Found array with 0 sample(s)".

      Dinh nghia moi giu nguyen Y DINH ("fit tren doan som nhat cua lich su cham diem duoc")
      va van la dinh nghia CAU TRUC, khong nhin nhan:

          tenure ∈ [burn_in_danh_gia, burn_in_danh_gia + so_ngay_neo)  =  [90, 150)

      Do la 34.669 dong (24,0% dev). Trong do co **126** ngay duong — con so nay la HE QUA
      DUOC BAO CAO, khong phai can cu duoc chon (R3), y het cach chon moc 90 o §13.4.10.
      Tuc bien the 3 gio KHONG con sach tuyet doi nhu vung neo cu, va phai noi ro dieu do
      khi bao cao: no la ablation "fit tren doan som", khong phai "fit tren du lieu sach".
    """
    if che_do == 1:                       # toan dev, khong nhan — CHINH
        mask = np.ones(len(dev), bool)
    elif che_do == 2:                     # loai top anomaly theo vong lap (sensitivity)
        d = mo_hinh().fit(Z.to_numpy(np.float64)).diem(Z.to_numpy(np.float64))
        mask = d < np.quantile(d, 0.99)
    elif che_do == 3:                     # doan som nhat cua risk set — CHI ablation
        t = dev["tenure"].to_numpy()
        mask = (t >= CFG.burn_in_danh_gia) & (t < CFG.burn_in_danh_gia + CFG.so_ngay_neo)
    else:
        raise SystemExit(f"che do contamination khong hop le: {che_do}")

    # ⚠️ Chan im lang: mot mat na rong lam mo hinh nem loi o TAN SAU (LedoitWolf/PCA), voi
    # thong bao khong lien quan gi den nguyen nhan. Gay ngay tai day, noi ro ly do.
    assert mask.sum() >= 1000, (
        f"contamination {che_do} chi chon {int(mask.sum())} dong tren {len(dev)} — "
        f"qua it de fit. Kiem lai dinh nghia vung fit so voi `burn_in_danh_gia`"
        f"={CFG.burn_in_danh_gia}."
    )
    return mask


def _doc_vong() -> int:
    return int(json.loads(SO_VONG.read_text())["vong"]) if SO_VONG.exists() else 1


def _ghi_vong(v: int) -> None:
    RA.mkdir(parents=True, exist_ok=True)
    SO_VONG.write_text(json.dumps({"vong": v, "toi_da": TOI_DA_VONG}), encoding="utf-8")


def chay_mot(ten: str, dung_rank: bool, contam: int, nhanh: str,
             kw: dict, force: bool, khoi_phat: bool) -> Path | None:
    RA.mkdir(parents=True, exist_ok=True)
    ma = "rank" if dung_rank else "goc"
    hau_to = f"__s{kw['seed']}" if "seed" in kw else ""   # seed khac -> tep khac, khong de
    p = RA / f"{ten}__{ma}__c{contam}__{nhanh}{hau_to}.json"
    if p.exists() and not force:
        print(f"  BO QUA (da co): {p.name}   — dung --force de chay lai")
        return p

    t0 = time.time()
    print(f"\n{'='*72}\n  {ten.upper()}  |  ma tran {ma}  |  contamination {contam}  "
          f"|  nhanh {nhanh}\n{'='*72}", flush=True)

    dev, Z = _bang_dev(NHANH[nhanh])
    print(f"  du lieu : {Z.shape[0]:,} dong x {Z.shape[1]} cot   "
          f"(k={CFG.k('dev')}, nguong dev={CFG.tran('dev')*100:.2f}%)", flush=True)

    if dung_rank:
        R = MaTranThuHang.fit(Z)
        Z = R.ap_dung(Z)
        print("  ma tran : da doi sang THU HANG GIUA [0,1] (§5.1b)", flush=True)
    X = Z.to_numpy(np.float64)

    def moi():
        return tao(ten, **kw)

    mask = _loc_contamination(dev, Z, contam, moi)
    print(f"  fit tren: {int(mask.sum()):,}/{len(dev):,} dong ({mask.mean()*100:.1f}%)",
          flush=True)

    m = moi()
    a = time.time()
    if ten in ("vae", "dagmm"):
        m.fit(X[mask], user=dev["user"].to_numpy()[mask])
    elif ten == "lof" and not mask.all():
        print("  ⚠️  LOF transductive: chi cham duoc chinh tap da fit -> bo qua luot nay")
        return None
    else:
        m.fit(X[mask])
    t_fit = time.time() - a
    print(f"  fit xong: {t_fit:.1f}s", flush=True)

    a = time.time()
    d = m.diem(X)
    t_diem = time.time() - a
    print(f"  cham xong: {t_diem:.1f}s", flush=True)

    ket = {
        "mo_hinh": ten, "ma_tran": ma, "contamination": contam, "nhanh": nhanh,
        "n_cot": int(X.shape[1]), "n_dong": int(X.shape[0]),
        "n_dong_fit": int(mask.sum()),
        # ⚠️ Van tay cua vector diem + cua danh sach cot. Hai luot chay ra hai con so khac
        #    nhau se lo ngay la khac MA TRAN hay khac DIEM — thay vi thanh mot "flake" phai
        #    dieu tra. Xem `co_ban.dau_van_tay` de biet chuyen da xay ra o §6.4.
        "diem_md5": dau_van_tay(d), "cot_md5": dau_van_tay_cot(Z.columns),
        "sieu_tham_so": m.sieu_tham_so(),
        "thoi_gian": {"fit_giay": t_fit, "cham_giay": t_diem},
        "moi_truong": {"python": platform.python_version(), "numpy": np.__version__,
                       "pandas": pd.__version__},
        "moc": {"k_dev": CFG.k("dev"), "nguong_dev": CFG.tran("dev"),
                "nen_dev": CFG.nen("dev"), "n_o_dev": CFG.n_o("dev")},
        "diem_tho": bang_day_du(dev, d, boot=True),
    }

    if khoi_phat:
        # ⚠️ Uoc luong nen dan so MOT LAN tren dev roi GHI RA JSON — do la artefact ma P9
        #    phai truyen nguoc vao `diem_khoi_phat` khi cham locked test. Truoc vong soat
        #    2026-08-06 gia tri nay khong duoc ghi o dau, nen loi hua "dong bang tu dev"
        #    trong docstring khong co gi de thuc hien.
        nen0 = nen_dan_so_tu_dev(dev, d)
        ket["nen_dan_so_khoi_phat"] = nen0
        dkp = diem_khoi_phat(dev, d, nen_dan_so=nen0)
        lo = kiem_lo_tenure(dev, dkp)
        ket["khoi_phat_bi_gan_co"] = bool(len(lo))
        if len(lo):
            print(f"  ⚠️  DIEM KHOI PHAT BI CONG METADATA GAN CO ({len(lo)} muc) "
                  f"-> KHONG bao cao p@k' cua no")
            ket["khoi_phat_chi_tiet_gan_co"] = lo.to_dict("records")
        else:
            ket["diem_khoi_phat"] = bang_day_du(dev, dkp, boot=False)

    p.write_text(json.dumps(ket, ensure_ascii=False, indent=1), encoding="utf-8")

    pk = ket["diem_tho"]["precision_at_k"]
    kp = ket["diem_tho"]["precision_khoi_phat"]
    tt = ket["diem_tho"]["tap_trung_canh_bao"]
    ir = ket["diem_tho"]["incident_recall"]
    print(f"\n  >>> p@{CFG.k('dev')}      = {pk['ky_vong']*100:6.2f}%   "
          f"[{pk['bi_quan']*100:.2f} .. {pk['lac_quan']*100:.2f}]   "
          f"(nguong {CFG.tran('dev')*100:.2f}%)")
    print(f"  >>> p@k' khoi phat = {kp['ky_vong']*100:6.2f}%   (k'={kp['k_phay']})"
          f"   <- so nay moi tra loi 'co bat dung NGAY DAU khong'")
    print(f"  >>> incident recall= {ir['bat']}/{ir['tong']}")
    print(f"  >>> tap trung      : {tt['n_user_bi_cham']} user, "
          f"top5 chiem {tt['top5_user_chiem']}/{tt['k']}, "
          f"role lift {tt['role_tap_trung_nhat_lift']:.2f}x")
    print(f"  da ghi {p.name}   ({time.time()-t0:.1f}s tong)", flush=True)
    return p


def main() -> int:
    ap = argparse.ArgumentParser(description="P7 — huan luyen bo phat hien tren DEVELOPMENT")
    ap.add_argument("--list", action="store_true", help="liet ke 8 mo hinh roi thoat")
    ap.add_argument("--model", help="ten mo hinh, hoac nhieu ten cach nhau bang dau phay")
    ap.add_argument("--all", action="store_true", help="ca 8 mo hinh x 2 ma tran")
    ap.add_argument("--rank", action="store_true", help="chi chay tren ma tran thu hang")
    ap.add_argument("--ca-hai", action="store_true", help="chay ca ma tran goc va thu hang")
    ap.add_argument("--contam", default="1", help="bien the §8c: 1,2,3 (mac dinh 1)")
    ap.add_argument("--nhanh", default="day_du", help=f"nhanh dac trung: {list(NHANH)}")
    ap.add_argument("--tap", default="dev", help="CHI 'dev' — 'test' bi chan cung (R3)")
    ap.add_argument("--force", action="store_true", help="chay lai ca luot da co ket qua")
    ap.add_argument("--khong-khoi-phat", action="store_true", help="bo bien the khoi phat")
    ap.add_argument("--vong", type=int, help="danh dau vong tinh chinh (1..3)")
    # sieu tham so hay dung
    ap.add_argument("--epochs", type=int); ap.add_argument("--beta", type=float)
    ap.add_argument("--latent", type=int); ap.add_argument("--k", type=int)
    ap.add_argument("--n-pc", type=int); ap.add_argument("--n-bin", type=int)
    # ⚠️ `--seed` KHONG phai de tim seed dep. VAE la mo hinh ngau nhien; neu khong do
    #    phuong sai theo seed thi moi ket luan ve "on dinh" cua no deu tron lan nhieu
    #    khoi tao voi tac dong cua cau hinh. Ket qua tung seed ghi ra tep RIENG.
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()

    if a.list:
        print(f"\n  {'ten':9} {'ho':13} {'nhay thang do':14} mo ta / uoc tinh")
        print("  " + "-" * 78)
        for t, (cls, mo_ta, tg) in DANG_KY.items():
            print(f"  {t:9} {cls.ho:13} {'CO' if cls.can_rank else 'khong':14} {mo_ta}  ({tg})")
        print(f"\n  nhanh dac trung : {list(NHANH)}")
        print(f"  contamination   : 1=toan dev (chinh) · 2=loai top 1% · 3=vung neo (ablation)")
        print(f"  vong tinh chinh : {_doc_vong()}/{TOI_DA_VONG}\n")
        return 0

    # ---------------------------------------------------------------- guardrail R3
    if a.tap != "dev":
        raise SystemExit(
            "⛔ R3: locked test mo DUNG MOT LAN o P9. `train.py` chi chay tren development.\n"
            "   Moi quyet dinh dua tren nhan — ke ca BO mot mo hinh — chi duoc dung dev."
        )

    # ---------------------------------------------------------------- guardrail vong
    vong = a.vong or _doc_vong()
    if vong > TOI_DA_VONG:
        raise SystemExit(
            f"⛔ Da het ngan sach tinh chinh: {vong} > {TOI_DA_VONG} vong.\n"
            f"   §P7c chot toi da {TOI_DA_VONG} vong roi DONG BANG. Muon doi thi phai ghi\n"
            f"   decision log kem ly do, roi sua `so_vong.json` bang tay — co y."
        )
    _ghi_vong(vong)

    tens = DANH_SACH if a.all else [t.strip() for t in (a.model or "").split(",") if t.strip()]
    if not tens:
        ap.error("phai co --model hoac --all (hoac --list)")
    for t in tens:
        if t not in DANG_KY:
            ap.error(f"khong co mo hinh `{t}` — co: {DANH_SACH}")

    ma_trans = [True] if a.rank else ([False, True] if (a.all or a.ca_hai) else [False])
    contams = [int(c) for c in str(a.contam).split(",")]
    nhanhs = [n.strip() for n in a.nhanh.split(",")]
    for n in nhanhs:
        if n not in NHANH:
            ap.error(f"nhanh khong hop le `{n}` — co: {list(NHANH)}")

    kw_chung = {k: v for k, v in
                {"epochs": a.epochs, "beta": a.beta, "latent": a.latent,
                 "k": a.k, "n_pc": a.n_pc, "n_bin": a.n_bin,
                 "seed": a.seed}.items() if v is not None}

    n = len(tens) * len(ma_trans) * len(contams) * len(nhanhs)
    print(f"\n  P7 — {n} luot | vong tinh chinh {vong}/{TOI_DA_VONG} | tap = DEVELOPMENT")
    print(f"  mo hinh: {tens}\n  ma tran: {['rank' if m else 'goc' for m in ma_trans]}"
          f"\n  contam : {contams}\n  nhanh  : {nhanhs}")

    t0 = time.time()
    for ten in tens:
        import inspect
        nhan = set(inspect.signature(DANG_KY[ten][0].__init__).parameters)
        kw = {k: v for k, v in kw_chung.items() if k in nhan}
        for ma in ma_trans:
            for c in contams:
                for nh in nhanhs:
                    try:
                        chay_mot(ten, ma, c, nh, kw, a.force, not a.khong_khoi_phat)
                    except Exception as e:      # mot mo hinh hong khong duoc lam dung ca lo
                        print(f"  ⛔ LOI o {ten}/{ma}/{c}/{nh}: {type(e).__name__}: {e}",
                              flush=True)
    print(f"\n  XONG {n} luot trong {time.time()-t0:.0f}s. "
          f"Chay `python models/report.py` de xem bang so sanh.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
