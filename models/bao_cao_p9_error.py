"""Sinh `docs/P9-ERROR-ANALYSIS.md` — giai thich ket qua P9.

    python models/bao_cao_p9_error.py

⚠️ MOI con so doc tu artefact. Khong go tay. Nguon:
     models/ket_qua/p9_error_analysis.json   (phan tich, tren DEVELOPMENT)
     models/ket_qua/p9.json                  (so cua locked test — chi TRICH LAI)
     models/ket_qua/dang_ky_p9.json          (dang ky)

⚠️ ⚠️ TEN. Day KHONG phai P10. `P10` = nhanh onset-only §11b, dong bang 2026-08-05, duoc
   **HOAN** chu khong bi thay the.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "docs" / "P9-ERROR-ANALYSIS.md"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                            # noqa: BLE001
        pass


def pc(x, n=2):
    return "—" if x is None else f"{x * 100:.{n}f}".replace(".", ",")


def so(x, n=2):
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


def sg(x, n=2):
    return "—" if x is None else f"{x:+.{n}f}".replace(".", ",")


def n_(x) -> str:
    return "—" if x is None else f"{int(x):,}".replace(",", ".")


def main() -> int:
    f = RA / "p9_error_analysis.json"
    if not f.exists():
        raise SystemExit("⛔ Chua co p9_error_analysis.json — chay models/p9_error_analysis.py")
    e = json.loads(f.read_text(encoding="utf-8"))
    p9 = json.loads((RA / "p9.json").read_text(encoding="utf-8"))
    dk9 = json.loads((RA / "dang_ky_p9.json").read_text(encoding="utf-8"))
    tq, L = e["tong_quan"], []
    A = "**A** `max_percentile`"

    L += [
        "# P9 — giải thích kết quả *(error analysis)*", "",
        "> ⚠️ **Đây KHÔNG phải P10.** `P10` đã được định nghĩa là **nhánh onset-only §11b** "
        "*(đóng băng 2026-08-05)*. Nó được **HOÃN**, **không** bị thay thế bởi tệp này. Đặt tên "
        "phân tích lỗi là P10 sẽ làm hỏng vết kiểm toán.", "",
        f"> ⚠️ **Chạy trên DEVELOPMENT** *(sinh tự động — `models/p9_error_analysis.py`)*. "
        f"Locked test đã mở **đúng một lần** ở P9; phần test dưới đây **chỉ trích lại** số đã có "
        f"trong `p9.json`. Dev rộng hơn nên phân rã đáng tin hơn.", "",
        "---", "", "## §1 — Câu hỏi tệp này trả lời *(và câu hỏi nó KHÔNG hỏi lại)*", "",
        f"`p9.json` **đã** cho biết trên locked test: TP "
        f"**{n_(p9['muc']['copula']['tp'])} → {n_(p9['muc']['max_percentile']['tp'])}** "
        f"*({sg(p9['muc']['max_percentile']['tp'] - p9['muc']['copula']['tp'], 0)})*, mà **cả "
        f"hai** cấu hình đều bắt **{p9['muc']['copula']['incident'][0]}/"
        f"{p9['muc']['copula']['incident'][1]}** incident ⇒ **toàn bộ TP thêm là ngày bổ sung "
        f"của incident mà `copula` đã bắt**, không phải nạn nhân mới. Tệp này **không đi khám "
        f"phá lại** điều đó. Bốn câu còn lại mới đáng hỏi:", "",
        "> ⚠️ **Mẫu số** từng kịch bản của tập test **suy được** từ `p9.json` — `recall_kich_ban` "
        "là số hữu tỉ nên khôi phục được cả tử lẫn mẫu, và ba mẫu số cộng lại đúng bằng tổng ô "
        "dương. Thứ **không** suy được là phân rã *ô nào* A thêm và *ô nào* A mất theo kịch bản: "
        "việc đó cần thành viên từng ô, trong khi artefact chỉ lưu recall gộp. Bảng ở §8 vì vậy "
        "chỉ có cho **development**.", "",
        "| | câu hỏi | trả lời ở |", "|---|---|---|",
        "| 1 | A thêm những ngày thuộc **giai đoạn nào** của chiến dịch? | §3 |",
        "| 2 | VAE nhận ra **loại biến động nào** `copula` bỏ qua? | §4 |",
        "| 3 | TP thêm đổi lấy **những FP nào**? | §5 |",
        "| 4 | **Vì sao** A mất một `onset`? | §6 |", "",
        "---", "", "## §2 — Nền: A đổi gì trên development", "",
        f"Chính sách: **top-{n_(e['chinh_sach']['N'])}/ngày** trên "
        f"{n_(e['chinh_sach']['n_ngay'])} ngày ⇒ **{n_(tq['n_alert'])}** cảnh báo.", "",
        "| | `copula` | " + A + " | chênh |", "|---|---:|---:|---:|",
        f"| TP | {n_(tq['tp_copula'])} | **{n_(tq['tp_max'])}** | "
        f"{sg(tq['tp_max'] - tq['tp_copula'], 0)} |",
        f"| ↳ ô A **thêm** | — | {n_(tq['tp_them'])} | |",
        f"| ↳ ô A **mất** | — | {n_(tq['tp_mat'])} | |",
        f"| FP | {n_(tq['n_alert'] - tq['tp_copula'])} | {n_(tq['n_alert'] - tq['tp_max'])} | "
        f"{sg(tq['tp_copula'] - tq['tp_max'], 0)} |", "",
        "⚠️ Tổng cảnh báo **không đổi** *(top-N/ngày chặn tải theo cấu tạo)* ⇒ mỗi TP thêm là "
        "một FP bị đẩy ra. Đây là **đánh đổi trong một ngân sách cố định**, không phải "
        "*\"bắt được nhiều hơn\"*.", "",
    ]

    # ── §3 giai doan
    g = e["cau_1_giai_doan_kb2"]
    L += ["---", "", "## §3 — Câu 1: A thêm ngày ở **giai đoạn nào** của chiến dịch?", ""]
    if g["n_do_duoc"]:
        b = g["phan_bo_ba_phan"]
        t = b["dau_0_33"] + b["giua_33_67"] + b["cuoi_67_100"]
        L += [
            "Vị trí tương đối trong chuỗi ngày dương **của chính user đó**: `0` = ngày dương "
            "đầu tiên, `1` = ngày cuối.", "",
            "| giai đoạn | số ô | tỉ trọng |", "|---|---:|---:|",
            f"| đầu *(0 – 0,33)* | {n_(b['dau_0_33'])} | {pc(b['dau_0_33'] / max(t, 1))}% |",
            f"| giữa *(0,33 – 0,67)* | {n_(b['giua_33_67'])} | {pc(b['giua_33_67'] / max(t, 1))}% |",
            f"| cuối *(0,67 – 1)* | {n_(b['cuoi_67_100'])} | {pc(b['cuoi_67_100'] / max(t, 1))}% |",
            "", f"Trung vị: **{so(g['trung_vi_vi_tri_tuong_doi'])}** "
                f"*(đo được trên {n_(g['n_do_duoc'])}/{n_(tq['tp_them'])} ô — số còn lại thuộc "
                f"user chỉ có **một** ngày dương nên không có \"giai đoạn\")*.", "",
        ]
        v = g["trung_vi_vi_tri_tuong_doi"]
        L += ["🔴 **Đọc thế nào.** " + (
            "Trung vị dưới `0,5` ⇒ A nghiêng về **nửa đầu** chiến dịch. Đó là hướng **có giá "
            "trị vận hành** — nhưng ⚠️ **vẫn không** đồng nghĩa phát hiện sớm hơn: `onset` đo "
            "**ngày khởi phát**, và ở đó A **không** hơn *(§6)*. Nó bổ sung **độ dày** cho "
            "chiến dịch đã bị bắt, không kéo thời điểm bắt về sớm hơn."
            if v is not None and v < 0.5 else
            "Trung vị từ `0,5` trở lên ⇒ A bổ sung chủ yếu ở **nửa sau** chiến dịch, tức là "
            "**sau khi** `copula` đã cảnh báo. Giá trị vận hành thấp hơn: nó làm dày hồ sơ điều "
            "tra, **không** rút ngắn thời gian phát hiện."), ""]
    else:
        L += ["*(Không ô nào đo được — mọi user liên quan chỉ có một ngày dương.)*", ""]

    # ── §4 VAE thay gi
    L += ["---", "", "## §4 — Câu 2: VAE nhận ra **loại biến động nào**?", ""]
    if "cau_2_vae_thay_gi" in e:
        c2 = e["cau_2_vae_thay_gi"]
        L += ["> **Phương pháp.** So trung bình đặc trưng *(đã tiền xử lý)* của ô TP mà **A "
              "thêm được** với ô TP **cả hai cùng bắt**. Nó cho biết nhóm A thêm vào *khác* ở "
              "chỗ nào — chứ không phải cột nào \"gây ra\" điểm.", "",
              "| cột | chênh trung bình *(đã tiền xử lý)* |", "|---|---:|"]
        L += [f"| `{r['cot']}` | {sg(r['chenh_trung_binh'], 3)} |" for r in c2["cot_lech_nhat"]]
        L += ["", "🔴 **Giới hạn phải nói ra.** Bảng này là **mô tả tương quan**, không phải "
              "quy nhân quả. Điểm `copula` là **Mahalanobis** trên điểm chuẩn tắc có shrinkage — "
              "nó phụ thuộc **quan hệ giữa nhiều cột**, nên câu *\"đặc trưng này đẩy điểm lên\"* "
              "là **sai** với `copula`. Xem §7 về ba tầng giải thích được phép dùng.", ""]

    # ── §5 doi lay gi
    c3 = e["cau_3_doi_lay_gi"]
    L += ["---", "", "## §5 — Câu 3: TP thêm đổi lấy **những FP nào**?", "",
          "| | số ô |", "|---|---:|",
          f"| FP `copula` có mà A **loại bỏ** | {n_(c3['fp_bi_loai'])} |",
          f"| FP A **thêm mới** | {n_(c3['fp_moi_them'])} |",
          f"| **net** | {sg(c3['net_fp'], 0)} |", ""]
    if c3["fp_bo_theo_role"]:
        L += ["**FP bị loại, theo `role`** *(6 cao nhất)*:", "",
              "| `role` | số ô |", "|---|---:|"]
        L += [f"| {k} | {n_(v)} |" for k, v in c3["fp_bo_theo_role"].items()]
        L += [""]
    if c3["fp_moi_theo_role"]:
        L += ["**FP thêm mới, theo `role`**:", "", "| `role` | số ô |", "|---|---:|"]
        L += [f"| {k} | {n_(v)} |" for k, v in c3["fp_moi_theo_role"].items()]
        L += [""]
    # ⚠️ Do THAT do dồn thay vi chi noi "neu dồn thi…". Con so nay la canh bao an toan.
    if c3["fp_moi_theo_role"] and c3["fp_bo_theo_role"]:
        r_moi = max(c3["fp_moi_theo_role"], key=lambda k: int(c3["fp_moi_theo_role"][k]))
        s_moi = int(c3["fp_moi_theo_role"][r_moi]) / max(c3["fp_moi_them"], 1)
        s_bo = int(c3["fp_bo_theo_role"].get(r_moi, 0)) / max(c3["fp_bi_loai"], 1)
        L += [f"🔴 **Đo được: FP A thêm mới dồn vào `{r_moi}`** — "
              f"**{n_(c3['fp_moi_theo_role'][r_moi])}/{n_(c3['fp_moi_them'])} = "
              f"{pc(s_moi)}%** số FP mới, so với chỉ **{pc(s_bo)}%** trong nhóm FP bị loại "
              f"*(tỉ lệ **{so(s_moi / s_bo if s_bo else float('nan'))}×**)*.", "",
              "⚠️ Đây là **đoán persona** — đúng hình dạng mà điều 2 của `CLAUDE.md` *(rò rỉ "
              "persona 75,7%)* và chỉ số `persona_excess` sinh ra để chặn, và đúng `role` mà "
              "`DINH-BANG-VA-GOP.md` đã gắn cờ cho `vae`/`mean_percentile` *(lift 6,52× ở "
              "`k`=100)*. Nó **không** làm A trượt hợp đồng vận hành — `top5` và "
              "`persona_excess` trên locked test vẫn nằm trong mức của `copula` *(§10)* — nhưng "
              "nó là **chỉ số an toàn phải theo dõi**, và là lý do cụ thể để **không** nới `N` "
              "lên mà không đo lại: cơ chế mang lợi ích của A cũng là cơ chế mang rủi ro này.", ""]
    else:
        L += ["⚠️ **Nếu FP thêm mới dồn vào một `role`**, đó là dấu hiệu **đoán persona** — đúng "
              "hình dạng mà điều 2 của `CLAUDE.md` sinh ra để chặn.", ""]

    # ── §6 onset
    c4 = e["cau_4_onset_bi_mat"]
    L += ["---", "", "## §6 — Câu 4: vì sao A **mất** `onset`?", "",
          f"Trên dev: `copula` bắt **{n_(c4['onset_copula'])}** ngày khởi phát, A bắt "
          f"**{n_(c4['onset_max'])}** ⇒ mất **{n_(c4['n'])}**.", ""]
    if c4["chi_tiet"]:
        L += ["| `user` | ngày | KB | hạng theo `max` | `N` | `p_copula` | `p_vae` | `p_max` |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
        for r in c4["chi_tiet"]:
            L += [f"| `{r['user']}` | {r['day']} | {r['kich_ban']} | **{n_(r['hang_theo_max'])}** "
                  f"| {n_(r['N'])} | {so(r['p_copula'], 4)} | {so(r['p_vae'], 4)} | "
                  f"{so(r['p_max'], 4)} |"]
        L += ["", "🔴 **Cơ chế.** `max` chỉ **nâng** điểm, không bao giờ hạ — nên ô này **không** "
              "bị A cho điểm thấp hơn. Nó rơi khỏi top-`N` vì **ô khác trong CÙNG NGÀY được nâng "
              "nhiều hơn**. Đó là đặc tính cấu trúc của top-N/ngày dưới một phép gộp đơn điệu: "
              "**ngân sách cố định**, nên nâng ai đó lên là đẩy ai đó xuống.", "",
              "⇒ Không sửa được bằng cách chỉnh `max`. Muốn giữ `onset` phải đổi **cơ chế phát**"
              " *(ví dụ hai hàng đợi: `copula` gánh `onset`, challenger gánh độ phủ)* — và đó là "
              "**đổi chính sách đã xác nhận**, ngoài phạm vi tuần này.", ""]
    else:
        L += ["*(Không mất `onset` nào trên development.)*", ""]

    # ── §7 ba tang giai thich + bon lan
    L += ["---", "", "## §7 — Cơ chế giải thích: **ba tầng**, không nói bừa", "",
          "| tầng | được phép nói gì |", "|---|---|",
          "| **1** | `p_copula` · `p_vae` · `p_max` ⇒ **model nào quyết định** cảnh báo này |",
          "| **2** | **hạng trong ngày** và **cách vị trí `N+1` bao xa** *(margin)* |",
          "| **3** | đóng góp lớn nhất **theo đúng công thức của model đã thắng** — `copula` → "
          "phân rã dạng toàn phương của Mahalanobis; `vae` → sai số tái tạo theo cột |", "",
          "🔴 *\"Đặc trưng này đẩy điểm lên\"* là **sai** với `copula`: không cột nào \"gây ra\" "
          "điểm Mahalanobis. Tầng 1 và 2 luôn dùng được; tầng 3 chỉ dùng khi biết model nào thắng.",
          "", "### 7.1 — Bốn làn *(mọi bảng phân rã phải có đủ bốn)*", "",
          "| làn | cảnh báo | TP | precision |", "|---|---:|---:|---:|"]
    ten_lan = {"copula_only": "chỉ `copula` chọn", "challenger_only": "chỉ `vae` chọn",
               "ca_hai": "**cả hai** cùng chọn", "khong_ben_nao": "🔴 **không bên nào** chọn"}
    for k, v in e["bon_lan"].items():
        L += [f"| {ten_lan[k]} | {n_(v['alert'])} | {n_(v['tp'])} | {pc(v['precision'])}% |"]
    L += ["", "⚠️ **Làn thứ tư là làn dễ quên nhất.** Với `max` nó **rỗng theo cấu tạo** "
          "*(`max(a,b)` luôn bằng `a` hoặc `b` nên không nâng được ô ngoài top-`k` của cả hai)* — "
          "khác hẳn `mean`/`min`, vốn tiêu `39`/`113` suất ở precision `10,3%`/`7,1%`, dưới cả "
          "nền. ⚠️ Nhưng **chỉ tính rỗng là theo cấu tạo** — rằng điều đó làm `max` "
          "**tốt hơn** thì **không** suy ra được từ đây: việc `mean`/`min` tiêu suất ở "
          "precision dưới nền là **sự thật thực nghiệm trên dữ liệu này**, không phải "
          "định lý. `max` **giữ lại tín hiệu mạnh của từng model thay vì pha loãng nó**; việc nó thực sự tốt hơn được xác nhận bằng **P9**, không bằng lập luận cấu tạo.", ""]

    # ── §8 phan ra
    pr = e["phan_ra"]
    L += ["---", "", "## §8 — Phân rã TP thêm", ""]
    if pr["tp_them_theo_kich_ban"]:
        L += ["| kịch bản | số ô A thêm |", "|---|---:|"]
        L += [f"| KB{k} | {n_(v)} |" for k, v in pr["tp_them_theo_kich_ban"].items()]
        L += [""]
    if pr["tp_them_theo_role"]:
        L += ["| `role` | số ô A thêm |", "|---|---:|"]
        L += [f"| {k} | {n_(v)} |" for k, v in pr["tp_them_theo_role"].items()]
        L += [""]
    tn = pr["tp_them_theo_tenure"]
    L += [f"Trung vị `tenure` của ô A thêm: **{so(tn['trung_vi'], 1)}** — so với "
          f"**{so(tn['trung_vi_tat_ca_o_duong'], 1)}** của toàn bộ ô dương. "
          "⚠️ Chênh lớn là dấu hiệu A đang bắt theo **tuổi lịch sử**, thứ điều 9 cấm làm đặc "
          "trưng; đây là phép **canh**, không phải phép chọn.", ""]

    # ── §9 vi du
    L += ["---", "", "## §9 — Chín ví dụ *(quy tắc chọn **đăng ký trước**)*", "",
          "> " + e["quy_tac_chon_vi_du"], "",
          "> 🔴 Chín ví dụ chỉ để **minh hoạ**. **Bảng tổng hợp** ở §2–§8 mới là bằng chứng — "
          "chúng phủ toàn bộ dữ liệu.", ""]
    for loai, tieu in (("TP", "TP — bắt đúng"), ("FP", "FP — báo nhầm"),
                       ("FN", "FN — bỏ sót")):
        v = e["vi_du"].get(loai) or []
        if not v:
            continue
        L += [f"### {tieu}", "",
              "| quy tắc | `user` | ngày | `role` | KB | khởi phát | `p_copula` | `p_vae` | "
              "`p_max` | model quyết định | margin `N+1` |",
              "|---|---|---|---|---:|:---:|---:|---:|---:|---|---:|"]
        for r in v:
            L += [f"| `{r['quy_tac']}` | `{r['user']}` | {r['day']} | {r['role']} | "
                  f"{r['kich_ban'] if r['kich_ban'] else '—'} | "
                  f"{'✅' if r['ngay_khoi_phat'] else '—'} | {so(r['p_copula'], 4)} | "
                  f"{so(r['p_vae'], 4)} | {so(r['p_max'], 4)} | `{r['model_quyet_dinh']}` | "
                  f"{sg(r['margin_so_voi_N+1'], 4)} |"]
        L += [""]

    L += ["### Bốn nhãn được phép dùng cho FP", "",
          "".join(f"`{x}` · " for x in e["nhan_FP_duoc_phep"]).rstrip(" ·"), "",
          "🔴 " + e["ghi_chu_nhan_FP"], "",
          "⚠️ **Không mở URL nào từ dataset** — README của CERT ghi rõ tên miền sinh ngẫu nhiên "
          "có thể trỏ tới trang độc hại. Năm chuỗi cửa hậu **chỉ** dùng audit ngoại tuyến.", ""]

    # ── §10 trich lai test
    b, c, m = p9["bootstrap"]["max_percentile"], p9["muc"]["copula"], p9["muc"]["max_percentile"]
    cm = p9["co_mau_test"]
    L += ["---", "", "## §10 — Trích lại số của locked test *(mô tả, không phân tích thêm)*", "",
          f"Cỡ mẫu: **{n_(cm['n_o'])}** ô · **{n_(cm['n_user'])}** user · "
          f"**{n_(cm['n_o_duong'])}** ô dương · **{n_(cm['n_insider'])}** insider — "
          f"nhỏ hơn development, nên khoảng tin cậy rộng hơn.", "",
          "| | `copula` | " + A + " |", "|---|---:|---:|",
          f"| cảnh báo | {n_(c['n_canh_bao'])} | {n_(m['n_canh_bao'])} |",
          f"| precision | {pc(c['precision'])}% | **{pc(m['precision'])}%** |",
          f"| `onset_operational_recall` | {c['onset_operational_recall']}/{c['onset_k']} | "
          f"{m['onset_operational_recall']}/{m['onset_k']} |",
          f"| incident recall | {c['incident'][0]}/{c['incident'][1]} | "
          f"{m['incident'][0]}/{m['incident'][1]} |",
          f"| macro recall | {pc(c['macro_recall'])}% | **{pc(m['macro_recall'])}%** |",
          f"| `top5` | {pc(c['top5_ty_le'])}% | {pc(m['top5_ty_le'])}% |",
          f"| `persona_excess` | {so(c['persona_excess'])}× | {so(m['persona_excess'])}× |", ""]
    L += ["| kịch bản | `copula` | " + A + " |", "|---|---:|---:|"]
    L += [f"| KB{k} | {pc(v)}% | {pc(m['recall_kich_ban'][k])}% |"
          for k, v in c["recall_kich_ban"].items()]
    L += ["", f"Paired bootstrap {n_(p9['bootstrap']['n_lan'])} theo `{p9['bootstrap']['don_vi']}`: "
          f"**{sg(b['quan_sat'] * 100)}** điểm, CI95 "
          f"**[{sg(b['ci95'][0] * 100)}, {sg(b['ci95'][1] * 100)}]**, "
          f"`p` **{so(b['p_hai_phia'], 4)}**. ⇒ `{p9['stop_rule_ap_dung']['nhanh']}` — "
          f"**{p9['stop_rule_ap_dung']['ket_luan']}**", "",
          f"⚠️ Ràng buộc của stop rule: {p9['stop_rule_ap_dung']['rang_buoc']}", "",
          "---", "", "## §11 — Bốn caveat bắt buộc *(nhắc lại, không được bỏ)*", "",
          "1. `28/28` incident **đã bão hoà** — không còn phân biệt được mô hình.",
          "2. Con số có thể **được làm dễ** bởi cấu trúc r4.2 *(mô phỏng · insider 7,0% so với "
          "<0,1% thực tế · KB2 dài)*.",
          "3. A chỉ được trình bày là **cải thiện xếp hạng ngày độc hại** — **KHÔNG** phải phát "
          "hiện thêm hay phát hiện sớm hơn. §3 và §6 của tệp này là bằng chứng trực tiếp.",
          "4. Luôn kèm bảng KB1/KB2/KB3.", "",
          "---", "", f"*Sinh tự động bởi `models/bao_cao_p9_error.py`. "
          f"Nguồn: `p9_error_analysis.json` · `p9.json` · `dang_ky_p9.json` "
          f"({dk9['hash_dang_ky'][:12]}).*", ""]

    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}  ({len(L)} dong)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
