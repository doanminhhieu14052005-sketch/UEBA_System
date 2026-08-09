"""gate.py — CONG P7b. Lay ba gia dinh ma P7a am tham nhan, xem ket qua co dung khong.

    conda activate tf-gpu
    cd E:\\VIN_SOC\\Tasks\\phase2-ueba

    python models/gate.py --model copula,knn,vae          # chay ca luoi 3x3 + rolling-origin
    python models/gate.py --model copula --chi-doc        # chi doc ket qua da co, khong chay
    python models/gate.py --model copula,knn,vae --json   # ghi gate_summary.json

P7a tra loi *"mo hinh nao tot nhat tren dev"*. P7b tra loi cau khac han:
**"ket qua do la that, hay la hien vat cua gia dinh?"**

Ba truc, moi truc lay mot gia dinh:

  ① CONTAMINATION  P7a fit tren TOAN dev, gom ca 581 ngay tan cong. kb2 keo 45-59 ngay va
                   chiem 89,1% o duong -> mo hinh co the da hoc chinh cuoc tan cong thanh
                   "binh thuong". Ba bien the §8c do do nhay.

  ② BA NHANH       ★ Day la phep kiem PERSONA, va no BAT BUOC.
                   Cong R2 la DON BIEN: khong cot nao mot minh lo persona, nhung TO HOP thi
                   co the. P7a da co dau hieu — `hbos rank` co lift_role 25,94x voi chi 12
                   user bi cham. Bo bot nhom roi xem mo hinh con song khong:
                       day_du  = g1+g2+g3+g4+g5     moc so sanh
                       phan_du = g2+g3+g5           bo dem tuyet doi (g1) va peer (g4)
                       ca_nhan = g3+g5              chat nhat
                   Tut manh tu day_du sang phan_du = song nho biet AI, khong nho biet HOM
                   NAY CO GI LA.

  ③ ROLLING-ORIGIN Split theo user tra loi "dung duoc cho nguoi chua thay khong". No KHONG
                   tra loi "moi dac trung co that su chi dung qua khu khong". Train tren
                   `day <= t0`, cham phan sau, lap o 4 moc. Mot ro ri thoi gian QUA duoc
                   tang mot va GAY o tang hai — hai tang khong thay nhau duoc.

⚠️ Cong nay KHONG tu dong loai mo hinh nao. No in ra so de nguoi doc quyet dinh, vi dat
   nguong cung o day se thanh mot quyet dinh dua tren nhan bi giau di trong code.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

for _luong in (sys.stdout, sys.stderr):     # console Windows cp1252 — xem train.py
    try:
        _luong.reconfigure(encoding="utf-8")
    except Exception:                       # pragma: no cover
        pass

from ueba.config import CFG                                  # noqa: E402
from ueba.danh_gia import goc_thoi_gian_cuon                  # noqa: E402
from ueba.models import DANG_KY, tao                          # noqa: E402
from train import NHANH, RA, _bang_dev, chay_mot              # noqa: E402

CONTAM = [1, 2, 3]


def _doc(ten: str, ma: str, c: int, nh: str) -> dict | None:
    p = RA / f"{ten}__{ma}__c{c}__{nh}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _lay(k: dict | None, truong: str = "p_at_k"):
    if not k:
        return None
    d = k["diem_tho"]
    return {"p_at_k": d["precision_at_k"]["ky_vong"],
            "onset": d["precision_khoi_phat"]["ky_vong"],
            "inc": d["incident_recall"]["bat"],
            "lift_role": d["tap_trung_canh_bao"]["role_tap_trung_nhat_lift"],
            "n_user": d["tap_trung_canh_bao"]["n_user_bi_cham"]}[truong]


# ⚠️ Sieu tham so RIENG cua cong, va ly do phai co:
#   `chay_mot` mac dinh cho VAE `epochs=200`. Nhung P7a da do duoc VAE chi hoi tu o epoch
#   **408** (patience, tran 1000). Neu de mac dinh thi o `day_du` giu ban HOI TU (da chay
#   truoc voi tran 1000) con 8 o con lai chay 200 epoch — luc do chenh lech giua cac nhanh
#   se TRON LAN hai thu: tac dong cua nhanh dac trung va tac dong cua do dai huan luyen.
#   Bang se khong doc duoc. Dat tran 1000 cho MOI o de patience quyet dinh dong deu.
KW_LUOI = {"vae": {"epochs": 1000}}


def luoi(ten: str, ma: str, chi_doc: bool, force: bool) -> None:
    """Chay (hoac doc) luoi 3 contamination x 3 nhanh cho mot mo hinh."""
    if chi_doc:
        return
    kw = KW_LUOI.get(ten, {})
    for c in CONTAM:
        for nh in NHANH:
            try:
                chay_mot(ten, ma == "rank", c, nh, dict(kw), force, True)
            except Exception as e:
                print(f"  ⛔ {ten}/{ma}/c{c}/{nh}: {type(e).__name__}: {e}", flush=True)


def bang_persona(ten: str, ma: str) -> None:
    """② Tut bao nhieu khi bo g1 (dem tuyet doi) va g4 (peer)?"""
    print(f"\n  ② PERSONA — {ten} ({ma}): p@k / onset / incident / lift_role theo NHANH")
    print(f"     {'contam':7} {'day_du':>22} {'phan_du':>22} {'ca_nhan':>22}   {'tut p@k':>9}")
    for c in CONTAM:
        o = []
        for nh in NHANH:
            k = _doc(ten, ma, c, nh)
            o.append(None if not k else
                     (_lay(k, "p_at_k"), _lay(k, "onset"), _lay(k, "inc"), _lay(k, "lift_role")))
        def f(x):
            return "        —          " if x is None else \
                f"{x[0]*100:5.2f}% {x[1]*100:5.2f}% {x[2]:2}/42 {x[3]:4.1f}x"
        tut = ("     —   " if (o[0] is None or o[1] is None)
               else f"{(o[1][0]-o[0][0])*100:+8.2f}")
        print(f"     c{c:<6} {f(o[0])} {f(o[1])} {f(o[2])} {tut}")
    print("     tut p@k = phan_du - day_du. Am nhieu = mo hinh song nho g1/g4, tuc nho biet AI.")


def bang_contam(ten: str, ma: str) -> None:
    """① Ket qua co doi khi lam sach tap huan luyen khong?"""
    print(f"\n  ① CONTAMINATION — {ten} ({ma}), nhanh day_du")
    goc = _lay(_doc(ten, ma, 1, "day_du"), "p_at_k")
    for c, nhan in ((1, "toan dev (chinh)"), (2, "bo top 1%"), (3, "vung neo (ablation)")):
        k = _doc(ten, ma, c, "day_du")
        if not k:
            print(f"     c{c} {nhan:22} —")
            continue
        p = _lay(k, "p_at_k")
        d = f"{(p-goc)*100:+6.2f}" if (goc is not None and c != 1) else "      "
        print(f"     c{c} {nhan:22} p@k {p*100:6.2f}%  {d}   onset {_lay(k,'onset')*100:5.2f}%"
              f"   inc {_lay(k,'inc')}/42")


def bang_cuon(ten: str, ma: str) -> dict:
    """③ Rolling-origin trong dev — tang chong ro ri thu hai."""
    print(f"\n  ③ ROLLING-ORIGIN — {ten} ({ma}), nhanh day_du", flush=True)
    dev, Z = _bang_dev(NHANH["day_du"])
    if ma == "rank":
        from ueba.models import MaTranThuHang
        Z = MaTranThuHang.fit(Z).ap_dung(Z)
    X = Z.to_numpy(np.float64)
    # ⚠️ VAE o day chay NGAN (60 epoch) chu khong toi hoi tu: rolling-origin phai fit lai 4
    #    lan, ma mot lan hoi tu mat ~4 phut -> 16 phut chi cho MOT dong bang. Day la mot
    #    DANH DOI CO Y THUC, va phai doc dung: con so rolling-origin cua VAE la CAN DUOI,
    #    khong so sanh truc tiep duoc voi p@k o §3 (ban hoi tu 408 epoch).
    kw = {"epochs": 60, "kien_nhan": 10} if ten == "vae" else {}
    if ten == "vae":
        print("     ⚠️ VAE chay 60 epoch (chua hoi tu) de rolling-origin kha thi -> CAN DUOI")

    def moi():
        m = tao(ten, **kw)
        if ten == "vae":
            m.ghi_log = False
        return m

    if ten == "lof":
        print("     bo qua: LOF transductive, khong cham duoc tap khac tap da fit")
        return {}
    r = goc_thoi_gian_cuon(dev, X, moi, n_goc=4)
    for g in r.get("goc", []):
        print(f"     moc {g['moc']}  train {g['n_train']:7,}  test {g['n_test']:7,}"
              f"  k={g['k']:3}  p@k {g['precision']*100:6.2f}%")
    for b in r.get("bo_qua", []):
        print(f"     moc {b['moc']}  BO QUA — chi {b['n_duong']} ngay duong o phan sau "
              f"(can >= 30; duoi nguong nay precision nhay bac qua tho)")
    if r.get("goc"):
        print(f"     trung vi {r['trung_vi']*100:.2f}%   min {r['min']*100:.2f}%"
              f"   max {r['max']*100:.2f}%")
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description="P7b — cong mo rong")
    ap.add_argument("--model", required=True, help="ten mo hinh, cach nhau bang dau phay")
    ap.add_argument("--ma-tran", default="goc", help="goc | rank")
    ap.add_argument("--chi-doc", action="store_true", help="khong chay lai, chi doc ket qua")
    ap.add_argument("--khong-cuon", action="store_true", help="bo rolling-origin (cham)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    tens = [t.strip() for t in a.model.split(",") if t.strip()]
    for t in tens:
        if t not in DANG_KY:
            ap.error(f"khong co mo hinh `{t}`")

    print(f"\n  P7b — cong mo rong | tap = DEVELOPMENT | k = {CFG.k('dev')} "
          f"| nguong = {CFG.tran('dev')*100:.2f}%")
    print(f"  mo hinh: {tens} | ma tran: {a.ma_tran} | luoi {len(CONTAM)}x{len(NHANH)}")

    t0 = time.time()
    tong = {}
    for ten in tens:
        luoi(ten, a.ma_tran, a.chi_doc, a.force)
        print(f"\n{'='*100}\n  {ten.upper()}  —  ma tran {a.ma_tran}\n{'='*100}")
        bang_contam(ten, a.ma_tran)
        bang_persona(ten, a.ma_tran)
        tong[ten] = {} if a.khong_cuon else bang_cuon(ten, a.ma_tran)

    print(f"\n  XONG trong {time.time()-t0:.0f}s.")
    print("  ⚠️ Cong nay khong tu loai mo hinh nao — dat nguong cung se thanh mot quyet dinh")
    print("     dua tren nhan bi giau trong code. Doc ba bang roi quyet, va ghi decision log.\n")

    if a.json:
        p = RA / "gate_summary.json"
        p.write_text(json.dumps({"rolling_origin": tong}, ensure_ascii=False, indent=1),
                     encoding="utf-8")
        print(f"  da ghi {p}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
