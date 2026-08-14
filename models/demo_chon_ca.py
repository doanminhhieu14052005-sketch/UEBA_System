"""Chot ca demo -> `models/ket_qua/demo_ca.json`.

    python models/demo_chon_ca.py

⚠️ ⚠️ KHONG NGHI QUY TAC MOI. Dung DUNG quy tac da dang ky trong docstring cua
   `models/p9_error_analysis.py` — ghi TRUOC khi nhin ket qua dev:

       diem cao nhat  ·  gan bien N/N+1 nhat  ·  mot ca rut bang seed 20260814

   Ap len alert cua P9. Vi khong them bac tu do nao, khong can mat bam moi.

⚠️ ⚠️ THU TU BAT BUOC: cham xong TRUOC, doc nhan SAU. Ham `_xep_hang` khong nhan `y_event`;
   nhan nap o `_nhan()` goi sau. Cung ky luat hai-tien-trinh da dung o P9.

⚠️ Day la MO TA HAU NGHIEM. Test da duoc mo dung mot lan o P9; script nay KHONG chon lai
   model, KHONG doi nguong, KHONG tinh chi so so sanh moi. No chi doc nhan cua dung nhung o
   se duoc hien thi.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, panel, store                            # noqa: E402
from ueba.metrics import nhan_ngay_khoi_phat                       # noqa: E402

RA = GOC / "models" / "ket_qua"
OUT = RA / "demo_ca.json"
SEED = 20260814

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


def _xep_hang(day: np.ndarray, diem: np.ndarray, N: int):
    """Cham va xep hang. ⚠️ KHONG nhan `y_event` — chu y chu ky ham."""
    hang = np.empty(len(diem), dtype=int)
    bien = np.full(len(diem), np.nan)
    for d in np.unique(day):
        j = np.flatnonzero(day == d)
        thu = j[np.argsort(-diem[j], kind="stable")]
        hang[thu] = np.arange(1, len(thu) + 1)
        if len(thu) > N:
            bien[j] = diem[thu[N]]
    return hang, diem - bien


def main() -> int:
    cf = json.loads((GOC / "artefacts/policy_A/cau_hinh.json").read_text(encoding="utf-8"))
    N = cf["N_locked_replay"]
    z = np.load(RA / "diem" / "p9__test.npz")
    pm, pc, pv = z["max_percentile"], z["copula"], z["vae"]

    # ── 1. CHAM (khong nhan) ─────────────────────────────────────────────
    kn = store.nap_khong_nhan(cf["chinh_sach"]["nhanh"], "test")
    day, user = kn["day"].to_numpy(), kn["user"].to_numpy()
    I = set(hop_nhat.chon_top_n_ngay(day, pm, N).tolist())
    hang, margin = _xep_hang(day, pm, N)
    hang_c, _ = _xep_hang(day, pc, N)
    print(f"\n  cham xong: {len(I):,} alert / {len(pm):,} o | N = {N}   (chua doc nhan)\n")

    # ── 2. CHI BAY GIO MOI DOC NHAN ──────────────────────────────────────
    tst = store.nap(cf["chinh_sach"]["nhanh"], "test")
    assert hop_nhat.hash_hang(tst) == hop_nhat.hash_hang(kn), "thu tu dong lech"
    y = tst["y_event"].to_numpy().astype(bool)
    kb, kp = tst["kich_ban"].to_numpy(), nhan_ngay_khoi_phat(tst)
    r = panel.role_tinh()

    tp = np.array(sorted(i for i in I if y[i]))
    fp = np.array(sorted(i for i in I if not y[i]))
    fn = np.array(sorted(i for i in np.flatnonzero(y) if i not in I))
    rng = np.random.default_rng(SEED)

    def mo_ta(i: int) -> dict:
        i = int(i)
        return {"user": str(user[i]), "ngay": str(pd.Timestamp(day[i]).date()),
                "role": str(r.get(user[i], "?")),
                "kich_ban": int(kb[i]) if y[i] else None, "y_event": bool(y[i]),
                "ngay_khoi_phat": bool(kp[i]), "duoc_phat": i in I,
                "p_copula": float(pc[i]), "p_vae": float(pv[i]), "p_max": float(pm[i]),
                "model_quyet_dinh": ("both" if pc[i] == pv[i]
                                     else "copula" if pc[i] > pv[i] else "vae"),
                "hang_trong_ngay": int(hang[i]), "hang_neu_copula_don": int(hang_c[i]),
                "n_o_trong_ngay": int((day == day[i]).sum()),
                "margin_so_voi_N+1": float(margin[i])}

    ra = {"loai": "chot_ca_demo__mo_ta_hau_nghiem",
          "quy_tac": ("DUNG quy tac da dang ky o p9_error_analysis.py: diem cao nhat | gan bien "
                      f"N/N+1 nhat | mot ca rut bang seed {SEED}. Khong them bac tu do nao."),
          "canh_bao": ("Test da mo dung mot lan o P9. Day la MO TA hau nghiem - khong chon lai "
                       "model, khong doi nguong, khong tinh chi so so sanh moi."),
          "N": N, "n_alert": len(I), "chin_ca": {}}
    for ten, t in (("TP", tp), ("FP", fp), ("FN", fn)):
        if not len(t):
            continue
        ra["chin_ca"][ten] = {
            "n": int(len(t)),
            "diem_cao_nhat": mo_ta(t[np.argmax(pm[t])]),
            "gan_bien_nhat": mo_ta(t[np.nanargmin(np.abs(margin[t]))]),
            "rut_seed": mo_ta(rng.choice(t))}

    # ── 3. NGAY DEMO: ngay chua ca TP diem-cao-nhat ──────────────────────
    # ★ Quy tac chon NGAY cung khong tuy y: lay ngay cua ca TP `diem_cao_nhat`.
    D = np.datetime64(ra["chin_ca"]["TP"]["diem_cao_nhat"]["ngay"])
    j = np.flatnonzero(day == D)
    thu = j[np.argsort(-pm[j], kind="stable")]
    thu_c = j[np.argsort(-pc[j], kind="stable")]
    ra["ngay_demo"] = {
        "ngay": str(pd.Timestamp(D).date()), "n_o": int(len(j)),
        "n_o_duong": int(y[j].sum()), "N": N,
        "diem_vi_tri_N+1": float(pm[thu[N]]),
        "chenh_hang_N_va_N+1": float(pm[thu[N - 1]] - pm[thu[N]]),
        "bang_top": [mo_ta(i) for i in thu[:6]],
        "o_duong_trong_ngay": [mo_ta(i) for i in sorted(j[y[j]], key=lambda i: hang[i])],
        "phat_boi_copula_don": [mo_ta(i) for i in thu_c[:N]],
        "phat_boi_A": [mo_ta(i) for i in thu[:N]],
    }
    ra["ngay_demo"]["tp_copula_don"] = int(y[thu_c[:N]].sum())
    ra["ngay_demo"]["tp_A"] = int(y[thu[:N]].sum())

    OUT.write_text(json.dumps(ra, ensure_ascii=False, indent=1), encoding="utf-8")

    nd = ra["ngay_demo"]
    print(f"  NGAY DEMO {nd['ngay']} - {nd['n_o']} o | {nd['n_o_duong']} o duong | N = {N}")
    # ⚠️ Terminal 80 cot. Giu MOI dong duoi 76 COT va KHONG dat emoji trong dong bang:
    #    `✅` chiem 2 cot nhung chi dem 1 ky tu -> lech con tro o bien gap dong -> terminal
    #    ve lai va sinh ra cac manh lap. Da gap that khi chay demo.
    print(f"  {'hang':>4} {'user':<9} {'role':<19} {'p_max':>7} {'model':<7} {'nhan':<11} ?")
    for b in nd["bang_top"]:
        nh = (f"KB{b['kich_ban']}" + (" ONSET" if b["ngay_khoi_phat"] else "")) if b["y_event"] else "-"
        co = "PHAT" if b["hang_trong_ngay"] <= N else ("CAT" if b["hang_trong_ngay"] == N + 1 else "")
        print(f"  {b['hang_trong_ngay']:>4} {b['user']:<9} {b['role'][:19]:<19} "
              f"{b['p_max']:>7.4f} {b['model_quyet_dinh']:<7} {nh:<11} {co}")
    print(f"\n  TP trong ngay: copula don {nd['tp_copula_don']}/{N}  |  A {nd['tp_A']}/{N}")
    print(f"  {'user':<9} {'KB':<4} {'hang copula':>12} {'hang A':>8}  khoi phat")
    for b in nd["o_duong_trong_ngay"]:
        print(f"  {b['user']:<9} KB{b['kich_ban']:<3} {b['hang_neu_copula_don']:>12} "
              f"{b['hang_trong_ngay']:>8}  {'co' if b['ngay_khoi_phat'] else ''}")
    print(f"\n  -> {OUT.relative_to(GOC)}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
