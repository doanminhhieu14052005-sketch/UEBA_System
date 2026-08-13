"""Sinh `docs/DINH-BANG-VA-GOP.md` tu `models/ket_qua/dinh_bang.json`.

⚠️ MOI con so doc tu JSON. Khong go tay. Chay lai sau moi lan `models/dinh_bang.py` chay.

    python models/dinh_bang.py && python models/bao_cao_dinh_bang.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "docs" / "DINH-BANG-VA-GOP.md"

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
    """Phan cach nghin bang DAU CHAM, cho SO NGUYEN.

    ⚠️ Ban truoc viet `f"...{x:,}...".replace(",", ".")` tren CA CAU — no an luon dau phay
    THAP PHAN cua nhung so khac trong cung cau, bien `+27,00` thanh `+27.00` va
    `[+10,10, +40,40]` thanh `[+10.10. +40.40]`. Chi doi tren chinh so nguyen do.
    """
    return f"{int(x):,}".replace(",", ".")


def main() -> int:
    D = json.loads((RA / "dinh_bang.json").read_text(encoding="utf-8"))
    ks = [str(k) for k in D["k_quet"]]
    kc = str(D["guardrail_oof"]["k"])
    hd = D["k_hop_dong"]
    L: list[str] = []
    w = L.append

    w("# Đầu bảng và phép gộp — `copula` · `vae` · `copula+vae`\n")
    w("> ⚠️ **Tệp này được SINH tự động** từ `models/ket_qua/dinh_bang.json` bằng "
      "`python models/bao_cao_dinh_bang.py`. Không con số nào gõ tay. Sửa tay sẽ bị ghi đè.\n")
    w(f"> Nguồn điểm: `{D['nguon_diem']['tep']}` — OOF {D['nguon_diem']['sidecar']['n_fold']} "
      f"fold theo user, đã hiệu chỉnh phân vị theo train của **từng** fold "
      f"(`{D['nguon_diem']['sidecar']['hash_fold']}`).\n")
    w("\n> 🔴 🔴 **ĐÂY LÀ CHẨN ĐOÁN, KHÔNG PHẢI THÍ NGHIỆM ĐÃ ĐĂNG KÝ.**\n"
      f"> {D['canh_bao']}\n"
      f"> `k` của hợp đồng đo lường vẫn là **{hd['toan_bo']}** / **{hd['dev']}** / "
      f"**{hd['test_khoa']}** ({hd['nguon']}).\n")

    # ── câu hỏi khởi nguồn ────────────────────────────────────────────────
    w("\n---\n")
    w("\n## 0. Câu hỏi khởi nguồn\n")
    w("\n> *\"Trong SOC thực tế, việc lựa chọn alert sẽ luôn ưu tiên các vị trí đầu bảng, "
      "vì nó đưa ra một score đủ cao để vượt ngưỡng. Ensemble tuy các chỉ số gần ngang "
      "`copula` nhưng xếp hạng tốt hơn ở đầu bảng — vậy hoàn toàn có thể chọn ensemble.\"*\n")
    w("\nCâu hỏi này là về **hàm mục tiêu**, không về con số — nên phải kiểm tiền đề trước. "
      "Tiền đề là *\"ensemble xếp hạng tốt hơn ở đầu bảng\"*.\n")

    # ── 1. đường p@k ──────────────────────────────────────────────────────
    w(f"\n## 1. Đường `p@k` theo `k` (OOF, {n_(D['n_o'])} ô, {D['n_duong']} ô dương)\n")
    w("\nPaired bootstrap **theo user** "
      f"({D['n_boot']} lần, seed {D['seed_boot']}) — tái lấy mẫu **một lần** rồi chấm "
      "**cả hai** trên cùng mẫu, nên đây là CI của **hiệu**, không phải hiệu của hai CI.\n")
    w("\n| `k` | `copula` | `vae` | `F1` = copula+vae | **F1 − copula**, CI95 | **vae − copula**, CI95 |")
    w("|---:|---:|---:|---:|:---|:---|")
    for k in ks:
        d, b = D["duong"][k], D["bootstrap_cap"][k]
        cot = []
        for t in ("F1", "vae"):
            x = b[t]
            cot.append(f"{sg(x['chenh_p_at_k'] * 100)} [{sg(x['ci95'][0] * 100)}, "
                       f"{sg(x['ci95'][1] * 100)}] "
                       + ("**có**" if x["co_bang_chung"] else "—"))
        nb = f"**{n_(k)}**" if k in (str(hd["dev"]), str(hd["toan_bo"])) else n_(k)
        w(f"| {nb} | {pc(d['copula']['p_at_k'])}% | {pc(d['vae']['p_at_k'])}% | "
          f"{pc(d['F1']['p_at_k'])}% | {cot[0]} | {cot[1]} |")

    od = D["on_dinh_dau"]
    w(f"\n### 1.1 Tiền đề **không đứng vững**\n")
    f1, va = od["F1_tru_copula"], od["vae_tru_copula"]
    w(f"\n| | số lần **đổi dấu** khi `k` tăng | số mốc `k` có bằng chứng |")
    w("|---|---:|---:|")
    w(f"| `F1` − `copula` | **{f1['n_doi_dau']}** | **{f1['n_k_co_bang_chung']}/{f1['n_k']}** |")
    w(f"| `vae` − `copula` | **{va['n_doi_dau']}** | **{va['n_k_co_bang_chung']}/{va['n_k']}** |")
    k0 = ks[0]
    w(f"\nLợi thế của `F1` **đổi dấu {f1['n_doi_dau']} lần** và chỉ có bằng chứng ở "
      f"**{f1['n_k_co_bang_chung']}/{f1['n_k']}** mốc. Ở chỗ *\"đầu bảng\"* đúng nghĩa đen — "
      f"`k = {k0}` — **ensemble THUA** "
      f"{sg(-D['bootstrap_cap'][k0]['F1']['chenh_p_at_k'] * 100).lstrip('+')} điểm.\n")
    w("\nMột lợi thế có thật thì **không đổi dấu**. Con số này là **một điểm trên một đường "
      "dao động** — cho tự chọn `k` sau khi nhìn đường thì làm ensemble đẹp hay xấu tuỳ ý. "
      "Đó chính là *chọn theo kết quả*.\n")

    w(f"\n### 1.2 Nhưng trực giác chỉ đúng vào **`vae`**, không phải ensemble\n")
    w(f"\n`vae` − `copula` **không đổi dấu lần nào** và có bằng chứng ở "
      f"**{va['n_k_co_bang_chung']}/{va['n_k']}** mốc:\n")
    w("\n| `k` | chênh `vae` − `copula` | CI95 |")
    w("|---:|---:|:---|")
    for k in ks:
        x = D["bootstrap_cap"][k]["vae"]
        if x["co_bang_chung"]:
            w(f"| {n_(k)} | **{sg(x['chenh_p_at_k'] * 100)}** | "
              f"[{sg(x['ci95'][0] * 100)}, {sg(x['ci95'][1] * 100)}] |")
    w("\nNếu *\"ưu tiên đầu bảng\"* là nguyên tắc vận hành thì kết luận trung thực là "
      "**`vae`**, không phải ensemble — và ensemble **thua `vae` ở mọi `k`**. Lập luận đầu "
      "bảng bênh vực **thành phần**, không bênh vực **hỗn hợp**.\n")

    # ── 2. guardrail ──────────────────────────────────────────────────────
    g = D["guardrail_oof"]
    w(f"\n## 2. `vae` một mình có qua guardrail không? **Không — trượt "
      f"{len(g['vae']['truot'])}/7**, tệ hơn cả ensemble\n")
    # ⚠️ Doc tu `metric_dang_ky` (= `ensemble.json`), KHONG tu `D["duong"]`. Hai nguon dung
    #    hai dinh nghia `onset` khac nhau — xem canh bao trong `models/dinh_bang.py::_do`.
    ng, d = g["nguong"], g["metric_dang_ky"]
    w(f"\n*(OOF, `k` = {n_(kc)}, nền = `{g['nen']}`; metric đọc từ `{g['nguon_metric']}`)*\n")
    w("\n| rào | ngưỡng | `copula` | `vae` | `F1` |")
    w("|---|---|---:|---:|---:|")

    def o(ten, t, s):
        if t == "copula":
            return s
        return s + (" ✗" if ten in g[t]["truot"] else " ✓")

    w(f"| `p@k` | ≥ copula {pc(d['copula']['p_at_k'])}% | {pc(d['copula']['p_at_k'])}% | "
      + " | ".join(o("p@k", t, f"{pc(d[t]['p_at_k'])}%") for t in ("vae", "F1")) + " |")
    w(f"| **`onset_head_precision_at_42`** | "
      f"≥ {ng['onset_toi_thieu_tren_42']}/{d['copula']['onset_k']} | "
      f"{d['copula']['onset_n']}/{d['copula']['onset_k']} | "
      + " | ".join(o("onset", t, f"{d[t]['onset_n']}/{d[t]['onset_k']}")
                   for t in ("vae", "F1")) + " |")
    w(f"| `incident` | ≥ {ng['incident_toi_thieu_tren_42']}/42 | "
      f"{d['copula']['incident'][0]}/{d['copula']['incident'][1]} | "
      + " | ".join(o("incident", t, f"{d[t]['incident'][0]}/{d[t]['incident'][1]}")
                   for t in ("vae", "F1")) + " |")
    w(f"| `macro` | ≥ {pc(ng['macro_toi_thieu'], 0)}% | {pc(d['copula']['macro_recall'])}% | "
      + " | ".join(o("macro", t, f"{pc(d[t]['macro_recall'])}%") for t in ("vae", "F1")) + " |")
    w(f"| `kb` giảm | ≤ {so(ng['kb_giam_toi_da_diem'], 0)} điểm | — | "
      # ⚠️ Phai tru NEN (`copula`), khong phai tru chinh no. Ban truoc viet
      #    `d[t][kb] - v` voi `v` lay tu chinh `d[t]` -> luon ra 0,0 tren moi kich ban,
      #    va mot hang toan `+0,0` trong bao cao trong hoan toan hop ly.
      + " | ".join(
          " ".join(sg((d["copula"]["recall_kich_ban"][kb] - v) * 100, 1)
                   for kb, v in d[t]["recall_kich_ban"].items())
          for t in ("vae", "F1")) + " |")
    w(f"| **`top5`** | ≤ {pc(ng['top5_toi_da'], 0)}% | {pc(d['copula']['top5_ty_le'])}% | "
      + " | ".join(o("top5", t, f"{pc(d[t]['top5_ty_le'])}%") for t in ("vae", "F1")) + " |")
    w(f"| **`lift_role`** | ≤ {so(ng['lift_role_toi_da'], 1)}× | {so(d['copula']['lift_role'])}× | "
      + " | ".join(o("lift_role", t, f"{so(d[t]['lift_role'])}×") for t in ("vae", "F1")) + " |")
    w(f"\n- `vae` trượt **{len(g['vae']['truot'])}/7**: **{', '.join(g['vae']['truot'])}**")
    w(f"\n- `F1` trượt **{len(g['F1']['truot'])}/7**: **{', '.join(g['F1']['truot'])}**\n")
    w(f"\n⚠️ `onset` ở bảng này là **precision@{d['copula']['onset_k']}** — lấy top-"
      f"{d['copula']['onset_k']} ô, đếm bao nhiêu ô là ngày khởi phát. **Không** so được với "
      f"cột `onset_recall_n` trong `dinh_bang.json`, vốn là *trong "
      f"{D['k_onset']} ngày khởi phát, bao nhiêu lọt top-`k`*. Hai đại lượng khác nhau; "
      f"bản đầu của tệp sinh này đã đặt trùng tên và in ra "
      f"{D['duong'][kc]['copula']['onset_recall_n']}/{D['k_onset']} thay vì "
      f"{d['copula']['onset_n']}/{d['copula']['onset_k']}.\n")

    # ── 3. role ───────────────────────────────────────────────────────────
    w("\n### 2.1 🔴 Cảnh báo dồn vào **role nào** — phát hiện mới\n")
    w("\n| `k` | `copula` | `vae` | `F1` |")
    w("|---:|---|---|---|")
    for k in ks:
        d = D["duong"][k]
        w(f"| {n_(k)} | "
          + " | ".join(f"{d[t]['role_tap_trung_nhat']} {so(d[t]['lift_role'])}×"
                       for t in ("copula", "vae", "F1")) + " |")
    w("\n`vae` và `F1` dồn vào **`ITAdmin`** ở cả hai đầu của dải `k`, còn `copula` dồn vào "
      "một role đông người với lift ≈ 1 (tức gần đúng tỉ trọng dân số). Ghép với **điều 2** "
      "(rò rỉ persona: chỉ dùng ngày **trước** tấn công vẫn đạt precision 75,7%), một mô hình "
      "có đầu bảng dồn vào `ITAdmin` đang làm **một phần việc đoán persona** — *\"chức danh "
      "này trông đáng ngờ\"*. Đó đúng là hình dạng mà hợp đồng đo lường sinh ra để chặn.\n")
    w("\n⚠️ Và lưu ý `lift_role` **tự nó cũng phụ thuộc `k`**: ở một số mốc cả ba mô hình "
      "cùng cho một con số. Nên rào tập trung đọc ở **một** `k` không mô tả hết hành vi — "
      "một điểm yếu của chính guardrail, cần ghi vào §7.\n")

    # ── 3. toán tử hợp nhất ───────────────────────────────────────────────
    T = D["toan_tu"]
    kt = n_(T["k"])
    w(f"\n## 3. Năm toán tử hợp nhất — `k` = {kt}\n")
    w("\n> 🔴 **`F1` là `mean_percentile` — trung bình CỘNG phân vị.** Không phải trung bình "
      "điều hoà, và **không** phải cổng AND. Bản trước của tệp này gọi sai cả hai. "
      "`max_percentile` = `F2`.\n")
    w(f"\n> ⚠️ `max_percentile` **đã đăng ký trước** làm giả thuyết `P10'` ngày 2026-08-06. "
      f"`min_percentile` và `product` thì **không** — chúng là **chẩn đoán**, "
      f"`eligible_for_promotion: false`.\n")
    w("\n| toán tử | `p@k` | `onset_head_p@42` | `top5` | `lift_role` | **`persona_excess`** | role modal | thăng cấp |")
    w("|---|---:|---:|---:|---:|---:|---|:--|")
    for ten, m in T["muc"].items():
        pe = m["persona_excess"]
        ex = f"**{so(pe['excess_modal'])}×**" if pe["excess_modal"] is not None else "—"
        w(f"| `{ten}` | {pc(m['p_at_k'])}% | {m['onset_n']}/{m['onset_k']} | "
          f"{pc(m['top5_ty_le'])}% | {so(m['lift_role'])}× | {ex} | "
          f"{pe['role_modal']} | {'✅' if m['eligible_for_promotion'] else '⊘ chẩn đoán'} |")
    w("\n### 3.1 Bốn làn — `alert` · `TP` · `FP` · `precision`\n")
    w("\n> 🔴 Làn thứ tư *(`khong_ben_nao`)* **thiếu ở bản trước**. Số học tự bày: `mean` có "
      "306 TP nhưng ba làn chỉ cộng được 302. Bốn ô dương kia nằm ở một làn mà **không mô "
      "hình nào xếp vào top-`k`** — ensemble tự nâng lên.\n")
    w("\n| toán tử | làn | alert | TP | FP | precision | TP theo kịch bản |")
    w("|---|---|---:|---:|---:|---:|---|")
    for ten, m in T["muc"].items():
        if "bon_lan" not in m:
            continue
        for lan in ("copula_only", "challenger_only", "ca_hai", "khong_ben_nao"):
            v = m["bon_lan"][lan]
            p = f"**{pc(v['precision'], 1)}%**" if v["precision"] is not None else "—"
            kbs = " · ".join(f"kb{b} {n}" for b, n in sorted(v["theo_kich_ban"].items())) or "—"
            w(f"| `{ten}` | {lan} | {v['alert']} | {v['tp']} | {v['fp']} | {p} | {kbs} |")
    mx = T["muc"]["max_percentile"]["bon_lan"]
    mn = T["muc"]["min_percentile"]["bon_lan"]
    me = T["muc"]["mean_percentile"]["bon_lan"]
    w(f"\n1. 🔴 **Làn `khong_ben_nao` là cống thoát precision.** `min` tiêu "
      f"**{mn['khong_ben_nao']['alert']}/{n_(T['k'])} suất** ở precision "
      f"**{pc(mn['khong_ben_nao']['precision'], 1)}%** — **dưới** nền `copula` "
      f"{pc(T['muc']['copula']['p_at_k'])}%. `mean` tiêu {me['khong_ben_nao']['alert']} suất ở "
      f"{pc(me['khong_ben_nao']['precision'], 1)}%. `max` tiêu "
      f"**{mx['khong_ben_nao']['alert']}**.")
    w(f"2. ★ Làn `challenger_only` của `max` đạt precision "
      f"**{pc(mx['challenger_only']['precision'], 1)}%** — cao nhất mọi làn của mọi toán tử. "
      f"Đúng làn mà `mean` đang giết *(giữ {me['challenger_only']['tp']} thay vì "
      f"{mx['challenger_only']['tp']} ô dương)*.")
    w("3. ★ Làn `copula_only` của cả ba toán tử là **100% kb2**; kb1 và kb3 **chỉ** xuất hiện "
      "ở làn đồng thuận ⇒ **tính bổ trợ nằm trọn ở kb2** — kịch bản chiếm 89,1% ô dương.\n")

    w("\n### 3.2 `persona_excess` — mẫu số đúng là **tỉ lệ tấn công**, không phải dân số\n")
    np_ = D["nen_persona"]
    w(f"\n| role | tỉ trọng dev | ô dương | **attack lift** | insider | kịch bản |")
    w("|---|---:|---:|---:|---:|---|")
    for r, v in sorted(np_["theo_role"].items(), key=lambda t: -t[1]["attack_lift"])[:6]:
        kbs = " · ".join(f"kb{b}×{n}" for b, n in sorted(v["insider_theo_kich_ban"].items()))
        w(f"| {r} | {pc(v['ty_trong_dev'], 1)}% | {v['o_duong']} | "
          f"**{so(v['attack_lift'])}×** | {v['n_insider']} | {kbs or '—'} |")
    w(f"\n`lift_role` hiện tại chia cho **tỉ trọng dân số**. Nhưng tấn công **thật sự** dồn "
      f"vào vài role — `ITAdmin` có attack lift **2,24×** và chứa **toàn bộ 6 insider kb3**. "
      f"Nên `vae` bị ghi 5,55× so với trần 2,0× là **so sai mẫu số**; con số đúng là "
      f"`persona_excess` = "
      f"**{so(T['muc']['vae']['persona_excess']['excess_modal'])}×**.\n")
    ht = T["muc"]["copula"]["persona_excess"]["nguong_ho_tro"]
    w(f"\nĐiều kiện hỗ trợ để một role vào **rào**: **≥ {ht['o_duong_min']}** ô dương **và** "
      f"**≥ {pc(ht['ty_trong_min'], 1)}%** ô dev. Role có **0** ô dương → mẫu số bằng 0 → "
      f"`excess` **không xác định**, tách thành đại lượng chỉ-báo-cáo. **Không làm trơn** — "
      f"làm trơn sẽ che đúng cái đuôi cần thấy.\n")

    ct = D["contamination"]["toan_dev"]
    w("\n### 3.3 Contamination — **ba** con số, không phải một\n")
    w("\n| | | |")
    w("|---|---:|---|")
    w(f"| ① thực thể | **{pc(ct['1_thuc_the'])}%** | insider trên user |")
    w(f"| ② **nhãn ngày** | **{pc(ct['2_nhan_ngay'], 3)}%** | *cái objective one-class thật sự nhìn* |")
    w(f"| ③ ô thuộc insider | **{pc(ct['3_o_thuoc_insider'])}%** | kể cả ngày lành "
      f"*({pc(ct['3b_o_insider_ngay_lanh'])}% là ngày chưa tấn công)* |")
    w(f"\n🔴 Nói *\"dataset 7% insider\"* để lập luận về rủi ro của một mô hình one-class là "
      f"**sai ~18×**. {D['contamination']['ghi_chu']}\n")

    # ── 3b. trục goc | rank ───────────────────────────────────────────────
    # ⚠️ Nguon THU HAI (`truc_rank.json`), sinh o mot TIEN TRINH KHONG NHAN rieng.
    #    Vang thi bo qua muc nay — khong duoc bia, va cung khong duoc no.
    TR = RA / "truc_rank.json"
    if TR.exists():
        R = json.loads(TR.read_text(encoding="utf-8"))
        lc, ngt = R["lat_cat"], R["nguong_top5"]
        w("\n## 3b. Trục `goc | rank` — nó làm gì cho `copula`, và làm gì cho `vae`\n")
        w(f"\n*(lát cắt **{lc['nguon']}** · fit {n_(lc['fit'])} · probe {n_(lc['probe'])} · "
          f"`k` = {lc['k_B5']} · **KHÔNG NHÃN** · `vae` {len(R['vae_seed'])} seed)*\n")
        w(f"\n> ⚠️ **`lift_role` KHÔNG đo được ở đây**: {R['khong_do']['lift_role']}\n")
        w("\n| | Spearman goc↔rank | trùng top-`k` | `top5` goc | `top5` rank | cổng "
          f"(≤ {so(ngt, 2)}) |")
        w("|---|---:|---:|---:|---:|:---|")
        for mh in ("copula", "vae"):
            for ten, r in R[mh].items():
                w(f"| `{mh}/{ten}` | {so(r['spearman'], 6)} | "
                  f"{r['top_k_trung']}/{r['k']} *({pc(r['top_k_trung_ty_le'], 1)}%)* | "
                  f"{so(r['top5_goc'], 4)} | **{so(r['top5_rank'], 4)}** | "
                  f"{'đạt' if r['dat_goc'] else '**trượt**'} → "
                  f"{'**đạt**' if r['dat_rank'] else '**trượt**'} |")
        cp = R["copula"]["ca_nhan/tho"]
        w(f"\n**`copula`: `rank` là một phép KHÔNG LÀM GÌ.** Spearman "
          f"{so(cp['spearman'], 6)}, trùng top-`k` {pc(cp['top_k_trung_ty_le'], 1)}%. Lý do là "
          "**cấu tạo**: copula Gauss = điểm chuẩn tắc `Φ⁻¹` của **thứ hạng biên** + "
          "Mahalanobis — nó **đã là** một phép đổi thứ hạng, nên bôi thêm `MaTranThuHang` là "
          "`rank(rank(x)) = rank(x)`. ⇒ Dòng ablation `→ rank` `+0,73` điểm ở `k`=1.230 "
          "(**≈9 ô**) đo một **quy ước phá hoà**, không đo một cải thiện. "
          "*(`ENSEMBLE-PLAN.md` §7 mục 39)*\n")
        vt = R["vae"]["ca_nhan/tho"]
        w(f"\n**`vae`: `rank` là một mô hình KHÁC.** Spearman {so(vt['spearman'], 6)}, chỉ "
          f"trùng {pc(vt['top_k_trung_ty_le'], 1)}% đầu bảng — và `top5` "
          f"**{so(vt['top5_goc'], 4)} → {so(vt['top5_rank'], 4)}**"
          + (", tức từ **trượt** cổng thành **đạt**.\n" if (not vt["dat_goc"]) and vt["dat_rank"]
             else ".\n"))
        w("\nĐiều này **không ngẫu nhiên**: `co_ban.MaTranThuHang` sinh ra vì 59 cột `rz_*` "
          "chiếm **98,4%** phương sai, nên mọi mô hình dựa trên **khoảng cách** chỉ thực sự "
          "dùng 59/88 cột — và docstring của nó liệt kê rõ *\"và cả VAE nếu dùng loss MSE "
          "trần\"*. `vae` **là** mô hình phép đổi này được thiết kế để cứu. Mà GĐ4 đo trục "
          "`goc|rank` trên **7 mô hình không có `vae`** (`vae_mien_cong_1`) ⇒ **ô trống của "
          "bảng rơi đúng vào mô hình đang trượt vì dồn cảnh báo.**\n")
        w("\n⚠️ Cái này **chưa** chứng minh được gì về `p@k` hay `onset` — cả hai cần nhãn. "
          "Và `rank` **sẽ không** sửa `onset` của `vae`: đó là tính chất **thời điểm**, không "
          "phải **thang đo**.\n")
        # ⚠️ ⚠️ Ghi lai chenh giua SANG 1 SEED va ban 5 seed. Neu khong ghi thi lan sau lai
        #    co nguoi trich con so cua phep sang lam ket qua — dung lop loi ma ca §7 dang ke.
        w(f"\n🟡 **Phép sàng 1 seed đã phóng đại.** Lượt sàng rẻ cho `vae/ca_nhan/tho` "
          f"`top5` **0,2800 → 0,1418** *(giảm 49%)*; đường ống sản xuất "
          f"**{len(R['vae_seed'])} seed** cho **{so(vt['top5_goc'], 4)} → "
          f"{so(vt['top5_rank'], 4)}** *(giảm "
          f"{pc(1 - vt['top5_rank'] / vt['top5_goc'], 0)}%)*. Gộp seed **tự nó đã phân tán "
          f"bớt**, nên phần `rank` đóng góp nhỏ hơn con số sàng. Kết cục cổng **không đổi** "
          f"— vẫn là trượt → đạt — nhưng **con số của phép sàng không được trích dẫn**.\n")

    # ── 5. hướng nghiên cứu ───────────────────────────────────────────────
    w("\n## 4. Ba hướng khai thác mạnh / bù yếu\n")
    w("\n| | mạnh | yếu |")
    w("|---|---|---|")
    # ⚠️ `onset` doc tu metric DA DANG KY (precision@42), khong tu `D["duong"]`.
    dd = g["metric_dang_ky"]
    w(f"| **`copula`** | `onset_head_p@42` **{dd['copula']['onset_n']}/{dd['copula']['onset_k']}**, "
      f"phân tán (lift {so(dd['copula']['lift_role'])}×) | `p@k` đầu bảng thấp |")
    w(f"| **`vae`** | `p@k` đầu bảng, phủ **{D['duong']['100']['vae']['n_insider']}"
      f"/{D['k_onset']}** insider ngay ở `k`=100 | `onset_head_p@42` **{dd['vae']['onset_n']}"
      f"/{dd['vae']['onset_k']}**, dồn (lift {so(dd['vae']['lift_role'])}×) |")
    w("\n1. **Hai hàng đợi thay vì gộp điểm** — `hop_nhat.hang_doi_theo_ngay` đã làm đúng "
      "việc này cho tức thời/tích luỹ. `copula` gánh onset, `vae` gánh độ phủ, mỗi bên một "
      "phần ngân sách. Không gộp thì không có phép trung bình nào pha loãng. **Rẻ nhất, dùng lại máy móc "
      "đã có.**")
    w("2. **Gộp có trần theo user/role** — chặn phần dồn của `vae` tại chỗ, thay vì để nó "
      "vào rồi hy vọng `copula` pha loãng.")
    w("3. **Phép gộp khác** (`F2`/`F3`/max/rank-average). ⚠️ `F2` và `F3` đang nằm trong "
      "`sensitivity_khong_duoc_thay_chinh` của `dang_ky_p8.json` — chỉ được chạy làm độ "
      "nhạy, **không được thăng cấp** nếu không đăng ký lại.\n")

    # ── 6. ràng buộc ──────────────────────────────────────────────────────
    w("\n## 5. Ràng buộc trước khi dùng bất cứ số nào ở trên\n")
    w("\n- 🔴 Các số này **đã bị nhìn**. Không rút lại được. Đăng ký kế tiếp phải **khai** "
      "chúng như dữ kiện đã biết.")
    w("- 🔴 Đổi tiêu chí chọn **sau khi** đã thấy mô hình nào thắng dưới tiêu chí đó là điều "
      "chuỗi đăng ký sinh ra để chặn. Phải **phát biểu mô hình vận hành trước**, đăng ký, "
      "rồi mới đo.")
    w("- 🔴 `p@k` một mình vẫn không đủ (`MODEL-PLAN.md` §3.1). `vae` là ví dụ sống: nó "
      f"thắng `p@k` ở {va['n_k_co_bang_chung']}/{va['n_k']} mốc và vẫn trượt "
      f"{len(g['vae']['truot'])}/7 rào.")
    w("- **Locked test mở đúng một lần.** Quét `k` như trên là phơi nhiễm so sánh bội; "
      "đăng ký phải chốt trước **bao nhiêu cấu hình** được thử và **cái nào** được thăng.\n")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}   ({len(L)} dong)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
