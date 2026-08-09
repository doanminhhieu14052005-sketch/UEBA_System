# Điểm yếu của CERT r4.2 — bảy phép kiểm trước khi xây mô hình

> **Bước 3 của phase 2** · đo ngày 2026-07-30 · mọi số sinh từ
> [`../dataset_selection/weakness_probe.ipynb`](../dataset_selection/weakness_probe.ipynb) →
> `weakness_summary.json`. Không con số nào gõ tay.
>
> **Khác gì [`CERT-R42.md`](CERT-R42.md)?** File kia hỏi *"dataset có gì, đã bị giải sẵn chưa"*. File này
> hỏi *"những giả định mà thiết kế UEBA đang dựa vào có đúng trên dataset này không"*. Bốn phép thử suy
> biến ở bước 2 **không** trả lời được câu thứ hai.
>
> Giải thích khái niệm (ICC, eta², rò rỉ persona) bằng ngôn ngữ thường: [`Details.md`](Details.md) Câu 4.

---

# §0 — TÓM TẮT MỘT TRANG

## Bảng quyết định

| | Câu hỏi | Kết quả đo | Quyết định |
|---|---|---|---|
| **W4** | Nhãn mức ngày là gì, bao nhiêu? | `y_event` **966** ngày · `y_window` **1.892** · **48,9%** ngày trong cửa sổ **không có** sự kiện độc hại nào | chốt **`y_event`** làm nhãn chính, **k = 966** |
| **W6** | Ngày vắng mặt nghĩa là gì? | **100,0%** ngày vắng mặt là cuối tuần/lễ — mục "khác" bằng **0** | dựng **`panel_full.parquet`** (464.687 dòng) có số 0 tường minh |
| **W1** | Hành vi nền có học được không? | ICC trung vị **0,81** — nhưng **6/11** đặc trưng có std trong-user = 0; **792** user có `n_http` **hằng số** | **cấm z-score cá nhân** trên 6 đặc trưng đó |
| **W2** ★ | Nhóm đồng cấp có tác dụng? | eta² tới **0,999**; nhưng mức ngày chỉ **`role`** hiệu quả (**6,74%** vs dân số **1,26%**) | **giữ `role`, loại 3 mức còn lại** |
| **W5** | Đủ lịch sử trước tấn công? | ít nhất **111** ngày, trung vị 192; **0** insider dưới 30 ngày | **không cần cơ chế cold-start** |
| **W3** ★★ | Insider khác biệt từ **trước** khi tấn công? | precision@70 = **75,7%**, AUC **0,901**, lift **10,8×** — chỉ dùng ngày trước tấn công | **rò rỉ persona nghiêm trọng** → đổi đơn vị đánh giá sang `(user, ngày)` |
| **W7** | Còn cửa hậu nội dung nào? | `wikileaks.org` **100,0%** · `sabatoge` · `isreal` · `keylog` — đều precision **100,0%** | mở rộng **danh sách cấm**, cấm cả kênh **URL/domain** |
| **W8** | Nên đối chứng bằng bản nào? | r4.2 **70**/1.000 · r5.2 **99**/2.000 · r6.2 **5**/4.000 | **bước 8 dùng r5.2**, không phải r6 |

## Ba điều quan trọng nhất

**1. Rò rỉ persona — phát hiện nghiêm trọng nhất.** Chỉ dùng dữ liệu của các ngày **trước khi** cửa sổ tấn
công bắt đầu, một bộ phân loại có giám sát vẫn chỉ đúng **75,7%** trong 70 người bị nghi nhiều nhất
(lift **10,8×** so với tỉ lệ nền **7,0%**). Insider cắm USB trung bình **1,35** lần/ngày so với **0,56** của
người lành — **từ trước khi họ làm gì sai**. Nghĩa là: chấm điểm ở **mức user** trên CERT r4.2 là đang đo
"tính cách do simulator gán", không phải đo năng lực phát hiện tấn công.

**2. Hành vi nền gần như tất định.** **792/930** user lành có **đúng một** giá trị `n_http` duy nhất suốt
mọi ngày làm việc — ví dụ `AAE0190` truy cập chính xác **143** URL mỗi ngày, không sai một lần nào. Người
thật không như thế. Hệ quả: z-score cá nhân chia cho 0, và mọi mô hình phát hiện bất thường sẽ **đẹp hơn
thực tế rất nhiều**.

