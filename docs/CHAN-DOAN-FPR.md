# Chẩn đoán: FP đến từ đâu, và giảm FPR bằng cách nào

> **Sinh tự động bởi `models/bao_cao_chan_doan_fpr.py`. Không con số nào gõ tay.**
> Nguồn: `models/ket_qua/chan_doan_fpr.json` — chạy trên **development** *(144.416 ô · 584 user · 410 ngày · 42 cột)* với điểm **OOF** đã có.

> ⚠️ **Thuần chẩn đoán.** Không chọn cấu hình nào, không đặt ngưỡng mới, không đụng tập test. Locked test đã mở đúng một lần ở P9 và không được mở lại.

---

## §0 — Câu hỏi

Yêu cầu là **giảm FPR**. Trước khi xây gì, phải trả lời bốn câu:

| | câu hỏi | trả lời ở |
|---|---|---|
| 1 | *"Giảm FPR"* nghĩa là gì dưới chính sách top-N/ngày? | §1 |
| 2 | Điểm có bị lệch theo **số chiều sống** của từng user không? | §2 |
| 3 | FP có phải là *"bất thường toàn cục, bình thường với chính user"*? | §3 |
| 4 | Cấu trúc phụ thuộc riêng của user có gây ra FP không? | §4 |

---

## §1 — 🔴 Phát hiện lớn nhất: ngân sách, không phải mô hình

Dưới top-N/ngày, **số alert là hằng số theo cấu tạo**. Hệ quả:

- **FPR cổ điển** `FP / tổng âm` chỉ chạy trong một dải rất hẹp ⇒ **không phải trục điều khiển được**.
- **Tăng precision ở cùng `N`** chỉ đổi FP lấy TP **1:1** ⇒ **tải analyst không đổi**.
- Cách **duy nhất** giảm *số* FP thật sự là **giảm `N`** — và giá phải trả là TP/onset.

Đường cong, chính sách `A = max(copula, vae)`, OOF:

| `N` | alert | TP | FP | precision | FPR cổ điển | incident | onset | FP thêm / TP thêm |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 410 | 120 | 290 | 29,27% | 0,202% | 39/42 | 25/42 | — |
| **2** | 820 | 218 | 602 | 26,59% | 0,419% | **42/42** | **35/42** | 3,2 |
| 3 | 1.229 | 285 | 944 | 23,19% | 0,656% | 42/42 | 35/42 | 5,1 |
| 4 | 1.636 | 333 | 1.303 | 20,35% | 0,906% | 42/42 | 36/42 | 7,5 |
| 5 | 2.043 | 373 | 1.670 | 18,26% | 1,161% | 42/42 | 37/42 | 9,2 |

### ★ `N` = 2 **chi phối** `N` = 3

Đi từ `N` = 3 xuống `N` = 2:

| | `N` = 3 | `N` = 2 | |
|---|---:|---:|---|
| **FP** | 944 | 602 | 🔴 **giảm 342 — 36,2%** |
| precision | 23,19% | 26,59% | **+3,40 điểm** |
| **incident recall** | 42/42 | 42/42 | ✅ **không đổi** |
| **onset** | 35/42 | 35/42 | ✅ **không đổi** |
| TP | 285 | 218 | −67 |

**Cắt 36,2% cảnh báo giả mà không mất một incident nào và không mất một onset nào.** TP mất đi đều là **ngày lặp lại** của incident đã bắt — incident recall và onset không suy giảm một đơn vị nào.

⚠️ Đặt cạnh công sức đã bỏ ra: toàn bộ tầng ensemble — tám mô hình, ba lần mở rộng họ mô hình, một phép gộp `max` — mua được **+4,31 điểm** precision trên development. Việc **siết ngân sách một bậc** mua được **+3,40 điểm** *(cùng thước)* **và** giảm tuyệt đối **342 cảnh báo giả**, thứ mà ensemble không làm được vì nó không đụng tới số alert.

🔴 **Nhưng đây không phải kết quả miễn phí — nó là một quyết định vận hành.** Nó nói rằng ngân sách hiện tại đang **mua những ngày lặp lại của incident đã bắt** với giá 5,1 FP cho mỗi TP. Việc đó có đáng hay không là câu hỏi cho SOC, không phải cho mô hình. Điều đo được là: **incident và onset đã bão hoà trước khi chạm ngân sách hiện tại**.

