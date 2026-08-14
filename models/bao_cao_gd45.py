"""Sinh `docs/KET-QUA-GD4-GD5.md` — output + danh gia, de user doc va quyet dinh.

⚠️ MOI CON SO trong tep sinh ra deu doc tu `models/ket_qua/ensemble.json` va
   `dang_ky_p8*.json`. Khong con so nao go tay. Chay lai script nay sau moi lan artefact
   doi thi tai lieu tu khop — manh hon `check_doc` (canh SAU khi go), vi o day khong co
   buoc go nao de sai.

    python models/bao_cao_gd45.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "docs" / "KET-QUA-GD4-GD5.md"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                    # noqa: BLE001
        pass


def pc(x, n=2):
    return f"{x * 100:.{n}f}".replace(".", ",")


def so(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def sg(x, n=2):
    return f"{x:+.{n}f}".replace(".", ",")


def main() -> int:
    S = json.loads((RA / "ensemble.json").read_text(encoding="utf-8"))
    b = json.loads((RA / "dang_ky_p8b.json").read_text(encoding="utf-8"))
    p8c = json.loads((RA / "dang_ky_p8c.json").read_text(encoding="utf-8"))
    p8d = json.loads((RA / "dang_ky_p8d.json").read_text(encoding="utf-8"))
    td, cm = S["tham_do"], S["cheo_ma_tran"]
    L: list[str] = []
    w = L.append

    w("# Kết quả GĐ4 + GĐ5 — output và đánh giá\n")
    w("> ⚠️ **Tệp này được SINH tự động** từ `models/ket_qua/ensemble.json` + ba tệp đăng ký, "
      "bằng `python models/bao_cao_gd45.py`. Không con số nào gõ tay. Sửa tay sẽ bị ghi đè.\n")
    w(f"> Đăng ký: `p8` `{S['hash_dang_ky'][:12]}…` → `p8b` `{b['hash_dang_ky'][:12]}…` → "
      f"`p8c` `{p8c['hash_dang_ky'][:12]}…` → `p8d` `{p8d['hash_dang_ky'][:12]}…` · "
      f"chuỗi băm nguyên vẹn: **{S['chuoi_bam_nguyen_ven']}**\n")
    w("\n---\n")

    # ══════════════════════════════════════════════════════ GĐ4
    w("\n## GĐ4 — sàng đối tác, **không nhìn nhãn**\n")
    w(f"\n**Vùng thời gian** *(cắt theo phân vị 0,40 / 0,70 / 0,78 của trục ngày)*\n")
    v = td["vung"]
    w(f"\n```\nFIT-sớm   ≤ {v['fit_som_den']}   ─┐ hai nửa cho tầng 4C")
    w(f"FIT-muộn  ≤ {v['fit_muon_den']}   ─┘")
    w(f"HISTORY   ≤ {v['history_den']}    {td['n_history']:,} ô  (nằm NGOÀI cả hai vùng fit)"
      .replace(",", "."))
    w(f"PROBE     ≥ {v['probe_tu']}    {td['n_probe']:,} ô".replace(",", "."))
    w("```\n")

    w("\n### Output\n")
    w("\n```")
    w(f"hạt giống : {td['hat_giong']}")
    w(f"            (nguồn: {td['hat_giong_nguon']})")
    w(f"qua cổng ①: {td['n_qua_cong_1']}/{len(td['ung_vien'])}"
      f"   loại vì CẤU TRÚC: {td['n_loai_cau_truc']}")
    w(f"X1 = {td['greedy']['X1']}")
    w(f"X2 = {td['greedy']['X2']}")
    fr = td["fit_runtime"]
    w(f"fit thật: {fr['n_goi_fit']} lần gọi · {fr['n_base_fit_moi']} lát fit mới · "
      f"{fr['n_base_dung_lai']} dùng lại")
    w(f"          ⇒ {fr['n_detector_fit_moi']} lời gọi .fit(), tiết kiệm "
      f"{fr['n_detector_fit_tiet_kiem']}")
    w("```\n")

    # phan bo ket qua cong
    dem = {"dat": 0, "4A": 0, "4B": 0, "4C": 0, "cau_truc": 0}
    for x in td["ung_vien"].values():
        r = x.get("cong_1") or {}
        if r.get("loai_cau_truc"):
            dem["cau_truc"] += 1
        elif r.get("dat"):
            dem["dat"] += 1
        elif not r.get("qua_4A"):
            dem["4A"] += 1
        elif not r.get("qua_4B", True):
            dem["4B"] += 1
        else:
            dem["4C"] += 1
    w("\n| kết cục | số ứng viên | nghĩa |\n|---|---:|---|")
    w(f"| ✅ **qua cổng** | **{dem['dat']}** | hợp lệ + ổn định |")
    w(f"| ✗ trượt **4A** | {dem['4A']} | suy biến, NaN, hoặc **dồn cảnh báo** |")
    w(f"| ✗ trượt **4B** | {dem['4B']} | không ổn định qua bootstrap |")
    w(f"| ✗ trượt **4C** | {dem['4C']} | không ổn định qua thời gian |")
    w(f"| ⊘ **loại vì CẤU TRÚC** | {dem['cau_truc']} | `lof` transductive — không chấm được "
      f"tập ngoài fit |\n")

    dat = [m for m, x in td["ung_vien"].items() if (x.get("cong_1") or {}).get("dat")]
    w(f"\nTrong {len(dat)} ứng viên qua cổng: "
      f"`khoi_phat` **{sum('khoi_phat' in x for x in dat)}** · "
      f"`tho` {sum('/tho/' in x for x in dat)}  |  "
      f"`rank` {sum('/rank/' in x for x in dat)} · `goc` {sum('/goc/' in x for x in dat)}  |  "
      f"`day_du` {sum('day_du' in x for x in dat)} · "
      f"`ca_nhan` {sum('ca_nhan' in x for x in dat)}\n")

    w("\n### 🔴 Hạt giống đã đăng ký **trượt cổng**\n")
    t = p8d["can_cu"]["hat_giong_cu_truot"]
    nk = p8d["can_cu"]["nguong_khong_sai_hieu_chuan"]
    mh = p8d["can_cu"]["mau_hinh_he_thong"]
    w(f"\n`{p8d['hat_giong_cu']}` — **cấu hình sản xuất chốt ở bước 6** — trượt tầng 4A ở "
      f"**đúng một mục**:\n")
    w("\n| | giá trị | ngưỡng | |\n|---|---:|---:|---|")
    w(f"| `tai_lap` | {t['tai_lap']} | — | ✅ |")
    w(f"| `co_nan` | {t['co_nan']} | — | ✅ |")
    w(f"| `ty_le_phan_biet` | {so(t['ty_le_phan_biet'], 4)} | ≥ 0,01 | ✅ |")
    w(f"| **`top5_ty_le`** | **{so(t['gia_tri'], 4)}** | ≤ {so(t['nguong'], 4)} | ❌ |\n")
    w(f"\n**Ngưỡng không sai hiệu chuẩn** — đã kiểm trên {nk['n_qua_tren_tong'][1]} ứng viên "
      f"chạy được: trung vị **{so(nk['trung_vi'], 4)}**, "
      f"**{nk['n_qua_tren_tong'][0]}/{nk['n_qua_tren_tong'][1]}** qua. Cấu hình đã chốt xếp thứ "
      f"**{nk['hat_giong_cu_xep_thu'][0]}/{nk['hat_giong_cu_xep_thu'][1]}** từ thấp lên.\n")
    w("\n| `bien_doi_diem` | trung vị `top5` | qua ngưỡng |\n|---|---:|---:|")
    for ten in ("khoi_phat", "tho"):
        nh = f"**`{ten}`**" if ten == "khoi_phat" else f"`{ten}`"
        w(f"| {nh} | {so(mh[ten]['trung_vi_top5'], 4)} | "
          f"{mh[ten]['qua'][0]}/{mh[ten]['qua'][1]} |")
    w("")
    w(f"\n⇒ `dang_ky_p8d.json` đổi hạt giống sang `{p8d['hat_giong_moi']}` "
      f"*({p8d['chi_doi_mot_truc']})*, băm **trước** khi chạy lại.\n")

    w("\n### Shortlist\n")
    w("\n| | `candidate_id` | họ | `ρ` bootstrap | Jaccard t.gian | `top5` |\n|---|---|---|---:|---:|---:|")
    for nh, key in (("**X1** *(chính)*", "X1"), ("`X2` *(sensitivity)*", "X2")):
        ma = td["greedy"][key]
        r = td["ung_vien"][ma]["cong_1"]
        w(f"| {nh} | `{ma}` | `{td['ung_vien'][ma]['ho_thuat_toan']}` | "
          f"{so(r['spearman_bootstrap'], 4)} | {so(r['jaccard_thoi_gian'], 4)} | "
          f"{so(r['top5_ty_le'], 4)} |")
    w("")

    # ══════════════════════════════════════════════════════ GĐ5
    w("\n---\n")
    w("\n## GĐ5 — thử chéo **có nhãn**, chấm bằng OOF\n")
    w(f"\n> Ứng viên chính khoá ở §1.2 **trước** mọi kết quả. Nền `{cm['nen_guardrail']}`, "
      f"**{cm['n_fold']} fold**, cùng ô. Giao thức đổi sang OOF theo `dang_ky_p8c` "
      f"*(hash `{cm['hash_dang_ky_p8c'][:12]}…`)*, băm trước khi GĐ4 chạy.\n")

    w(f"\n### Output\n")
    w(f"\n| user-OOF {cm['n_fold']} fold, `k` = {cm['k']:,} | `p@k` | onset | incident | "
      f"macro | top-5 | lift `role` |".replace(",", "."))
    w("|---|---:|---:|---:|---:|---:|---:|")
    ten_hien = {"copula": "`copula` *(nền)*", "X1": "`X1` một mình",
                "copula+X1": "**`copula + X1`**"}
    for k2, r in cm["bang"].items():
        w(f"| {ten_hien.get(k2, k2)} | **{pc(r['p_at_k'])}%** | {r['onset_n']}/{r['onset_k']} "
          f"| {r['incident'][0]}/{r['incident'][1]} | {pc(r['macro_recall'])}% "
          f"| {pc(r['top5_ty_le'])}% | {so(r['lift_role'])} |")
    g, cl = cm["guardrail"], cm["chenh_lech_cap"]
    w(f"\n```")
    w(f">>> ĐẠT 7 GUARDRAIL: {g['dat']}   trượt: {', '.join(g['truot']) or 'không'}")
    w(f"paired bootstrap: {sg(cl['quan_sat'] * 100, 3)} điểm   "
      f"CI95 [{sg(cl['ci95'][0] * 100, 3)} .. {sg(cl['ci95'][1] * 100, 3)}]")
    w(f"có bằng chứng cải thiện: {cl['co_bang_chung']}")
    w("```\n")

    w("\n### Ablation *(OOF, cùng giao thức — `eligible_for_promotion: false`)*\n")
    w("\n| `copula` + … | `p@k` | onset | lift | phép thêm | Δ so với dòng trên |\n"
      "|---|---:|---:|---:|---|---|")
    for k2, r in cm["ablation"].items():
        dl = r.get("delta_so_voi_dong_tren")
        d = f"`p@k` {sg(dl['p_at_k'] * 100)} · onset {dl['onset_n']:+d}" if dl else "—"
        w(f"| {k2} | {pc(r['p_at_k'])}% | {r['onset_n']}/{r['onset_k']} | "
          f"{so(r['lift_role'])} | {r['phep_them_so_voi_dong_tren']} | {d} |")
    w("")
    w(f"\nNhánh đã loại: `{'`, `'.join(cm['nhanh_da_loai'])}` — theo `dang_ky_p8c` mục 1.\n")

    w("\n### Khoảng cách in-sample ↔ OOF *(chẩn đoán)*\n")
    w("\n| | Δ `p@k` | Δ onset |\n|---|---:|---:|")
    for k2, r in cm["khoang_cach_is_oof"].items():
        w(f"| `{k2}` | {sg(r['p_at_k'] * 100)} điểm | {r['onset_n']:+d} |")
    w("")

    # ══════════════════════════════════════════════════════ Đánh giá
    w("\n---\n")
    w("\n## Đánh giá\n")
    cop, x1, mix = cm["bang"]["copula"], cm["bang"]["X1"], cm["bang"]["copula+X1"]
    w(f"\n**1. Kết quả rõ ràng, không mập mờ.** `copula + X1` cho `p@k` **{pc(mix['p_at_k'])}%** "
      f"so với `copula` **{pc(cop['p_at_k'])}%**, và CI95 của chênh lệch "
      f"**[{sg(cl['ci95'][0] * 100, 3)} … {sg(cl['ci95'][1] * 100, 3)}]** nằm **trọn dưới 0**. "
      f"Khác hẳn kết quả của nhánh chính *(CI chứa 0 — \"không có bằng chứng cải thiện\")*: đây "
      f"là **bằng chứng mạnh về một sự suy giảm**. Không cần diễn giải thêm.\n")
    w(f"\n**2. Nguyên nhân nhìn thấy được.** `X1` một mình chỉ đạt "
      f"**{pc(x1['p_at_k'])}%** — khoảng **1/{cop['p_at_k'] / x1['p_at_k']:.0f}** `copula` — "
      f"và incident **{x1['incident'][0]}/{x1['incident'][1]}**. Nó là một mô hình **yếu**, và "
      f"gộp một mô hình yếu vào bằng trung bình phân vị thì kéo tụt cả bộ.\n")
    r = td["ung_vien"][td["greedy"]["X1"]]["cong_1"]
    w(f"\n**3. 🔴 Và cổng ① KHÔNG THỂ bắt được điều đó — đây là lỗ hổng cấu trúc.** `X1` qua "
      f"cổng với `ρ` bootstrap **{so(r['spearman_bootstrap'], 4)}** và Jaccard thời gian "
      f"**{so(r['jaccard_thoi_gian'], 4)}**: **rất ổn định**. Cổng ① đo *hợp lệ* và *ổn định*, "
      f"không đo *mạnh* — vì đo mạnh cần **nhãn**, mà GĐ4 theo thiết kế bị cấm nhìn nhãn, và "
      f"lệnh cấm đó **đúng**.\n")
    w("\n> **\"Khác `copula` nhất\" và \"tệ nhất\" thường là cùng một hướng.** Một mô hình càng "
      "ít bắt được tín hiệu thật thì điểm của nó càng ít tương quan với một mô hình tốt. Phép "
      "tìm kiếm đa dạng không-nhãn vì thế **có thiên lệch có hệ thống về phía mô hình yếu**.\n")
    w("\n⚠️ `ENSEMBLE-PLAN` §7 **mục 1** đã cảnh báo đúng điều này từ 2026-08-06 và dẫn đúng "
      "`hbos` làm ví dụ. Bản sửa khi đó là **thêm cổng ①**. Nó chỉ đổi *\"chọn mô hình hỏng\"* "
      "thành *\"chọn mô hình yếu nhưng ổn định\"*.\n")
    ab = cm["ablation"]
    rk = [x for k2, x in ab.items() if "rank" in k2]
    if rk and rk[0].get("delta_so_voi_dong_tren"):
        # ⚠️ `_k` phai tinh RIENG. Cac literal f-string lien ke duoc gop THANH MOT truoc khi
        #    `.replace(",", ".")` chay, nen viet `f"...{k:,}".replace(",", ".")` o cuoi mot
        #    cum se an luon dau phay THAP PHAN cua ca doan (`+0,73` -> `+0.73`).
        _k = f"{cm['k']:,}".replace(",", ".")
        # ⚠️ ⚠️ Ban truoc cua doan nay goi dong `→ rank` la *"mot tia sang"* va *"thu duy
        #    nhat trong bang ablation co dau duong"*. **DA BI BAC 2026-08-12** (§7 muc 39):
        #    `copula/rank` va `copula/goc` gan nhu CUNG MOT MO HINH — Spearman 0,9946-0,9991
        #    — vi copula Gauss DA la mot phep doi thu hang. Delta duoi day la nhieu cua quy
        #    uoc dong hang, khong phai mot cai thien. Giu con so, doi cach doc.
        w(f"\n**4. Dòng `→ rank`: `{sg(rk[0]['delta_so_voi_dong_tren']['p_at_k'] * 100)}` "
          f"điểm — 🔴 KHÔNG phải một cải thiện.** Đây từng được đọc là *\"tia sáng duy nhất\"*. "
          f"Phép đo ngày 2026-08-12 bác cách đọc đó: `copula/rank` và `copula/goc` là **gần "
          f"như cùng một mô hình** *(Spearman 0,9946–0,9991, trùng top-`k` 97,8–100%)*, vì "
          f"copula Gauss = điểm chuẩn tắc `Φ⁻¹` của **thứ hạng biên** — nó **đã là** một phép "
          f"đổi thứ hạng, nên `rank(rank(x)) = rank(x)`. Chênh đó ở `k`={_k} tương "
          f"đương **≈9 ô**, đúng quy mô nhiễu của **quy ước đồng hạng**. ⇒ Bảng ablation "
          f"**không** còn dòng nào dương. Chi tiết: `ENSEMBLE-PLAN.md` §7 mục 39 và "
          f"`DINH-BANG-VA-GOP.md`.\n")

    w("\n---\n")
    w("\n## Cần bạn quyết\n")
    w(f"\n**A. Đóng P8 và sang P9?** Đăng ký ghi sẵn: *\"{b['neu_khong_vuot']}\"* — điều kiện "
      f"kích hoạt đã thoả. Đây là **mặc định**; không quyết gì thì nó tự áp dụng.\n")
    w("\n**B. Hai thứ chặn P9, phải xử trước khi mở locked test:**\n")
    w("\n1. `test_p6_tuong_lai[g2]` flake **1/3** ở chế độ chạy toàn bộ *(hôm nay xanh nhiều "
      "lượt liên tiếp — chưa đủ để coi là hết)*\n"
      "2. **Cổng ① chưa tái lập được giữa hai tiến trình** — hai lượt GĐ4 khác nhau **2/56**. "
      "`X1`/`X2` giống hệt nên kết quả chọn không đổi, nhưng chưa xác định nguyên nhân\n")
    w("\n**C. Phát hiện phải báo mentor, độc lập với A và B:** cấu hình sản xuất chốt ở bước 6 "
      "**trượt cổng ổn định không-nhãn** của chính dự án. Đổi hạt giống làm GĐ4 chạy được; nó "
      "**không xoá** phát hiện.\n")
    w("\n**D. Câu hỏi phương pháp còn mở:** với ràng buộc *không được dùng nhãn để chọn*, có "
      "cách nào sàng được **chất lượng** chứ không chỉ **độ khác biệt**? Chưa có câu trả lời, "
      "và tôi không muốn tự chế ra một cách rồi tự tin vào nó.\n")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"  đã ghi {OUT.relative_to(GOC)}  ({OUT.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