**3. Kết luận "kb1 không suy biến" của bước 2 là sai.** Xem [§10](#10--kết-toán-lại-mức-suy-biến). Thực tế
**40/70 = 57,1%** insider giải được bằng luật chuỗi một dòng, không phải 14,3%.

## Kết luận

**Vẫn đi tiếp với CERT r4.2**, nhưng với **sáu ràng buộc thiết kế** ([§11](#11--sáu-thay-đổi-thiết-kế-bắt-buộc))
và nghĩa vụ nêu rõ ba giới hạn trên trong mọi báo cáo. Không có phát hiện nào đủ nghiêm trọng để đổi dataset
— nhưng có hai phát hiện đủ nghiêm trọng để **đổi cách đánh giá**.

---

# MỤC LỤC

- [§1 — Vì sao cần bước này](#1--vì-sao-cần-bước-này)
- [§2 — W4: nhãn ở mức ngày](#2--w4--nhãn-ở-mức-ngày)
- [§3 — W6: cấu trúc thời gian](#3--w6--cấu-trúc-thời-gian)
- [§4 — W1: hành vi nền có học được không](#4--w1--hành-vi-nền-có-học-được-không)
- [§5 — W2 ★: nhóm đồng cấp](#5--w2--nhóm-đồng-cấp-có-giải-thích-được-hành-vi-không)
- [§6 — W5: cold start](#6--w5--cold-start)
- [§7 — W3 ★★: rò rỉ persona](#7--w3--rò-rỉ-persona)
- [§8 — W7: cửa hậu nội dung](#8--w7--cửa-hậu-nội-dung)
- [§9 — W8: chọn bản đối chứng](#9--w8--chọn-bản-đối-chứng)
- [§10 — Kết toán lại mức suy biến](#10--kết-toán-lại-mức-suy-biến)
- [§11 — Sáu thay đổi thiết kế bắt buộc](#11--sáu-thay-đổi-thiết-kế-bắt-buộc)
- [§12 — Phụ lục tái lập](#12--phụ-lục-tái-lập)

---

# 1 — Vì sao cần bước này

Bốn phép thử suy biến ở bước 2 trả lời **một** câu hỏi: *"bài toán đã bị giải sẵn chưa?"* — kết luận: chưa,
đi tiếp được. Nhưng chúng **không** trả lời câu hỏi thứ hai, quan trọng ngang: *"những công cụ mình định
dùng có hoạt động trên dữ liệu này không?"*

Ba dấu hiệu cho thấy câu thứ hai đang bị bỏ ngỏ:

1. Thiết kế coi *"lệch so với nhóm đồng cấp"* là **cơ chế giảm FP chính** — nhưng phép thử 3 đo được nó chỉ
   đạt 4,3%, thấp hơn cả ngẫu nhiên 7,0%. Đã quy cho việc gộp toàn thời gian mà **chưa kiểm chứng**.
2. Đã xử lý một kênh rò rỉ ("rời tổ chức") nhưng chưa ai hỏi insider có khác biệt **từ trước** khi tấn công
   không.
3. `panel.parquet` có 330.452 dòng mà chưa biết bao nhiêu dòng là **dương**.

**Bài học phase 1:** sai lầm không phải chọn nhầm thuật toán, mà là **xây trên giả định chưa kiểm chứng**
rồi mất một tuần. Chi phí kiểm bảy giả định ở đây: khoảng một ngày.

Mỗi phép kiểm có **quy tắc quyết định viết trước khi chạy**, để kết luận không bị bẻ theo kết quả.

---

# 2 — W4 — Nhãn ở mức ngày

**Câu hỏi.** `panel.parquet` có 330.452 dòng `(user, ngày)` — bao nhiêu dòng dương, và "dương" nghĩa là gì?

Hai định nghĩa hợp lý, cho hai bài toán khác nhau:

| Nhãn | Định nghĩa | Số ngày |
|---|---|---:|
| `y_event` | ngày có **≥ 1 sự kiện độc hại** | **966** |
| `y_window` | ngày **nằm trong** `[start, end]` của `insiders.csv` | **1.892** |

![nhãn mức ngày](../dataset_selection/assets/weak_label_days.png)

## Kết quả

**Gần một nửa cửa sổ tấn công là ngày trống.** **926** ngày (**48,9%**) nằm trong cửa sổ nhưng **không có**
một sự kiện độc hại nào:

| Kịch bản | `y_event` | `y_window` | Ngày rỗng | Tỉ lệ rỗng |
|---|---:|---:|---:|---:|
| kb1 | 85 | 196 | 111 | 56,6% |
| kb2 | 861 | 1.676 | 815 | 48,6% |
| kb3 | 20 | 20 | 0 | 0,0% |

Đọc bảng này:

- **kb2 chiếm 89% số ngày dương** (861/966) dù chỉ có 30/70 insider — vì cửa sổ của nó dài (~56 ngày).
- **kb3 khít tuyệt đối**: 20 ngày cửa sổ, 20 ngày có sự kiện, không thừa ngày nào. Tấn công gọn trong 2 ngày.
- **kb1 rỗng nhiều nhất** (56,6%): kẻ tấn công vào 1–2 đêm rồi im lặng cả tuần.

Kiểm chứng thêm: **0** ngày dương nào nằm ngoài `panel.parquet` — nhãn và dữ liệu hành vi khớp tuyệt đối.
Ngày dương trung vị có **8** sự kiện độc hại.

## Quyết định

Chốt **`y_event` làm nhãn chính** cho huấn luyện và đánh giá: nó chính xác, không suy diễn. Dùng `y_window`
sẽ dạy mô hình rằng 926 ngày *không có gì xảy ra* là "tấn công" — nhiễu nhãn 48,9%.

`y_window` giữ lại làm nhãn phụ để báo cáo **recall mức thực thể** ("bắt được bao nhiêu trong 70 người").

**Tỉ lệ dương ở mức ngày là 0,292%** — thấp hơn 24 lần so với tỉ lệ nền mức user (7,0%). Đây là con số thật
mà mô hình phải đối mặt, và nó gần thực tế SOC hơn nhiều. **k = 966** cho precision@k.

---

# 3 — W6 — Cấu trúc thời gian

**Câu hỏi.** 330.452 ÷ (1.000 × 500) = 66% → một phần ba ô `(user, ngày)` không có dòng nào. Cuối tuần?
Nghỉ phép? Đã nghỉ việc?

Vấn đề thật: **trung bình trượt tính trên bảng thưa sẽ sai lệch có hệ thống** — "trung bình 30 ngày gần
nhất" của một người nghỉ hai tuần sẽ lấn sang tận tháng trước.

![cấu trúc thời gian](../dataset_selection/assets/weak_calendar.png)

## Kết quả — một phát hiện bất ngờ

Dựng lưới đầy đủ theo thời gian tại chức của từng user: **464.687** dòng, trong đó **134.235** ngày vắng mặt
(28,9%). Phân loại:

| Loại | Số ngày |
|---|---:|
| Cuối tuần | 125.511 |
| Ngày lễ | 8.724 |
| **Khác** | **0** |

**100,0%** ngày vắng mặt là cuối tuần hoặc ngày lễ. Mục "khác" bằng **0** — nghĩa là **trong suốt 17 tháng,
không một nhân viên nào nghỉ phép, nghỉ ốm, hay đi công tác một ngày nào**.

Đây là artifact rõ rệt của simulator, và có hai hệ quả trái chiều:

- **Tiện:** không cần xử lý nghỉ phép, "vắng mặt bất thường" không tồn tại như một kênh nhiễu.
- **Nguy:** trong triển khai thật, nghỉ phép là **nguồn FP lớn** (người đi nghỉ về, hành vi lệch baseline).
  Mô hình luyện trên CERT sẽ không hề gặp tình huống đó → phải nêu rõ khi báo cáo.

**11 ngày lễ tự nhận được từ dữ liệu** (không tra lịch): 02/04/2010 · 31/05 · 05/07 · 06/09 · 25–26/11 ·
23–24/12 · 31/12 · 22/04/2011 · 17/05/2011 — khớp đúng lịch nghỉ liên bang Mỹ (Good Friday, Memorial Day,
Independence Day, Labor Day, Thanksgiving, Christmas, New Year). Ngày cuối là ngày dữ liệu kết thúc giữa
chừng.

Cuối tuần có lưu lượng bằng **4,8%** ngày thường — không phải 0, nên vẫn phải giữ trong lưới.

## Quyết định

Dựng **`panel_full.parquet`** — lưới đầy đủ **464.687** dòng, số 0 tường minh, kèm cờ `is_weekend`,
`is_holiday`, `vang_mat`, và nhãn `y_event` / `y_window`. Kiểm chứng: tổng sự kiện giữ nguyên
**32.770.222**, không mất dòng nào.

Từ bước 4 trở đi **dùng `panel_full.parquet`**, không dùng `panel.parquet`.

---

# 4 — W1 — Hành vi nền có học được không

**Câu hỏi.** Dữ liệu do script sinh có đủ biến thiên để lập baseline cá nhân không? Quá đều → mọi lệch nhỏ
thành "bất thường". Quá ngẫu nhiên → không có gì để học.

**Cách đo.** Trên user lành, chỉ ngày làm việc (**307.732** dòng). Với mỗi trong **11** đặc trưng đếm:
độ lệch chuẩn **trong-user** (trung vị qua các user), và **ICC** = phần phương sai đến từ *"user khác nhau"*
thay vì *"ngày khác nhau"*.

![phân rã phương sai](../dataset_selection/assets/weak_variance.png)

## Kết quả — tin tốt và tin xấu nằm cùng một chỗ

ICC trung vị **0,81**; **10** trong 11 đặc trưng có ICC > 0,5. Đọc thô thì đây là **tin tốt**: user thật sự
khác nhau, baseline cá nhân có cơ sở.

Nhưng nhìn cột bên cạnh thì đó lại là **tin xấu**:

| Đặc trưng | ICC | std trong-user (trung vị) | Số user có std = 0 |
|---|---:|---:|---:|
| `n_http` | 0,999 | **0,00** | **792** |
| `n_device_connect` | 0,949 | **0,00** | 735 |
| `n_file` | 0,806 | **0,00** | 735 |
| `n_logon_logon` | 0,757 | **0,00** | 501 |
| `n_email` | 0,952 | 1,01 | 0 |
| `n_domain` | 0,712 | 7,56 | 0 |

**6 trong 11** đặc trưng có std trong-user bằng 0 ở quá nửa số user. Cụ thể với `n_http`: **792/930** user
lành chỉ có **đúng một** giá trị duy nhất trong suốt mọi ngày làm việc.

```
AAE0190:  143, 143, 143, 143, 143, 143, 143, 143, 143, 143, 143, 143, ...
```

ICC cao **không phải vì user đa dạng**, mà vì **mỗi user là một hằng số khác nhau**. Phương sai trong-user
bằng 0 thì tỉ số nào cũng ra gần 1.

## Vì sao đây là điểm yếu chứ không phải may mắn

1. **z-score cá nhân chia cho 0** → vô nghĩa hoặc vô cùng.
2. **Bài toán bị làm dễ đi một cách giả tạo.** Nếu hành vi bình thường là hằng số thì phát hiện bất thường
   rút gọn thành phép so sánh `x ≠ hằng_số` — không cần mô hình. Người thật ngày nào cũng khác nhau.
3. **Kết quả không chuyển được.** Mọi chỉ số đo trên CERT sẽ lạc quan hơn thực tế đáng kể. Phải nói rõ điều
   này khi báo cáo, nếu không con số đẹp sẽ bị hiểu nhầm.

## Quyết định

- **Cấm z-score cá nhân** trên 6 đặc trưng có std trong-user = 0. Thay bằng **robust scaling** (median/IQR)
  hoặc đặc trưng nhị phân *"hôm nay khác hằng số cá nhân"*.
- Ghi hằng số hoá vào danh sách cạm bẫy của `CERT-R42.md`, và nêu rõ trong mọi báo cáo kết quả.

---

# 5 — W2 — Nhóm đồng cấp có giải thích được hành vi không?

**Đây là phép kiểm quan trọng nhất về mặt thiết kế:** `PLAN.md` §5 coi *"lệch so với nhóm đồng cấp"* là cơ
chế giảm FP chính. Nghi ngờ có cơ sở: phép thử 3 ở bước 2 đo được nó chỉ đạt 4,3%, **thấp hơn ngẫu nhiên**.

Câu hỏi cần tách bạch: nhóm đồng cấp vô dụng **thật**, hay chỉ vì bước 2 gộp theo toàn bộ 500 ngày?

![nhóm đồng cấp](../dataset_selection/assets/weak_peer_eta2.png)

## Kết quả phần 1 — nhóm giải thích hành vi rất mạnh

eta² (phần phương sai hành vi giải thích được bằng nhóm), trên 930 user lành:

| Đặc trưng | role | team | department | functional_unit |
|---|---:|---:|---:|---:|
| `n_http` | **0,999** | 0,768 | 0,780 | 0,327 |
| `n_email` | 0,998 | 0,762 | 0,776 | 0,342 |
| `email_bytes` | 0,998 | 0,762 | 0,775 | 0,342 |
| `n_logon_logoff` | 0,954 | 0,882 | 0,557 | 0,301 |
| `n_domain` | 0,900 | 0,791 | 0,808 | 0,458 |
| `n_device_connect` | 0,038 | 0,033 | 0,013 | 0,002 |

**32/44** ô đạt ≥ 0,05; chỉ **6** ô dưới 0,02. Giá trị lớn nhất **0,999** (`n_http` theo `role`).

Nghĩa là: **biết chức danh của một người là đoán được gần như chính xác họ truy cập bao nhiêu URL mỗi
ngày.** Đây lại là dấu hiệu simulator (thực tế không bao giờ chặt đến thế), nhưng nó bác bỏ giả thuyết
"nhóm đồng cấp vô dụng".

Ngoại lệ đáng chú ý: **`n_device_connect` và `n_file` gần như không phụ thuộc nhóm** (eta² ≈ 0,03). Đây
đúng là hai đặc trưng nhạy nhất với hành vi lấy cắp dữ liệu — nên với chúng, nhóm đồng cấp không giúp gì.

## Kết quả phần 2 — nhưng chỉ một mức dùng được

Phép so thực dụng ở mức `(user, ngày)`: chuẩn hoá theo nhóm rồi lấy top-k, k = **950**:

| Chuẩn hoá theo | precision@k |
|---|---:|
| **`role`** | **6,74%** |
| dân số | 1,26% |
| ngẫu nhiên | 0,29% |
| `functional_unit` | 0,11% |
| `team` | 0,11% |
| `department` | 0,00% |

- **`role` tốt gấp 23 lần ngẫu nhiên** và gấp 5 lần chuẩn hoá theo dân số → nhóm đồng cấp **sống**.
- **`team`, `department`, `functional_unit` tệ hơn cả ngẫu nhiên** → chuẩn hoá theo chúng làm *hỏng* tín
  hiệu. Lý do: nhóm to và trộn nhiều chức danh, nên phương sai trong nhóm lớn, chia cho nó thì nén mất
  chính phần lệch cần tìm.

Điều này cũng giải thích kết quả 4,3% ở bước 2: vừa gộp toàn thời gian, vừa dùng sai mức nhóm.

## Quyết định

**Giữ nhóm đặc trưng "lệch so với nhóm đồng cấp", nhưng chỉ ở mức `role`.** Loại `team`, `department`,
`functional_unit` khỏi thiết kế. Với `n_device_connect` / `n_file`, dùng baseline cá nhân thay vì nhóm.

---

# 6 — W5 — Cold start

**Câu hỏi.** Baseline cửa sổ trượt cần lịch sử. Insider nào tấn công quá sớm thì không có gì để so.

![cold start](../dataset_selection/assets/weak_history.png)

## Kết quả

Không có vấn đề cold-start nào cả:

| | Số ngày hoạt động trước khi tấn công |
|---|---:|
| Ít nhất | **111** |
| Trung vị | 192 |
| Nhiều nhất | 333 |

**0** insider có dưới 30 ngày lịch sử; **0** insider dưới 10 ngày. Cửa sổ baseline dài tới **115** ngày vẫn
phủ được 95% insider.

Đây là artifact nữa: **mọi cuộc tấn công đều xảy ra muộn** trong 17 tháng dữ liệu. Trong thực tế, nhân viên
mới vào là một nhóm rủi ro riêng và luôn thiếu baseline.

## Quyết định

**Không cần cơ chế cold-start.** Chọn cửa sổ baseline **30–60 ngày làm việc** — thoải mái so với mức tối
thiểu 111, và đủ ngắn để bắt kịp thay đổi hành vi hợp lệ. Ghi hạn chế "không có user mới" vào báo cáo.

---

# 7 — W3 — Rò rỉ persona

**Dạng rò rỉ nguy hiểm nhất, và chưa ai kiểm.** Đã biết một kênh rò rỉ ("rời tổ chức", `CERT-R42.md` §11) và
xử lý bằng thiết kế ba lớp A/B/C. Nhưng nếu simulator gán cho insider một "tính cách" khác **ngay từ đầu**
thì mô hình bắt được họ **mà không cần một hành vi tấn công nào**.

**Cách đo.** Với mỗi insider chỉ giữ các ngày **trước** `start`; user lành giữ toàn bộ. Đặc trưng dùng
**trung bình mỗi ngày làm việc** (không phải tổng) để độ dài lịch sử khác nhau không tự nó thành tín hiệu.
Huấn luyện bộ phân loại **có giám sát** — thứ mạnh hơn hẳn mô hình bất thường sẽ dùng ở bước 5 — đánh giá
chéo 5-fold, lấy điểm out-of-fold.

![rò rỉ persona](../dataset_selection/assets/weak_persona_leak.png)

## Kết quả — vượt xa ngưỡng báo động

| Mô hình | precision@70 | AUC |
|---|---:|---:|
| **gradient boosting** | **75,7%** | **0,901** |
| logistic regression | 32,9% | 0,696 |
| `psychometric` (biến ẩn) | 8,6% | 0,532 |
| *tỉ lệ nền* | *7,0%* | *0,500* |

**75,7%** so với ngưỡng cảnh báo 20% và tỉ lệ nền **7,0%** — **lift 10,8×**, chỉ dùng dữ liệu của những ngày
**trước khi** cuộc tấn công bắt đầu.

**Cả 13 đặc trưng** đều khác biệt có ý nghĩa thống kê (Mann–Whitney, hiệu chỉnh Benjamini–Hochberg). Mạnh
nhất:

| Đặc trưng | Insider | Người lành | AUC đơn biến |
|---|---:|---:|---:|
| `n_device_connect` | **1,35** | 0,56 | 0,783 |
| `n_file` | 1,83 | 1,31 | 0,755 |
| `n_logon_logoff` | 1,56 | 1,15 | 0,591 |

Insider cắm USB **gấp 2,4 lần** người thường và chép file ra nhiều hơn **40%** — *trước khi* họ làm gì sai.

**Điểm sáng duy nhất:** `psychometric` đạt **8,6%**, tức ngang tỉ lệ nền. Simulator **không** mã hoá "tính
cách bất mãn" vào bộ Big Five. Rò rỉ nằm ở **hành vi**, không ở biến ẩn.

## Giải thích công bằng cho cả hai phía

**Bênh dataset:** trong thực tế, người sắp trở thành nội gián *có thể* đã có dấu hiệu từ trước — đó chính là
tiền đề của UEBA. Việc mô hình bắt được họ sớm không hẳn sai.

**Nhưng vấn đề không nằm ở đó.** Vấn đề là cường độ: lift 10,8× từ hành vi nền, trong một dataset mà mọi
người khác đều là hằng số. Và cửa sổ `[start, end]` đánh dấu **sự kiện độc hại đầu tiên** — nên phần "chuẩn
bị" đã bị đẩy hết ra ngoài cửa sổ và trở thành "hành vi bình thường" của insider. Kết quả: **mô hình có thể
đạt điểm cao mà không định vị được tấn công xảy ra khi nào** — vô dụng với analyst, vì cảnh báo "người này
đáng ngờ" mà không kèm ngày nào thì không điều tra được.

## Quyết định

**Đổi đơn vị đánh giá chính từ mức user sang `(user, ngày)` với nhãn `y_event`.** Buộc mô hình chỉ ra
**ngày nào** bất thường, không chỉ **ai** bất thường. Recall mức thực thể vẫn báo cáo nhưng là chỉ số phụ.

Và ở mỗi báo cáo, đưa **75,7% làm baseline persona phải trừ đi**: một mô hình chỉ đạt xấp xỉ mức đó ở mức
user thì chưa chứng minh được gì.

---

# 8 — W7 — Cửa hậu nội dung

**Câu hỏi.** `keylog` đã giải sẵn kb3. Nhưng phép thử 1 ở bước 2 chỉ thử **ba chuỗi do mình nghĩ ra**. Còn
từ khoá nào khác cũng giải sẵn mà chưa ai nghĩ tới?

Ở đây làm phiên bản **vét cạn, tự động** — để dữ liệu tự khai thay vì đoán.

## W7a — tên miền (vét cạn, chính xác)

Quét toàn bộ 28,4 triệu dòng `http`. Insider ghé thăm **471** tên miền khác nhau; **12** trong đó có
precision > 80%. Chỉ **1** đạt cả precision > 80% **và** recall ≥ 20%:

| Tên miền | User ghé | Insider | Precision | Recall |
|---|---:|---:|---:|---:|
| **`wikileaks.org`** | 30 | **30** | **100,0%** | 42,9% |
| `www.refog.com` | 7 | 7 | 100,0% | 10,0% |

**`wikileaks.org` được truy cập bởi đúng 30 người, và cả 30 đều là insider kb1** — toàn bộ kb1, không sót
ai, không một FP. `www.refog.com` là hãng bán phần mềm giám sát, thuộc kb3.

⚠️ **Đây là đính chính cho bước 2.** Phép thử 1 báo `wikileaks` precision 29,4% (102 user) và kết luận
"kb1 không suy biến". Nhưng phép thử đó quét chuỗi trên **hợp của `url` và `content`**. Tách riêng:

| Kênh | User | Insider | Precision |
|---|---:|---:|---:|
| `url` (hoặc `domain`) | 30 | 30 | **100,0%** |
| `url` ∪ `content` | 102 | 30 | 29,4% |

72 user lành kia dính chỉ vì chữ "wikileaks" xuất hiện trong **nội dung trang** họ đọc. **Kênh URL một mình
giải sạch kb1.**

## W7b — token nội dung (ứng viên → xác minh)

Sinh ứng viên bằng log-odds giữa nội dung ngày tấn công và ngày thường, rồi **xác minh chính xác** trên toàn
bộ `email` và `http_content`:

| Token | User | Insider | Precision | Recall |
|---|---:|---:|---:|---:|
| **`sabatoge`** | 29 | 29 | **100,0%** | 41,4% |
| **`isreal`** | 27 | 27 | **100,0%** | 38,6% |
| `keylog` | 10 | 10 | 100,0% | 14,3% |
| `sleeplessness` | 93 | 13 | 14,0% | 18,6% |
| `covert` | 792 | 60 | 7,6% | 85,7% |
| `apologize` | 956 | 63 | 6,6% | 90,0% |

**`sabatoge` và `isreal` là hai từ viết sai chính tả** (*sabotage*, *Israel*) nằm trong email của insider.
Không ai đoán ra được — chỉ phép quét vét cạn mới lộ. Chúng bắt đúng 29 và 27 insider với **0 FP**.

Đối lập: `covert` và `apologize` có recall rất cao (85,7% / 90,0%) nhưng precision ~7% = tỉ lệ nền → vô
dụng. Đây là minh hoạ tốt cho việc **recall cao một mình không có nghĩa gì**.

## Quyết định

**Danh sách cấm** (không đặc trưng nào của mô hình được chạm vào):

| Loại | Giá trị |
|---|---|
| Tên miền / URL | `wikileaks.org` · `www.refog.com` |
| Token nội dung | `keylog` · `sabatoge` · `isreal` |

Và mở rộng phạm vi cấm: **cấm cả kênh URL/domain**, không chỉ `content` như quyết định cũ. Nếu muốn dùng
kênh nội dung, chỉ được ở một **ablation riêng**, báo cáo tách bạch.

---

# 9 — W8 — Chọn bản đối chứng

Số insider của r5.x/r6.x trước đây được ghi theo **nguồn thứ cấp, chưa tự đo** — vi phạm nguyên tắc "mọi
claim phải có số liệu tự đo". Hoá ra không cần tải thêm gì: `answers.tar.bz2` (**1,25 MB**, đã tải cùng
r4.2) chứa nhãn của **mọi bản phát hành**, kèm `scenarios.txt` là mô tả chính thức 5 kịch bản.

| Bản | User | Insider | kb1 | kb2 | kb3 | kb4 | kb5 | Tỉ lệ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| r4.1 | 1.000 | 3 | 1 | 1 | 1 | — | — | 0,3% |
| **r4.2** ← đang dùng | 1.000 | **70** | 30 | 30 | 10 | — | — | **7,0%** |
| r5.1 | 2.000 | 4 | 1 | 1 | 1 | 1 | — | 0,2% |
| **r5.2** | 2.000 | **99** | 29 | 30 | 10 | **30** | — | **4,95%** |
| r6.1 | 4.000 | **5** | 1 | 1 | 1 | 1 | 1 | 0,125% |
| r6.2 | 4.000 | **5** | 1 | 1 | 1 | 1 | 1 | 0,125% |

## Quyết định

**Bước 8 đối chứng bằng r5.2, không phải r6.** r5.2 gấp đôi quy mô (không phải gấp bốn), giữ mật độ nhãn
gần bằng r4.2 (**99** insider), và **thêm được kịch bản 4 với 30 mẫu**. r6 chỉ có **5** insider trên 4.000
user — bắt trúng thêm một người là recall nhảy 20 điểm phần trăm, không đánh giá được gì.

Điều này **sửa lập luận sai** trong `CERT-R42.md` §1 (viết rằng r5.2 quá thưa).

---

# 10 — Kết toán lại mức suy biến

Ghép W7a và W7b lại, mức suy biến của CERT r4.2 **cao hơn bước 2 kết luận**:

| Kịch bản | Luật chuỗi một dòng | TP | FP | Kết quả |
|---|---|---:|---:|---|
| kb1 (30) | `domain == wikileaks.org` | 30/30 | **0** | **giải sẵn** |
| kb2 (30) | *không tìm ra luật nào* | — | — | **còn nguyên** |
| kb3 (10) | `keylog` hoặc `refog.com` | 10/10 | **0** | **giải sẵn** |

→ **40/70 = 57,1%** insider giải được bằng luật chuỗi, **không phải 14,3%**.

## Vì sao vẫn đi tiếp

Con số 57,1% chỉ đúng khi **được phép đọc kênh nội dung/URL**. Thiết kế đã cấm kênh đó từ đầu (quyết định
2026-07-30 về `keylog`, nay mở rộng ở §8). Bài toán thật là *"tìm 70 insider bằng hành vi, không nhìn nội
dung"* — và baseline hành vi tốt nhất vẫn chỉ đạt precision@70 **12,9%** (phép thử 3, `CERT-R42.md` §10).

Điều thay đổi không phải kết luận, mà là **mức độ nghiêm ngặt khi báo cáo**: phải nêu rõ mô hình không dùng
kênh nào. Nếu không, người đọc kỹ sẽ tự tìm ra `wikileaks.org` và mọi kết quả mất giá trị.

---

# 11 — Sáu thay đổi thiết kế bắt buộc

| # | Thay đổi | Vì |
|---|---|---|
| **1** | **Đơn vị đánh giá chính: `(user, ngày)` + nhãn `y_event`**, không phải mức user | W3: đạt 75,7% precision@70 mức user mà không cần hành vi tấn công nào |
| **2** | **Nhóm đồng cấp chỉ dùng `role`** | W2: `team`/`department`/`functional_unit` cho precision thấp hơn ngẫu nhiên |
| **3** | **Cấm z-score cá nhân** trên 6 đặc trưng std = 0 → robust scaling | W1: 792 user có `n_http` hằng số → chia cho 0 |
| **4** | **Danh sách cấm mở rộng**, cấm cả kênh URL/domain | W7: `wikileaks.org`, `refog.com`, `keylog`, `sabatoge`, `isreal` |
| **5** | **Cửa sổ baseline 30–60 ngày**, không cần cơ chế cold-start | W5: mọi insider có ít nhất 111 ngày lịch sử |
| **6** | **Dùng `panel_full.parquet`** thay `panel.parquet` | W6: trung bình trượt trên bảng thưa sai lệch có hệ thống |

## Ba giới hạn phải nêu trong mọi báo cáo

1. **Hành vi nền tất định** — 792/930 user có `n_http` hằng số. Kết quả trên CERT lạc quan hơn thực tế.
2. **Rò rỉ persona 75,7%** — mọi chỉ số mức user phải so với mốc này, không so với 7,0%.
3. **Không ai nghỉ phép** — nguồn FP lớn nhất của UEBA thật hoàn toàn vắng mặt ở đây.

---

# 12 — Phụ lục tái lập

```bash
cd /e/VIN_SOC/Tasks/phase2-ueba/dataset_selection

# 1. Bay phep kiem W1-W7 (~25 phut; W7 quet 28,4 trieu dong http)
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=tf-gpu weakness_probe.ipynb

# 2. W8 — ho r1..r6.2, doc tu answers/insiders.csv (~5 giay)
python probe_release_family.py

# 3. Doi chieu tung con so trong tai lieu nay voi JSON
python check_doc.py
```

| Đầu ra | Nội dung |
|---|---|
| `weakness_summary.json` | **nguồn duy nhất** của mọi số trong tài liệu này (khoá `W1`…`W8`) |
| `panel_full.parquet` | 464.687 dòng `(user, ngày)` — lưới đầy đủ, dùng từ bước 4 |
| `assets/weak_*.png` | 6 hình nhúng ở trên |

Môi trường đã chạy: python 3.10.19 · pandas 2.1.0 · numpy 1.26.4 · scikit-learn 1.6.1.
