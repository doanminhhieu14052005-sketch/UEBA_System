"""Nghiem thu tang demo: chay hai luot, so artefact, do thoi gian that.

    python models/demo_nghiem_thu.py        # ~3 phut

⚠️ ⚠️ SO ARTEFACT, KHONG SO LOG. `demo/output_terminal.txt` chua thoi gian chay nen no
   LUON khac giua hai luot — so no se cho mot ket qua "lech" gia. Thu phai giong het la
   danh sach canh bao, cac trace JSON, va hai hinh.

⚠️ Thoi gian do o day la thoi gian MAY. Thoi gian NOI phai bam gio khi dien thu that.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
DEMO = GOC / "demo"
OUT = RA / "demo_nghiem_thu.json"
N_LAP = 3

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass

LENH = {
    "nghiem_thu_A": ["models/nghiem_thu_A.py"],
    "cham_alert_locked_replay": [
        "models/cham_alert.py", "--bundle", "artefacts/policy_A",
        "--vao", "demo/vao_test.parquet", "--ra", "demo/alerts_p9_replay.csv",
        "--che-do", "locked-replay"],
    "demo_chon_ca": ["models/demo_chon_ca.py"],
    "demo_trace": ["models/demo_trace.py", "--tu-demo-ca", "--tat-ca"],
    "demo_hinh": ["models/demo_hinh.py"],
}

# ⚠️ `output_terminal.txt` KHONG nam trong day — no chua thoi gian chay.
THEO_DOI = ["alerts_p9_replay.csv", "bang_p9.md",
            *[f"trace/{p.name}" for p in sorted((DEMO / "trace").glob("*.json"))],
            *[f"assets/{p.name}" for p in sorted((DEMO / "assets").glob("*.png"))]]


def _bam() -> dict:
    r = {}
    for t in THEO_DOI:
        p = DEMO / t
        if p.exists():
            r[t] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return r


def _chay(ten: str) -> float:
    t = time.perf_counter()
    r = subprocess.run([sys.executable, *LENH[ten]], cwd=GOC, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=3600)
    dt = time.perf_counter() - t
    if r.returncode:
        raise SystemExit(f"⛔ `{ten}` lỗi:\n{r.stdout}\n{r.stderr}")
    return dt


def main() -> int:
    t0 = time.time()
    if not (DEMO / "vao_test.parquet").exists():
        raise SystemExit("⛔ Chưa có demo/vao_test.parquet — chạy `models/demo_chuan_bi.py`")

    print(f"\n  do thoi gian may, {N_LAP} luot moi lenh\n", flush=True)
    thoi_gian, bam = {}, []
    for lap in range(N_LAP):
        for ten in LENH:
            dt = _chay(ten)
            thoi_gian.setdefault(ten, []).append(dt)
            print(f"     [{lap+1}/{N_LAP}] {ten:<26} {dt:6.2f}s", flush=True)
        bam.append(_bam())
        print(flush=True)

    # ── so artefact giua cac luot ────────────────────────────────────────
    lech = sorted({t for b in bam[1:] for t in bam[0]
                   if b.get(t) != bam[0].get(t)})
    ra = {
        "loai": "nghiem_thu_tang_demo",
        "n_lap": N_LAP,
        "ghi_chu": ("So ARTEFACT, khong so `output_terminal.txt` - tep do chua thoi gian "
                    "chay nen luon khac. Thoi gian o day la thoi gian MAY; thoi gian NOI "
                    "phai bam gio khi dien thu that."),
        "artefact_theo_doi": len(bam[0]),
        "artefact_lech": lech,
        "tat_dinh": not lech,
        "thoi_gian_giay": {k: {"min": round(min(v), 2), "trung_vi": round(sorted(v)[len(v) // 2], 2),
                               "max": round(max(v), 2)} for k, v in thoi_gian.items()},
    }
    # ⚠️ BON lenh chay TRUOC MENTOR. `demo_trace` CO chay live (kich ban §3, phut 1:40-3:40);
    #    chi `demo_hinh` la chuan bi truoc. Ban dau toi chi tinh ba lenh, va cong `check_doc`
    #    bat duoc chenh lech giua con so nay va tieu de §2 cua DEMO.md.
    truc_tiep = ("nghiem_thu_A", "cham_alert_locked_replay", "demo_chon_ca", "demo_trace")
    ra["tong_giay_chay_truc_tiep"] = round(
        sum(ra["thoi_gian_giay"][k]["trung_vi"] for k in truc_tiep), 1)

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  artefact theo doi: {ra['artefact_theo_doi']}")
    print(f"  {' TAT DINH - ' + str(N_LAP) + ' luot cho artefact giong het' if ra['tat_dinh'] else ' LECH: ' + str(lech)}")
    print(f"\n  {'lenh':<28} {'min':>7} {'trung vi':>9} {'max':>7}")
    for k, v in ra["thoi_gian_giay"].items():
        sao = " ←" if k in truc_tiep else ""
        print(f"  {k:<28} {v['min']:>6.2f}s {v['trung_vi']:>8.2f}s {v['max']:>6.2f}s{sao}")
    print(f"\n  bon lenh chay truc tiep: {ra['tong_giay_chay_truc_tiep']} giay may")
    print(f"  -> {OUT.relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0 if ra["tat_dinh"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
