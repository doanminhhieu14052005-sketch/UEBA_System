# Chạy demo trước mentor

> **Sinh tự động bởi `models/bao_cao_demo.py`. Không con số nào gõ tay.**

Tệp này **chỉ** là hướng dẫn thao tác. Nội dung nghiên cứu nằm ở [`report/Report_2.md`](../report/Report_2.md) *(bản trình bày)* và [`report/Report_1.md`](../report/Report_1.md) *(kỹ thuật đầy đủ)* — demo **không** lặp lại nó.

**Demo chứng minh đúng một điều:** policy cuối **không phải một con số trong slide** — nó là một thư mục chạy được, tự chứng minh được nó đúng là policy đã xác nhận, và giải thích được vì sao một cảnh báo cụ thể được phát ra.

---

## §0 — Trình tự buổi 20 phút: lúc nào màn hình là gì

Ba tài liệu, ba vai. **Bản trình bày** `Report_2.md` gánh phần kể; báo cáo kỹ thuật đầy đủ `Report_1.md` *(2.056 dòng)* để tra cứu, **không cuộn tay giữa buổi, mở sẵn theo mục)*; **demo gánh phần chứng minh**.

🔴 **Demo đặt SAU §12, không đặt cuối.** Kịch bản demo mở đầu bằng *"báo cáo đã trình bày quá trình xây dựng"* và kết thúc bằng **bảng kết quả P9** — nên nó chính là **đoạn chuyển** vào §13, không phải phần phụ lục dán thêm. Đặt nó sau §13 sẽ khiến bảng P9 bị trình **hai lần**.

| phút | màn hình | mục | nói gì |
|---|---|---|---|
| 0–2 | báo cáo | §1–§4 | bài toán UEBA · vì sao CERT r4.2 · **đơn vị `(user, ngày)`** |
| 2–6 | báo cáo | §5–§8 | sàng suy biến · **rò rỉ persona 75,7%** · feature và guardrail |
| 6–9 | báo cáo | §9–§11 | tám mô hình / ba họ · vì sao `copula`+`vae` · P8 kết quả âm |
| 9–11 | báo cáo | §12 | P8-v2 — A thắng **trên development**, B bị loại |
| **11–16** | **terminal** | **§3 của tệp này** | bundle chạy · một ngày · một ô |
| 16–18 | báo cáo | **§13** + §15 | ⚠️ bảng P9 **đã hiện ở cuối demo** — ở đây là **đi sâu**: kịch bản KB1/KB2/KB3, bốn caveat, hạn chế |
| 18–20 | báo cáo | §14 · §19 | error analysis · kết luận · P10/P11 · hỏi đáp |

*(Phân bổ này là **đề xuất**, không phải số đo. Bấm giờ khi diễn thử rồi chỉnh.)*

⚠️ **Chỗ dễ vỡ nhất là đoạn chuyển ở phút 11.** Câu nối: *"Đến đây policy A mới chỉ thắng trên development. Trước khi mở kết quả trên tập test, tôi cho xem nó thực sự chạy như thế nào."* — rồi chuyển terminal.

**Nếu bị cắt còn 10 phút**: bỏ §5–§8 và §14, giữ §1–§4 *(2 phút)* → demo rút gọn *(3 phút)* → §13 + bốn caveat *(3 phút)* → §19 *(2 phút)*. **Không** bỏ bốn caveat.

---

## §1 — Chuẩn bị *(làm TRƯỚC buổi họp, không làm trước mặt mentor)*

```bash
conda activate tf-gpu
cd E:\VIN_SOC\Tasks\phase2-ueba
python models/demo_chuan_bi.py          # ~25 giây
```

Sinh `demo/`: đầu vào · `alerts_p9_replay.csv` · **bản lưu output của cả ba lệnh** *(dùng khi live lỗi)* · `bang_p9.md` *(bảng kết quả ngắn, mở nhanh giữa buổi)*.

