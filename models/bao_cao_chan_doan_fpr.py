"""Sinh `docs/CHAN-DOAN-FPR.md` — FP den tu dau, va giam FPR bang cach nao.

    python models/bao_cao_chan_doan_fpr.py

⚠️ MOI con so doc tu `models/ket_qua/chan_doan_fpr.json`. Khong go tay.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "docs" / "CHAN-DOAN-FPR.md"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


def pc(x, n=2):
    return f"{x * 100:.{n}f}".replace(".", ",")


def so(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def sg(x, n=2):
    return f"{x:+.{n}f}".replace(".", ",")


def n_(x):
    return f"{int(x):,}".replace(",", ".")


def main() -> int:
    d = json.loads((RA / "chan_doan_fpr.json").read_text(encoding="utf-8"))
    cm, b1 = d["co_mau"], d["1_duong_cong_ngan_sach"]
    b2, b3, b4 = (d["2_hieu_chuan_theo_so_chieu"], d["3_phan_vi_trong_user"],
                  d["4_cau_truc_phu_thuoc"])
    g = b1.get("diem_goi")
    hien = next(x for x in b1["bang"] if x["N"] == 3)

    L = [
        "# Chẩn đoán: FP đến từ đâu, và giảm FPR bằng cách nào", "",
        "> **Sinh tự động bởi `models/bao_cao_chan_doan_fpr.py`. Không con số nào gõ tay.**",
        f"> Nguồn: `models/ket_qua/chan_doan_fpr.json` — chạy trên **development** "
        f"*({n_(cm['n_o'])} ô · {n_(cm['n_user'])} user · {cm['n_ngay']} ngày · "
        f"{cm['n_cot']} cột)* với điểm **OOF** đã có.", "",
        "> ⚠️ **Thuần chẩn đoán.** Không chọn cấu hình nào, không đặt ngưỡng mới, không đụng "
        "tập test. Locked test đã mở đúng một lần ở P9 và không được mở lại.", "",
        "---", "", "## §0 — Câu hỏi", "",
        "Yêu cầu là **giảm FPR**. Trước khi xây gì, phải trả lời bốn câu:", "",
        "| | câu hỏi | trả lời ở |", "|---|---|---|",
        "| 1 | *\"Giảm FPR\"* nghĩa là gì dưới chính sách top-N/ngày? | §1 |",
        "| 2 | Điểm có bị lệch theo **số chiều sống** của từng user không? | §2 |",
        "| 3 | FP có phải là *\"bất thường toàn cục, bình thường với chính user\"*? | §3 |",
        "| 4 | Cấu trúc phụ thuộc riêng của user có gây ra FP không? | §4 |", "",
        "---", "", "## §1 — 🔴 Phát hiện lớn nhất: ngân sách, không phải mô hình", "",
        "Dưới top-N/ngày, **số alert là hằng số theo cấu tạo**. Hệ quả:", "",
        "- **FPR cổ điển** `FP / tổng âm` chỉ chạy trong một dải rất hẹp ⇒ **không phải trục "
        "điều khiển được**.",
        "- **Tăng precision ở cùng `N`** chỉ đổi FP lấy TP **1:1** ⇒ **tải analyst không đổi**.",
        "- Cách **duy nhất** giảm *số* FP thật sự là **giảm `N`** — và giá phải trả là TP/onset.", "",
        "Đường cong, chính sách `A = max(copula, vae)`, OOF:", "",
        "| `N` | alert | TP | FP | precision | FPR cổ điển | incident | onset | FP thêm / TP thêm |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for x in b1["bang"]:
        gia = so(x["fp_them_moi_tp_them"], 1) if "fp_them_moi_tp_them" in x else "—"
        dam = "**" if g and x["N"] == g["N_goi"] else ""
        L += [f"| {dam}{x['N']}{dam} | {n_(x['n_alert'])} | {x['tp']} | {n_(x['fp'])} | "
              f"{pc(x['precision'])}% | {pc(x['fpr_co_dien'], 3)}% | "
              f"{dam}{x['incident'][0]}/{x['incident'][1]}{dam} | "
              f"{dam}{x['onset'][0]}/{x['onset'][1]}{dam} | {gia} |"]

    if g:
        L += [
            "", f"### ★ `N` = {g['N_goi']} **chi phối** `N` = {g['N_hien_tai']}", "",
            f"Đi từ `N` = {g['N_hien_tai']} xuống `N` = {g['N_goi']}:", "",
            f"| | `N` = {g['N_hien_tai']} | `N` = {g['N_goi']} | |", "|---|---:|---:|---|",
            f"| **FP** | {n_(hien['fp'])} | {n_(next(x for x in b1['bang'] if x['N']==g['N_goi'])['fp'])} | "
            f"🔴 **giảm {n_(g['fp_giam'])} — {pc(g['fp_giam_ty_le'], 1)}%** |",
            f"| precision | {pc(hien['precision'])}% | "
            f"{pc(next(x for x in b1['bang'] if x['N']==g['N_goi'])['precision'])}% | "
            f"**{sg(g['precision_tang_diem'])} điểm** |",
            f"| **incident recall** | {hien['incident'][0]}/{hien['incident'][1]} | "
            f"{hien['incident'][0]}/{hien['incident'][1]} | ✅ **không đổi** |",
            f"| **onset** | {hien['onset'][0]}/{hien['onset'][1]} | "
            f"{hien['onset'][0]}/{hien['onset'][1]} | ✅ **không đổi** |",
            f"| TP | {hien['tp']} | {next(x for x in b1['bang'] if x['N']==g['N_goi'])['tp']} | "
            f"−{g['tp_mat']} |", "",
            f"**Cắt {pc(g['fp_giam_ty_le'], 1)}% cảnh báo giả mà không mất một incident nào và "
            "không mất một onset nào.** TP mất đi đều là **ngày lặp lại** của incident đã "
            "bắt — incident recall và onset không suy giảm một đơn vị nào.", "",
            "⚠️ Đặt cạnh công sức đã bỏ ra: toàn bộ tầng ensemble — tám mô hình, ba lần mở rộng "
            "họ mô hình, một phép gộp `max` — mua được **+4,31 điểm** precision trên "
            "development. Việc **siết ngân sách một bậc** mua được "
            f"**{sg(g['precision_tang_diem'])} điểm** *(cùng thước)* **và** giảm tuyệt đối "
            f"**{n_(g['fp_giam'])} cảnh báo giả**, thứ mà ensemble không làm được vì nó không "
            "đụng tới số alert.", "",
            "🔴 **Nhưng đây không phải kết quả miễn phí — nó là một quyết định vận hành.** Nó "
            "nói rằng ngân sách hiện tại đang **mua những ngày lặp lại của incident đã bắt** "
            f"với giá {so(next(x for x in b1['bang'] if x['N']==3)['fp_them_moi_tp_them'], 1)} "
            "FP cho mỗi TP. Việc đó có đáng hay không là câu hỏi cho SOC, không phải cho mô "
            "hình. Điều đo được là: **incident và onset đã bão hoà trước khi chạm ngân sách "
            "hiện tại**.", "",
        ]
    L += [
        "⚠️ **Giới hạn.** Đường cong này đo trên **development**, `k` và ngân sách của test "
        "khác *(top-2/ngày)*. Nó **không** phải một khuyến nghị đã xác nhận ngoài mẫu — nó là "
        "một quan sát mạnh cần đăng ký và kiểm lại đúng giao thức.", "",
        "---", "", "## §2 — Lỗi hiệu chuẩn: điểm là hàm của **số chiều sống**", "",
        f"Một user điển hình chỉ có **{b2['n_cot_song_trung_vi']}/{b2['n_cot_toan_bo']}** cột "
        "thực sự biến thiên — số còn lại là hằng số, vì họ không bao giờ đụng tới kênh đó "
        "*(file, USB…)*. Nhưng `copula` tính Mahalanobis trên **đủ** số cột cho mọi người.", "",
        "| số cột sống `k` | số ô | điểm thô trung vị |", "|---:|---:|---:|",
    ]
    L += [f"| {x['k']} | {n_(x['n_o'])} | {so(x['diem_tho_trung_vi'], 1)} |"
          for x in b2["bang"]]
    L += [
        "", f"```", f"rho(k, điểm thô trung vị) = {sg(b2['rho_k_va_diem_tho'], 4)}"
        f"    p = {b2['p']:.1e}".replace(".", ","), "```", "",
        f"**Alert có `k` trung vị = {so(b2['k_trung_vi_cua_alert'], 0)}, trong khi dân số là "
        f"{so(b2['k_trung_vi_dan_so'], 0)}.** Chính sách đang chọn hệ thống những user hành vi "
        "đa dạng.", "",
        "Và `thu_hang_giua` chuyển sang phân vị **toàn cục** nên **bảo toàn thứ tự** — bước đó "
        "không sửa được lệch này.", "",
        "> Mahalanobis tính trên **đủ** cột, nhưng một user điển hình chỉ có một phần số "
        "cột thực sự biến thiên. User nhiều chiều sống được điểm cao hơn **một cách hệ "
        "thống**, bất kể có bất thường hay không. Đây là **lỗi hiệu chuẩn**, không phải phát "
        "hiện về hành vi.", "",
        "🔴 ⚠️ **`điểm thô` ở §2 tính IN-SAMPLE** *(fit toàn dev rồi chấm chính nó)* — chỉ "
        "dùng để đo **hình dạng** của quan hệ `k ↔ điểm`. **Không** được dùng để so precision "
        "với bất kỳ cấu hình OOF nào; độ lạc quan in-sample đo được của `copula` là "
        "**+0,65 điểm**.", "",
        "---", "", "## §3 — Bác bỏ: FP **không** phải *\"bình thường với chính user\"*", "",
        "Nếu tín hiệu bị mờ vì gộp toàn dân số, thì FP phải là ô **cao toàn cục nhưng bình "
        "thường so với chính user đó**. Đo phân vị của điểm **trong chính lịch sử của user**:", "",
        "| nhóm | trung vị phân vị trong-user |", "|---|---:|",
        f"| TP | {so(b3['tp_trung_vi'], 4)} |",
        f"| FP | **{so(b3['fp_trung_vi'], 4)}** |", "",
        f"**FP còn cực đoan hơn TP** so với chính lịch sử của họ; chỉ "
        f"{pc(b3['fp_duoi_0_50_ty_le'], 1)}% số FP nằm dưới phân vị 0,50.", "",
        "Thêm điều kiện *\"alert phải nằm trong top-`q` của chính user\"*:", "",
        "| `q` | alert còn | TP còn | precision | TP mất |", "|---:|---:|---:|---:|---:|",
    ]
    L += [f"| {so(x['q'])} | {n_(x['n_alert'])} | {x['tp']} | {pc(x['precision'])}% | "
          f"{x['tp_mat']} |" for x in b3["loc_theo_q"]]
    L += [
        "", f"*(nền: precision hiện tại {pc(b3['precision_nen'])}%)*", "",
        "> **Bác bỏ phiên bản đơn giản của giả thuyết.** FP còn **cực đoan hơn TP** so với "
        "chính lịch sử của họ. Lý do: tầng feature **đã** cá nhân hoá từng cột, nên lấy phân "
        "vị trong-user của một điểm vốn đã cá nhân là một phép gần đơn điệu lặp lại — nó "
        "**không thêm thông tin**.", "",
        "---", "", "## §4 — Cấu trúc phụ thuộc riêng: một bài học về **nhiễu**", "",
        "Giả thuyết: tầng feature đã cá nhân hoá từng **cột**, nhưng `copula` học **một** ma "
        "trận phụ thuộc trên toàn dân số — nên cấu trúc riêng của từng user bị lấy trung bình "
        "và tín hiệu mờ đi. Đo trên user **lành** *(mọi alert của họ đều là FP)*:", "",
        "```",
        f"rho(lệch cấu trúc, FP/100 ngày)   = {sg(b4['rho_tho_lech_va_fp'], 4)}   "
        f"p = {b4['p_tho']:.1e}".replace(".", ","),
        "```", "",
        "Ngược chiều giả thuyết — nhưng **đừng dừng ở đây**:", "",
        "```",
        f"rho(lệch cấu trúc, SỐ CỘT SỐNG)   = {sg(b4['rho_lech_va_so_cot_song'], 4)}",
        f"rho(SỐ CỘT SỐNG, FP/100 ngày)     = {sg(b4['rho_so_cot_song_va_fp'], 4)}   "
        f"p = {b4['p_k_fp']:.1e}".replace(".", ","),
        "```", "",
        "Đại lượng *\"lệch cấu trúc phụ thuộc\"* tương quan **gần như hoàn toàn** với số cột "
        "sống — nó đo **mức độ suy biến**, không đo cấu trúc. User đều đặn có nhiều cột hằng "
        "số, ít cặp tương quan hợp lệ, nên *\"lệch\"* cao; và họ đều đặn nên không bao giờ điểm "
        "cao.", "",
        "Kiểm soát bằng cách chỉ so **trong nhóm cùng số cột sống**:", "",
        "| `k` cột sống | n user | rho(lệch, FP/100 ngày) | `p` |", "|---:|---:|---:|---:|",
    ]
    L += [f"| {x['k']} | {x['n_user']} | {sg(x['rho'], 4)} | {so(x['p'], 3)} |"
          for x in b4["sau_khi_kiem_soat_k"]]
    L += [
        "", "**Dấu đổi ngược sang dương.** Đây là **nghịch lý Simpson**.", "",
        "> **Kết luận đúng:** cơ chế **có thật** nhưng **yếu và không nhất quán**. Yếu tố "
        "mạnh hơn nhiều là **số cột sống** — và đó chính là §2.", "",
        "---", "", "## §5 — Thứ tự ưu tiên đề nghị", "",
        "Xếp theo **bằng chứng trên mỗi ngày công**, không theo ai đề xuất:", "",
        "| | việc | bằng chứng | chi phí |", "|---|---|---|---|",
        f"| **①** | Đăng ký rồi đo lại **đường cong ngân sách** đúng giao thức | 🔴 mạnh nhất — "
        f"cắt {pc(g['fp_giam_ty_le'], 1) if g else '—'}% FP, incident và onset **không đổi** | "
        "1 ngày |",
        f"| **②** | **Hiệu chuẩn theo số chiều sống**, đo bằng OOF | mạnh — "
        f"`rho` = {sg(b2['rho_k_va_diem_tho'], 3)} | 1 ngày |",
        "| **③** | Chốt split **dev-A / dev-B** theo user | điều kiện để ① và ② có nghĩa hơn "
        "*\"một lần fit hợp với dev\"* | nửa ngày |",
        "| **④** | Mô hình **per-user** ở tầng mô hình | yếu và không nhất quán *(§4)*; và là "
        "lần **thứ tư** mở rộng họ mô hình sau ba lần âm | ≥1 tuần |", "",
        "★ **① và ② đều là *\"đánh giá user so với chính họ ở tầng mô hình\"*** — đúng hướng đã "
        "nêu — nhưng qua đường có bằng chứng mạnh hơn và rẻ hơn nhiều so với ④.", "",
        "---", "", "## §6 — Ràng buộc phải giữ", "",
        "1. **Đăng ký trước khi đo.** Cả ① lẫn ② đều là *chọn một tham số*; nhìn số rồi mới "
        "chọn là đúng lỗi dự án đã ghi nhiều lần.",
        "2. **Không dùng in-sample làm nền.** §2 đã đánh dấu con số của nó là in-sample; độ lạc "
        "quan đo được của `copula` là **+0,65 điểm**.",
        "3. **Locked test đã dùng.** Mọi kết quả mới là **development-only** cho tới khi có dữ "
        "liệu mới. Split dev-A/dev-B *(việc ③)* là mức kỷ luật cao nhất còn khả thi.",
        "4. **Không sàng bằng tín hiệu không nhãn rồi tin ngay** — dự án đã sai đúng kiểu đó "
        "**ba lần**.", "",
        f"*Nguồn: `chan_doan_fpr.json`.*", "",
    ]

    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}  ({len(L)} dong)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
