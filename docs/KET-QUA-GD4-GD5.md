# Kết quả GĐ4 + GĐ5 — output và đánh giá

> ⚠️ **Tệp này được SINH tự động** từ `models/ket_qua/ensemble.json` + ba tệp đăng ký, bằng `python models/bao_cao_gd45.py`. Không con số nào gõ tay. Sửa tay sẽ bị ghi đè.

> Đăng ký: `p8` `69c047065dd8…` → `p8b` `0e4986dedd60…` → `p8c` `5ae9859ac4f4…` → `p8d` `ab09cbb1721b…` · chuỗi băm nguyên vẹn: **True**


---


## GĐ4 — sàng đối tác, **không nhìn nhãn**


**Vùng thời gian** *(cắt theo phân vị 0,40 / 0,70 / 0,78 của trục ngày)*


```
FIT-sớm   ≤ 2010-09-14   ─┐ hai nửa cho tầng 4C
FIT-muộn  ≤ 2011-01-15   ─┘
HISTORY   ≤ 2011-02-14    11.273 ô  (nằm NGOÀI cả hai vùng fit)
PROBE     ≥ 2011-02-15    33.341 ô
```


### Output


```
hạt giống : copula/goc/ca_nhan/khoi_phat/c1
            (nguồn: dang_ky_p8d.json)
qua cổng ①: 27/56   loại vì CẤU TRÚC: 8
X1 = hbos/rank/day_du/khoi_phat/c1
X2 = knn/rank/day_du/khoi_phat/c1
fit thật: 218 lần gọi · 120 lát fit mới · 98 dùng lại
          ⇒ 192 lời gọi .fit(), tiết kiệm 170
```


| kết cục | số ứng viên | nghĩa |
|---|---:|---|
| ✅ **qua cổng** | **27** | hợp lệ + ổn định |
| ✗ trượt **4A** | 18 | suy biến, NaN, hoặc **dồn cảnh báo** |
| ✗ trượt **4B** | 3 | không ổn định qua bootstrap |
| ✗ trượt **4C** | 0 | không ổn định qua thời gian |
| ⊘ **loại vì CẤU TRÚC** | 8 | `lof` transductive — không chấm được tập ngoài fit |


Trong 27 ứng viên qua cổng: `khoi_phat` **22** · `tho` 5  |  `rank` 16 · `goc` 11  |  `day_du` 14 · `ca_nhan` 13


### 🔴 Hạt giống đã đăng ký **trượt cổng**


`copula/goc/ca_nhan/tho/c1` — **cấu hình sản xuất chốt ở bước 6** — trượt tầng 4A ở **đúng một mục**:


| | giá trị | ngưỡng | |
|---|---:|---:|---|
| `tai_lap` | True | — | ✅ |
| `co_nan` | False | — | ✅ |
| `ty_le_phan_biet` | 0,2738 | ≥ 0,01 | ✅ |
| **`top5_ty_le`** | **0,2800** | ≤ 0,2500 | ❌ |


**Ngưỡng không sai hiệu chuẩn** — đã kiểm trên 48 ứng viên chạy được: trung vị **0,2055**, **30/48** qua. Cấu hình đã chốt xếp thứ **34/48** từ thấp lên.


| `bien_doi_diem` | trung vị `top5` | qua ngưỡng |
|---|---:|---:|
| **`khoi_phat`** | 0,1418 | 24/24 |
| `tho` | 0,3400 | 6/24 |


⇒ `dang_ky_p8d.json` đổi hạt giống sang `copula/goc/ca_nhan/khoi_phat/c1` *(bien_doi_diem: tho → khoi_phat (4 truc con lai giu nguyen))*, băm **trước** khi chạy lại.


### Shortlist


| | `candidate_id` | họ | `ρ` bootstrap | Jaccard t.gian | `top5` |
|---|---|---|---:|---:|---:|
| **X1** *(chính)* | `hbos/rank/day_du/khoi_phat/c1` | `cdf` | 0,9859 | 0,7477 | 0,2042 |
| `X2` *(sensitivity)* | `knn/rank/day_du/khoi_phat/c1` | `khoang_cach` | 0,9499 | 0,6322 | 0,1021 |


---


## GĐ5 — thử chéo **có nhãn**, chấm bằng OOF


> Ứng viên chính khoá ở §1.2 **trước** mọi kết quả. Nền `copula_OOF`, **5 fold**, cùng ô. Giao thức đổi sang OOF theo `dang_ky_p8c` *(hash `5ae9859ac4f4…`)*, băm trước khi GĐ4 chạy.


### Output


| user-OOF 5 fold. `k` = 1.230 | `p@k` | onset | incident | macro | top-5 | lift `role` |
|---|---:|---:|---:|---:|---:|---:|
| `copula` *(nền)* | **24,72%** | 9/42 | 42/42 | 68,31% | 9,43% | 1,19 |
| `X1` một mình | **4,39%** | 3/42 | 27/42 | 38,10% | 16,91% | 1,24 |
| **`copula + X1`** | **10,65%** | 11/42 | 40/42 | 49,44% | 10,65% | 1,18 |

```
>>> ĐẠT 7 GUARDRAIL: False   trượt: p@k, incident, macro, kb2, kb3
paired bootstrap: -14,065 điểm   CI95 [-19,107 .. -8,156]
có bằng chứng cải thiện: False
```


### Ablation *(OOF, cùng giao thức — `eligible_for_promotion: false`)*