🔴 **Phải có CUDA.** Đã đo *(`cpu_vs_cuda.json`)*: trên CPU, `randn_like` dùng chuỗi mẫu khác ⇒ vẫn in ra **đúng số** cảnh báo nhưng **tập ô khác** *(chồng lấn 99,24%, lệch 7 ô mỗi phía)*. **Đúng con số, sai tuyên bố.** `demo_chuan_bi.py` tự dừng nếu không thấy CUDA.

**Kiểm nhanh 30 giây trước khi vào phòng**: chạy `python models/nghiem_thu_A.py`, thấy `DAT` là xong.

Hai hình dùng trong buổi *(sinh bằng `python models/demo_hinh.py`)* nằm ở `demo/assets/` — mở sẵn ở một tab, đừng vẽ lại giữa buổi.

---

## §2 — Bốn lệnh, tổng **29,6 giây** máy chạy

*(Thời gian đo thật, trung vị 3 lượt — `models/demo_nghiem_thu.py`. Đây là thời gian **máy**; thời gian **nói** phải bấm giờ khi diễn thử.)*

| # | Lệnh | Đo được | Chứng minh điều gì |
|---|---|---:|---|
| 1 | `python models/nghiem_thu_A.py` | 7,2s | bundle **đúng là** policy đã xác nhận ở P9 |
| 2 | `python models/cham_alert.py --bundle artefacts/policy_A --vao demo/vao_test.parquet --che-do locked-replay --ra demo/alerts_p9_replay.csv` | 7,0s | chấm lại và ra **820** cảnh báo |
| 3 | `python models/demo_chon_ca.py` | 5,8s | bảng một ngày cụ thể |
| 4 | `python models/demo_trace.py --tu-demo-ca` | 9,5s | lần vết **một** ô qua sáu tầng |

⚠️ Lệnh 4 mặc định in **một ca** *(~49 dòng)*. Ca giới hạn ở §3.4 xem bằng `--ca FN_bi_cat`. Cờ `--tat-ca` in cả ba *(~147 dòng)* — **đừng dùng khi trình bày**: 5 màn hình cuộn là lúc console dễ vẽ lại vùng scrollback và bảng trông như bị lặp.

*(`models/demo_hinh.py` — 1,4s — chạy ở bước chuẩn bị, không chạy trước mentor.)*

⚠️ **Không mở cả tệp CSV** trước mentor — chỉ bảng tóm tắt và vài dòng đầu.

---

## §3 — Kịch bản, 4–6 phút

### 0:00–0:40 — Mở đầu

> *"Báo cáo đã trình bày quá trình xây dựng. Phần này chỉ chứng minh policy cuối thực sự chạy được, và một cảnh báo được hình thành như thế nào."*

Nói thêm hai câu, vì mọi thứ sau đó dựa vào chúng:

- Đơn vị chấm là **`(user, ngày)`**, không phải user — vì chấm ở mức user thì một bộ phân loại chỉ dùng ngày **trước** khi tấn công bắt đầu vẫn đạt precision **75,7%**, tức là nó đoán **chân dung người**, không phát hiện **hành vi**.
- Cơ chế phát là **top-N mỗi ngày**, không phải ngưỡng — vì năng lực điều tra của SOC là một con số cố định mỗi ngày, còn ngưỡng thì tạo ngày bùng nổ cảnh báo.

### 0:40–1:40 — Bundle và replay *(chạy lệnh 1 và 2)*

> *"Đây không phải một con số trong báo cáo. Đây là thư mục policy A, và việc đầu tiên nó làm là tự chứng minh nó đúng là policy đã được xác nhận."*

Chỉ vào ba dòng `bit-exact True`:

- Chấm lại toàn bộ tập test cho **0 ô lệch** trên cả ba vector điểm, và ra **đúng cùng 820 cảnh báo**.
- 🔴 **Nói đúng tên**: các object model của lần chạy P9 **không được lưu**. Đây là bản **tái dựng từ công thức đã đăng ký**, và nó **chứng minh được** cho điểm trùng khớp từng bit. Khác với *"chúng tôi giữ lại model"* — và cái ta có vẫn đủ mạnh vì nó kiểm được.

