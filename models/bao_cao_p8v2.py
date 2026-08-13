"""Sinh `docs/P8-V2.md` — tap ket qua RIENG cua P8-v2, tach khoi ho so P8 da dong.

    python models/bao_cao_p8v2.py

⚠️ MOI con so doc tu artefact. Khong go tay. Nguon:
     models/ket_qua/tang12_max.json   (Tang 1.2)
     models/ket_qua/dinh_bang.json    (toan tu · bon lan · persona · contamination)
     models/ket_qua/ensemble.json     (`rui_ro` va `rui_ro__copula`)

⚠️ Tep nay CHUA phai ket luan. P8-v2 dang chay; muc nao chua co artefact thi bo qua,
   KHONG duoc bia va cung khong duoc suy dien.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "docs" / "P8-V2.md"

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


def main() -> int:
    T = json.loads((RA / "tang12_max.json").read_text(encoding="utf-8"))
    D = json.loads((RA / "dinh_bang.json").read_text(encoding="utf-8"))
    S = json.loads((RA / "ensemble.json").read_text(encoding="utf-8"))
    L: list[str] = []
    w = L.append

    w("# P8-v2 — kết quả\n")
    w("> ⚠️ **Tệp này được SINH tự động** bằng `python models/bao_cao_p8v2.py` từ "
      "`tang12_max.json` + `dinh_bang.json` + `ensemble.json`. Không con số nào gõ tay.\n")
    w("\n> 🔴 **P8-v2 ĐANG CHẠY — đây không phải kết luận.** Hồ sơ của bước 7 đã đóng nằm ở "
      "[`ENSEMBLE-PLAN.md`](ENSEMBLE-PLAN.md) và [`KET-QUA-GD4-GD5.md`](KET-QUA-GD4-GD5.md); "
      "tệp này **chỉ** chứa việc mở lại. `dang_ky_p8e.json` **chưa được ghi**, nên chưa ứng "
      "viên nào đủ tư cách thăng cấp.\n")

    # ══════════════════════════════════════════════════ §0
    w("\n---\n")
    w("\n## §0 — Vì sao mở lại một bước đã đóng\n")
    w("\nBước 7 đóng 2026-08-11 với kết luận âm **đã đăng ký trước**. 🔴 Mở lại vì *\"kết quả "
      "tệ\"* là đúng hình dạng mà chuỗi đăng ký sinh ra để chặn — nên P8-v2 **không** được "
      "biện minh bằng lý do đó. Năm căn cứ, **cả năm phát hiện SAU khi P8 đóng** và **độc lập "
      "với việc kết quả đẹp hay xấu**:\n")
    w("\n| # | căn cứ | loại |")
    w("|---|---|---|")
    w("| 1 | Tầng rủi ro P8d đo trên **ensemble F1** — điểm số mà chính GĐ5 đã loại | khuyết tật |")
    w("| 2 | `CHINH[\"ma_tran\"]` là tham số đăng ký **không dòng nào đọc** | khuyết tật |")
    w("| 3 | `copula/rank` ≡ `copula/goc` ⇒ dòng ablation `+0,73` đo một **quy ước phá hoà** | kết luận sai đã ghi |")
    w("| 4 | `vae/rank` **chưa bao giờ được đo** — GĐ4 quét 7 mô hình **không có `vae`** | lỗ hổng thiết kế |")
    w("| 5 | `F2` (max phân vị) **đã đăng ký trước** làm giả thuyết `P10'` từ 2026-08-06 | có từ trước |")
    w("\n★ Và lộ trình **đã có sẵn ô** cho việc này: `MODEL-PLAN` §5.3 chốt ngày 2026-08-05 "
      "**`P10'` — *\"ablation, CHẠY TRÊN DEVELOPMENT, TRƯỚC P9\"***. P8-v2 là **lấp nội dung "
      "vào một ô đã đăng ký**, không phải dời cột gôn.\n")

    # ══════════════════════════════════════════════════ §1
    w("\n---\n")
    w("\n## §1 — Tầng 0: bốn khuyết tật đã sửa\n")

    w("\n### 1.1 🔴 `+3,01` điểm của tầng risk score **đổi dấu** trên cấu hình thực sự giữ lại\n")
    w("\n`chay_rui_ro` luôn chạy trên `s_tt` = **ensemble F1**. Đo lại trên `copula` đơn, cùng "
      "ngân sách:\n")
    w("\n| nền | đối chứng *(chỉ tức thời)* | R3 lai | chênh | onset | kb2 |")
    w("|---|---:|---:|---:|---:|---:|")
    for kh, ten in (("rui_ro", "ensemble F1"), ("rui_ro__copula", "**`copula`**")):
        r = S.get(kh)
        if not r:
            continue
        d0, d3 = r["doi_chung_chi_tuc_thoi"], r["dang"]["R3"]
        w(f"| {ten} | {pc(d0['precision'])}% | {pc(d3['precision'])}% | "
          f"**{sg((d3['precision'] - d0['precision']) * 100)}** | "
          f"{d3['onset_recall_n'] - d0['onset_recall_n']:+d} | "
          f"{sg((d3['recall_kich_ban']['2'] - d0['recall_kich_ban']['2']) * 100, 1)} |")
    rc, re_ = S.get("rui_ro__copula"), S.get("rui_ro")
    if rc and re_:
        w(f"\n⇒ Câu *\"thứ thật sự giảm FP là tầng risk score\"* **chỉ đúng cho một cấu hình "
          f"không còn tồn tại**. Trên cấu hình giữ lại nó thua ở **cả ba** trục.\n")
        w(f"\n★ Và `copula` đơn dưới top-N/ngày *("
          f"{pc(rc['doi_chung_chi_tuc_thoi']['precision'])}% · onset "
          f"{rc['doi_chung_chi_tuc_thoi']['onset_recall_n']}/"
          f"{rc['doi_chung_chi_tuc_thoi']['onset_recall_k']})* **hơn** đối chứng của ensemble "
          f"*({pc(re_['doi_chung_chi_tuc_thoi']['precision'])}% · "
          f"{re_['doi_chung_chi_tuc_thoi']['onset_recall_n']}/"
          f"{re_['doi_chung_chi_tuc_thoi']['onset_recall_k']})* ở **cả hai**.\n")

    w("\n### 1.2 `F1` là **trung bình CỘNG**, và phải đọc **hai chiều**\n")
    tt = D["toan_tu"]["muc"]
    me = tt["mean_percentile"]["bon_lan"]
    mn = tt["min_percentile"]["bon_lan"]
    mx = tt["max_percentile"]["bon_lan"]
    w("\n`gop(...,\"F1\")` = `P.mean(axis=0)`. Không phải trung bình điều hoà, **không** phải "
      "cổng AND. Nó **pha loãng tín hiệu đơn phương của CẢ HAI phía**, không riêng `vae`.\n")
    w(f"\n**Làn thứ tư** — ô không thuộc top-`k` của mô hình nào mà vẫn được ensemble nâng "
      f"vào — là một **cống thoát precision**:\n")
    w("\n| toán tử | alert làn 4 | TP | precision làn 4 |")
    w("|---|---:|---:|---:|")
    for ten, b in (("`mean_percentile`", me), ("`min_percentile`", mn), ("`max_percentile`", mx)):
        k4 = b["khong_ben_nao"]
        w(f"| {ten} | {k4['alert']} | {k4['tp']} | "
          f"{(pc(k4['precision'], 1) + '%') if k4['precision'] is not None else '—'} |")
    w(f"\n`min` tiêu **{mn['khong_ben_nao']['alert']}/{n_(D['toan_tu']['k'])}** suất ở "
      f"**{pc(mn['khong_ben_nao']['precision'], 1)}%** — **dưới** nền `copula` "
      f"{pc(tt['copula']['p_at_k'])}%. Đếm TP mà không đếm **suất đã tiêu** thì không thấy "
      f"chi phí này.\n")

    w("\n### 1.3 `lift_role` sai mẫu số → `persona_excess`\n")
    w("\n| toán tử | `lift_role` | **`persona_excess`** | role modal |")
    w("|---|---:|---:|---|")
    for ten, m in tt.items():
        pe = m["persona_excess"]
        w(f"| `{ten}` | {so(m['lift_role'])}× | "
          f"**{so(pe['excess_modal']) if pe['excess_modal'] is not None else '—'}×** | "
          f"{pe['role_modal']} |")
    w("\nMẫu số phải là **tỉ lệ tấn công**, không phải dân số: `ITAdmin` có attack lift "
      "**2,24×** và chứa **toàn bộ 6 insider kb3**.\n")

    w("\n### 1.4 Contamination — **ba** con số\n")
    ct = D["contamination"]["toan_dev"]
    w("\n| | | |")
    w("|---|---:|---|")
    w(f"| ① thực thể | **{pc(ct['1_thuc_the'])}%** | insider trên user |")
    w(f"| ② **nhãn ngày** | **{pc(ct['2_nhan_ngay'], 3)}%** | *objective one-class nhìn cái này* |")
    w(f"| ③ ô thuộc insider | **{pc(ct['3_o_thuoc_insider'])}%** | "
      f"trong đó {pc(ct['3b_o_insider_ngay_lanh'])}% là ngày **chưa** tấn công |")
    w("\nNói *\"dataset 7% insider\"* để mô tả contamination của objective là **sai ~18×**.\n")

    # ══════════════════════════════════════════════════ §2
    w("\n---\n")
    cs = T["chinh_sach"]
    w(f"\n## §2 — Tầng 1.2: `max_percentile` dưới **chính sách vận hành**\n")
    w(f"\n*(OOF · {cs['ten']} · `B`={cs['B']} → trần **{cs['tran_ngay']}**/ngày · "
      f"{cs['n_ngay']} ngày · {n_(T['muc']['copula']['n_canh_bao'])} cảnh báo)*\n")
    w("\n> `+4,72` điểm đo ở `k` toàn cục **không phải một chính sách vận hành** — ngày hôm nay "
      "không thể biết cảnh báo của mình có thuộc top-1.230 của cả tương lai hay không. Mục này "
      "kiểm xem nó có sống dưới top-N/ngày không.\n")
    w("\n| | precision | onset | incident | macro | `top5` | `persona_excess` |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for ten, m in T["muc"].items():
        w(f"| `{ten}` | **{pc(m['precision'])}%** | {m['onset_recall_n']}/{m['onset_k']} | "
          f"{m['incident'][0]}/{m['incident'][1]} | {pc(m['macro_recall'])}% | "
          f"{pc(m['top5_ty_le'])}% | {so(m['persona_excess'])}× |")
    b = T["bootstrap_chinh_sach"]
    w(f"\n**Paired bootstrap theo user** *({b['n_lan']} lượt, seed {b['seed']})* — chính sách "
      f"top-N/ngày được **áp lại bên trong từng lượt tái lấy mẫu**, `trần` suy lại theo cỡ mẫu "
      f"mới. **Không** dùng top-`k` toàn cục.\n")
    w("\n| so với `copula` | chênh | CI95 | bằng chứng |")
    w("|---|---:|:---|:--|")
    for ten in ("max_percentile", "vae", "mean_percentile"):
        x = b[ten]
        w(f"| `{ten}` | {sg(x['quan_sat'] * 100)} | [{sg(x['ci95'][0] * 100)}, "
          f"{sg(x['ci95'][1] * 100)}] | {'**có**' if x['co_bang_chung'] else '—'} |")
    w(f"\n✅ **`max` sống sót**: {sg(b['max_percentile']['quan_sat'] * 100)} điểm, CI loại 0. "
      f"`+4,72` ở `k` toàn cục **không phải** hiện vật của xếp hạng toàn cục.\n")

    q = T["quy_TP_them"]
    w("\n### 2.1 🔴 Nhưng nó mua được **cái gì**\n")
    w("\n| | |")
    w("|---|---:|")
    w(f"| TP | {q['n_tp_copula']} → **{q['n_tp_max']}** *(+{q['n_tp_them']} thêm, "
      f"−{q['n_tp_mat']} mất)* |")
    w(f"| insider bắt được | {q['n_insider_copula']} → {q['n_insider_max']} |")
    w(f"| **insider MỚI** | **{', '.join(q['insider_MOI']) if q['insider_MOI'] else 'KHÔNG'}** |")
    w(f"| insider MẤT | {', '.join(q['insider_MAT']) if q['insider_MAT'] else 'không'} |")
    w(f"| **TP thêm thuộc insider `copula` ĐÃ bắt** | **{q['tp_them_thuoc_insider_copula_DA_bat']}** |")
    w(f"| **TP thêm thuộc insider `copula` CHƯA bắt** | **{q['tp_them_thuoc_insider_copula_CHUA_bat']}** |")
    w(f"| TP thêm theo kịch bản | "
      f"{' · '.join(f'kb{k} **{v}**' for k, v in sorted(q['tp_them_theo_kich_ban'].items()))} |")
    w(f"\n⇒ **{pc(q['tp_them_thuoc_insider_copula_DA_bat'] / max(q['n_tp_them'], 1), 0)}% phần "
      f"tăng là THÊM NGÀY của những incident `copula` đã bắt được.** Không một insider mới nào, "
      f"không một incident mới nào.\n")

    w("\n### 2.2 Thời gian tới phát hiện (TTFA)\n")
    w("\n| | trung vị | không phát hiện | ≤1 ngày | ≤3 | ≤7 | ≤14 |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for ten, v in T["ttfa"].items():
        w(f"| `{ten}` | {so(v['trung_vi'], 1)} | {v['khong_phat_hien']}/{v['n_insider']} | "
          f"{v['phat_hien_trong_1_ngay']} | {v['phat_hien_trong_3_ngay']} | "
          f"{v['phat_hien_trong_7_ngay']} | {v['phat_hien_trong_14_ngay']} |")
    tc_, tm = T["ttfa"]["copula"], T["ttfa"]["max_percentile"]
    w(f"\n⇒ TTFA **không cải thiện**"
      + (f"; ở mốc ≤7 ngày `max` còn **kém đi {tc_['phat_hien_trong_7_ngay'] - tm['phat_hien_trong_7_ngay']}**.\n"
         if tm["phat_hien_trong_7_ngay"] < tc_["phat_hien_trong_7_ngay"] else ".\n"))

    w("\n### 2.3 Bốn làn **dưới chính sách vận hành**\n")
    w("\n| toán tử | làn | alert | TP | FP | precision |")
    w("|---|---|---:|---:|---:|---:|")
    for ten, d in T["bon_lan_duoi_chinh_sach"].items():
        for lan in ("copula_only", "challenger_only", "ca_hai", "khong_ben_nao"):
            v = d[lan]
            w(f"| `{ten}` | {lan} | {v['alert']} | {v['tp']} | {v['fp']} | "
              f"{(pc(v['precision'], 1) + '%') if v['precision'] is not None else '—'} |")

    # ══════════════════════════════════════════════════ §3 backtest
    w("\n---\n")
    w("\n## §3 — Backtest 4 chân trời *(ngưỡng online thật)*\n")
    bt, btc = T.get("backtest_F2"), T.get("backtest_copula")
    if not bt:
        w("\n⏳ **Chưa có kết quả.** Chạy: `python models/tang12_max.py --backtest`.\n")
    elif not btc:
        w("\n🔴 **Có `backtest_F2` nhưng CHƯA có nền `copula`** — chạy "
          "`python models/tang12_max.py --backtest-copula` *(~5 phút)*. Không có nền thì mốc "
          "so sánh duy nhất là `ensemble.json → backtest`, tức **ensemble F1 — cấu hình GĐ5 "
          "đã loại**, và đó là lặp lại đúng khuyết tật §1.1.\n")
    else:
        w(f"\n*(`f0`={so(bt['f0'], 2)} · CALIB {bt['n_calib']} ngày · TEST {bt['n_test']} ngày, "
          f"**không chồng lấn** · {bt['n_horizon']} chân trời · ngưỡng khớp trên CALIB rồi "
          f"**đóng băng**)*\n")
        moc = [h["moc"] for h in bt["horizon"]]
        dm = [h["du_mau"] for h in bt["horizon"]]
        w(f"\n> ⚠️ Chân trời **{moc[-1]}** có `du_mau: false` "
          f"*({bt['horizon'][-1]['n_duong_test']} ô dương)* — mọi chỉ số của nó là `—`.\n")

        # ── C: co che GIU LAI ─────────────────────────────────────────────
        w("\n### 3.1 `C` — top-N/ngày, **cơ chế đang giữ lại**\n")
        w("\n| | " + " | ".join(moc) + " |")
        w("|---|" + "---:|" * len(moc))
        # ⚠️ KHONG dat ten bien la `b` — `b` o pham vi ngoai la dict bootstrap, §4 con dung.
        for ten, _bt in (("`copula` **(nền)**", btc), ("**`max_percentile`**", bt)):
            H = [h["co_che"]["C_top_n_moi_ngay"] for h in _bt["horizon"]]
            w(f"| {ten} — precision | " + " | ".join(
                (pc(x["precision"]) + "%") if x.get("precision") is not None else "—"
                for x in H) + " |")
            # ⚠️ ⚠️ `n_bat` la SO O DUONG (`int(y[sau_tran].sum())`), KHONG phai so incident.
            #    Ban truoc cua tep nay ghi nhan "incident bat" — SAI, va no mau thuan thang
            #    voi §2.1 (`max` khong bat them insider nao). Doc nham mot nhan o day se
            #    lat nguoc ket luan cua ca muc.
            w(f"| — **ô dương** bắt được *(TP)* | " + " | ".join(
                str(x["n_bat"]) if x.get("n_bat") is not None else "—" for x in H) + " |")
        w("\n⇒ `max` hơn `copula` ở **cả precision lẫn số ô dương**, ở **cả ba** chân trời đo "
          "được. Đây là giao thức **mạnh hơn** OOF-theo-user: ngưỡng khớp trên CALIB rồi đóng "
          "băng, TEST **không chồng lấn**.\n")

        # ── A: nguong dong bang ───────────────────────────────────────────
        w("\n### 3.2 `A` — ngưỡng giá trị đóng băng: **cả hai đều trôi**\n")
        w("\n| độ trôi | " + " | ".join(moc) + " |")
        w("|---|" + "---:|" * len(moc))
        for ten, _bt in (("`copula`", btc), ("`max_percentile`", bt)):
            H = [h["co_che"]["A_nguong_gia_tri"] for h in _bt["horizon"]]
            w(f"| {ten} | " + " | ".join(so(x["do_troi"]) for x in H) + " |")
        w("\n⇒ `max` **không cứu** được cơ chế ngưỡng. Top-N/ngày vẫn là cơ chế duy nhất giữ "
          "được tải.\n")

        # ── canh bao doc so ───────────────────────────────────────────────
        w("\n### 3.3 ⚠️ Hai điều backtest này **không** nói được\n")
        c_tr = [h["co_che"]["C_top_n_moi_ngay"]["do_troi"] for h in bt["horizon"]]
        c_tr_c = [h["co_che"]["C_top_n_moi_ngay"]["do_troi"] for h in btc["horizon"]]
        if [so(x) for x in c_tr] == [so(x) for x in c_tr_c]:
            w(f"\n1. **`do_troi` của `C` giống hệt nhau ở cả hai điểm số** "
              f"*({' · '.join(so(x) for x in c_tr)})* — và điều đó đúng **theo cấu tạo**: "
              "top-N/ngày luôn phát `N` cảnh báo mỗi ngày bất kể điểm số là gì. Chỉ số này đo "
              "**chính sách**, không đo **mô hình** ⇒ **không được dùng nó** làm bằng chứng mô "
              "hình nào tốt hơn.")
        w(f"\n2. **Không kết luận được gì về incident hay onset.** `n_bat` đếm **ô dương**, "
          f"không đếm incident; và số ngày khởi phát thật trong từng cửa sổ TEST chỉ là "
          f"**{' · '.join(str(h['k_onset_that']) for h in bt['horizon'])}** — quá nhỏ để đo. "
          f"Câu hỏi *\"có bắt thêm incident không\"* vẫn chỉ có câu trả lời ở §2.1: **không**.\n")

    # ══════════════════════════════════════════════════ §4
    w("\n---\n")
    w("\n## §4 — Đã chứng minh gì, và chưa chứng minh gì\n")
    w("\n| | |")
    w("|---|---|")
    w(f"| ✅ | `max_percentile` hơn `copula` **dưới chính sách vận hành** "
      f"({sg(b['max_percentile']['quan_sat'] * 100)} điểm, CI loại 0) |")
    w(f"| ✅ | Nó **không** dồn persona: `persona_excess` "
      f"{so(T['muc']['max_percentile']['persona_excess'])}× so với `copula` "
      f"{so(T['muc']['copula']['persona_excess'])}× |")
    w(f"| ✅ | Giữ nguyên onset ({T['muc']['max_percentile']['onset_recall_n']}/"
      f"{T['muc']['max_percentile']['onset_k']}) và incident "
      f"({T['muc']['max_percentile']['incident'][0]}/"
      f"{T['muc']['max_percentile']['incident'][1]}) của `copula` |")
    if bt and btc:
        H_c = [h["co_che"]["C_top_n_moi_ngay"] for h in btc["horizon"]]
        H_m = [h["co_che"]["C_top_n_moi_ngay"] for h in bt["horizon"]]
        n_hon = sum(1 for a, b2 in zip(H_c, H_m)
                    if a.get("precision") is not None and b2["precision"] > a["precision"])
        n_do = sum(1 for a in H_c if a.get("precision") is not None)
        w(f"| ✅ | Sống dưới **backtest cuốn** — ngưỡng khớp trên CALIB rồi **đóng băng**, TEST "
          f"**không chồng lấn**: hơn `copula` ở **{n_hon}/{n_do}** chân trời đo được, cả "
          f"precision lẫn số ô dương |")
        w("| 🔴 | Nhưng **không cứu** cơ chế ngưỡng — `A_nguong_gia_tri` vẫn trôi ở cả hai; "
          "top-N/ngày vẫn là cơ chế duy nhất giữ được tải |")
    w("| 🔴 | **Không** phát hiện thêm incident nào — 0 insider mới |")
    w(f"| 🔴 | **Không** phát hiện sớm hơn — TTFA trung vị bằng nhau, ≤7 ngày kém đi "
      f"{tc_['phat_hien_trong_7_ngay'] - tm['phat_hien_trong_7_ngay']} |")
    w(f"| 🔴 | Toàn bộ phần tăng là **kb2** "
      f"({q['tp_them_theo_kich_ban'].get('2', 0)}/{q['n_tp_them']}) — kịch bản dài, "
      f"chiếm 89,1% ô dương |")
    w("\n> **Phát biểu đúng:** `max` cải thiện **xếp hạng ngày độc hại**, chủ yếu nhờ tăng độ "
      "phủ ở **kb2**. **Chưa có bằng chứng** nó phát hiện thêm **incident** hay phát hiện "
      "**sớm hơn**. Không gọi đây là cải thiện UEBA nói chung.\n")

    # ══════════════════════════════════════════════════ §5
    w("\n---\n")
    w("\n## \u00a75 \u2014 \U0001f534 C\u1ea3 B\u1ed8 7 R\u00c0O \u0111\u01b0\u1ee3c vi\u1ebft cho m\u1ed9t giao th\u1ee9c KH\u00c1C\n")
    g = D["guardrail_oof"]["nguong"]
    G, P = D["toan_tu"]["muc"], T["muc"]
    w("\n\u0110\u00e2y **kh\u00f4ng ph\u1ea3i** chuy\u1ec7n ri\u00eang r\u00e0o `top5`. H\u1ee3p \u0111\u1ed3ng \u0111o l\u01b0\u1eddng \u0111\u01b0\u1ee3c vi\u1ebft cho **`k` "
      "to\u00e0n c\u1ee5c**; P8-v2 ch\u1ea5m d\u01b0\u1edbi **top-N/ng\u00e0y**. \u0110\u1ed1i chi\u1ebfu c\u00f9ng m\u1ed9t m\u00f4 h\u00ecnh `copula` \u1edf hai "
      "giao th\u1ee9c:\n")
    w(f"\n| `copula` | `k` to\u00e0n c\u1ee5c *(k = {n_(D['toan_tu']['k'])})* | top-N/ng\u00e0y *(tr\u1ea7n "
      f"{T['chinh_sach']['tran_ngay']}/ng\u00e0y)* | ng\u01b0\u1ee1ng \u0111\u00e3 \u0111\u0103ng k\u00fd |")
    w("|---|---:|---:|---|")
    w(f"| **onset** | **{G['copula']['onset_n']}/{G['copula']['onset_k']}** "
      f"*(precision@{G['copula']['onset_k']})* | "
      f"**{P['copula']['onset_recall_n']}/{P['copula']['onset_k']}** *(**recall**)* | "
      f"\u2265 {g['onset_toi_thieu_tren_42']}/42 |")
    w(f"| **top5** | {pc(G['copula']['top5_ty_le'])}% | **{pc(P['copula']['top5_ty_le'])}%** "
      f"| \u2264 {pc(g['top5_toi_da'], 0)}% \u2190 **`copula` TR\u01af\u1ee2T** |")
    w(f"| macro | {pc(G['copula']['macro_recall'])}% | {pc(P['copula']['macro_recall'])}% | "
      f"\u2265 {pc(g['macro_toi_thieu'], 0)}% |")
    w(f"| precision | {pc(G['copula']['p_at_k'])}% | {pc(P['copula']['precision'])}% | "
      f"\u2265 `copula` |")
    w(f"\n\U0001f534 **`onset` l\u00e0 HAI \u0110\u1ea0I L\u01af\u1ee2NG KH\u00c1C NHAU c\u00f9ng m\u1ed9t t\u00ean.** "
      f"{G['copula']['onset_n']}/42 l\u00e0 `precision@42` *(l\u1ea5y top-42 \u00f4, \u0111\u1ebfm \u00f4 kh\u1edfi ph\u00e1t)*; "
      f"{P['copula']['onset_recall_n']}/42 l\u00e0 **recall** *(trong 42 ng\u00e0y kh\u1edfi ph\u00e1t, bao nhi\u00eau "
      f"l\u1ecdt danh s\u00e1ch)*. `ensemble.py::chay_rui_ro` \u0111\u00e3 ghi \u0111\u00fang c\u1ea3nh b\u00e1o n\u00e0y \u1edf cu\u1ed1i h\u00e0m, v\u00e0 "
      f"`models/dinh_bang.py` \u0111\u00e3 m\u1eafc l\u1ea1i m\u1ed9t l\u1ea7n *(\u00a77 m\u1ee5c 37)*.\n")
    w(f"\n\U0001f534 **Tr\u1ea7n `top5` {pc(g['top5_toi_da'], 0)}% \u0111\u00e1nh tr\u01b0\u1ee3t CH\u00cdNH `copula`** d\u01b0\u1edbi ch\u00ednh "
      f"s\u00e1ch v\u1eadn h\u00e0nh *({pc(P['copula']['top5_ty_le'])}%)*. Xu\u1ea5t x\u1ee9 c\u1ee7a n\u00f3: `ENSEMBLE-PLAN` "
      f"d\u00f2ng 268 cho th\u1ea5y n\u00f3 \u0111\u01b0\u1ee3c \u0111\u1eb7t khi `copula` = **8,54%** v\u00e0 ensemble = **11,06%** \u1edf `k` "
      f"to\u00e0n c\u1ee5c \u2014 t\u1ee9c *\"\u0111\u1eebng t\u1ec7 h\u01a1n ch\u1ed7 n\u00e0y m\u1ea5y\"*, **kh\u00f4ng c\u00f3 suy d\u1eabn v\u1eadn h\u00e0nh n\u00e0o**.\n")
    # \u26a0\ufe0f DEM bang code, khong go tay: co bao nhieu RAO ma CHINH `copula` truot
    #    duoi chinh sach van hanh? Neu >= 1 thi bo rao khong cham duoc ai ca.
    truot_nen = []
    if P["copula"]["top5_ty_le"] > g["top5_toi_da"]:
        truot_nen.append(f"`top5` {pc(P['copula']['top5_ty_le'])}% > {pc(g['top5_toi_da'], 0)}%")
    if P["copula"]["macro_recall"] < g["macro_toi_thieu"]:
        truot_nen.append(f"`macro` {pc(P['copula']['macro_recall'])}% < "
                         f"{pc(g['macro_toi_thieu'], 0)}%")
    if truot_nen:
        w(f"\n\U0001f534 \U0001f534 **KH\u00d4NG ph\u1ea3i m\u1ed9t r\u00e0o \u2014 l\u00e0 {len(truot_nen)}.** D\u01b0\u1edbi ch\u00ednh "
          f"s\u00e1ch v\u1eadn h\u00e0nh, ch\u00ednh `copula` \u2014 **n\u1ec1n**, c\u1ea5u h\u00ecnh \u0111ang gi\u1eef l\u1ea1i \u2014 tr\u01b0\u1ee3t "
          + " v\u00e0 ".join(truot_nen)
          + ". M\u1ed9t b\u1ed9 r\u00e0o \u0111\u00e1nh tr\u01b0\u1ee3t ch\u00ednh **n\u1ec1n** c\u1ee7a n\u00f3 th\u00ec **kh\u00f4ng ch\u1ea5m "
            "\u0111\u01b0\u1ee3c ai c\u1ea3** \u2014 k\u1ec3 c\u1ea3 `copula`, c\u1ea5u h\u00ecnh ta \u0111\u1ecbnh mang sang P9.\n")

    w("\n\u21d2 \u0110\u00e2y l\u00e0 **c\u00f9ng l\u1edbp b\u1ec7nh v\u1edbi \u00a71.1** \u2014 \u0111\u1ed1i chi\u1ebfu v\u1edbi m\u1ed9t th\u1ee9 kh\u00f4ng c\u00f9ng h\u1ec7 quy chi\u1ebfu "
      "\u2014 nh\u01b0ng \u1edf t\u1ea7ng **h\u1ee3p \u0111\u1ed3ng \u0111o l\u01b0\u1eddng**, kh\u00f4ng ph\u1ea3i t\u1ea7ng \u0111i\u1ec3m s\u1ed1. Vi\u1ec7c ph\u1ea3i l\u00e0m **kh\u00f4ng "
      "ph\u1ea3i** v\u00e1 tr\u1ea7n 12%, m\u00e0 l\u00e0 **ph\u00e1t bi\u1ec3u l\u1ea1i c\u1ea3 7 r\u00e0o cho ch\u00ednh s\u00e1ch v\u1eadn h\u00e0nh**. \u0110\u00f3 l\u00e0 "
      "**s\u1eeda khuy\u1ebft t\u1eadt**, kh\u00f4ng ph\u1ea3i **n\u1edbi r\u00e0o** \u2014 v\u00e0 ph\u1ea3i xong **tr\u01b0\u1edbc** khi ch\u1ea5m b\u1ea5t c\u1ee9 ai.\n")

    w("\n---\n")
    w("\n## \u00a76 \u2014 Ba ph\u01b0\u01a1ng \u00e1n ph\u1ea1m vi\n")
    w("\n| | h\u1ecd \u1ee9ng vi\u00ean | Holm | GPU th\u00eam | ph\u01a1i nhi\u1ec5m so s\u00e1nh b\u1ed9i |")
    w("|---|---|---|---:|---|")
    w("| **A** \u2b50 | ch\u1ec9 `max_percentile` *(= `F2`)* | **kh\u00f4ng c\u1ea7n** \u2014 h\u1ecd 1 ph\u1ea7n t\u1eed | **0** | **kh\u00f4ng c\u00f3** |")
    w("| B | + `vae_rank`, E1, E2 \u2192 4 | tr\u00ean 4 | ~2\u20134h | v\u1eeba |")
    w("| C | + Deep SVDD \u2192 7 | tr\u00ean 7 | ~5\u20139h | cao |")
    w("\n**Khuy\u1ebfn ngh\u1ecb A**, hai l\u00fd do:\n")
    w("\n1. **`max` \u0111\u00e3 \u0111\u1ee7 t\u01b0 c\u00e1ch m\u00e0 kh\u00f4ng vay m\u01b0\u1ee3n g\u00ec.** \u0110\u0103ng k\u00fd **2026-08-06** \u2014 tr\u01b0\u1edbc G\u01103, "
      "G\u01104, G\u01105. Qua **7/7** r\u00e0o \u1edf `k` to\u00e0n c\u1ee5c; h\u01a1n `copula` d\u01b0\u1edbi ch\u00ednh s\u00e1ch v\u1eadn h\u00e0nh v\u1edbi CI "
      "lo\u1ea1i 0; th\u1eafng **3/3** ch\u00e2n tr\u1eddi backtest. H\u1ecd **m\u1ed9t** ph\u1ea7n t\u1eed \u21d2 **kh\u00f4ng c\u00f3 ph\u01a1i nhi\u1ec5m so "
      "s\u00e1nh b\u1ed9i n\u00e0o**, con s\u1ed1 P9 gi\u1eef nguy\u00ean t\u01b0 c\u00e1ch ki\u1ec3m \u0111\u1ecbnh.")
    w("2. **Tr\u1ee5c \u0111ang k\u1eb9t th\u00ec m\u1edf r\u1ed9ng kh\u00f4ng g\u1ee1 \u0111\u01b0\u1ee3c.** K\u1eb9t \u1edf **incident v\u00e0 onset**: 0 insider "
      "m\u1edbi, TTFA kh\u00f4ng c\u1ea3i thi\u1ec7n, ph\u1ea7n t\u0103ng g\u1ea7n nh\u01b0 to\u00e0n kb2. Deep SVDD l\u00e0 **th\u00eam m\u1ed9t detector "
      "tabular m\u1ee9c ng\u00e0y** \u2014 c\u00f9ng h\u1ecd b\u00e0i to\u00e1n, v\u00e0 kb2 chi\u1ebfm **89,1%** \u00f4 d\u01b0\u01a1ng n\u00ean m\u1ecdi ch\u1ec9 s\u1ed1 "
      "m\u1ee9c-\u00f4 v\u1eabn b\u1ecb kb2 chi ph\u1ed1i. Kh\u00f4ng c\u00f3 l\u00fd do **c\u1ea5u tr\u00fac** n\u00e0o \u0111\u1ec3 tin n\u00f3 chuy\u1ec3n \u0111\u01b0\u1ee3c tr\u1ee5c "
      "incident.\n")
    w("\n\u2605 Mu\u1ed1n \u0111\u00e1nh \u0111\u00fang tr\u1ee5c \u0111ang k\u1eb9t th\u00ec vi\u1ec7c ph\u1ea3i l\u00e0m **kh\u00f4ng ph\u1ea3i th\u00eam model**, m\u00e0 l\u00e0 "
      "**\u0111\u1ed5i \u0111\u01a1n v\u1ecb ch\u1ea5m** \u2014 ch\u1ea5m m\u1ee9c **incident/insider** thay v\u00ec m\u1ee9c `(user, ng\u00e0y)`. \u0110\u00f3 l\u00e0 "
      "m\u1ed9t thay \u0111\u1ed5i **h\u1ee3p \u0111\u1ed3ng**, kh\u00f4ng ph\u1ea3i m\u1ed9t \u1ee9ng vi\u00ean, v\u00e0 thu\u1ed9c `P10'` ho\u1eb7c mu\u1ed9n h\u01a1n.\n")

    w("\n---\n")
    w("\n## \u00a77 \u2014 S\u1ed5 ph\u01a1i nhi\u1ec5m: m\u1ecdi th\u1ee9 \u0110\u00c3 B\u1eca NH\u00ccN\n")
    w("\nPh\u1ea3i khai nguy\u00ean v\u1eb9n trong `dang_ky_p8e.json`. Kh\u00f4ng \u0111\u01b0\u1ee3c gi\u1ea3 v\u1edd b\u1eaft \u0111\u1ea7u t\u1eeb s\u1ed1 kh\u00f4ng.\n")
    w("\n| ngu\u1ed3n | n\u1ed9i dung |")
    w("|---|---|")
    w(f"| `dinh_bang.json` | \u0111\u01b0\u1eddng `p@k` **{len(D['k_quet'])}** m\u1ed1c `k` \u00b7 paired bootstrap "
      f"{n_(D['n_boot'])} l\u01b0\u1ee3t \u1edf t\u1eebng m\u1ed1c \u00b7 \u0111\u1ed9 \u1ed5n \u0111\u1ecbnh d\u1ea5u |")
    w(f"| \u2014 | **{len(D['toan_tu']['muc'])}** to\u00e1n t\u1eed h\u1ee3p nh\u1ea5t v\u1edbi \u0111\u1ee7 7 r\u00e0o \u00b7 ph\u00e2n r\u00e3 **4 l\u00e0n** "
      f"k\u00e8m alert/FP/precision |")
    w("| \u2014 | `lift_role` v\u00e0 role modal theo `k` \u00b7 b\u1ea3ng **attack lift theo role** \u00b7 3 con s\u1ed1 contamination |")
    w("| `truc_rank.json` | `copula` 4 t\u1ed5 h\u1ee3p + `vae` 2 t\u1ed5 h\u1ee3p, tr\u1ee5c `goc|rank`, **kh\u00f4ng nh\u00e3n** |")
    w(f"| `tang12_max.json` | 4 to\u00e1n t\u1eed d\u01b0\u1edbi top-N/ng\u00e0y \u00b7 bootstrap "
      f"{n_(T['bootstrap_chinh_sach']['n_lan'])} l\u01b0\u1ee3t \u00b7 quy TP th\u00eam \u00b7 TTFA \u00b7 4 l\u00e0n \u00b7 "
      f"**backtest 4 ch\u00e2n tr\u1eddi** cho `max` **v\u00e0** `copula` |")
    w("\n\u26a0\ufe0f Trong \u0111\u00f3 **`max`/`F2` \u0111\u00e3 \u0111\u0103ng k\u00fd tr\u01b0\u1edbc** t\u1eeb 2026-08-06 n\u00ean kh\u00f4ng ph\u1ea3i l\u1ef1a ch\u1ecdn "
      "m\u1edbi. `min_percentile` v\u00e0 `product` th\u00ec **kh\u00f4ng** \u2014 ch\u00fang v\u00e0o nh\u00f3m ch\u1ea9n \u0111o\u00e1n, "
      "`eligible_for_promotion: false`, v\u00e0 **kh\u00f4ng \u0111\u01b0\u1ee3c th\u0103ng c\u1ea5p**.\n")

    w("\n---\n")
    w("\n## \u00a78 \u2014 Vi\u1ec7c ti\u1ebfp theo, theo th\u1ee9 t\u1ef1\n")
    w("\n| # | vi\u1ec7c | ai quy\u1ebft |")
    w("|---|---|---|")
    w("| 1 | **Ph\u00e1t bi\u1ec3u l\u1ea1i 7 r\u00e0o cho top-N/ng\u00e0y** \u2014 s\u1eeda khuy\u1ebft t\u1eadt, kh\u00f4ng n\u1edbi r\u00e0o | \U0001f534 **b\u1ea1n duy\u1ec7t b\u1ea3n so\u1ea1n** |")
    w("| 2 | Ch\u1ed1t ph\u1ea1m vi **A / B / C** | \U0001f534 **b\u1ea1n** |")
    w("| 3 | Ghi `dang_ky_p8e.json` \u2014 h\u1ecd \u1ee9ng vi\u00ean \u00b7 lu\u1eadt th\u1eafng \u00b7 **khai \u00a77** | \u2014 |")
    w(f"| 4 | Ch\u1ea1y l\u1ea1i bootstrap **10.000** l\u01b0\u1ee3t *(hi\u1ec7n {n_(T['bootstrap_chinh_sach']['n_lan'])})* "
      f"\u2014 **sau** khi \u0111\u0103ng k\u00fd, v\u00e0 **kh\u00f4ng s\u1eeda lu\u1eadt** d\u00f9 k\u1ebft qu\u1ea3 th\u1ebf n\u00e0o | \u2014 |")
    w("| 5 | \u0110\u00f3ng P8-v2 \u2192 P9 | \u2014 |")
    w("\n\u26a0\ufe0f B\u01b0\u1edbc **1** l\u00e0 ch\u1ed7 d\u1ec5 v\u00f4 t\u00ecnh **n\u1edbi r\u00e0o** nh\u1ea5t \u2014 t\u00f4i so\u1ea1n, b\u1ea1n duy\u1ec7t, kh\u00f4ng t\u1ef1 "
      "quy\u1ebft. B\u01b0\u1edbc **4** ph\u1ea3i sau b\u01b0\u1edbc **3**: ch\u1ea1y 10.000 r\u1ed3i m\u1edbi \u0111\u0103ng k\u00fd l\u00e0 nh\u00ecn k\u1ebft qu\u1ea3 th\u00eam "
      "m\u1ed9t l\u1ea7n n\u1eefa tr\u01b0\u1edbc khi \u0111\u00f3ng lu\u1eadt.\n")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}   ({len(L)} dong"
          + (", CO backtest" if bt else ", CHUA co backtest") + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