⚠️ **Giới hạn.** Đường cong này đo trên **development**, `k` và ngân sách của test khác *(top-2/ngày)*. Nó **không** phải một khuyến nghị đã xác nhận ngoài mẫu — nó là một quan sát mạnh cần đăng ký và kiểm lại đúng giao thức.

---

## §2 — Lỗi hiệu chuẩn: điểm là hàm của **số chiều sống**

Một user điển hình chỉ có **28/42** cột thực sự biến thiên — số còn lại là hằng số, vì họ không bao giờ đụng tới kênh đó *(file, USB…)*. Nhưng `copula` tính Mahalanobis trên **đủ** số cột cho mọi người.

| số cột sống `k` | số ô | điểm thô trung vị |
|---:|---:|---:|
| 23 | 7.766 | 14,4 |
| 24 | 16.208 | 11,8 |
| 26 | 18.670 | 16,6 |
| 27 | 25.056 | 15,9 |
| 28 | 5.349 | 23,6 |
| 29 | 4.331 | 21,8 |
| 30 | 7.620 | 26,6 |
| 31 | 4.144 | 32,1 |
| 32 | 7.061 | 30,2 |
| 33 | 5.031 | 37,5 |
| 34 | 3.944 | 58,2 |
| 35 | 3.596 | 44,5 |
| 36 | 6.107 | 54,9 |
| 37 | 1.782 | 63,7 |
| 38 | 7.140 | 63,4 |
| 39 | 6.319 | 64,8 |
| 40 | 959 | 69,7 |
| 41 | 2.705 | 67,7 |
| 42 | 10.321 | 71,7 |

```
rho(k, điểm thô trung vị) = +0,9842    p = 3,2e-14
```

**Alert có `k` trung vị = 39, trong khi dân số là 28.** Chính sách đang chọn hệ thống những user hành vi đa dạng.

Và `thu_hang_giua` chuyển sang phân vị **toàn cục** nên **bảo toàn thứ tự** — bước đó không sửa được lệch này.

> Mahalanobis tính trên **đủ** cột, nhưng một user điển hình chỉ có một phần số cột thực sự biến thiên. User nhiều chiều sống được điểm cao hơn **một cách hệ thống**, bất kể có bất thường hay không. Đây là **lỗi hiệu chuẩn**, không phải phát hiện về hành vi.

🔴 ⚠️ **`điểm thô` ở §2 tính IN-SAMPLE** *(fit toàn dev rồi chấm chính nó)* — chỉ dùng để đo **hình dạng** của quan hệ `k ↔ điểm`. **Không** được dùng để so precision với bất kỳ cấu hình OOF nào; độ lạc quan in-sample đo được của `copula` là **+0,65 điểm**.

---

## §3 — Bác bỏ: FP **không** phải *"bình thường với chính user"*

Nếu tín hiệu bị mờ vì gộp toàn dân số, thì FP phải là ô **cao toàn cục nhưng bình thường so với chính user đó**. Đo phân vị của điểm **trong chính lịch sử của user**:

| nhóm | trung vị phân vị trong-user |
|---|---:|
| TP | 0,9646 |
| FP | **0,9766** |

**FP còn cực đoan hơn TP** so với chính lịch sử của họ; chỉ 2,2% số FP nằm dưới phân vị 0,50.

Thêm điều kiện *"alert phải nằm trong top-`q` của chính user"*:

| `q` | alert còn | TP còn | precision | TP mất |
|---:|---:|---:|---:|---:|
| 0,80 | 1.119 | 273 | 24,40% | 12 |
| 0,90 | 973 | 236 | 24,25% | 49 |
| 0,95 | 788 | 175 | 22,21% | 110 |
| 0,98 | 533 | 95 | 17,82% | 190 |

*(nền: precision hiện tại 23,19%)*