### 1:40–3:40 — 🔴 Lần vết một ngày *(chạy lệnh 3)*

**Ngày 2010-07-15** — **393** ô được chấm, ngân sách **top-2**, và trong ngày có **5** ô thực sự là ngày tấn công.

| hạng | user | `role` | `p_max` | model quyết định | nhãn | |
|---:|---|---|---:|---|---|---|
| 1 | `JGT0221` | ITAdmin | 1,0000 | `copula` | KB3 · **ngày khởi phát** | ✅ **phát** |
| 2 | `JMB0308` | Salesman | 0,9998 | `vae` | KB1 | ✅ **phát** |
| 3 | `RHL0992` | IndustrialEngineer | 0,9997 | `vae` | KB2 | 🔴 **bị cắt** |
| 4 | `RKD0604` | Salesman | 0,9988 | `vae` | *không có nhãn độc hại* |  |
| 5 | `GZC0735` | Salesman | 0,9987 | `copula` | *không có nhãn độc hại* |  |
| 6 | `CBB0365` | ITAdmin | 0,9986 | `copula` | *không có nhãn độc hại* |  |

![cơ chế top-N/ngày](../demo/assets/hinh2_top_n_ngay.png)


**Ba điều phải nói, theo đúng thứ tự này:**

1. **Hai model đều đóng góp.** Hạng 1 do `copula` quyết định, hạng 2 do `vae`. Đây là lý do dùng cả hai chứ không dùng một — và nó nhìn thấy được trong **một ngày**, không cần bảng tổng hợp.
2. **Ngân sách là ràng buộc thật.** Hạng 3 — `RHL0992`, KB2 — là một ngày tấn công **thật** và nó **bị cắt**, chênh với hạng 2 chỉ **0,000143**. Không phải model sai; là **hết suất**.
3. **Và đây là điều quan trọng nhất** — bảng dưới. Trong ngày này cả `copula` đơn lẫn A đều dùng **2** suất để chọn **2** true positive. ⚠️ Ngày đó có **5** ô dương, nên **không** policy nào bắt hết — và **A không bắt được nhiều hơn `copula`.** Thứ A đổi là **thứ hạng**:

| ô dương thật | KB | hạng nếu `copula` đơn | hạng với **A** | |
|---|---|---:|---:|---|
| `JGT0221` | KB3 | 1 | 1 | = · khởi phát |
| `JMB0308` | KB1 | 6 | 2 | **↑** |
| `RHL0992` | KB2 | 2 | 3 | **↓** |
| `AAF0535` | KB2 | 28 | 8 | **↑** |
| `LCC0819` | KB2 | 46 | 11 | **↑** |

> *"A kéo **3/5** ngày tấn công lại gần ngân sách hơn, và làm xấu **1**. Trên đúng ngày này nó **không** bắt được nhiều hơn `copula`. Đó chính là điều chúng tôi kết luận: **A cải thiện chất lượng xếp hạng, không phải khả năng phát hiện.**"*

⚠️ **Chọn ngày này một cách có kỷ luật, không chọn bằng mắt** — nó là ngày của ca TP điểm cao nhất, theo **đúng quy tắc đã đăng ký trước** khi nhìn kết quả. Nếu mentor hỏi *"sao lại lấy ngày này"*, câu trả lời có sẵn: `demo_ca.json` ghi quy tắc, và ngày này **không** phải ngày A thắng đẹp nhất.

### 3:40–4:40 — Một ca giới hạn *(chọn MỘT, bỏ nếu quá giờ)*

**Lựa chọn A — FP điểm cao nhất**: `MAS0025` ngày 2010-09-22, InstructionalCoordinator, `p_max` = **0,9999**, hạng 1/377 — **không có nhãn độc hại**.

> *"Ô bất thường nhất trong ngày hôm đó không phải là tấn công. Đây không phải lỗi cần sửa — **bất thường không đồng nghĩa với độc hại**. Một hệ thống UEBA xếp hạng mức bất thường; việc còn FP ở đầu bảng là **kết quả mong đợi của bài toán**, và đó chính là lý do phải đo bằng ngân sách chứ không bằng ngưỡng."*

