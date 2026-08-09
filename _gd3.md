### 6.10 — GĐ3: kết quả **ngoài mẫu**, và một kết luận đổi

> ⚠️ Nền là `copula` **OOF** — cùng fold, cùng ô. Bảng in-sample chỉ dùng đo khoảng cách, **không** được chấm guardrail (§7 mục 15).

| user-OOF 5 fold, `k` = 1.230 | `p@k` | onset | incident | macro | top-5 user | lift `role` | guardrail |
|---|---|---|---|---|---|---|---|
| `copula` *(nền)* | **24,72%** | **9/42** | 42/42 | 68,31% | 9,43% | 1,19 | — *(là nền)* |
| `VAE` 5 hạt giống | **27,72%** | **5/42** | 42/42 | 68,58% | 14,80% | 5,55 | ❌ trượt **onset, top5, lift_role** |
| **`F1` = ensemble** | **24,88%** | **9/42** | 42/42 | 66,34% | 12,36% | 4,88 | ❌ trượt **top5, lift_role** |

**Ngưỡng tuyệt đối:** top-5 user ≤ **12,00%** · lift `role` ≤ **2,00** · onset ≥ **8/42** · incident ≥ **41/42** · macro ≥ **65,00%**.

#### Ba điều đo được

**1. Ensemble TỔNG QUÁT — kịch bản xấu nhất đã không xảy ra.** Khoảng cách in-sample ↔ OOF chỉ **+0,65** điểm với `copula` và **+0,98** điểm với `F1` (25,85% → 24,88%). Không có sụp đổ. Câu hỏi trung tâm của GĐ3 được trả lời: con số cũ **không** phải sản phẩm của việc mô hình nhớ dữ liệu.

**2. Nhưng ensemble không mua được gì.** `F1` hơn `copula` đúng **+0,16** điểm `p@k` và onset **bằng nhau** (9/42 so với 9/42). Yếu hơn cả mức in-sample vốn đã có CI chứa 0. ⇒ **Kết quả âm nay được xác nhận ngoài mẫu.**

**3. 🔴 Và nó TRƯỢT 2/7 guardrail — cả hai đều về TẬP TRUNG cảnh báo.** `F1` dồn **12,36%** cảnh báo vào 5 user *(trần 12,00%)* và lift `role` **4.88** *(trần 2,00)* — trong khi `copula` ở **9,43%** và **1.19**. Nguồn nhìn rõ: `VAE` một mình còn tệ hơn (14,80% và 5.55), và mất **4/42** ngày khởi phát. **Gộp `VAE` vào không làm tăng phát hiện — nó kéo persona `role` vào.**

#### Phản chứng ① — tín hiệu là thật

Xáo ngày trong từng user, 200 lần: precision thật **24,88%** → xáo **5,36%**. ⇒ **78,44%** tín hiệu **không** giải thích được bằng persona. Đây là con số mạnh nhất của bước 7, và nay nó đứng trên điểm **ngoài mẫu**.

#### Bảng quyết định §1.1 rơi vào dòng nào

Đăng ký định nghĩa *"sụp"* = **trượt ≥ 1 trong 7 guardrail trên số OOF**. `copula` qua sạch cả năm ngưỡng tuyệt đối; `VAE` trượt 3; `F1` trượt 2.

> ⇒ **Dòng 1: *"copula ổn · VAE và F1 sụp ⇒ vấn đề ở VAE"*.** Hệ quả đã đăng ký trước: **bỏ nhánh `copula + vae + X`**. Nhánh ba mô hình của GĐ5 **chết** — không phải vì số xấu, mà vì một quy tắc viết ra **trước khi** thấy số.

⚠️ Dòng 3 *("F1 ≈ copula, không hơn"）* **cũng** mô tả đúng bức tranh `p@k`. Hai dòng không loại trừ nhau như bảng đã viết — đó là một khiếm khuyết của chính đăng ký, ghi nhận ở §7 mục 27. Dòng 1 là dòng **mang hệ quả** và điều kiện của nó được thoả **đúng nguyên văn**, nên nó được áp dụng.

★ **`copula + X1` vẫn là ứng viên chính** — nó đã được khoá ở §1.2 **trước** và **không phụ thuộc** kết quả này. Đó chính là lý do quy tắc đó tồn tại: nếu để GĐ3 chọn ứng viên chính thì ta vừa đưa label-dependence vào thiết kế.