> **Bác bỏ phiên bản đơn giản của giả thuyết.** FP còn **cực đoan hơn TP** so với chính lịch sử của họ. Lý do: tầng feature **đã** cá nhân hoá từng cột, nên lấy phân vị trong-user của một điểm vốn đã cá nhân là một phép gần đơn điệu lặp lại — nó **không thêm thông tin**.

---

## §4 — Cấu trúc phụ thuộc riêng: một bài học về **nhiễu**

Giả thuyết: tầng feature đã cá nhân hoá từng **cột**, nhưng `copula` học **một** ma trận phụ thuộc trên toàn dân số — nên cấu trúc riêng của từng user bị lấy trung bình và tín hiệu mờ đi. Đo trên user **lành** *(mọi alert của họ đều là FP)*:

```
rho(lệch cấu trúc, FP/100 ngày)   = -0,7215   p = 1,4e-84
```

Ngược chiều giả thuyết — nhưng **đừng dừng ở đây**:

```
rho(lệch cấu trúc, SỐ CỘT SỐNG)   = -0,9849
rho(SỐ CỘT SỐNG, FP/100 ngày)     = +0,7450   p = 5,7e-93
```

Đại lượng *"lệch cấu trúc phụ thuộc"* tương quan **gần như hoàn toàn** với số cột sống — nó đo **mức độ suy biến**, không đo cấu trúc. User đều đặn có nhiều cột hằng số, ít cặp tương quan hợp lệ, nên *"lệch"* cao; và họ đều đặn nên không bao giờ điểm cao.

Kiểm soát bằng cách chỉ so **trong nhóm cùng số cột sống**:

| `k` cột sống | n user | rho(lệch, FP/100 ngày) | `p` |
|---:|---:|---:|---:|
| 26 | 73 | +0,2013 | 0,088 |
| 27 | 96 | +0,3183 | 0,002 |
| 30 | 29 | +0,5285 | 0,003 |
| 32 | 27 | -0,1112 | 0,581 |
| 42 | 30 | +0,2450 | 0,192 |

**Dấu đổi ngược sang dương.** Đây là **nghịch lý Simpson**.

> **Kết luận đúng:** cơ chế **có thật** nhưng **yếu và không nhất quán**. Yếu tố mạnh hơn nhiều là **số cột sống** — và đó chính là §2.

---

## §5 — Thứ tự ưu tiên đề nghị

Xếp theo **bằng chứng trên mỗi ngày công**, không theo ai đề xuất:

| | việc | bằng chứng | chi phí |
|---|---|---|---|
| **①** | Đăng ký rồi đo lại **đường cong ngân sách** đúng giao thức | 🔴 mạnh nhất — cắt 36,2% FP, incident và onset **không đổi** | 1 ngày |
| **②** | **Hiệu chuẩn theo số chiều sống**, đo bằng OOF | mạnh — `rho` = +0,984 | 1 ngày |
| **③** | Chốt split **dev-A / dev-B** theo user | điều kiện để ① và ② có nghĩa hơn *"một lần fit hợp với dev"* | nửa ngày |
| **④** | Mô hình **per-user** ở tầng mô hình | yếu và không nhất quán *(§4)*; và là lần **thứ tư** mở rộng họ mô hình sau ba lần âm | ≥1 tuần |

★ **① và ② đều là *"đánh giá user so với chính họ ở tầng mô hình"*** — đúng hướng đã nêu — nhưng qua đường có bằng chứng mạnh hơn và rẻ hơn nhiều so với ④.

---

## §6 — Ràng buộc phải giữ

1. **Đăng ký trước khi đo.** Cả ① lẫn ② đều là *chọn một tham số*; nhìn số rồi mới chọn là đúng lỗi dự án đã ghi nhiều lần.
2. **Không dùng in-sample làm nền.** §2 đã đánh dấu con số của nó là in-sample; độ lạc quan đo được của `copula` là **+0,65 điểm**.
3. **Locked test đã dùng.** Mọi kết quả mới là **development-only** cho tới khi có dữ liệu mới. Split dev-A/dev-B *(việc ③)* là mức kỷ luật cao nhất còn khả thi.
4. **Không sàng bằng tín hiệu không nhãn rồi tin ngay** — dự án đã sai đúng kiểu đó **ba lần**.

*Nguồn: `chan_doan_fpr.json`.*
