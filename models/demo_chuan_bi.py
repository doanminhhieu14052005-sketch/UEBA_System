"""Chuan bi demo -> `demo/`. Chay TRUOC buoi bao cao, khong chay truoc mat mentor.

    python models/demo_chuan_bi.py          # ~30 giay

Sinh:
    demo/vao_test.parquet        dau vao cho `cham_alert.py`  (13 MB, .gitignore — sinh lai duoc)
    demo/alerts_p9_replay.csv    820 alert cua P9
    demo/output_terminal.txt     ban luu output cua ca ba lenh — DU PHONG khi live loi
    demo/bang_p9.md              bang ket qua P9 ngan, de mo nhanh

⚠️ `--che-do locked-replay` PHAI chay CUDA. Da do (`cpu_vs_cuda.json`): tren CPU
   `randn_like` dung chuoi mau khac ⇒ van in ra dung SO alert nhung TAP O khac
   (chong lan 99,24%, lech 7 o moi phia). Dung con so, sai tuyen bo.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import store                                             # noqa: E402

RA = GOC / "models" / "ket_qua"
DEMO = GOC / "demo"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


def _chay(*lenh: str) -> str:
    r = subprocess.run([sys.executable, *lenh], cwd=GOC, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=3600)
    if r.returncode:
        raise SystemExit(f"⛔ lỗi:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def main() -> int:
    t0 = time.time()
    DEMO.mkdir(exist_ok=True)
    cf = json.loads((GOC / "artefacts/policy_A/cau_hinh.json").read_text(encoding="utf-8"))

    import torch
    if not torch.cuda.is_available():
        print("\n  ⚠️ ⚠️ KHÔNG THẤY CUDA. `locked-replay` sẽ cho TẬP Ô KHÁC với P9.\n"
              "     Xem `models/ket_qua/cpu_vs_cuda.json`. Dừng.\n")
        return 1

    vao = DEMO / "vao_test.parquet"
    store.nap_khong_nhan(cf["chinh_sach"]["nhanh"], "test").to_parquet(vao)
    print(f"  vao_test.parquet ({vao.stat().st_size/1e6:.1f} MB)", flush=True)

    ghi = ["=" * 78, "BẢN LƯU OUTPUT DEMO — dùng khi chạy live gặp lỗi", "=" * 78, ""]
    for nhan, lenh in (
        ("[1/3] python models/nghiem_thu_A.py",
         ("models/nghiem_thu_A.py",)),
        ("[2/3] python models/cham_alert.py --bundle artefacts/policy_A "
         "--vao demo/vao_test.parquet --che-do locked-replay --ra demo/alerts_p9_replay.csv",
         ("models/cham_alert.py", "--bundle", "artefacts/policy_A",
          "--vao", str(vao), "--ra", str(DEMO / "alerts_p9_replay.csv"),
          "--che-do", "locked-replay")),
        ("[3/3] python models/demo_chon_ca.py", ("models/demo_chon_ca.py",)),
    ):
        t = time.time()
        out = _chay(*lenh)
        ghi += ["", "$ " + nhan.split("] ", 1)[1], "", out.rstrip(),
                f"   ({time.time()-t:.1f} giây)", "-" * 78]
        print(f"  {nhan.split(']')[0]}] xong ({time.time()-t:.1f}s)", flush=True)

    (DEMO / "output_terminal.txt").write_text("\n".join(ghi), encoding="utf-8")

    # ── bang P9 ngan, de mo nhanh giua buoi ──────────────────────────────
    p9 = json.loads((RA / "p9.json").read_text(encoding="utf-8"))
    c, m = p9["muc"]["copula"], p9["muc"]["max_percentile"]
    b = p9["bootstrap"]["max_percentile"]

    def pc(x, n=2):
        return f"{x*100:.{n}f}".replace(".", ",")

    def sg(x, n=2):
        return f"{x:+.{n}f}".replace(".", ",")

    L = [f"# Kết quả P9 — bảng ngắn", "",
         f"Test: **{p9['co_mau_test']['n_o']:,}** ô · **{p9['co_mau_test']['n_user']}** user · "
         f"**{p9['co_mau_test']['n_o_duong']}** ô dương · **{p9['co_mau_test']['n_insider']}** "
         f"insider · top-{p9['chinh_sach'].get('N', 2)}/ngày".replace(",", "."), "",
         "| | `copula` (nền) | **A** |", "|---|---:|---:|",
         f"| cảnh báo | {c['n_canh_bao']} | {m['n_canh_bao']} |",
         f"| precision | {pc(c['precision'])}% | **{pc(m['precision'])}%** |",
         f"| onset op. | {c['onset_operational_recall']}/{c['onset_k']} | "
         f"{m['onset_operational_recall']}/{m['onset_k']} |",
         f"| incident | {c['incident'][0]}/{c['incident'][1]} | {m['incident'][0]}/{m['incident'][1]} |",
         f"| macro | {pc(c['macro_recall'])}% | **{pc(m['macro_recall'])}%** |",
         f"| `top5` | {pc(c['top5_ty_le'])}% | {pc(m['top5_ty_le'])}% |", "",
         "| kịch bản | `copula` | **A** |", "|---|---:|---:|"]
    L += [f"| KB{k} | {pc(v)}% | {pc(m['recall_kich_ban'][k])}% |"
          for k, v in c["recall_kich_ban"].items()]
    L += ["", f"**A − `copula` = {sg(b['quan_sat']*100)} điểm**, CI95 "
          f"**[{sg(b['ci95'][0]*100)}, {sg(b['ci95'][1]*100)}]**, "
          f"`p` **{b['p_hai_phia']:.4f}".replace(".", ",") + "**", "",
          "🔴 `28/28` incident **đã bão hoà** — không còn phân biệt được mô hình. A là cải thiện "
          "**xếp hạng ngày độc hại**, **không** phải phát hiện thêm hay phát hiện sớm hơn."]
    (DEMO / "bang_p9.md").write_text("\n".join(L), encoding="utf-8")

    print(f"\n  -> {DEMO.relative_to(GOC)}   ({time.time()-t0:.0f}s)")
    print(f"  ⚠️ Chạy lại `models/bao_cao_demo.py` nếu con số đổi.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