**Lựa chọn B — FN sát biên** *(`python models/demo_trace.py --tu-demo-ca --ca FN_bi_cat`)*: dùng luôn hạng 3 của bảng trên. Ngắn hơn, và nối thẳng vào câu chuyện vừa kể.

### 4:40–5:30 — Kết quả và giới hạn *(mở `demo/bang_p9.md` hoặc §13 của báo cáo)*

| | `copula` *(nền)* | **A** |
|---|---:|---:|
| precision | 17,20% | **20,85%** |
| onset operational | 22/28 | 21/28 |
| incident | 28/28 | 28/28 |
| macro | 53,18% | **57,76%** |

**A − `copula` = +3,66 điểm** · CI95 **[+1,73, +5,60]** · `p` **0,0002** — paired bootstrap 10.000 lượt theo user.

**Rồi nói ngay bốn giới hạn, đừng để mentor phải hỏi:**

1. **`28/28` incident đã bão hoà** — cả hai cấu hình đều bắt hết, nên chỉ số này **không còn phân biệt được mô hình**.
2. Con số có thể **được làm dễ** bởi cấu trúc CERT r4.2: dữ liệu **mô phỏng** · tỉ lệ insider **7,0%** so với dưới 0,1% ngoài thực tế · **792/930** user lành có lưu lượng http **hằng số**.
3. A là **cải thiện xếp hạng ngày độc hại** — **không** phát hiện thêm nạn nhân, **không** phát hiện sớm hơn. *(Bảng ở §3 là bằng chứng trực tiếp.)*
4. Lợi ích tập trung ở **KB2**. Luôn kèm bảng KB1/KB2/KB3.

---

## §4 — Cách gọi tập test *(thống nhất một cách nói)*

> Policy A được chốt **hoàn toàn trên development**. Tập test được giữ khoá cho tới P9 và **đã được mở đúng một lần** để đánh giá cuối. Demo chỉ **replay lại** kết quả đó bằng policy đã đóng băng, **không** dùng test để điều chỉnh gì.

⚠️ **Đừng nói *"locked test"* ở thì hiện tại** — nó đã mở. Các ca test hiển thị trong demo là **phân tích hậu nghiệm**, không phải một phép đánh giá hay lựa chọn mới.

---

## §5 — 🔴 Ba câu KHÔNG được nói

| Đừng nói | Vì sao sai | Nói thay |
|---|---|---|
| *"`p_max` = 1 nghĩa là chắc chắn độc hại"* | `p_max` là **điểm phân vị** so với phân phối điểm trên tập fit, không phải xác suất | *"cao hơn gần như toàn bộ tập tham chiếu"* |
| *"`max` tốt hơn theo cấu tạo"* | chỉ **tính rỗng của làn thứ tư** là theo cấu tạo; rằng nó **tốt hơn** là **quan sát thực nghiệm trên dữ liệu này** | *"`max` giữ lại tín hiệu mạnh của từng model thay vì pha loãng. Việc nó thực sự tốt hơn được xác nhận bằng P9"* |
| *"đặc trưng này gây ra cảnh báo"* | điểm `copula` là Mahalanobis trên **quan hệ giữa nhiều cột** — không cột nào "gây ra" nó | *"đóng góp lớn nhất vào điểm bất thường"* |

---

## §6 — Nếu live gặp lỗi

**Mở `demo/output_terminal.txt`** — bản lưu output của cả ba lệnh, sinh từ đúng lần chạy đã kiểm. Nói thẳng: *"đây là bản lưu, lệnh giống hệt"*. Không sửa lệnh giữa buổi.

