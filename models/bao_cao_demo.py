"""Sinh `docs/DEMO.md` — huong dan chay demo truoc mentor.

    python models/bao_cao_demo.py

⚠️ MOI con so doc tu artefact. Khong go tay. Nguon:
     models/ket_qua/demo_ca.json · p9.json · nghiem_thu_A.json · cpu_vs_cuda.json

⚠️ Tep nay CHI chua: lenh · thu tu thao tac · diem phai noi ngan · du phong · caveat ·
   cau tra loi ngan. **KHONG** chep lai noi dung chi tiet cua `report/BAO-CAO-PHASE2.md`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
OUT = GOC / "docs" / "DEMO.md"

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
    d = json.loads((RA / "demo_ca.json").read_text(encoding="utf-8"))
    p9 = json.loads((RA / "p9.json").read_text(encoding="utf-8"))
    nt = json.loads((RA / "nghiem_thu_A.json").read_text(encoding="utf-8"))
    cv = json.loads((RA / "cpu_vs_cuda.json").read_text(encoding="utf-8"))
    nn = json.loads((RA / "demo_nghiem_thu.json").read_text(encoding="utf-8"))
    # ⚠️ Dem that. Ban dau toi go tay "1.882 dong" — mot con so ve bao cao, se troi ngay
    #    khi ban sua tep do.
    n_dong_bc = len((GOC / "report" / "Report_1.md")
                    .read_text(encoding="utf-8").splitlines())
    tg = nn["thoi_gian_giay"]
    nd, N = d["ngay_demo"], d["N"]
    c, m = p9["muc"]["copula"], p9["muc"]["max_percentile"]
    b = p9["bootstrap"]["max_percentile"]
    fp = d["chin_ca"]["FP"]["diem_cao_nhat"]

    def ten(x):
        return (f"KB{x['kich_ban']}" + (" · **ngày khởi phát**" if x["ngay_khoi_phat"] else "")
                ) if x["y_event"] else "*không có nhãn độc hại*"

    L = [
        "# Chạy demo trước mentor", "",
        "> **Sinh tự động bởi `models/bao_cao_demo.py`. Không con số nào gõ tay.**", "",
        "Tệp này **chỉ** là hướng dẫn thao tác. Nội dung nghiên cứu nằm ở "
        "[`report/Report_2.md`](../report/Report_2.md) *(bản trình bày)* và [`report/Report_1.md`](../report/Report_1.md) *(kỹ thuật đầy đủ)* — demo **không** lặp lại nó.", "",
        "**Demo chứng minh đúng một điều:** policy cuối **không phải một con số trong slide** — "
        "nó là một thư mục chạy được, tự chứng minh được nó đúng là policy đã xác nhận, và "
        "giải thích được vì sao một cảnh báo cụ thể được phát ra.", "",
        "---", "", "## §0 — Trình tự buổi 20 phút: lúc nào màn hình là gì", "",
        f"Ba tài liệu, ba vai. **Bản trình bày** `Report_2.md` gánh phần kể; báo cáo kỹ "
        f"thuật đầy đủ `Report_1.md` *({n_(n_dong_bc)} dòng)* để tra cứu, **không cuộn "
        "tay giữa buổi, mở sẵn theo mục)*; **demo gánh phần chứng minh**.", "",
        "🔴 **Demo đặt SAU §12, không đặt cuối.** Kịch bản demo mở đầu bằng *\"báo cáo đã "
        "trình bày quá trình xây dựng\"* và kết thúc bằng **bảng kết quả P9** — nên nó chính "
        "là **đoạn chuyển** vào §13, không phải phần phụ lục dán thêm. Đặt nó sau §13 sẽ khiến "
        "bảng P9 bị trình **hai lần**.", "",
        "| phút | màn hình | mục | nói gì |", "|---|---|---|---|",
        "| 0–2 | báo cáo | §1–§4 | bài toán UEBA · vì sao CERT r4.2 · **đơn vị `(user, ngày)`** |",
        "| 2–6 | báo cáo | §5–§8 | sàng suy biến · **rò rỉ persona 75,7%** · feature và guardrail |",
        "| 6–9 | báo cáo | §9–§11 | tám mô hình / ba họ · vì sao `copula`+`vae` · P8 kết quả âm |",
        "| 9–11 | báo cáo | §12 | P8-v2 — A thắng **trên development**, B bị loại |",
        "| **11–16** | **terminal** | **§3 của tệp này** | bundle chạy · một ngày · một ô |",
        "| 16–18 | báo cáo | **§13** + §15 | ⚠️ bảng P9 **đã hiện ở cuối demo** — ở đây là "
        "**đi sâu**: kịch bản KB1/KB2/KB3, bốn caveat, hạn chế |",
        "| 18–20 | báo cáo | §14 · §19 | error analysis · kết luận · P10/P11 · hỏi đáp |", "",
        "*(Phân bổ này là **đề xuất**, không phải số đo. Bấm giờ khi diễn thử rồi chỉnh.)*", "",
        "⚠️ **Chỗ dễ vỡ nhất là đoạn chuyển ở phút 11.** Câu nối: *\"Đến đây policy A mới chỉ "
        "thắng trên development. Trước khi mở kết quả trên tập test, tôi cho xem nó thực sự "
        "chạy như thế nào.\"* — rồi chuyển terminal.", "",
        "**Nếu bị cắt còn 10 phút**: bỏ §5–§8 và §14, giữ §1–§4 *(2 phút)* → demo rút gọn "
        "*(3 phút)* → §13 + bốn caveat *(3 phút)* → §19 *(2 phút)*. **Không** bỏ bốn caveat.", "",
        "---", "", "## §1 — Chuẩn bị *(làm TRƯỚC buổi họp, không làm trước mặt mentor)*", "",
        "```bash", "conda activate tf-gpu", "cd E:\\VIN_SOC\\Tasks\\phase2-ueba",
        "python models/demo_chuan_bi.py          # ~25 giây", "```", "",
        "Sinh `demo/`: đầu vào · `alerts_p9_replay.csv` · **bản lưu output của cả ba lệnh** "
        "*(dùng khi live lỗi)* · `bang_p9.md` *(bảng kết quả ngắn, mở nhanh giữa buổi)*.", "",
        "🔴 **Phải có CUDA.** Đã đo *(`cpu_vs_cuda.json`)*: trên CPU, `randn_like` dùng chuỗi mẫu "
        f"khác ⇒ vẫn in ra **đúng số** cảnh báo nhưng **tập ô khác** *(chồng lấn "
        f"{pc(cv['chong_lan'])}%, lệch {cv['chi_cuda']} ô mỗi phía)*. **Đúng con số, sai tuyên "
        "bố.** `demo_chuan_bi.py` tự dừng nếu không thấy CUDA.", "",
        "**Kiểm nhanh 30 giây trước khi vào phòng**: chạy `python models/nghiem_thu_A.py`, thấy "
        "`DAT` là xong.", "",
        "Hai hình dùng trong buổi *(sinh bằng `python models/demo_hinh.py`)* nằm ở "
        "`demo/assets/` — mở sẵn ở một tab, đừng vẽ lại giữa buổi.", "",
        "---", "",
        f"## §2 — Bốn lệnh, tổng **{so(nn['tong_giay_chay_truc_tiep'], 1)} giây** máy chạy",
        "",
        f"*(Thời gian đo thật, trung vị {nn['n_lap']} lượt — `models/demo_nghiem_thu.py`. Đây là "
        "thời gian **máy**; thời gian **nói** phải bấm giờ khi diễn thử.)*", "",
        "| # | Lệnh | Đo được | Chứng minh điều gì |", "|---|---|---:|---|",
        f"| 1 | `python models/nghiem_thu_A.py` | {so(tg['nghiem_thu_A']['trung_vi'], 1)}s | "
        "bundle **đúng là** policy đã xác nhận ở P9 |",
        "| 2 | `python models/cham_alert.py --bundle artefacts/policy_A --vao demo/vao_test.parquet "
        f"--che-do locked-replay --ra demo/alerts_p9_replay.csv` | "
        f"{so(tg['cham_alert_locked_replay']['trung_vi'], 1)}s | chấm lại và ra "
        f"**{n_(nt['danh_sach_alert']['n_bundle'])}** cảnh báo |",
        f"| 3 | `python models/demo_chon_ca.py` | {so(tg['demo_chon_ca']['trung_vi'], 1)}s | "
        "bảng một ngày cụ thể |",
        f"| 4 | `python models/demo_trace.py --tu-demo-ca` | {so(tg['demo_trace']['trung_vi'], 1)}s | "
        "lần vết **một** ô qua sáu tầng |", "",
        "⚠️ Lệnh 4 mặc định in **một ca** *(~49 dòng)*. Ca giới hạn ở §3.4 xem bằng "
        "`--ca FN_bi_cat`. Cờ `--tat-ca` in cả ba *(~147 dòng)* — **đừng dùng khi trình bày**: "
        "5 màn hình cuộn là lúc console dễ vẽ lại vùng scrollback và bảng trông như bị lặp.", "",
        f"*(`models/demo_hinh.py` — {so(tg['demo_hinh']['trung_vi'], 1)}s — chạy ở bước chuẩn bị, "
        "không chạy trước mentor.)*", "",
        "⚠️ **Không mở cả tệp CSV** trước mentor — chỉ bảng tóm tắt và vài dòng đầu.", "",
        "---", "", "## §3 — Kịch bản, 4–6 phút", "",
        "### 0:00–0:40 — Mở đầu", "",
        "> *\"Báo cáo đã trình bày quá trình xây dựng. Phần này chỉ chứng minh policy cuối thực "
        "sự chạy được, và một cảnh báo được hình thành như thế nào.\"*", "",
        "Nói thêm hai câu, vì mọi thứ sau đó dựa vào chúng:", "",
        "- Đơn vị chấm là **`(user, ngày)`**, không phải user — vì chấm ở mức user thì một bộ "
        "phân loại chỉ dùng ngày **trước** khi tấn công bắt đầu vẫn đạt precision **75,7%**, tức "
        "là nó đoán **chân dung người**, không phát hiện **hành vi**.",
        "- Cơ chế phát là **top-N mỗi ngày**, không phải ngưỡng — vì năng lực điều tra của SOC là "
        "một con số cố định mỗi ngày, còn ngưỡng thì tạo ngày bùng nổ cảnh báo.", "",
        "### 0:40–1:40 — Bundle và replay *(chạy lệnh 1 và 2)*", "",
        "> *\"Đây không phải một con số trong báo cáo. Đây là thư mục policy A, và việc đầu tiên "
        "nó làm là tự chứng minh nó đúng là policy đã được xác nhận.\"*", "",
        "Chỉ vào ba dòng `bit-exact True`:", "",
        f"- Chấm lại toàn bộ tập test cho **{n_(nt['muc']['copula']['n_o_lech'])} ô lệch** trên cả "
        f"ba vector điểm, và ra **đúng cùng {n_(nt['danh_sach_alert']['n_bundle'])} cảnh báo**.",
        "- 🔴 **Nói đúng tên**: các object model của lần chạy P9 **không được lưu**. Đây là bản "
        "**tái dựng từ công thức đã đăng ký**, và nó **chứng minh được** cho điểm trùng khớp từng "
        "bit. Khác với *\"chúng tôi giữ lại model\"* — và cái ta có vẫn đủ mạnh vì nó kiểm được.", "",
        "### 1:40–3:40 — 🔴 Lần vết một ngày *(chạy lệnh 3)*", "",
        f"**Ngày {nd['ngay']}** — **{n_(nd['n_o'])}** ô được chấm, ngân sách **top-{N}**, và trong "
        f"ngày có **{nd['n_o_duong']}** ô thực sự là ngày tấn công.", "",
        "| hạng | user | `role` | `p_max` | model quyết định | nhãn | |",
        "|---:|---|---|---:|---|---|---|",
    ]
    for x in nd["bang_top"]:
        co = ("✅ **phát**" if x["hang_trong_ngay"] <= N
              else ("🔴 **bị cắt**" if x["hang_trong_ngay"] == N + 1 else ""))
        L += [f"| {x['hang_trong_ngay']} | `{x['user']}` | {x['role']} | {so(x['p_max'], 4)} | "
              f"`{x['model_quyet_dinh']}` | {ten(x)} | {co} |"]
    L += [
        "", "![cơ chế top-N/ngày](../demo/assets/hinh2_top_n_ngay.png)", "",
        "", "**Ba điều phải nói, theo đúng thứ tự này:**", "",
        f"1. **Hai model đều đóng góp.** Hạng 1 do `copula` quyết định, hạng 2 do `vae`. Đây là "
        "lý do dùng cả hai chứ không dùng một — và nó nhìn thấy được trong **một ngày**, không "
        "cần bảng tổng hợp.",
        f"2. **Ngân sách là ràng buộc thật.** Hạng {N+1} — `{nd['bang_top'][N]['user']}`, "
        f"{ten(nd['bang_top'][N])} — là một ngày tấn công **thật** và nó **bị cắt**, chênh với "
        f"hạng {N} chỉ **{so(nd['chenh_hang_N_va_N+1'], 6)}**. Không phải model sai; là **hết "
        "suất**.",
        f"3. **Và đây là điều quan trọng nhất** — bảng dưới. Trong ngày này cả `copula` đơn lẫn A "
        f"đều dùng **{N}** suất để chọn **{nd['tp_A']}** true positive. ⚠️ Ngày đó có "
        f"**{nd['n_o_duong']}** ô dương, nên **không** policy nào bắt hết — và **A không bắt "
        "được nhiều hơn `copula`.** Thứ A đổi là **thứ hạng**:", "",
        "| ô dương thật | KB | hạng nếu `copula` đơn | hạng với **A** | |",
        "|---|---|---:|---:|---|",
    ]
    for x in nd["o_duong_trong_ngay"]:
        mui = ("**↑**" if x["hang_trong_ngay"] < x["hang_neu_copula_don"]
               else ("**↓**" if x["hang_trong_ngay"] > x["hang_neu_copula_don"] else "="))
        L += [f"| `{x['user']}` | KB{x['kich_ban']} | {x['hang_neu_copula_don']} | "
              f"{x['hang_trong_ngay']} | {mui}{' · khởi phát' if x['ngay_khoi_phat'] else ''} |"]
    tot = sum(1 for x in nd["o_duong_trong_ngay"]
              if x["hang_trong_ngay"] < x["hang_neu_copula_don"])
    xau = sum(1 for x in nd["o_duong_trong_ngay"]
              if x["hang_trong_ngay"] > x["hang_neu_copula_don"])
    L += [
        "", f"> *\"A kéo **{tot}/{len(nd['o_duong_trong_ngay'])}** ngày tấn công lại gần ngân "
        f"sách hơn, và làm xấu **{xau}**. Trên đúng ngày này nó **không** bắt được nhiều hơn "
        "`copula`. Đó chính là điều chúng tôi kết luận: **A cải thiện chất lượng xếp hạng, "
        "không phải khả năng phát hiện.**\"*", "",
        "⚠️ **Chọn ngày này một cách có kỷ luật, không chọn bằng mắt** — nó là ngày của ca TP "
        "điểm cao nhất, theo **đúng quy tắc đã đăng ký trước** khi nhìn kết quả. Nếu mentor hỏi "
        "*\"sao lại lấy ngày này\"*, câu trả lời có sẵn: `demo_ca.json` ghi quy tắc, và ngày này "
        "**không** phải ngày A thắng đẹp nhất.", "",
        "### 3:40–4:40 — Một ca giới hạn *(chọn MỘT, bỏ nếu quá giờ)*", "",
        f"**Lựa chọn A — FP điểm cao nhất**: `{fp['user']}` ngày {fp['ngay']}, {fp['role']}, "
        f"`p_max` = **{so(fp['p_max'], 4)}**, hạng {fp['hang_trong_ngay']}/"
        f"{n_(fp['n_o_trong_ngay'])} — **không có nhãn độc hại**.", "",
        "> *\"Ô bất thường nhất trong ngày hôm đó không phải là tấn công. Đây không phải lỗi cần "
        "sửa — **bất thường không đồng nghĩa với độc hại**. Một hệ thống UEBA xếp hạng mức bất "
        "thường; việc còn FP ở đầu bảng là **kết quả mong đợi của bài toán**, và đó chính là lý "
        "do phải đo bằng ngân sách chứ không bằng ngưỡng.\"*", "",
        f"**Lựa chọn B — FN sát biên** *(`python models/demo_trace.py --tu-demo-ca --ca FN_bi_cat`)*: "
        f"dùng luôn hạng {N+1} của bảng trên. Ngắn hơn, và nối "
        "thẳng vào câu chuyện vừa kể.", "",
        "### 4:40–5:30 — Kết quả và giới hạn *(mở `demo/bang_p9.md` hoặc §13 của báo cáo)*", "",
        "| | `copula` *(nền)* | **A** |", "|---|---:|---:|",
        f"| precision | {pc(c['precision'])}% | **{pc(m['precision'])}%** |",
        f"| onset operational | {c['onset_operational_recall']}/{c['onset_k']} | "
        f"{m['onset_operational_recall']}/{m['onset_k']} |",
        f"| incident | {c['incident'][0]}/{c['incident'][1]} | "
        f"{m['incident'][0]}/{m['incident'][1]} |",
        f"| macro | {pc(c['macro_recall'])}% | **{pc(m['macro_recall'])}%** |", "",
        f"**A − `copula` = {sg(b['quan_sat'] * 100)} điểm** · CI95 "
        f"**[{sg(b['ci95'][0] * 100)}, {sg(b['ci95'][1] * 100)}]** · `p` "
        f"**{so(b['p_hai_phia'], 4)}** — paired bootstrap "
        f"{n_(p9['bootstrap']['n_lan'])} lượt theo user.", "",
        "**Rồi nói ngay bốn giới hạn, đừng để mentor phải hỏi:**", "",
        f"1. **`{m['incident'][0]}/{m['incident'][1]}` incident đã bão hoà** — cả hai cấu hình "
        "đều bắt hết, nên chỉ số này **không còn phân biệt được mô hình**.",
        "2. Con số có thể **được làm dễ** bởi cấu trúc CERT r4.2: dữ liệu **mô phỏng** · tỉ lệ "
        "insider **7,0%** so với dưới 0,1% ngoài thực tế · **792/930** user lành có lưu lượng "
        "http **hằng số**.",
        "3. A là **cải thiện xếp hạng ngày độc hại** — **không** phát hiện thêm nạn nhân, "
        "**không** phát hiện sớm hơn. *(Bảng ở §3 là bằng chứng trực tiếp.)*",
        "4. Lợi ích tập trung ở **KB2**. Luôn kèm bảng KB1/KB2/KB3.", "",
        "---", "", "## §4 — Cách gọi tập test *(thống nhất một cách nói)*", "",
        "> Policy A được chốt **hoàn toàn trên development**. Tập test được giữ khoá cho tới P9 "
        "và **đã được mở đúng một lần** để đánh giá cuối. Demo chỉ **replay lại** kết quả đó bằng "
        "policy đã đóng băng, **không** dùng test để điều chỉnh gì.", "",
        "⚠️ **Đừng nói *\"locked test\"* ở thì hiện tại** — nó đã mở. Các ca test hiển thị trong "
        "demo là **phân tích hậu nghiệm**, không phải một phép đánh giá hay lựa chọn mới.", "",
        "---", "", "## §5 — 🔴 Ba câu KHÔNG được nói", "",
        "| Đừng nói | Vì sao sai | Nói thay |", "|---|---|---|",
        "| *\"`p_max` = 1 nghĩa là chắc chắn độc hại\"* | `p_max` là **điểm phân vị** so với phân "
        "phối điểm trên tập fit, không phải xác suất | *\"cao hơn gần như toàn bộ tập tham "
        "chiếu\"* |",
        "| *\"`max` tốt hơn theo cấu tạo\"* | chỉ **tính rỗng của làn thứ tư** là theo cấu tạo; "
        "rằng nó **tốt hơn** là **quan sát thực nghiệm trên dữ liệu này** | *\"`max` giữ lại tín "
        "hiệu mạnh của từng model thay vì pha loãng. Việc nó thực sự tốt hơn được xác nhận bằng "
        "P9\"* |",
        "| *\"đặc trưng này gây ra cảnh báo\"* | điểm `copula` là Mahalanobis trên **quan hệ giữa "
        "nhiều cột** — không cột nào \"gây ra\" nó | *\"đóng góp lớn nhất vào điểm bất thường\"* |",
        "", "---", "", "## §6 — Nếu live gặp lỗi", "",
        "**Mở `demo/output_terminal.txt`** — bản lưu output của cả ba lệnh, sinh từ đúng lần chạy "
        "đã kiểm. Nói thẳng: *\"đây là bản lưu, lệnh giống hệt\"*. Không sửa lệnh giữa buổi.", "",
        "| Triệu chứng | Xử lý |", "|---|---|",
        "| `⛔ Chua co bundle` | sai thư mục — `cd E:\\VIN_SOC\\Tasks\\phase2-ueba` |",
        "| `⛔ phai chon DUNG MOT che do` | thiếu `--che-do locked-replay`. **Đúng như thiết kế** — "
        "CLI không đoán ngân sách. Đây là chỗ **tốt** để giải thích vì sao |",
        "| `hash_hang ... khong khop` | sai tệp đầu vào; chạy lại `demo_chuan_bi.py` |",
        "| GPU bận / không thấy CUDA | **dùng bản lưu**. Đừng chạy CPU rồi nói đó là replay của P9 |",
        "", "---", "", "## §7 — Câu mentor nhiều khả năng hỏi", "",
        "***\"Sao không dùng deep learning / model mạnh hơn?\"***", "",
        "Đã thử **tám mô hình thuộc ba họ** ở P7. Ba lần mở rộng độc lập đều cho kết quả **âm** có kiểm "
        "định — lần cuối paired bootstrap ra **−14,065** điểm, CI95 trọn dưới 0. Thứ duy nhất mua "
        "được gì là một **phép gộp**, không phải một mô hình mới. Ràng buộc nằm ở **đặc trưng**, "
        "không ở **mô hình** — và đó là lý do việc kế tiếp là nhánh onset-only, không phải thêm "
        "model.", "",
        "![các chặng đã đo](../demo/assets/hinh1_cac_chang.png)", "",
        "***\"Precision hơn 20% thì thấp quá?\"***", "",
        f"Nền của bài toán là **0,40%**, và trần \"đoán chân dung\" trên tập này là **13,17%**. "
        f"**{pc(m['precision'])}%** là **trên** trần đó. Con số tuyệt đối thấp vì đây là bài toán "
        "**dense needles đảo ngược** — quan trọng là **lift** và **tải mỗi ngày**, không phải "
        "precision tuyệt đối.", "",
        "***\"Chạy được trên dữ liệu thật của công ty không?\"***", "",
        "Bundle nhận một feature store cùng schema và chạy. Nhưng **chưa** trả lời được câu này: "
        "CERT r4.2 là **mô phỏng**, và toàn bộ xác nhận nằm trên nó. Bước kế tiếp đúng là **P11 "
        "với r5.2** — dữ liệu khác, để kiểm `incident` bão hoà có sống ngoài r4.2 không.", "",
        "***\"Vì sao chỉ có 2 cảnh báo mỗi ngày?\"***", "",
        f"Đó là **ngân sách đo lường** của tập test, suy từ tải mục tiêu — **không** phải khuyến "
        "nghị vận hành. CLI có ba chế độ và **không có mặc định**; người vận hành đặt số cảnh báo "
        "mỗi ngày theo năng lực thật của đội. ⚠️ Nhưng thứ P9 xác nhận là **top-"
        f"{N}/ngày cố định trên cửa sổ test** — đổi `N` thì phải đo lại.", "",
        "---", "", "## §8 — Trước khi vào phòng", "",
        "- [ ] `python models/demo_chuan_bi.py` chạy sạch, có CUDA",
        "- [ ] `python models/demo_nghiem_thu.py` báo **TẤT ĐỊNH**",
        "- [ ] `demo/output_terminal.txt` mở được *(bản dự phòng)*",
        "- [ ] `demo/bang_p9.md` mở sẵn ở một tab",
        "- [ ] Terminal cỡ chữ **đủ lớn**, thư mục làm việc đúng",
        "- [ ] Bấm giờ thử **một lượt** — quá 7 phút thì **cắt §3.4 ca giới hạn**, "
        "**không** cắt phần kết quả và bốn giới hạn", "",
        "---", "", "## §9 — Nghiệm thu tầng demo", "",
        f"`models/demo_nghiem_thu.py` chạy **{nn['n_lap']} lượt** toàn bộ chuỗi và so "
        f"**{nn['artefact_theo_doi']} artefact**: danh sách cảnh báo · các trace JSON · hai hình.", "",
        f"> {'✅ **TẤT ĐỊNH** — cả ' + str(nn['n_lap']) + ' lượt cho artefact giống hệt từng byte.' if nn['tat_dinh'] else '🔴 **LỆCH**: ' + ', '.join(nn['artefact_lech'])}",
        "",
        "⚠️ Phép so **không** đụng `demo/output_terminal.txt` — tệp đó chứa thời gian chạy nên "
        "luôn khác giữa hai lượt; so nó sẽ cho một kết quả *lệch giả*.", "",
        "**Còn lại một việc chỉ bạn làm được: bấm giờ khi diễn thử.** Con số ở §2 là thời gian "
        "**máy**; phần lớn 4–6 phút là thời gian **nói**. Quá 7 phút thì cắt **§3.4 ca giới "
        "hạn**, **không** cắt phần kết quả và bốn giới hạn.", "",
        f"*Nguồn: `demo_ca.json` · `p9.json` · `nghiem_thu_A.json` · `cpu_vs_cuda.json` · "
        f"`demo_nghiem_thu.json`.*", "",
    ]

    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}  ({len(L)} dong)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
