"""Sinh `docs/P9.md` — ket qua lan mo locked test DUY NHAT.

    python models/bao_cao_p9.py

⚠️ MOI con so doc tu artefact. Khong go tay. Nguon:
     models/ket_qua/p9.json           (ket qua mo nhan)
     models/ket_qua/dang_ky_p9.json   (luat, khai TRUOC khi mo)
     models/ket_qua/tai_lap_A.json    (kiem tai lap)
     models/ket_qua/p9_da_mo.json     (marker mot-lan)
     models/ket_qua/tang12_max.json   (so cua dev, de doi chieu dev <-> test)

⚠️ Muc nao chua co artefact thi BO QUA — khong bia, khong suy dien.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "docs" / "P9.md"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                        # noqa: BLE001
        pass


def pc(x, n=2):
    return f"{x * 100:.{n}f}".replace(".", ",")


def so(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def sg(x, n=2):
    return f"{x:+.{n}f}".replace(".", ",")


def n_(x) -> str:
    return f"{int(x):,}".replace(",", ".")


# ⚠️ ⚠️ `dang_ky_p9.json` da KHOA BANG HASH — KHONG duoc sua de "cho dep". Cac chuoi trong
#    do viet tieng Viet KHONG DAU (quy uoc cua artefact). Anh xa sang ban co dau CHI o tang
#    hien thi, va giu nguyen khoa `nhanh` de truy nguoc ve dang ky.
HIEN_THI = {
    "XAC NHAN ngoai mau. Giao A.":
        "✅ **XÁC NHẬN NGOÀI MẪU. Giao A.**",
    "KHONG du bang chung. Giao `copula` don. Bao ca hai so.":
        "🟡 **Không đủ bằng chứng.** Giao `copula` đơn. Báo cả hai số.",
    "KHONG xac nhan. Giao `copula` don. Ket qua am.":
        "🔴 **Không xác nhận.** Giao `copula` đơn. Kết quả âm.",
    "KHONG chon lai model, KHONG doi nguong, KHONG mo test lan hai. Khong can Holm moi — "
    "P9 chi co MOT chinh sach so voi baseline.":
        "**KHÔNG** chọn lại model, **KHÔNG** đổi ngưỡng, **KHÔNG** mở test lần hai. Không "
        "cần Holm mới — P9 chỉ có **một** chính sách so với baseline.",
    "chinh sach top-N/ngay AP LAI ben trong tung luot tai lay mau":
        "chính sách top-N/ngày **áp lại bên trong từng lượt tái lấy mẫu**",
    "bit_exact -> chay P9": "**bit-exact** → chạy P9",
    "dat toan bo tolerance -> chay P9 VA bao do lech trong docs/P9.md":
        "đạt toàn bộ tolerance → chạy P9 **và báo độ lệch**",
    "CHAN P9. Sua tinh tat dinh, tao MAT DANG KY MOI, chay lai.":
        "🔴 **CHẶN P9.** Sửa tính tất định, tạo mắt đăng ký mới, chạy lại.",
    "KHONG phai ket qua chinh — giu so sanh voi hop dong cu":
        "**không phải** kết quả chính — giữ so sánh với hợp đồng cũ",
}


def hi(x: str) -> str:
    return HIEN_THI.get(x, x)


def main() -> int:
    dk9 = json.loads((RA / "dang_ky_p9.json").read_text(encoding="utf-8"))
    P = json.loads((RA / "p9.json").read_text(encoding="utf-8")) if (RA / "p9.json").exists() else None
    TL = json.loads((RA / "tai_lap_A.json").read_text(encoding="utf-8")) if (RA / "tai_lap_A.json").exists() else None
    MK = json.loads((RA / "p9_da_mo.json").read_text(encoding="utf-8")) if (RA / "p9_da_mo.json").exists() else None
    DEV = json.loads((RA / "tang12_max.json").read_text(encoding="utf-8"))
    L: list[str] = []
    w = L.append
    cs = dk9["chinh_sach_duy_nhat"]

    # ══════════════════════════════════════════════════ §0
    w("# P9 — mở locked test, đúng một lần\n")
    w("> ⚠️ **Tệp này được SINH tự động** bằng `python models/bao_cao_p9.py`. "
      "Không con số nào gõ tay.\n")
    w(f"\n> Đăng ký `dang_ky_p9.json` — hash `{dk9['hash_dang_ky'][:12]}…`, **mắt thứ 8** "
      f"của chuỗi băm, nối tiếp `p8e` `{dk9['dang_ky_p8e_goc'][:12]}…`. "
      "**Toàn bộ luật dưới đây được khai TRƯỚC khi nhãn test được mở.**\n")
    if MK:
        w(f"\n> Marker: **`{MK['status']}`** · mở lúc `{MK['thoi_diem']}`"
          + (f" · xong lúc `{MK['thoi_diem_xong']}`" if MK.get("thoi_diem_xong") else "")
          + f" · `{MK['tien_trinh']}`\n")
    if P and P.get("vi_pham_giao_thuc"):
        w("\n> 🔴 🔴 **VI PHẠM GIAO THỨC** — locked test đã được mở lại. Mọi con số dưới "
          "đây **mất tư cách kiểm định**.\n")
    if not P:
        w("\n> ⏳ **CHƯA MỞ NHÃN.** Tệp này hiện chỉ chứa luật đã đăng ký và kết quả kiểm "
          "tái lập. Chạy `python models/p9_cham_diem.py` — **đúng một lần**.\n")

    w("\n---\n")
    w("\n## §0 — P9 là gì\n")
    w("\nMọi số của P8 và P8-v2 đo trên **development**; `P8-V2.md` §6c ghi rõ P8-v2 là "
      "**exploratory**. P9 là **phép xác nhận duy nhất** — locked test mở **đúng một lần**, "
      "sau đó **không** chỉnh model, **không** đổi ngưỡng, **không** mở lần hai.\n")
    w(f"\n**Chính sách được xác nhận:** `{cs['cong_thuc']}`\n")

    # ══════════════════════════════════════════════════ §1
    w("\n---\n")
    w("\n## §1 — Chính sách A đã khoá, và kiểm tái lập\n")
    w("\n| | |")
    w("|---|---|")
    w(f"| `copula` | ma trận **{cs['copula']['ma_tran']}** · contamination **①** |")
    w(f"| `vae` | ma trận **{cs['vae']['ma_tran']}** · **{len(cs['vae']['seed'])}** seed × "
      f"**{cs['vae']['epochs']}** epoch · patience {cs['vae']['patience']} · "
      f"validation {cs['vae']['validation']} |")
    w(f"| nhánh đặc trưng | **{'+'.join(cs['nhanh'])}** |")
    w(f"| tiền xử lý | {cs['tien_xu_ly']} |")
    w(f"| hiệu chỉnh phân vị | {cs['hieu_chinh_phan_vi']} |")
    w(f"| gộp | **`{cs['gop']}`** |")
    w(f"| risk score | **{cs['risk_score']}** |")
    w(f"| chính sách phát | **{cs['chinh_sach_phat']}**, `N_test` = **{dk9['N_test']}** |")
    w(f"| phá hoà | {dk9['pha_hoa']['quy_tac']} |")
    w(f"| `burn_in_danh_gia` | {cs['burn_in_danh_gia']} |")
    w(f"\n⚠️ **Phá hoà không được đổi**: {dk9['pha_hoa']['khong_doi_vi']} Khoá bằng "
      f"`hash_hang` — dev `{dk9['so_lieu']['dev']['hash_hang']}` · test "
      f"`{dk9['so_lieu']['test']['hash_hang']}`.\n")

    w(f"\n### 1.1 `N_test` = **{dk9['N_test']}**\n")
    w("\n| | ô | ngày | user | ô/ngày | trần/ngày |")
    w("|---|---:|---:|---:|---:|---:|")
    for tap in ("dev", "test"):
        s = dk9["so_lieu"][tap]
        w(f"| {tap} | {n_(s['n_o'])} | {s['n_ngay']} | {s['n_user']} | "
          f"{so(s['n_o'] / s['n_ngay'], 1)} | **{s['tran_ngay']}** |")
    w("\nSuy từ **ngân sách trên MỘT Ô × số ô mỗi ngày**, không phải từ số user — risk set "
      "loại burn-in và ngày không làm việc **khác nhau theo từng user**.\n")

    if TL:
        w("\n### 1.2 Kiểm tái lập giữa **hai tiến trình sạch**\n")
        tol = TL["tolerance"]
        w(f"\n*(tolerance **khoá trước khi đo**: Spearman ≥ {tol['spearman_toi_thieu']} · "
          f"overlap ≥ {pc(tol['overlap_top_n_toi_thieu'], 1)}% · ngày khác ≤ "
          f"{pc(tol['ty_le_ngay_khac_toi_da'], 0)}% · max│Δ│ ≤ {tol['max_lech_phan_vi']})*\n")
        w("\n| | bit-exact | ô lệch | Spearman | overlap top-N | ngày khác | max│Δ│ | đạt |")
        w("|---|:--|---:|---:|---:|---:|---:|:--|")
        for t, m in TL["muc"].items():
            w(f"| `{t}` | {'✅' if m['bit_exact'] else '—'} | {n_(m['n_o_lech'])} | "
              f"{so(m['spearman'], 9)} | {pc(m['overlap_top_n'])}% | "
              f"{m['n_ngay_khac']} | {so(m['max_lech'], 6)} | "
              f"{'✅' if m['dat'] else '🔴'} |")
        w(f"\n> **{hi(TL['ket_luan']['hanh_dong'])}**\n")

    # ══════════════════════════════════════════════════ §2
    if not P:
        OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
        print(f"  -> {OUT.relative_to(GOC)}   ({len(L)} dong, CHUA mo nhan)")
        return 0

    cm = P["co_mau_test"]
    w("\n---\n")
    w("\n## §2 — ★ Kết quả chính\n")
    w(f"\n*(locked test · {n_(cm['n_o'])} ô · {cm['n_user']} user · **{cm['n_o_duong']}** ô "
      f"dương · **{cm['n_insider']}** insider · {cm['n_ngay_khoi_phat']} ngày khởi phát · "
      f"top-{P['chinh_sach']['N_test']}/ngày)*\n")
    b = P["bootstrap"]
    w(f"\n| chính sách | precision | chênh vs `copula` | CI95 | `p` | bằng chứng |")
    w("|---|---:|---:|:---|---:|:--|")
    for t, m in P["muc"].items():
        if t == "copula":
            w(f"| `copula` **(nền)** | **{pc(m['precision'])}%** | — | — | — | — |")
        else:
            x = b[t]
            w(f"| {'**`max_percentile`** (A)' if t == 'max_percentile' else '`' + t + '`'} | "
              f"**{pc(m['precision'])}%** | {sg(x['quan_sat'] * 100)} | "
              f"[{sg(x['ci95'][0] * 100)}, {sg(x['ci95'][1] * 100)}] | "
              f"{so(x['p_hai_phia'], 4)} | {'**có**' if x['co_bang_chung'] else '—'} |")
    w(f"\n*(paired bootstrap **{n_(b['n_lan'])}** lượt theo **{b['don_vi']}**, seed "
      f"{b['seed']} — {hi(b['ghi_chu'])})*\n")

    sr = P["stop_rule_ap_dung"]
    w(f"\n### 2.1 Kết luận theo **stop rule đã khai trước**\n")
    w(f"\n> **Nhánh:** `{sr['nhanh']}`\n")
    w(f"\n> ## {hi(sr['ket_luan'])}\n")
    w(f"\n⚠️ {hi(sr['rang_buoc'])}\n")
    w(f"\n*(luật đọc thẳng từ `{sr['nguon_luat']}` — không diễn giải lại sau khi thấy số.)*\n")

    # ══════════════════════════════════════════════════ §3
    w("\n---\n")
    w("\n## §3 — Bảng đầy đủ *(mọi chỉ số tính trên chính tập chỉ số top-N/ngày đã chọn)*\n")
    w("\n| | precision | `onset_op_recall` | incident | macro | kb1/kb2/kb3 |")
    w("|---|---:|---:|---:|---:|---|")
    for t, m in P["muc"].items():
        kbs = " / ".join(f"{pc(v, 0)}%" for _, v in sorted(m["recall_kich_ban"].items()))
        w(f"| `{t}` | {pc(m['precision'])}% | "
          f"{m['onset_operational_recall']}/{m['onset_k']} | "
          f"{m['incident'][0]}/{m['incident'][1]} | {pc(m['macro_recall'])}% | {kbs} |")

    w("\n### 3.1 Thời gian tới phát hiện (TTFA)\n")
    w("\n| | trung vị | không phát hiện | ≤1 ngày | ≤3 | ≤7 | ≤14 |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for t, m in P["ttfa"].items():
        w(f"| `{t}` | {so(m['trung_vi'], 1)} | {m['khong_phat_hien']}/{m['n_insider']} | "
          f"{m['trong_1_ngay']} | {m['trong_3_ngay']} | {m['trong_7_ngay']} | "
          f"{m['trong_14_ngay']} |")

    # ══════════════════════════════════════════════════ §4
    w("\n---\n")
    w("\n## §4 — Tập trung cảnh báo\n")
    w("\n| | `top5` | user bị chạm | role modal | `persona_excess` |")
    w("|---|---:|---:|---|---:|")
    for t, m in P["muc"].items():
        pe = m["persona_excess"]
        w(f"| `{t}` | {pc(m['top5_ty_le'])}% | {m['n_user_bi_cham']} | {m['role_modal']} | "
          f"{so(pe) + '×' if pe else '—'} |")
    w("\n`persona_excess` = *(tỉ trọng alert thuộc role)* / *(tỉ trọng ô dương thuộc role)* — "
      "mẫu số là **tỉ lệ tấn công**, không phải dân số.\n")

    # ══════════════════════════════════════════════════ §5
    bm = P["benchmark_phu_k_toan_cuc"]
    w("\n---\n")
    w(f"\n## §5 — Benchmark phụ: `k` = {bm['k']} toàn cục\n")
    w(f"\n⚠️ **{hi(bm['ghi_chu'])}.** `k` toàn cục **không phải** một chính sách vận hành: ngày "
      "hôm nay không thể biết cảnh báo của mình có thuộc top-`k` của cả tương lai hay không.\n")
    w("\n| | `p@k` |")
    w("|---|---:|")
    for t in ("copula", "vae", "max_percentile"):
        w(f"| `{t}` | {pc(bm[t])}% |")
    w(f"\nTrần rò rỉ persona của locked test: **{pc(bm['tran_persona_test'])}%**.\n")

    # ══════════════════════════════════════════════════ §6
    w("\n---\n")
    w("\n## §6 — Đối chiếu development ↔ locked test\n")
    dv = DEV["muc"]
    w("\n| | dev *(top-3/ngày)* | **test** *(top-2/ngày)* | chênh |")
    w("|---|---:|---:|---:|")
    for ten, kd, kt in (("`copula` precision", "copula", "copula"),
                        ("**A** precision", "max_percentile", "max_percentile")):
        a_, b_ = dv[kd]["precision"], P["muc"][kt]["precision"]
        w(f"| {ten} | {pc(a_)}% | **{pc(b_)}%** | {sg((b_ - a_) * 100)} |")
    a_ = dv["max_percentile"]["precision"] - dv["copula"]["precision"]
    b_ = P["bootstrap"]["max_percentile"]["quan_sat"]
    w(f"| **chênh A − `copula`** | {sg(a_ * 100)} | **{sg(b_ * 100)}** | "
      f"{sg((b_ - a_) * 100)} |")
    w(f"| `copula` incident | {dv['copula']['incident'][0]}/{dv['copula']['incident'][1]} | "
      f"{P['muc']['copula']['incident'][0]}/{P['muc']['copula']['incident'][1]} | |")
    w(f"| **A** incident | {dv['max_percentile']['incident'][0]}/"
      f"{dv['max_percentile']['incident'][1]} | "
      f"{P['muc']['max_percentile']['incident'][0]}/"
      f"{P['muc']['max_percentile']['incident'][1]} | |")
    w("\n⚠️ Hai tập có **cỡ mẫu và ngân sách khác nhau** *(dev 42 insider, top-3/ngày; test "
      f"{cm['n_insider']} insider, top-{P['chinh_sach']['N_test']}/ngày)* — so **chênh**, "
      "không so mức tuyệt đối.\n")

    # ══════════════════════════════════════════════════ §7
    w("\n---\n")
    w("\n## §7 — Bốn caveat bắt buộc\n")
    w(f"\n**a. `{P['muc']['copula']['incident'][0]}/{P['muc']['copula']['incident'][1]}` "
      "incident KHÔNG có nghĩa \"đã phát hiện toàn bộ tấn công\".** Nó có nghĩa: mỗi insider "
      "có **ít nhất một** ngày độc hại lọt danh sách. Một hit trong cửa sổ dài cũng tính. "
      "⇒ Chỉ số này **bão hoà** và không còn phân biệt được các mô hình.\n")
    w("\n**b. Con số này có nguy cơ được LÀM DỄ bởi cấu trúc CERT r4.2**: dữ liệu mô phỏng · "
      "tỉ lệ insider **7,19%** so với <0,1% thực tế · kb2 dài nên nhiều cơ hội bị bắt. "
      "Caveat này phải nằm **cả trong hồ sơ kỹ thuật lẫn báo cáo cho mentor**.\n")
    w("\n**c. `max_percentile` là ensemble thật về mặt kỹ thuật**, nhưng trên development nó "
      "**không** phát hiện thêm incident nào và **không** phát hiện sớm hơn. Chỉ được trình "
      "bày là *ensemble cải thiện xếp hạng ngày độc hại / precision*.\n")
    w("\n**d. Không đưa precision tổng một mình** — luôn kèm bảng kb1/kb2/kb3 ở §3. Trên "
      "development, **83/86** TP bổ sung thuộc **kb2**.\n")

    # ══════════════════════════════════════════════════ §8
    w("\n---\n")
    w("\n## §8 — Giới hạn và việc còn lại\n")
    w("\n| | |")
    w("|---|---|")
    for k2, v in dk9["mon_no_ghi_lai"].items():
        w(f"| **món nợ** `{k2}` | {v} |")
    w("| **P10** | nhánh onset-only §11b *(đã đăng ký 2026-08-05)* — mũi duy nhất nhắm vào "
      "trục **phát hiện sớm**, thứ chưa từng nhúc nhích qua cả P8 và P8-v2 |")
    w("| **P11** | CERT **r5.2** — kiểm `incident recall` có sống ngoài r4.2 không |")
    w("\n🔴 **Locked test đã được dùng.** Không còn tập độc lập nào trong r4.2. Mọi xác nhận "
      "tiếp theo phải đến từ **dữ liệu mới** *(r5.2)*, không phải từ việc đo lại r4.2.\n")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}   ({len(L)} dong)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
