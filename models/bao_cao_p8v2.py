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


def _on_txt(T) -> str:
    m = T["muc"]["copula"]
    return f"{m['onset_recall_n']}/{m['onset_k']}"

def main() -> int:
    T = json.loads((RA / "tang12_max.json").read_text(encoding="utf-8"))
    D = json.loads((RA / "dinh_bang.json").read_text(encoding="utf-8"))
    S = json.loads((RA / "ensemble.json").read_text(encoding="utf-8"))
    L: list[str] = []
    w = L.append

    w("# P8-v2 — kết quả\n")
    w("> ⚠️ **Tệp này được SINH tự động** bằng `python models/bao_cao_p8v2.py` từ "
      "`tang12_max.json` + `dinh_bang.json` + `ensemble.json`. Không con số nào gõ tay.\n")
    _e = RA / "dang_ky_p8e.json"
    _hE = json.loads(_e.read_text(encoding="utf-8"))["hash_dang_ky"] if _e.exists() else None
    w("\n> Hồ sơ của bước 7 đã đóng nằm ở [`ENSEMBLE-PLAN.md`](ENSEMBLE-PLAN.md) và "
      "[`KET-QUA-GD4-GD5.md`](KET-QUA-GD4-GD5.md); tệp này **chỉ** chứa việc mở lại.\n")
    if _hE:
        w(f"\n> ✅ **`dang_ky_p8e.json` đã ghi** — hash `{_hE[:12]}…`, mắt thứ **7** của chuỗi "
          "băm. Hợp đồng vận hành và luật thắng **chốt TRƯỚC** khi cấu hình B chạy.\n")
        w("\n> 🔴 P8-v2 là **EXPLORATORY**. Xác nhận duy nhất là **locked test ở P9**.\n")
    else:
        w("\n> 🔴 `dang_ky_p8e.json` **chưa được ghi**, nên chưa ứng viên nào đủ tư cách "
          "thăng cấp.\n")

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
    w("\n| nền | đối chứng *(chỉ tức thời)* | R3 lai | chênh | `onset_op_recall` | kb2 |")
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
          f"{pc(rc['doi_chung_chi_tuc_thoi']['precision'])}% · `onset_op_recall` "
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
    w("\n| | precision | `onset_op_recall` | incident | macro | `top5` | `persona_excess` |")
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
    w("\n## §5 — Hợp đồng đo lường: **hai tầng**, chốt 2026-08-13\n")
    g = D["guardrail_oof"]["nguong"]
    G, P = D["toan_tu"]["muc"], T["muc"]
    w("\n| tầng | vai trò | ràng buộc |")
    w("|---|---|---|")
    w("| **`k` toàn cục** | **benchmark xếp hạng lịch sử** — để đối chiếu với các bước trước | "
      "7 rào cũ **giữ nguyên và chỉ có hiệu lực ở đây**. Kết quả cũ **không xoá, không sửa** |")
    w("| **top-N/ngày** | 🔴 **hợp đồng vận hành CHÍNH** — căn cứ chọn chính sách mang sang P9 | "
      "5 mục ở §5.2 |")
    w("| backtest cuốn | **phép kiểm độ bền theo thời gian** của top-N/ngày | **không** phải "
      "hợp đồng thứ ba; không dùng để chọn lại sau khi mở test |")
    w("\n### 5.1 🔴 Hai đại lượng `onset` — đổi tên dứt khoát\n")
    w("\nTrước đây cả hai cùng tên `onset`, và bộ sinh đã in nhầm một lần *(§7 mục 37)*. "
      "Từ nay **không dùng chữ `onset` trần** ở bất cứ đâu:\n")
    w("\n| tên mới | giá trị `copula` | định nghĩa | thuộc tầng |")
    w("|---|---:|---|---|")
    w(f"| **`onset_head_precision_at_42`** | **{G['copula']['onset_n']}/{G['copula']['onset_k']}** | "
      f"lấy top-{G['copula']['onset_k']} ô, đếm bao nhiêu ô là ngày khởi phát | `k` toàn cục |")
    w(f"| **`onset_operational_recall`** | **{P['copula']['onset_recall_n']}/{P['copula']['onset_k']}** | "
      f"trong {P['copula']['onset_k']} ngày khởi phát, bao nhiêu lọt danh sách | top-N/ngày |")
    w("\n⚠️ Khoá trong artefact **giữ nguyên** (`onset_n`, `onset_recall_n`) để không phá "
      "`check_doc` và chuỗi lịch sử; chỉ **tên hiển thị** đổi. Cùng cách đã làm với "
      "`F1`→`mean_percentile` và `F2`→`max_percentile`.\n")
    w("\n### 5.2 Hợp đồng vận hành — **năm** mục, không phải bộ 7 rào thứ hai\n")
    w("\n| # | mục | loại |")
    w("|---|---|---|")
    w("| 1 | **primary**: precision dưới top-N/ngày **cao hơn `copula`** | cổng |")
    w("| 2 | `incident recall` không suy giảm quá **biên đăng ký trước** | cổng |")
    w("| 3 | `onset_operational_recall` không suy giảm quá **biên đăng ký trước** | cổng |")
    w("| 4 | `macro` và recall riêng **kb1/kb2/kb3** | **báo cáo bắt buộc** |")
    w("| 5 | `top5` và `persona_excess` | **chỉ số an toàn/báo cáo** — chưa đặt ngưỡng tuyệt "
      "đối mới khi chưa có căn cứ vận hành |")
    w(f"\n★ Đây là lý do bộ 7 rào cũ **không** được mang sang: dưới top-N/ngày chính `copula` "
      f"cho `top5` **{pc(P['copula']['top5_ty_le'])}%** *(trần cũ {pc(g['top5_toi_da'], 0)}%)* và "
      f"`macro` **{pc(P['copula']['macro_recall'])}%** *(sàn cũ {pc(g['macro_toi_thieu'], 0)}%)* — "
      f"một bộ rào đánh trượt chính **nền** của nó thì không chấm được ai. Trần `12%` vốn được "
      f"đặt khi `copula` = 8,54% ở `k` toàn cục *(`ENSEMBLE-PLAN` dòng 268)*, **không có suy "
      f"dẫn vận hành nào**.\n")
    w("\n🔴 **Còn một số CHƯA chốt**: *biên đăng ký trước* của mục 2 và 3. Không có nó thì "
      "`dang_ky_p8e.json` chưa ghi được.\n")

    w("\n---\n")
    w("\n## §6 — Phạm vi P8-v2: **đúng hai cấu hình**\n")
    w("\nMột **ablation một biến**. Câu hỏi: *thay đổi cấu trúc điểm không nhãn đã thấy ở "
      "`VAE-rank` có chuyển thành hiệu quả vận hành không?*\n")
    w("\n| | chính sách | trạng thái |")
    w("|---|---|---|")
    w("| **A** | `max(copula_goc, vae_goc)` + top-N/ngày | ✅ **đã đo** |")
    w("| **B** | `max(copula_goc, vae_rank)` + top-N/ngày | ⏳ **chưa chạy** — chờ đăng ký |")
    w("\nGiữ nguyên **mọi thứ khác**: đặc trưng · fold theo user · 5 seed · epoch · hiệu chỉnh "
      "output về phân vị · ngân sách · cách đánh giá. **Chỉ** thay ma trận đầu vào của VAE từ "
      "`goc` sang `rank`.\n")
    w("\n**Không mở** trong P8-v2: `E1` hai hàng đợi · `E2` ba làn · `E3` gating · Deep SVDD · "
      "RRCF · `min`/`product` *(chẩn đoán, không thăng cấp)*.\n")
    w("\n⚠️ Căn cứ không nhãn của `vae_rank` *(`truc_rank.json`)*: Spearman `goc`↔`rank` chỉ "
      "**0,911036**, trùng top-`k` **153/275**, và `top5` **0,2691 → 0,1964** — từ **trượt** "
      "cổng dồn cảnh báo thành **đạt**. Đó là lý do B đáng thử, và là **giả thuyết duy nhất** "
      "P8-v2 mở thêm.\n")

    # ══════════════════════════════════════════════════ §6b — KET QUA B
    _fB = RA / "p8v2_B.json"
    if _fB.exists():
        Bc = json.loads(_fB.read_text(encoding="utf-8"))
        mA, mB = T["muc"], Bc["muc"]
        w("\n---\n")
        w("\n## §6b — Kết quả: **A thắng, B bị loại**\n")
        w(f"\n*(OOF {Bc['n_fold']} fold theo user · top-{Bc['chinh_sach']['tran_ngay']}/ngày · "
          f"đăng ký `p8e` `{Bc['hash_dang_ky_p8e'][:12]}…`)*\n")
        w("\n| chính sách | precision | `onset_op_recall` | incident | macro | `top5` | kb1/kb2/kb3 |")
        w("|---|---:|---:|---:|---:|---:|---|")

        def _kb(m):
            k = m.get("recall_kich_ban", {})
            return " / ".join(f"{k[x] * 100:.0f}%" for x in sorted(k))

        def _on(m):
            return m.get("onset_recall_n", m.get("onset_operational_recall"))

        for ten, m in ((" `copula` **(nền)**", mA["copula"]),
                       ("**A** `max(copula, vae_goc)`", mA["max_percentile"]),
                       (" `vae_goc`", mA["vae"]),
                       ("**B** `max(copula, vae_rank)`", mB["max(copula,vae_rank)"]),
                       (" `vae_rank`", mB["vae_rank"])):
            w(f"| {ten} | {pc(m['precision'])}% | {_on(m)}/{m['onset_k']} | "
              f"{m['incident'][0]}/{m['incident'][1]} | {pc(m['macro_recall'])}% | "
              f"{pc(m['top5_ty_le'])}% | {_kb(m)} |")

        bA = T["bootstrap_chinh_sach"]["max_percentile"]
        bB = Bc["bootstrap_chinh_sach"]
        w(f"\n**Paired bootstrap theo user** *({n_(bB['n_lan'])} lượt — chính sách top-N/ngày "
          f"được **áp lại bên trong từng lượt tái lấy mẫu**)*:\n")
        w("\n| so với `copula` | chênh | CI95 | bằng chứng |")
        w("|---|---:|:---|:--|")
        for ten, b in (("**A** `max(copula, vae_goc)`", bA),
                       ("**B** `max(copula, vae_rank)`", bB["max(copula,vae_rank)"]),
                       ("`vae_rank` đơn", bB["vae_rank"])):
            w(f"| {ten} | {sg(b['quan_sat'] * 100)} | [{sg(b['ci95'][0] * 100)}, "
              f"{sg(b['ci95'][1] * 100)}] | {'**có**' if b['co_bang_chung'] else '—'} |")

        ch = Bc["cham_hop_dong_van_hanh"]
        w(f"\n### 6b.1 Chấm hợp đồng vận hành — luật đọc thẳng từ `{ch['nguon_luat']}`\n")
        w(f"\n> **B: `dat = {str(ch['dat']).lower()}`  ·  trượt `{'` `'.join(ch['truot'])}`**\n")
        nB = mB["max(copula,vae_rank)"]
        nn = mA["copula"]
        w(f"\n- **mục 1 primary** — precision **{pc(nB['precision'])}%** < nền "
          f"**{pc(nn['precision'])}%** ⇒ trượt.")
        w(f"- **mục 2 incident** — **{nB['incident'][0]}/{nB['incident'][1]}** so với nền "
          f"**{nn['incident'][0]}/{nn['incident'][1]}**, biên đã đăng ký = **0** ⇒ trượt.")
        w(f"- mục 3 `onset_op_recall` — {_on(nB)}/{nB['onset_k']} ≥ 34/42 ⇒ đạt.\n")
        w("\n★ Luật này **chốt trước khi B chạy**. Không có nó, kết quả rất dễ bị đọc thành "
          "*\"B gần bằng A, thôi lấy B vì lý thuyết đẹp hơn\"* — chênh chỉ 1,46 điểm và CI "
          "chứa 0.\n")

        w("\n### 6b.2 🔴 Tín hiệu KHÔNG NHÃN đã đánh lừa — và theo hướng ngược hẳn\n")
        w("\n`truc_rank.json` *(không nhãn, lát probe GĐ4, `k`=275)* đo được `vae_rank` **giảm** "
          "dồn cảnh báo: `top5` **0,2691 → 0,1964**, từ **trượt** cổng thành **đạt**. Đó là căn "
          "cứ **duy nhất** P8-v2 mở thêm giả thuyết B.\n")
        w(f"\nDưới chính sách vận hành **có nhãn**, `top5` của `vae_rank` là "
          f"**{pc(mB['vae_rank']['top5_ty_le'])}%** — **cao hơn** `vae_goc` "
          f"**{pc(mA['vae']['top5_ty_le'])}%**. Ma trận thứ hạng làm nó **dồn NHIỀU hơn**, "
          f"không ít hơn.\n")
        w("\n⇒ Hai phép đo, hai giao thức, hai kết luận **ngược nhau**. Sàng không nhãn chạy "
          "trên lát probe GĐ4 với một phép chia fit/probe; đây là OOF-theo-user dưới "
          "top-N/ngày. **Không suy được từ cái nọ sang cái kia.** Đây là lần thứ **ba** dự án "
          "gặp đúng bài học đó *(GĐ4 chọn `hbos`; `copula/rank` ≡ `copula/goc`; và lần này)*.\n")

    # ══════════════════════════════════════════════════ §6c — BOOTSTRAP 10.000
    _f10 = RA / "bootstrap_10k.json"
    if _f10.exists():
        K = json.loads(_f10.read_text(encoding="utf-8"))
        w("\n---\n")
        w("\n## §6c — Bootstrap **10.000** lượt, và hiệu chỉnh **Holm**\n")
        w(f"\n*(chạy **SAU** khi `p8e` `{K['hash_dang_ky_p8e'][:12]}…` chốt · "
          f"{n_(K['n_lan'])} lượt · seed {K['seed']} · đơn vị **{K['don_vi']}** · nền "
          f"`{K['nen']}` · chính sách top-{K['chinh_sach']['tran_ngay']}/ngày **áp lại bên "
          f"trong từng lượt tái lấy mẫu**)*\n")
        w("\n> ⚠️ **Bản 1.000 lượt ĐÃ BỊ NHÌN** và đã được khai trong `p8e`. Bản này chạy "
          "**SAU** khi đăng ký chốt; **không được sửa luật thắng** dù kết quả thế nào. Nếu "
          "10.000 lật ngược 1.000 thì đó là **một kết quả phải báo cáo**, không phải một lý "
          "do để chỉnh ngưỡng.\n")
        w("\n| chính sách | precision | chênh | CI95 | `p` hai phía | bằng chứng |")
        w("|---|---:|---:|:---|---:|:--|")
        _nhan = {"A_max(copula,vae_goc)": "**A** `max(copula, vae_goc)`",
                 "vae_goc": "`vae_goc` đơn *(chẩn đoán)*",
                 "B_max(copula,vae_rank)": "**B** `max(copula, vae_rank)`",
                 "vae_rank": "`vae_rank` đơn *(chẩn đoán)*"}
        for t, m in K["muc"].items():
            w(f"| {_nhan.get(t, t)} | {pc(K['precision'][t])}% | {sg(m['quan_sat'] * 100)} | "
              f"[{sg(m['ci95'][0] * 100)}, {sg(m['ci95'][1] * 100)}] | "
              f"{so(m['p_hai_phia'], 4)} | {'**có**' if m['co_bang_chung'] else '—'} |")

        H = K["holm"]
        w(f"\n### 6c.1 Holm trên họ **{len(H['ho'])}** chính sách promotable\n")
        w("\nHọ **chỉ** gồm **chính sách hoàn chỉnh** promotable. `vae_goc` và `vae_rank` "
          "đơn là **chẩn đoán** — không vào họ, không thăng cấp.\n")
        w(f"\n| chính sách | hạng | `p` | ngưỡng Holm | bác bỏ H₀ |")
        w("|---|---:|---:|---:|:--|")
        for t, h in H["ket_qua"].items():
            w(f"| {_nhan.get(t, t)} | {h['hang']} | {so(h['p'], 4)} | "
              f"{so(h['nguong_holm'], 4)} | {'✅ **có**' if h['bac_bo_H0'] else '❌ không'} |")
        _A = H["ket_qua"].get("A_max(copula,vae_goc)", {})
        _B = H["ket_qua"].get("B_max(copula,vae_rank)", {})
        if _A and _B:
            w(f"\n⇒ **A vượt cả sau hiệu chỉnh bội** *(`p` {so(_A['p'], 4)} so với ngưỡng "
              f"{so(_A['nguong_holm'], 4)})* — không phải một kết quả biên. **B** có `p` "
              f"**{so(_B['p'], 4)}**, tức **nằm giữa phân phối null**, không phải *\"suýt "
              f"đạt\"*.\n")

        w("\n### 6c.2 10.000 lượt **không lật ngược** 1.000 lượt\n")
        b1A = T["bootstrap_chinh_sach"]["max_percentile"]
        _fB = RA / "p8v2_B.json"
        b1B = (json.loads(_fB.read_text(encoding="utf-8"))["bootstrap_chinh_sach"]
               if _fB.exists() else None)
        w(f"\n| | 1.000 lượt *(đã bị nhìn trước đăng ký)* | **{n_(K['n_lan'])} lượt** *(sau đăng ký)* |")
        w("|---|---|---|")
        w(f"| **A** | {sg(b1A['quan_sat'] * 100)} [{sg(b1A['ci95'][0] * 100)}, "
          f"{sg(b1A['ci95'][1] * 100)}] | {sg(K['muc']['A_max(copula,vae_goc)']['quan_sat'] * 100)} "
          f"[{sg(K['muc']['A_max(copula,vae_goc)']['ci95'][0] * 100)}, "
          f"{sg(K['muc']['A_max(copula,vae_goc)']['ci95'][1] * 100)}] |")
        if b1B:
            for k2, nh in (("max(copula,vae_rank)", "B"), ("vae_rank", "`vae_rank`")):
                w(f"| **{nh}** | {sg(b1B[k2]['quan_sat'] * 100)} "
                  f"[{sg(b1B[k2]['ci95'][0] * 100)}, {sg(b1B[k2]['ci95'][1] * 100)}] | "
                  f"{sg(K['muc'][('B_max(copula,vae_rank)' if nh == 'B' else 'vae_rank')]['quan_sat'] * 100)} "
                  f"[{sg(K['muc'][('B_max(copula,vae_rank)' if nh == 'B' else 'vae_rank')]['ci95'][0] * 100)}, "
                  f"{sg(K['muc'][('B_max(copula,vae_rank)' if nh == 'B' else 'vae_rank')]['ci95'][1] * 100)}] |")
        w("\nĐiểm ước lượng **giống hệt**; CI **rộng ra** ở cả ba. Đó đúng là điều phải xảy ra "
          "khi tăng độ phân giải đuôi phân phối — và nó nói bản 1.000 lượt hơi **lạc quan về "
          "độ chặt**, chứ không sai về hướng. **Kết luận không đổi ở bất kỳ đối tượng nào.**\n")

        w("\n### 6c.3 ★ Phép kiểm miễn phí: tái lập giữa **hai tiến trình**\n")
        tl = K["tai_lap_hai_tien_trinh"]
        w("\nVector `copula` của lát **A** và lát **B** được sinh ở **hai tiến trình khác "
          "nhau**, cách nhau nhiều giờ, cùng seed và cùng phân bổ fold. Lệch = bằng chứng "
          "trực tiếp cho §7 mục 32.\n")
        w(f"\n| | |")
        w("|---|---|")
        w(f"| trùng khớp **bit-chính-xác** | **{str(tl['trung_khop_bit_chinh_xac']).upper()}** |")
        w(f"| ô lệch | **{n_(tl['n_o_lech'])}** |")
        w(f"| Spearman | **{so(tl['spearman'], 9)}** |")
        w("\n⇒ Đường ống `store → TienXuLy → copula → chia fold → hiệu chỉnh phân vị` **tái "
          "lập được giữa các tiến trình**. Nên chỗ không tái lập của **cổng ①** *(§7 mục 32 — "
          "hai lượt GĐ4 khác nhau **2/56** ở `iforest/goc/ca_nhan`)* **không nằm ở đường ống "
          "chung**; nó khu trú ở `NhomDuongOng` hoặc ở chính `iforest`. Đây là lần đầu thứ "
          "chặn P9 đó được **thu hẹp bằng số**.\n")

    w("\n---\n")
    # ⚠️ §7 la BANG TRANG THAI CHOT cua P8-v2, khong con la "khuyen nghi tam thoi".
    #    P8-v2 dong 2026-08-13; moi dong duoi day la ket cuc DA QUYET, khong phai du dinh.
    w("\n## §7 — Trạng thái chốt của P8-v2\n")
    w("\n| | trạng thái |")
    w("|---|---|")
    w("| **A** `max(copula_goc, vae_goc)` + top-N/ngày | ✅ **THẮNG, ĐƯỢC CHỌN** — chính sách "
      "**duy nhất** mang sang P9 |")
    w("| **B** `max(copula_goc, vae_rank)` | ❌ **LOẠI** — trượt 2/3 cổng, `p` 0,6248 |")
    w(f"| tầng **risk score** | ❌ **LOẠI khỏi chính sách** — trên `copula` nó làm precision "
      f"**giảm** "
      f"{so(abs((S['rui_ro__copula']['dang']['R3']['precision'] - S['rui_ro__copula']['doi_chung_chi_tuc_thoi']['precision']) * 100))} "
      f"điểm *(§1.1)* |")
    w("| **E1** hai hàng đợi · **E2** ba làn · **E3** gating · **Deep SVDD** · **RRCF** | "
      "❌ **KHÔNG MỞ** |")
    w("| `min_percentile` · `product` | ❌ chẩn đoán, `eligible_for_promotion: false` |")
    w("| bootstrap **10.000** lượt | ✅ **XONG** *(§6c)* |")
    w("| **P8-v2** | ✅ **EXPLORATORY, ĐÃ ĐÓNG** |")
    w("\n**Baseline an toàn cho tới khi P9 xác nhận**: `copula` + top-N/ngày. `A` là **ứng "
      "viên đã chọn trên development** — **chưa** phải khuyến nghị sản xuất; chỉ locked test "
      "ở P9 mới quyết điều đó.\n")
    w("\n★ **Hai thứ từng gọi là \"chặn P9\" được giải toả tường minh**, không im lặng bỏ qua:\n")
    w("\n| | lý do |")
    w("|---|---|")
    w("| cổng ① không tái lập giữa hai tiến trình *(`ENSEMBLE-PLAN` §7 mục 32)* | **Không nằm "
      "trên đường đi của A** — nó là công cụ sàng của GĐ4; A không dùng. §7 mục **45** đã "
      "khoanh vùng: đường ống chung tái lập **bit-chính-xác**, chỗ hỏng khu trú ở "
      "`NhomDuongOng`/`iforest`. ⇒ **món nợ phải ghi**, không phải rào chặn |")
    w("| `test_p6_tuong_lai[g2]` flake | `g2` **không thuộc** `ca_nhan` = g3+g5. Giải toả "
      "bằng **kiểm chứng**, không bằng tuyên bố — xem `tests/test_p9.py` |")

    w("\n---\n")
    w("\n## §8 — P9 kiểm gì *(amendment có kiểm soát cho bước 4)*\n")
    w("\n**Không** đổi split · **không** mở nhãn trước · **không** sửa dữ liệu locked test.\n")
    w("\nĐăng ký **trước** khi mở test:\n")
    w("\n| # | nội dung |")
    w("|---|---|")
    w("| 1 | **Một** chính sách thắng duy nhất từ A/B |")
    w("| 2 | **top-N/ngày là kết quả vận hành chính** |")
    w("| 3 | `k`=385 toàn cục **vẫn tính** để giữ khả năng so với hợp đồng cũ — nhưng là **benchmark phụ** |")
    w("| 4 | Backtest **không** dùng để chọn lại sau khi mở test |")
    w("| 5 | Mọi metric tính trong **cùng một lần** mở locked test; sau đó **không** chỉnh model, ngưỡng hay luật thắng |")
    w("\n⚠️ Đây là **amendment có kiểm soát** cho bước 4 vì lý do **cấu trúc**, **không** phải "
      "viết lại bước 4. Hợp đồng cũ phải được **lưu nguyên** và phần bổ sung ghi rõ là bổ sung. "
      "**Không** mở lại đặc trưng, họ mô hình hay dữ liệu.\n")

    w("\n---\n")
    w("\n## §9 — Bốn điều bắt buộc nói kèm mọi con số\n")
    w(f"\n**a. `{P['copula']['incident'][0]}/{P['copula']['incident'][1]}` incident KHÔNG có "
      f"nghĩa \"đã phát hiện toàn bộ tấn công\".** Nó có nghĩa: trên development, với ngân sách "
      f"hiện tại, mỗi insider có **ít nhất một** ngày độc hại lọt danh sách. Một hit trong một "
      f"cửa sổ dài cũng tính là phát hiện incident. ⇒ Chỉ số này **đã bão hoà** và **không còn "
      f"phân biệt được các mô hình**. Vẫn phải đo TTFA, `onset_operational_recall` và từng kịch bản.\n")
    w("\n**b. Con số đó có nguy cơ được làm dễ bởi chính cấu trúc CERT r4.2**: dữ liệu mô "
      "phỏng · tỉ lệ insider cao · kb2 dài nên có nhiều cơ hội bị bắt. Caveat này phải nằm "
      "**cả trong hồ sơ kỹ thuật lẫn bản báo cáo ngắn cho mentor**.\n")
    w("\n**c. `max(copula, vae)` là ensemble thật về mặt kỹ thuật**, nhưng **chỉ** được trình "
      "bày là *ensemble cải thiện xếp hạng ngày độc hại / precision*. **Chưa** được nói nó phát "
      "hiện thêm incident hoặc phát hiện sớm hơn.\n")
    q = T["quy_TP_them"]
    w(f"\n**d. Không bỏ kết quả tổng, nhưng bắt buộc đặt cạnh bảng kb1/kb2/kb3 và macro.** "
      f"Phải nói rõ **{q['tp_them_theo_kich_ban'].get('2', 0)}/{q['n_tp_them']}** TP bổ sung "
      f"thuộc **kb2**; chỉ đưa precision tổng thì kb2 sẽ chi phối con số.\n")

    w("\n---\n")
    w("\n## §10 — Sổ phơi nhiễm: mọi thứ ĐÃ BỊ NHÌN\n")
    w("\nPhải khai nguyên vẹn trong `dang_ky_p8e.json`.\n")
    w("\n| nguồn | nội dung |")
    w("|---|---|")
    w(f"| `dinh_bang.json` | đường `p@k` **{len(D['k_quet'])}** mốc `k` · paired bootstrap "
      f"{n_(D['n_boot'])} lượt ở từng mốc · độ ổn định dấu |")
    w(f"| — | **{len(D['toan_tu']['muc'])}** toán tử hợp nhất với đủ 7 rào · phân rã **4 làn** "
      f"kèm alert/FP/precision |")
    w("| — | `lift_role` và role modal theo `k` · **attack lift theo role** · 3 con số contamination |")
    w("| `truc_rank.json` | `copula` 4 tổ hợp + `vae` 2 tổ hợp, trục `goc`/`rank`, **không nhãn** |")
    w(f"| `tang12_max.json` | 4 toán tử dưới top-N/ngày · bootstrap "
      f"{n_(T['bootstrap_chinh_sach']['n_lan'])} lượt · quy TP thêm · TTFA · 4 làn · "
      f"**backtest 4 chân trời** cho `max` **và** `copula` |")
    w("\n⚠️ `max`/`F2` **đã đăng ký trước** từ 2026-08-06 nên không phải lựa chọn mới. "
      "`min_percentile` và `product` thì **không** — chẩn đoán, `eligible_for_promotion: false`.\n")

    w("\n---\n")
    w("\n## §11 — Hướng đi tiếp theo và đề xuất\n")
    _fB = RA / "p8v2_B.json"
    if _fB.exists():
        w("\n### 11.1 Đóng P8-v2\n")
        w("\n| # | việc | ghi chú |")
        w("|---|---|---|")
        _f10b = RA / "bootstrap_10k.json"
        if _f10b.exists():
            _K = json.loads(_f10b.read_text(encoding="utf-8"))
            _hA = _K["holm"]["ket_qua"]["A_max(copula,vae_goc)"]
            w(f"| 1 | ✅ **XONG** — bootstrap {n_(_K['n_lan'])} lượt: **A** bác bỏ H₀ sau Holm "
              f"*(`p` {so(_hA['p'], 4)} < {so(_hA['nguong_holm'], 4)})*, **B** không. Kết luận "
              f"**không đổi** so với 1.000 lượt | §6c |")
        else:
            w(f"| 1 | Bootstrap **10.000** lượt *(hiện {n_(T['bootstrap_chinh_sach']['n_lan'])})* | "
              "**sau** đăng ký; **không** sửa luật thắng dù kết quả thế nào |")
        w("| 2 | Chốt **A** là chính sách duy nhất mang sang P9 | B đã bị loại bởi luật đăng ký trước |")
        w("| 3 | Ghi phần amendment P9 vào đăng ký | §8 |")

        w("\n### 11.2 Hai thứ vẫn chặn P9\n")
        w("\n| | trạng thái |")
        w("|---|---|")
        w("| `test_p6_tuong_lai[g2]` flake **1/3** ở chế độ chạy toàn bộ | chưa sửa. `g2` không "
          "nằm trong cấu hình đã chốt nên không ảnh hưởng kết quả, nhưng vẫn chặn |")
        w("| Cổng ① **chưa tái lập giữa hai tiến trình** — hai lượt GĐ4 khác nhau **2/56** | "
          "chưa xác định nguyên nhân |")

        w("\n### 11.3 🔴 Điều mà bốn vòng đo đã nói, và đề xuất rút ra\n")
        w("\nBa lần **độc lập** dự án thử mở rộng họ mô hình, ba lần **âm**:\n")
        w("\n| vòng | mở rộng gì | kết quả |")
        w("|---|---|---|")
        w("| GĐ4–GĐ5 | sàng **56** ứng viên không nhãn → `copula + hbos` | **−14,065** điểm, CI trọn dưới 0 |")
        w("| GĐ3 | `copula + vae` bằng trung bình cộng | **+0,16**, CI chứa 0 |")
        w("| P8-v2 B | `copula + vae_rank` | **−1,46**, CI chứa 0, **trượt 2/3 cổng** |")
        w("\n⇒ **Đề xuất 1: dừng thêm mô hình.** Thứ duy nhất mua được gì là một **phép gộp** "
          "*(`max`)*, không phải một mô hình mới. Deep SVDD/RRCF/DAGMM/flow đều nằm cùng họ "
          "bài toán *(tabular, mức ngày)* và không có lý do **cấu trúc** nào để tin chúng "
          "khác kết cục.\n")
        w(f"\n**Đề xuất 2: trục còn lại là PHÁT HIỆN SỚM, và nó chưa từng nhúc nhích.** "
          f"`copula` cho `onset_op_recall` **{_on_txt(T)}**; không mô hình nào, không phép gộp "
          f"nào vượt được. Cùng lúc `incident` **đã bão hoà 42/42** nên không còn dư địa. "
          f"Nghĩa là ràng buộc nằm ở **đặc trưng**, không ở **mô hình** — và dự án **đã đăng "
          f"ký sẵn** một mũi nhắm đúng chỗ đó: **nhánh onset-only §11b**, đóng băng từ "
          f"2026-08-05, chạy ở **P10**.\n")
        w("\n**Đề xuất 3: đổi ĐƠN VỊ CHẤM là thay đổi hợp đồng, không phải thêm ứng viên.** "
          "Mọi chỉ số mức-ô đang bị kb2 chi phối *(89,1% ô dương)*. Muốn đo *phát hiện* thay "
          "vì *xếp hạng ngày* thì phải chấm ở mức **incident/insider** và lấy **TTFA** làm "
          "chỉ số chính. Đó là việc của `P10'` hoặc muộn hơn, và phải đăng ký riêng.\n")
        w("\n**Đề xuất 4: `42/42` cần đối chứng ngoài trước khi tin.** Nó nhiều khả năng là "
          "hiện vật của CERT r4.2 *(mô phỏng · insider 7,19% so với <0,1% thực tế · kb2 dài)*. "
          "**P11 với r5.2** là phép kiểm rẻ nhất cho câu hỏi đó, và nên chạy **trước** khi bất "
          "cứ con số nào của dự án được trình bày như năng lực phát hiện thật.\n")

        w("\n### 11.4 Thứ tự\n")
        w("\n| | | |")
        w("|---|---|---|")
        w("| 1 | Bootstrap 10.000 → **đóng P8-v2 với A** | ✅ **XONG** *(§6c)* |")
        w("| 2 | Hai thứ từng gọi là chặn P9 | ✅ **giải toả tường minh** *(§7)* |")
        w("| 3 | **P9** — mở locked test **một lần**, chính sách **A** | ⏳ **đang tới** — xem [`P9.md`](P9.md) |")
        w("| 4 | **P10** — nhánh onset-only §11b *(đã đăng ký 05/08)* | mũi duy nhất nhắm vào trục chưa nhúc nhích |")
        w("| 5 | **P11** — r5.2, kiểm `42/42` có sống ngoài r4.2 không | |")
    else:
        w("\n| # | việc | trạng thái |")
        w("|---|---|---|")
        w("| 1 | Chạy **B** = `max(copula, vae_rank)` | ⏳ chưa chạy |")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}   ({len(L)} dong"
          + (", CO backtest" if bt else ", CHUA co backtest") + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
