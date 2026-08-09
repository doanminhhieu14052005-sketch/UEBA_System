"""report.py — gop moi JSON trong `models/ket_qua/` thanh MOT bang so sanh.

    python models/report.py                 # bang chinh
    python models/report.py --json          # ghi models/ket_qua/model_summary.json
    python models/report.py --day-du        # them cot tai van hanh, TTFA, bootstrap

★ Bang nay co bon cot ma `precision@k` khong noi duoc, va chung moi la ly do no ton tai:

    p@k'      bat dung NGAY KHOI PHAT khong — hay chi phat hien "dang bi tan cong"?
    inc       bat duoc bao nhieu insider it nhat MOT lan
    user      top-k canh bao roi vao bao nhieu NGUOI. It nguoi = dang xep hang NGUOI,
              tuc hoc PERSONA chu khong hoc hanh vi
    lift_role role bi don nhat gap may lan ti trong dan so cua chinh no

Vi du that tu lan chay dau: PCA-recon dat p@581 = 33,91% (gap 3,6 lan nguong 9,33%) nhung
p@k' = 0,00% va 5 user chiem 70/581 canh bao. Doc mot cot thi no la mo hinh tot nhat; doc
bon cot thi no khong dinh vi duoc mot ngay khoi phat nao.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

for _luong in (sys.stdout, sys.stderr):     # console Windows cp1252 — xem train.py
    try:
        _luong.reconfigure(encoding="utf-8")
    except Exception:                       # pragma: no cover
        pass

from ueba.config import CFG          # noqa: E402

RA = Path(__file__).resolve().parent / "ket_qua"


def nap() -> list[dict]:
    if not RA.exists():
        raise SystemExit(f"chua co {RA} — chay `python models/train.py --all` truoc")
    ra = []
    for p in sorted(RA.glob("*.json")):
        if p.name in ("so_vong.json", "model_summary.json"):
            continue
        try:
            ra.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception as e:
            print(f"  bo qua {p.name}: {e}")
    return ra


def _hang(k: dict, khoa: str) -> dict | None:
    d = k.get(khoa)
    if not d:
        return None
    pk, kp = d["precision_at_k"], d["precision_khoi_phat"]
    tt, ir = d["tap_trung_canh_bao"], d["incident_recall"]
    return {
        "mo_hinh": k["mo_hinh"], "ma_tran": k["ma_tran"], "c": k["contamination"],
        "nhanh": k["nhanh"], "diem": "tho" if khoa == "diem_tho" else "khoi_phat",
        "p_at_k": pk["ky_vong"], "bi_quan": pk["bi_quan"], "lac_quan": pk["lac_quan"],
        "p_khoi_phat": kp["ky_vong"], "k_phay": kp["k_phay"],
        "inc_bat": ir["bat"], "inc_tong": ir["tong"],
        "n_user": tt["n_user_bi_cham"], "top5": tt["top5_user_chiem"],
        "lift_role": tt["role_tap_trung_nhat_lift"],
        "macro_recall": d.get("macro_recall"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--day-du", action="store_true")
    a = ap.parse_args()

    ket = nap()
    if not ket:
        raise SystemExit("chua co ket qua nao")
    hang = [h for k in ket for kh in ("diem_tho", "diem_khoi_phat")
            if (h := _hang(k, kh)) is not None]
    hang.sort(key=lambda x: -x["p_at_k"])

    ng, k = CFG.tran("dev"), CFG.k("dev")
    print(f"\n  P7 — DEVELOPMENT | k = {k} | nguong tran persona = {ng*100:.2f}% "
          f"| nen = {CFG.nen('dev')*100:.4f}%")
    print(f"  {len(ket)} luot chay -> {len(hang)} dong diem\n")
    print(f"  {'mo hinh':9} {'ma tran':8} {'diem':10} {'c':1} {'nhanh':8} "
          f"{'p@k':>8} {'khoang':>16} {'p@k-phay':>9} {'inc':>7} {'user':>5} "
          f"{'top5':>5} {'lift_role':>9}")
    print("  " + "-" * 106)
    for h in hang:
        sao = "★" if h["p_at_k"] > ng else " "
        print(f"{sao} {h['mo_hinh']:9} {h['ma_tran']:8} {h['diem']:10} {h['c']:1} "
              f"{h['nhanh']:8} {h['p_at_k']*100:7.2f}% "
              f"[{h['bi_quan']*100:5.2f}..{h['lac_quan']*100:6.2f}] "
              f"{h['p_khoi_phat']*100:8.2f}% "
              f"{h['inc_bat']:3}/{h['inc_tong']:<3} {h['n_user']:5} {h['top5']:5} "
              f"{h['lift_role']:8.2f}x")

    print(f"\n  ★ = vuot tran persona dev ({ng*100:.2f}%). "
          f"Vuot mot minh KHONG du — doc them p@k-phay va tap trung.")
    print("  p@k-phay = precision tren NGAY KHOI PHAT (k' = so insider). 0,00% nghia la mo")
    print("             hinh phat hien 'dang bi tan cong' chu khong dinh vi duoc ngay dau.")
    print("  user/top5 = top-k canh bao roi vao bao nhieu nguoi / 5 nguoi dau chiem bao nhieu.")
    print("             It nguoi + top5 cao = dang xep hang NGUOI, tuc hoc persona (rui ro 75,7%).\n")

    if a.json:
        p = RA / "model_summary.json"
        p.write_text(json.dumps({"moc": {"k_dev": k, "nguong_dev": ng,
                                         "nen_dev": CFG.nen("dev")},
                                 "bang": hang}, ensure_ascii=False, indent=1),
                     encoding="utf-8")
        print(f"  da ghi {p}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
