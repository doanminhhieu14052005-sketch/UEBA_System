"""Sinh hai hinh cho bao cao + demo -> `demo/assets/`.

    python models/demo_hinh.py

⚠️ MOI con so doc tu artefact. Khong go tay. Nguon:
     models/ket_qua/model_summary.json · ensemble.json · p8v2_B.json · p9.json · demo_ca.json

Hinh 1  cac chang da do va KET QUA tung chang  (phieu quyet dinh)
Hinh 2  co che top-N/ngay tren mot ngay cu the

⚠️ ⚠️ HINH 1 KHONG duoc ve thanh mot phieu thu hep don dieu. Lich su that KHONG phai mot
   duong di len: ba lan mo rong ho mo hinh deu cho ket qua AM, va thu duy nhat mua duoc gi
   la mot PHEP GOP. Nen moi chang phai mang nhan ket qua **am hay duong** ngay tren hinh —
   neu khong, hinh se ke mot cau chuyen tien bo deu dan ma du an khong he co.

⚠️ HINH 2 dung CHAM (dot plot), khong dung cot. Diem `p_max` nam trong dai 0,998-1,000 nen
   truc x phai phong to; cot ma cat truc goc la mot anti-pattern (dien tich noi doi), con
   cham thi khong ngu y dien tich tu 0.

Bang mau: slot 1 va 2 cua bang phan loai tham chieu, DA CHAY VALIDATOR:
   #2a78d6 + #eb6834 — qua ca 6 check o che do sang, CVD dE 24,7 (nguong 8), thuong 33,6.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "demo" / "assets"

# ── bang mau (da validate) + muc in ──────────────────────────────────────
NEN = "#fcfcfb"
XANH, CAM = "#2a78d6", "#eb6834"
MUC, MUC2, MO = "#0b0b0b", "#52514e", "#898781"
LUOI, TRUC = "#e1e0d9", "#c3c2b7"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.facecolor": NEN, "axes.facecolor": NEN, "savefig.facecolor": NEN,
        "font.size": 10, "axes.edgecolor": TRUC, "axes.labelcolor": MUC2,
        "xtick.color": MO, "ytick.color": MO, "text.color": MUC,
        "axes.grid": False, "figure.dpi": 200,
    })
    return plt


def n_(x):
    return f"{int(x):,}".replace(",", ".")


def so(x, n=2):
    # dau tru THAT (U+2212) — tai lieu tieng Viet cua du an dung ky tu nay
    return f"{x:.{n}f}".replace(".", ",").replace("-", "−")


# ══════════════════════════════════════════════ HINH 1
def hinh1(plt) -> dict:
    ms = json.loads((RA / "model_summary.json").read_text(encoding="utf-8"))["bang"]
    en = json.loads((RA / "ensemble.json").read_text(encoding="utf-8"))
    p9 = json.loads((RA / "p9.json").read_text(encoding="utf-8"))
    td, cm = en["tham_do"], en["cheo_ma_tran"]
    b = p9["bootstrap"]["max_percentile"]
    bt = cm["chenh_lech_cap"]

    n_p7, n_mh = len(ms), len({r["mo_hinh"] for r in ms})
    n_uv, n_qua = len(td["ung_vien"]), td["n_qua_cong_1"]

    # (nhan, so ung vien do, ket qua, duong?)
    chang = [
        (f"P7 — tầng mô hình\n{n_mh} mô hình / 3 họ", n_p7,
         "chốt `copula` + nhánh cá nhân", True),
        (f"GĐ4 — cổng ① không nhãn\n{n_qua}/{n_uv} qua cổng", n_uv,
         "chọn X1 — nhưng cổng không nhãn\nkhông đo được chất lượng", False),
        ("GĐ5 — ensemble `copula+X1`", 1,
         f"ÂM  ({so(bt['quan_sat']*100)} điểm,\nCI95 trọn dưới 0)", False),
        ("P8-v2 — phép gộp `max`\nA và B", 2,
         "A thắng · B bị loại", True),
        ("P9 — mở test đúng một lần", 1,
         f"XÁC NHẬN  ({so(b['quan_sat']*100, 2)} điểm,\n"
         f"CI95 loại 0, p {so(b['p_hai_phia'], 4)})", True),
    ]
    y = np.arange(len(chang))[::-1]
    fig, ax = plt.subplots(figsize=(9.2, 4.4))
    for k, (ten, n, kq, duong) in enumerate(chang):
        ax.barh(y[k], n, height=0.5, color=XANH if duong else MO,
                edgecolor=NEN, linewidth=2)
        ax.text(n + 1.6, y[k], n_(n), va="center", ha="left",
                fontsize=11, fontweight="bold", color=MUC)
        ax.text(-2.0, y[k], ten, va="center", ha="right", fontsize=9, color=MUC2)
        # ⚠️ Cot ket qua o mot X CO DINH ben phai moi thanh dai nhat. Ban dau toi dat x=30
        #    va chu DE LEN THANH cua hai chang dau — khong doc duoc. Chi thay khi mo anh ra.
        ax.text(96, y[k], kq, va="center", ha="left", fontsize=8.5,
                color=MUC if duong else MO,
                fontweight="bold" if "XÁC NHẬN" in kq or "ÂM" in kq else "normal")

    ax.set_yticks([])
    ax.set_xlim(0, 190)
    ax.set_xticks([0, 20, 40, 60, 80])
    ax.set_xlabel("số cấu hình được đo ở chặng đó", fontsize=9)
    ax.spines[["top", "right", "left"]].set_visible(False)
    # ⚠️ Dat ca ba dong bang TOA DO TUONG MINH. `set_title(pad=…)` + `text(1.155)` chong
    #    len nhau — chi thay khi mo anh ra, khong thay khi doc code.
    ax.text(0, 1.34, "Các chặng đã đo, và kết quả của từng chặng", transform=ax.transAxes,
            fontsize=12.5, fontweight="bold", color=MUC, va="bottom")
    ax.text(0, 1.22, "Ba lần mở rộng họ mô hình đều cho kết quả ÂM — cải thiện duy "
                     "nhất đến từ cơ chế gộp điểm.",
            transform=ax.transAxes, fontsize=9, color=MUC2, va="bottom")
    for x, c, t in ((0.0, XANH, "được giữ lại"), (0.145, MO, "kết quả âm")):
        ax.plot([x + 0.008], [1.10], "s", ms=7, color=c, transform=ax.transAxes,
                clip_on=False)
        ax.text(x + 0.024, 1.10, t, transform=ax.transAxes, fontsize=8.5,
                va="center", color=MUC2)
    ax.xaxis.set_label_coords(0.21, -0.115)
    fig.subplots_adjust(left=0.235, right=0.99, top=0.74, bottom=0.16)
    f = OUT / "hinh1_cac_chang.png"
    fig.savefig(f)
    plt.close(fig)
    return {"tep": f.name, "n_p7": n_p7, "n_mo_hinh": n_mh,
            "n_ung_vien_gd4": n_uv, "n_qua_cong_1": n_qua}


# ══════════════════════════════════════════════ HINH 2
def hinh2(plt) -> dict:
    d = json.loads((RA / "demo_ca.json").read_text(encoding="utf-8"))
    nd, N = d["ngay_demo"], d["N"]
    top = nd["bang_top"]

    fig, ax = plt.subplots(figsize=(9.6, 4.5))
    y = np.arange(len(top))[::-1]
    px = [x["p_max"] for x in top]
    lo, hi = min(px), max(px)
    dem = (hi - lo) * 0.10
    ax.set_xlim(lo - dem, hi + dem)

    # ⚠️ Nhan lam TICK LABEL o cot trai co dinh, khong dat theo toa do du lieu. Ban dau toi
    #    dat nhan canh tung cham va chung TRAN CA HAI MEP — chi thay khi mo anh ra.
    nhan = []
    for x in top:
        t = (f"KB{x['kich_ban']}" + (" · khởi phát" if x["ngay_khoi_phat"] else "")
             ) if x["y_event"] else "y_event = 0"
        nhan.append(f"{x['hang_trong_ngay']}.  {x['user']}   {t}")
    ax.set_yticks(y, nhan, fontsize=9)
    for t, x in zip(ax.get_yticklabels(), top):
        t.set_color(MUC if x["y_event"] else MUC2)
    ax.tick_params(axis="y", length=0, pad=8)

    for k, x in enumerate(top):
        ax.plot(x["p_max"], y[k], "o", ms=11, color=XANH if x["y_event"] else CAM,
                markeredgecolor=NEN, markeredgewidth=2, zorder=3)

    ax.axhline(y[N] + 0.5, color=MUC, lw=1.6, ls=(0, (5, 3)), zorder=2)
    ax.text(0.012, (y[N] + 0.62 - ax.get_ylim()[0]) / (ax.get_ylim()[1] - ax.get_ylim()[0]),
            f"ngân sách: chỉ {N} cảnh báo mỗi ngày", transform=ax.transAxes,
            fontsize=9, fontweight="bold", color=MUC, va="bottom")
    # ⚠️ Dat ben PHAI — cac cham hang 4-6 nam o phia trai truc da phong to, chu o x=0,012
    #    de len chung. Chi thay khi mo anh ra.
    ax.text(0.55, 0.045,
            f"ô hạng {N+1} thua hạng {N} đúng {so(nd['chenh_hang_N_va_N+1'], 6)} điểm",
            transform=ax.transAxes, fontsize=8.5, color=MUC2)

    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", color=LUOI, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.set_xlabel("p_max — phân vị so với phân phối điểm trên tập fit, "
                  "KHÔNG phải xác suất tấn công", fontsize=9)
    ax.text(0, 1.30, f"Một ngày: {nd['ngay']} — {n_(nd['n_o'])} ô được chấm, "
                     f"{nd['n_o_duong']} ô là ngày tấn công thật",
            transform=ax.transAxes, fontsize=12.5, fontweight="bold", color=MUC, va="bottom")
    ax.text(0, 1.185, f"Ô hạng {N+1} là một ngày tấn công thật và nó bị cắt — không phải vì "
                      "điểm thấp, mà vì hết suất.",
            transform=ax.transAxes, fontsize=9, color=MUC2, va="bottom")
    for x, c, t in ((0.0, XANH, "ngày tấn công thật"), (0.245, CAM, "y_event = 0 — không có sự kiện độc hại được gán nhãn")):
        ax.plot([x + 0.007], [1.09], "o", ms=8, color=c, transform=ax.transAxes,
                clip_on=False)
        ax.text(x + 0.022, 1.09, t, transform=ax.transAxes, fontsize=8.5,
                va="center", color=MUC2)
    fig.subplots_adjust(left=0.265, right=0.975, top=0.745, bottom=0.155)
    f = OUT / "hinh2_top_n_ngay.png"
    fig.savefig(f)
    plt.close(fig)
    return {"tep": f.name, "ngay": nd["ngay"], "n_o": nd["n_o"], "N": N}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    plt = _mpl()
    r = {"hinh1": hinh1(plt), "hinh2": hinh2(plt),
         "bang_mau": {"xanh": XANH, "cam": CAM,
                      "da_validate": "6/6 check che do sang, CVD dE 24,7 (nguong 8)"}}
    (RA / "demo_hinh.json").write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    for k, v in r.items():
        if k != "bang_mau":
            print(f"  {v['tep']}")
    print(f"  -> {OUT.relative_to(GOC)}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