| `copula` + … | `p@k` | onset | lift | phép thêm | Δ so với dòng trên |
|---|---:|---:|---:|---|---|
| goc/ca_nhan/tho | 24,72% | 9/42 | 1,19 | moc | — |
| → rank | 25,45% | 9/42 | 1,21 | doi ma tran | `p@k` +0,73 · onset +0 |
| → + day_du | 24,07% | 8/42 | 1,13 | doi nhanh dac trung | `p@k` -1,38 · onset -1 |
| → + khoi_phat | 23,82% | 10/42 | 1,17 | doi bien doi diem | `p@k` -0,24 · onset +2 |


Nhánh đã loại: `copula+vae+X1` — theo `dang_ky_p8c` mục 1.


### Khoảng cách in-sample ↔ OOF *(chẩn đoán)*


| | Δ `p@k` | Δ onset |
|---|---:|---:|
| `copula` | +0,65 điểm | +0 |
| `X1` | +0,16 điểm | +2 |
| `copula+X1` | +0,33 điểm | +0 |


---


## Đánh giá


**1. Kết quả rõ ràng, không mập mờ.** `copula + X1` cho `p@k` **10,65%** so với `copula` **24,72%**, và CI95 của chênh lệch **[-19,107 … -8,156]** nằm **trọn dưới 0**. Khác hẳn kết quả của nhánh chính *(CI chứa 0 — "không có bằng chứng cải thiện")*: đây là **bằng chứng mạnh về một sự suy giảm**. Không cần diễn giải thêm.


**2. Nguyên nhân nhìn thấy được.** `X1` một mình chỉ đạt **4,39%** — khoảng **1/6** `copula` — và incident **27/42**. Nó là một mô hình **yếu**, và gộp một mô hình yếu vào bằng trung bình phân vị thì kéo tụt cả bộ.


**3. 🔴 Và cổng ① KHÔNG THỂ bắt được điều đó — đây là lỗ hổng cấu trúc.** `X1` qua cổng với `ρ` bootstrap **0,9859** và Jaccard thời gian **0,7477**: **rất ổn định**. Cổng ① đo *hợp lệ* và *ổn định*, không đo *mạnh* — vì đo mạnh cần **nhãn**, mà GĐ4 theo thiết kế bị cấm nhìn nhãn, và lệnh cấm đó **đúng**.


> **"Khác `copula` nhất" và "tệ nhất" thường là cùng một hướng.** Một mô hình càng ít bắt được tín hiệu thật thì điểm của nó càng ít tương quan với một mô hình tốt. Phép tìm kiếm đa dạng không-nhãn vì thế **có thiên lệch có hệ thống về phía mô hình yếu**.


⚠️ `ENSEMBLE-PLAN` §7 **mục 1** đã cảnh báo đúng điều này từ 2026-08-06 và dẫn đúng `hbos` làm ví dụ. Bản sửa khi đó là **thêm cổng ①**. Nó chỉ đổi *"chọn mô hình hỏng"* thành *"chọn mô hình yếu nhưng ổn định"*.


**4. Dòng `→ rank`: `+0,73` điểm — 🔴 KHÔNG phải một cải thiện.** Đây từng được đọc là *"tia sáng duy nhất"*. Phép đo ngày 2026-08-12 bác cách đọc đó: `copula/rank` và `copula/goc` là **gần như cùng một mô hình** *(Spearman 0,9946–0,9991, trùng top-`k` 97,8–100%)*, vì copula Gauss = điểm chuẩn tắc `Φ⁻¹` của **thứ hạng biên** — nó **đã là** một phép đổi thứ hạng, nên `rank(rank(x)) = rank(x)`. Chênh đó ở `k`=1.230 tương đương **≈9 ô**, đúng quy mô nhiễu của **quy ước đồng hạng**. ⇒ Bảng ablation **không** còn dòng nào dương. Chi tiết: `ENSEMBLE-PLAN.md` §7 mục 39 và `DINH-BANG-VA-GOP.md`.


---


## Cần bạn quyết


**A. Đóng P8 và sang P9?** Đăng ký ghi sẵn: *"GIU copula don + top-N/ngay, dong P8 voi ket luan am, sang P9. KHONG mo them mo hinh vo han."* — điều kiện kích hoạt đã thoả. Đây là **mặc định**; không quyết gì thì nó tự áp dụng.


**B. Hai thứ chặn P9, phải xử trước khi mở locked test:**


1. `test_p6_tuong_lai[g2]` flake **1/3** ở chế độ chạy toàn bộ *(hôm nay xanh nhiều lượt liên tiếp — chưa đủ để coi là hết)*
2. **Cổng ① chưa tái lập được giữa hai tiến trình** — hai lượt GĐ4 khác nhau **2/56**. `X1`/`X2` giống hệt nên kết quả chọn không đổi, nhưng chưa xác định nguyên nhân


**C. Phát hiện phải báo mentor, độc lập với A và B:** cấu hình sản xuất chốt ở bước 6 **trượt cổng ổn định không-nhãn** của chính dự án. Đổi hạt giống làm GĐ4 chạy được; nó **không xoá** phát hiện.


**D. Câu hỏi phương pháp còn mở:** với ràng buộc *không được dùng nhãn để chọn*, có cách nào sàng được **chất lượng** chứ không chỉ **độ khác biệt**? Chưa có câu trả lời, và tôi không muốn tự chế ra một cách rồi tự tin vào nó.