| Triệu chứng | Xử lý |
|---|---|
| `⛔ Chua co bundle` | sai thư mục — `cd E:\VIN_SOC\Tasks\phase2-ueba` |
| `⛔ phai chon DUNG MOT che do` | thiếu `--che-do locked-replay`. **Đúng như thiết kế** — CLI không đoán ngân sách. Đây là chỗ **tốt** để giải thích vì sao |
| `hash_hang ... khong khop` | sai tệp đầu vào; chạy lại `demo_chuan_bi.py` |
| GPU bận / không thấy CUDA | **dùng bản lưu**. Đừng chạy CPU rồi nói đó là replay của P9 |

---

## §7 — Câu mentor nhiều khả năng hỏi

***"Sao không dùng deep learning / model mạnh hơn?"***

Đã thử **tám mô hình thuộc ba họ** ở P7. Ba lần mở rộng độc lập đều cho kết quả **âm** có kiểm định — lần cuối paired bootstrap ra **−14,065** điểm, CI95 trọn dưới 0. Thứ duy nhất mua được gì là một **phép gộp**, không phải một mô hình mới. Ràng buộc nằm ở **đặc trưng**, không ở **mô hình** — và đó là lý do việc kế tiếp là nhánh onset-only, không phải thêm model.

![các chặng đã đo](../demo/assets/hinh1_cac_chang.png)

***"Precision hơn 20% thì thấp quá?"***

Nền của bài toán là **0,40%**, và trần "đoán chân dung" trên tập này là **13,17%**. **20,85%** là **trên** trần đó. Con số tuyệt đối thấp vì đây là bài toán **dense needles đảo ngược** — quan trọng là **lift** và **tải mỗi ngày**, không phải precision tuyệt đối.

***"Chạy được trên dữ liệu thật của công ty không?"***

Bundle nhận một feature store cùng schema và chạy. Nhưng **chưa** trả lời được câu này: CERT r4.2 là **mô phỏng**, và toàn bộ xác nhận nằm trên nó. Bước kế tiếp đúng là **P11 với r5.2** — dữ liệu khác, để kiểm `incident` bão hoà có sống ngoài r4.2 không.

***"Vì sao chỉ có 2 cảnh báo mỗi ngày?"***

Đó là **ngân sách đo lường** của tập test, suy từ tải mục tiêu — **không** phải khuyến nghị vận hành. CLI có ba chế độ và **không có mặc định**; người vận hành đặt số cảnh báo mỗi ngày theo năng lực thật của đội. ⚠️ Nhưng thứ P9 xác nhận là **top-2/ngày cố định trên cửa sổ test** — đổi `N` thì phải đo lại.

---

## §8 — Trước khi vào phòng

- [ ] `python models/demo_chuan_bi.py` chạy sạch, có CUDA
- [ ] `python models/demo_nghiem_thu.py` báo **TẤT ĐỊNH**
- [ ] `demo/output_terminal.txt` mở được *(bản dự phòng)*
- [ ] `demo/bang_p9.md` mở sẵn ở một tab
- [ ] Terminal cỡ chữ **đủ lớn**, thư mục làm việc đúng
- [ ] Bấm giờ thử **một lượt** — quá 7 phút thì **cắt §3.4 ca giới hạn**, **không** cắt phần kết quả và bốn giới hạn

---

## §9 — Nghiệm thu tầng demo

`models/demo_nghiem_thu.py` chạy **3 lượt** toàn bộ chuỗi và so **7 artefact**: danh sách cảnh báo · các trace JSON · hai hình.

> ✅ **TẤT ĐỊNH** — cả 3 lượt cho artefact giống hệt từng byte.

⚠️ Phép so **không** đụng `demo/output_terminal.txt` — tệp đó chứa thời gian chạy nên luôn khác giữa hai lượt; so nó sẽ cho một kết quả *lệch giả*.

**Còn lại một việc chỉ bạn làm được: bấm giờ khi diễn thử.** Con số ở §2 là thời gian **máy**; phần lớn 4–6 phút là thời gian **nói**. Quá 7 phút thì cắt **§3.4 ca giới hạn**, **không** cắt phần kết quả và bốn giới hạn.

*Nguồn: `demo_ca.json` · `p9.json` · `nghiem_thu_A.json` · `cpu_vs_cuda.json` · `demo_nghiem_thu.json`.*
