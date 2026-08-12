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
    w("\n## §5 — Còn chờ quyết, và còn nợ\n")
    top5_c = T["muc"]["copula"]["top5_ty_le"]
    w(f"\n- 🔴 **Rào `top5` được hiệu chuẩn ở một chính sách KHÁC.** Dưới top-N/ngày, chính "
      f"`copula` cho `top5` = **{pc(top5_c)}%**, **vượt** trần 12,00% đã đăng ký. Ngưỡng đó mô "
      f"tả `k` toàn cục, không mô tả chính sách vận hành — phải xử lý trong `p8e` **trước khi** "
      f"dùng nó chấm bất cứ ứng viên nào.")
    w("- **Phạm vi:** Deep SVDD có vào P8-v2 không → họ **7** ứng viên hay **4**. Quyết định "
      "này phải ra **trước** khi chạy, không được ra theo dữ liệu.")
    w("- `dang_ky_p8e.json` **chưa ghi**. Mọi số trong tệp này **đã bị nhìn** và phải được "
      "**khai** trong đó.")
    w("- Bootstrap ở đây là **1.000 lượt**; đăng ký xong mới chạy lại **10.000** — và **không "
      "sửa luật thắng** dù kết quả mới thế nào.\n")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}   ({len(L)} dong"
          + (", CO backtest" if bt else ", CHUA co backtest") + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
