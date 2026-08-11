# MODEL-PLAN — Tầng mô hình (bước 6, P7 → P11)

> **Trạng thái:** P7a · P7b · P7c **XONG** · **§6 phép kiểm phản chứng XONG** ·
> **vòng soát rò rỉ dữ liệu XONG** (§7 mục 21–26, §8) · **P8 GĐ3 XONG** (§6.11) · GĐ4–GĐ5 chưa chạy.
> Cập nhật **2026-08-07**.
>
> ⚠️ 🔴 **§5.1 — cấu hình đã chốt TRƯỢT cổng ổn định không-nhãn của chính dự án** (§6.12,
> P8 GĐ4): `top5_ty_le` **0,2800** so với trần **0,25**. Ngưỡng đã kiểm là không sai hiệu
> chuẩn (30/48 ứng viên qua, trung vị 0,2055). Đây **không** phải bằng chứng §5.1 chọn sai
> — khác trục, khác cổng, khác `k` — nhưng nó **phải được báo cáo**.
>
> ⚠️ 🔴 **§6.8 đã bị bác một phần** — xem **§6.11** trước khi trích bất kỳ con số ensemble nào của §6.8.
> Khuyến nghị *"ensemble đáng làm"* dựa trên số **in-sample**; ngoài mẫu, `+5,85` điểm co lại còn
> **+0,16** và cái giá rơi vào **tập trung cảnh báo** (lift `role` **4,88×**, trần **2,00**) chứ không
> vào onset như §6.8 dự đoán.
> **Chốt:** `copula` Gauss · nhánh `ca_nhan` (g3+g5) · contamination ①.
> **Đọc trước:** [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §0 + §2 (ba quy tắc R1/R2/R3) ·
> [`PROBLEM-DEFINITION.md`](PROBLEM-DEFINITION.md) §0 (hợp đồng đo lường).
> Số liệu sinh từ `models/ket_qua/*.json` qua `models/report.py --json` và `models/kiem_chung.py`.
> **Không số nào gõ tay** — `check_doc.py` canh **185** giá trị của riêng tài liệu này (tổng **1.034**).
> ⚠️ Nhưng cổng chỉ kiểm *"giá trị trong JSON có xuất hiện trong `.md` không"*, **không** kiểm *"mọi số
> trong `.md` có nguồn không"* — §7 mục 23 ghi lại một lần lớp lỗi đó đã lọt thật.
>
> ⚠️ **Ba điều tài liệu này KHÔNG tuyên bố** — đọc §6.10 trước khi trích dẫn bất cứ con số nào:
> hệ thống **chưa** chứng minh được là cảnh báo **sớm** (nó là xếp ưu tiên **cuối ngày**) ·
> persona **chưa** bị loại trừ hoàn toàn (còn ~**19,2%**) · **chưa** biết gì về khả năng tổng quát ngoài CERT.

---

## §0 — Bảng một trang

Bước 5 giao lại một ma trận **144.416 × 88** cho development. P7 hỏi: *thuật toán nào biến ma trận đó
thành một danh sách cảnh báo dùng được?*

| | |
|---|---|
| Đơn vị chấm | `(user, ngày)`, `k = 581` trên dev |
| **Mốc phải vượt** | trần rò rỉ persona dev = **9,33%** *(không dùng 10,56% hay 13,17% ở đây)* |
| Tỉ lệ nền | **0,4023%** — mọi thứ phải so với con số này, không phải với 50% |
| Số mô hình | **8**, thuộc **3 họ** — chọn theo lý thuyết trước khi chạy |
| Hai ma trận | gốc (§12) và **thứ hạng** — biến thể ở tầng mô hình, không sửa `tien_xu_ly.json` |
| Hai điểm mỗi mô hình | điểm thô và **điểm hướng khởi phát** |
| Ngân sách R3 | tối đa **3 vòng** tinh chỉnh rồi đóng băng; locked test mở **một lần** ở P9 |

**Kết quả một dòng của P7a:** mô hình đứng đầu `precision@k` (**PCA, 33,91%** — gấp 3,6× mốc) bắt được
**0/42** ngày khởi phát. Nếu P7 chỉ báo `precision@k`, ta trình mentor một mô hình không định vị được ngày
tấn công nào.

**Kết quả một dòng của vòng soát rò rỉ (2026-08-06):** đường dữ liệu **sạch** — với nhánh `ca_nhan` mọi
phép tính là **trong-một-user**, nên feature store dù dựng một lần trên toàn kỳ vẫn không đưa hành vi user
locked test vào đặc trưng user dev. Nhưng **ba tuyên bố của chính tài liệu này bị chính phép đo bác bỏ**
(§7 mục 21 · 25 · 26), và **hai trong ba** là do một chỉ số **tự suy tham số từ bảng được truyền vào** —
`nen_dan_so` của `diem_khoi_phat` và nhãn của `nhan_ngay_khoi_phat`. Đó là lớp lỗi §8 giờ chặn bằng code.

---

## §1 — Vì sao 8 mô hình này, không phải 4 mô hình cũ

Phase 1 để lại 4 thuật toán (IF · LOF · One-Class SVM · VAE). Dùng lại nguyên bộ là **tiện**, không phải
**đúng**. P7 chọn lại từ đầu dựa trên tính chất đo được của chính ma trận này.

### 1.1 — Ba phép đo quyết định danh sách

**① Ma trận không đồng nhất về phương sai.**

| Loại cột | Số cột | % tổng phương sai |
|---|---:|---:|
| `rz_*` / `troi_dat_*` / đếm — robust-z winsorize `[−10,10]` | **59** | **98,4%** |
| nhị phân 0/1 + thứ hạng `[0,1]` | **29** | **1,6%** |

Đóng góp của một cột vào khoảng cách Euclid tỉ lệ với phương sai của nó → mô hình khoảng cách **nhìn 88 cột
nhưng thực chất dùng 59**. Cột phương sai thấp nhất là `phan_vi_n_http` (0,00127), mà audit R2 đo được lift
**9,60×** trong nội bộ insider.

**② Không có dòng trùng lặp.** **0/144.416**, kể cả khi chỉ nhìn 59 cột scaled. Giả thuyết *"hành vi nền
tất định → nhiều dòng giống hệt → k-distance = 0 → LOF vỡ"* đã **bị bác bỏ**. LOF/kNN chạy được.

**③ Compute không phải ràng buộc.** IForest 2,1 s · ECOD 0,8 s · HBOS 0,4 s · PCA 0,1 s · kNN 23 s. Ràng
buộc thật là **R3**, không phải CPU — nên được phép mở rộng danh sách.

### 1.2 — Ba họ, mỗi cặp là một phép đo

| Họ | Mô hình | Cặp này trả lời câu gì |
|---|---|---|
| **CDF / cây** | ECOD · HBOS · Copula · IForest | HBOS giả định **độc lập**, Copula mô hình **phụ thuộc** → *tương tác giữa đặc trưng có mang tín hiệu không?* |
| **Tái tạo** | PCA · VAE | PCA là đối chứng **tuyến tính** → *phi tuyến có mua được gì không?* |
| **Khoảng cách** | kNN · LOF | → *mất cân bằng phương sai 98,4%/1,6% có hại không?* |

Cài bằng numpy/scipy, **không dùng `pyod`**: mỗi cái 20–40 dòng, đọc được từng dòng, có test khoá — giữ
nguyên tắc *"mọi số phải tái lập được"*.

---

## §2 — Từng thuật toán: giả định · vai trò · kết quả

Số dưới đây là **contamination ①, nhánh `day_du`, điểm thô, ma trận gốc** — cấu hình chính.

### 2.1 — ECOD *(Empirical-CDF Outlier Detection, Li 2022)*

Điểm = tổng `−log` xác suất đuôi từng chiều, hướng chọn theo độ lệch của chính chiều đó.

**Vì sao trong danh sách:** ★ **không có siêu tham số**. Điều đó không chỉ là tiện — ngân sách R3 chỉ cho
**3 vòng** tinh chỉnh, và mỗi vòng là một lần nhìn vào nhãn. Mô hình không cần tinh chỉnh thì **không tiêu
một đồng nào** của ngân sách đó. Bất biến với mọi phép biến đổi đơn điệu từng cột → không dính bệnh
98,4%/1,6%.

**Kết quả:** p@581 **14,46%** · onset **16,67%** · incident **31/42** · lift_role 15,22×

### 2.2 — HBOS *(Histogram-Based Outlier Score, Goldstein 2012)*

Giả định các cột **độc lập hoàn toàn**: điểm = tổng `−log` mật độ biên.

**Vai trò: chẩn đoán, không phải để thắng.** Bin theo **tần suất bằng nhau** chứ không theo độ rộng — vì
792/930 user lành có `n_http` hằng số, bin đều sẽ dồn gần hết khối lượng vào một ô.

**Kết quả:** p@581 **6,02%** — *dưới* mốc 9,33% · onset **0,00%** · incident **10/42** · lift_role 21,63×

### 2.3 — Copula Gauss *(điểm chuẩn tắc + Mahalanobis có shrinkage)*

Hai bước: mỗi cột → `Φ⁻¹(CDF thực nghiệm)`, rồi Mahalanobis với hiệp phương sai ước lượng bằng
**Ledoit-Wolf shrinkage**. Sau bước một mọi cột có cùng phân phối biên, nên thông tin còn lại **chỉ là cấu
trúc phụ thuộc** — đó chính là định nghĩa copula.

> ⚠️ **Sai lệch có chủ ý so với kế hoạch.** Kế hoạch chốt cặp chẩn đoán là "HBOS ↔ COPOD". Khi cài mới thấy
> **COPOD (2020) và ECOD (2022) gần như là một thuật toán** — cùng nhóm tác giả, ECOD là bản kế nhiệm, cả
> hai đều lấy tích CDF biên rồi max theo ba hướng. Chạy cả hai sẽ cho hai đường trùng nhau và **không** trả
> lời được câu hỏi về phụ thuộc. Nên vị trí "mô hình có phụ thuộc" dùng copula Gauss. **Đổi tên** chứ không
> giữ tên `copod`: gọi một thứ là COPOD trong khi cài thứ khác là sai sự thật về phương pháp.

**Kết quả:** p@581 **18,59%** · onset **11,90%** · incident **42/42** ← *duy nhất trong 8 mô hình bắt đủ* ·
lift_role 7,59×

> ⚠️ **Ba giả định của copula Gauss mà dữ liệu này KHÔNG thoả — phải nói rõ khi trình bày.**
> Nó chạy tốt về thực nghiệm, nhưng đừng trình bày như thể mọi giả định lý thuyết đã được đáp ứng.
>
> **(a) Phụ thuộc kiểu Gauss.** Sau khi đưa từng cột về chuẩn tắc, mô hình dùng hiệp phương sai — tức nó
> mô hình hoá tốt quan hệ dạng **ellipse, gần tuyến tính**. Nó sẽ **bỏ lỡ** quan hệ đa mode, quan hệ cong,
> phụ thuộc đuôi đặc biệt, và các chế độ hành vi khác hẳn nhau theo vai trò/thời gian.
>
> **(b) Biên liên tục.** Copula Gauss hợp nhất với biên **liên tục**. Ma trận này có **13** cột nhị phân,
> nhiều cột đếm nhỏ, và **rất nhiều giá trị hoà**. CDF thực nghiệm vẫn chạy, nhưng điểm chuẩn tắc tạo thành
> **các khối rời rạc**, không phải phân phối Gauss liên tục. Đây cũng chính là lý do bất biến ECOD ở §7 mục 1
> không đúng như tôi tuyên bố.
>
> **(c) Các dòng độc lập.** **144.416** dòng **không** phải 144.416 mẫu độc lập — chúng là các ngày lặp lại
> của **584** user. User nào có nhiều ngày hơn thì đóng góp nhiều hơn vào CDF, vào hiệp phương sai, và vào
> tâm phân phối. Chưa chạy phép so *"mỗi user trọng số bằng nhau"* vs *"mỗi user-ngày trọng số bằng nhau"* —
> đã đưa vào danh sách ablation **P10'** (đăng ký trước).

### 2.4 — Isolation Forest

Cắt theo trục, mỗi lần chỉ nhìn một cột → không dính bệnh phương sai. Baseline bền nhất trong ADBench.

⚠️ **Không** bất biến hoàn toàn với phép biến đổi đơn điệu: điểm cắt lấy ngẫu nhiên đều trên `[min, max]`,
nên đổi sang thứ hạng **có** đổi phân phối các lát cắt. Vì thế nó vẫn được chạy trên cả hai ma trận.

**Kết quả:** p@581 **7,23%** — *dưới* mốc · onset **14,29%** · incident **19/42** · lift_role 19,39×

### 2.5 — PCA reconstruction

Sai số tái tạo sau khi chiếu xuống **17** PC — con số lấy từ chính dữ liệu: 17 PC đạt 90% phương sai,
effective dimension **10,83**.

**Vai trò: đối chứng tuyến tính trung thực cho VAE.** Nếu VAE ≈ PCA thì phi tuyến không mua được gì, và
phải nói thẳng điều đó.

**Kết quả:** p@581 **33,91%** ← *cao nhất toàn bảng* · onset **0,00%** ← *mù hoàn toàn* · incident 30/42

### 2.6 — VAE *(reconstruction probability, An & Cho 2015)*

`88 → 64 → 32 → latent 16 → 32 → 64 → 88`, GELU. Latent 16 lấy từ `n90 = 17`.

⚠️ **Không dùng loss MSE trần** — MSE thừa hưởng đúng bệnh 98,4%/1,6% và VAE sẽ chỉ học tái tạo 59 cột kia.
Dùng **Gaussian NLL với log-variance học được theo từng cột**. Điểm là reconstruction probability ước lượng
Monte-Carlo, **không** phải MSE tái tạo: nó tính cả độ không chắc chắn của bản mã hoá.

⚠️ Early stopping tách validation **theo USER**, không theo dòng — tách theo dòng sẽ cho các ngày khác nhau
của cùng một người nằm cả ở train lẫn valid, đúng loại rò rỉ persona mà hợp đồng đo lường sinh ra để chặn.

**Hội tụ:** dừng ở epoch **408** (trần 1000) bằng patience, val_ELBO **−92,00**. Bản `rank` dừng ở **462**,
val_ELBO **−177,42**.

**Kết quả:** p@581 **20,65%** · onset **19,05%** · incident **41/42** · lift_role 6,19×

### 2.7 — kNN-distance

Khoảng cách tới láng giềng thứ 20. Giả định yếu hơn LOF: chỉ cần *"bất thường thì xa mọi người"*.

**Kết quả (gốc):** p@581 **12,39%** · onset **0,00%** · incident 30/42
**Kết quả (rank):** p@581 10,84% · onset **26,19%** ← *đảo chiều hoàn toàn*

### 2.8 — LOF

Mật độ cục bộ — **giả định mạnh nhất trong cả 8**. Dự đoán lý thuyết trước khi chạy: yếu trên dataset này,
vì hành vi nền tất định làm các cụm lành cực đặc và đều.

**Kết quả:** p@581 **3,44%** — thấp nhất toàn bảng, **dưới** mốc 9,33%. Dự đoán đúng.

---

## §3 — P7a: kết quả và ba câu hỏi lý thuyết

16 lượt = 8 mô hình × 2 ma trận, contamination ①, nhánh `day_du`.

### 3.1 — ★ Bảng đầu, đọc một cột thì sai ngay

| Mô hình | p@581 | **onset `p@k'`** | incident | lift_role |
|---|---:|---:|---:|---:|
| `pca` gốc | **33,91%** | **0,00%** | 30/42 | 4,80× |
| `vae` gốc | 20,65% | 19,05% | 41/42 | 6,19× |
| `copula` gốc | 18,59% | 11,90% | **42/42** | 7,59× |
| `ecod` gốc | 14,46% | 16,67% | 31/42 | 15,22× |
| `knn` gốc | 12,39% | 0,00% | 30/42 | 15,08× |
| `iforest` gốc | 7,23% | 14,29% | 19/42 | 19,39× |
| `hbos` gốc | 6,02% | 0,00% | 10/42 | 21,63× |
| `lof` gốc | 3,44% | 2,38% | 11/42 | 2,13× |

PCA gấp **3,6×** mốc persona và bắt **0/42** ngày khởi phát. Đây là bằng chứng mạnh nhất cho việc cổng mở
rộng ở §13.1 phải là **bắt buộc**, không phải phụ lục.

### 3.2 — ① Tương tác giữa đặc trưng có mang tín hiệu không? — **CÓ**

Thứ hạng đơn điệu đúng theo trục *"dùng bao nhiêu cấu trúc phụ thuộc"*:

| | giả định | p@581 | incident | lift_role |
|---|---|---:|---:|---:|
| `hbos` | độc lập hoàn toàn | 6,02% | 10/42 | 21,63× |
| `ecod` | độc lập, nhìn đuôi | 14,46% | 31/42 | 15,22× |
| `copula` | **có phụ thuộc** | **18,59%** | **42/42** | **7,59×** |

→ **P8 ensemble bắt buộc phải có mô hình bắt được tương tác.** Và đây là lý do việc đổi COPOD → copula Gauss
là đúng: giữ COPOD thì cặp chẩn đoán này không tồn tại.

### 3.3 — ② Phi tuyến có mua được gì không? — **CÓ, nhưng không ở chỗ nhìn thấy đầu tiên**

| | p@581 | onset | incident |
|---|---:|---:|---:|
| `pca` (tuyến tính) | **33,91%** | **0,00%** | 30/42 |
| `vae` (phi tuyến) | 20,65% | **19,05%** | **41/42** |

PCA thắng `p@k`; VAE thắng **onset** và **incident recall**. Cùng ma trận, cùng dữ liệu.

### 3.4 — ③ Mất cân bằng phương sai có hại không? — **câu hỏi sai, và câu trả lời hay hơn**

> ⚠️ **Kết luận này lật hai giả thuyết trước đó của chính báo cáo — xem §7 nhật ký đính chính.**

| | p@k gốc → rank | **onset gốc → rank** |
|---|---|---|
| `knn` | 12,39% → 10,84% ↓ | **0,00% → 26,19%** ↑↑ |
| `pca` | 33,91% → 12,56% ↓↓ | **0,00% → 21,43%** ↑↑ |
| `ecod` | 14,46% → 12,91% ↓ | 16,67% → 19,05% ↑ |
| `vae` | 20,65% → 12,39% ↓↓ | 19,05% → 2,38% ↓↓ |

Rank **không** làm mô hình tốt hơn hay tệ hơn — nó **đổi loại tín hiệu mô hình nhìn thấy**:

> **59 cột phương sai cao mang tín hiệu *"đang bị tấn công"*; 29 cột phương sai thấp mang tín hiệu *"ngày
> khởi phát"*.**

Kết quả này chỉ lộ ra vì chạy **cả hai** ma trận **và** đo **cả hai** chỉ số. Bỏ một trong bốn ô là mất nó.

### 3.5 — Biến đổi điểm khởi phát: cải thiện 8/16 cấu hình, không làm tệ chỗ nào

`diem_khoi_phat[u,t] = diem[u,t] − trung_vị(diem[u, t−30 … t−1])`. Mạnh nhất đúng ở nơi cần:
`hbos` **+11,90** điểm onset · `iforest rank` **+11,90** · `knn` gốc **+9,52**.

---

## §4 — P7b: cổng mở rộng *(đang chạy)*

P7a trả lời *"mô hình nào tốt nhất trên dev"*. P7b trả lời câu khác hẳn: **"kết quả đó là thật, hay là hiện
vật của giả định?"** — bằng cách lay ba giả định mà P7a đã âm thầm nhận.

### 4.1 — ① Contamination: ba giả định về tập huấn luyện (§8c)

P7a train trên **toàn bộ dev, gồm cả 581 ngày tấn công**. kb2 kéo 45–59 ngày và chiếm 89,1% ô dương → mô
hình rất có thể đã học chính cuộc tấn công thành "bình thường".

| | Train trên | Vai trò |
|---|---|---|
| ① | toàn dev, không nhãn | **chính** |
| ② | bỏ top 1% bất thường rồi fit lại | độ nhạy |
| ③ | `tenure ∈ [90, 150)` | **chỉ ablation** — xem cảnh báo §8c |

### 4.2 — ★ ② Ba nhánh đặc trưng: phép kiểm persona, **bắt buộc**

`lift_role` của P7a đã báo động: `hbos rank` **25,94×** với chỉ **12** user bị chấm.

Cổng R2 **không bắt được** vì R2 là **đơn biến**: không cột nào một mình lộ persona, nhưng **tổ hợp** thì
có thể. *Không rò rỉ đơn biến ⇏ không rò rỉ đa biến.*

| Nhánh | Gồm | Hỏi gì |
|---|---|---|
| `day_du` | g1+g2+g3+g4+g5 | mốc so sánh |
| `phan_du` | g2+g3+g5 | bỏ **g1** (đếm tuyệt đối) và **g4** (peer) → chỉ còn "lệch so với chính mình" |
| `ca_nhan` | g3+g5 | chặt nhất |

Tụt mạnh từ `day_du` sang `phan_du` = mô hình sống nhờ biết **ai**, không nhờ biết **hôm nay có gì lạ**.

### 4.3 — ③ Rolling-origin: tầng chống rò rỉ thứ hai

Split theo user trả lời *"dùng được cho người chưa từng thấy không"*. Nó **không** trả lời *"mọi đặc trưng
có thật sự chỉ dùng quá khứ không"*. Train trên `day ≤ t0`, chấm phần sau, lặp ở 4 mốc. **Một rò rỉ thời
gian qua được tầng một và gãy ở tầng hai** — hai tầng không thay nhau được.

⚠️ Mốc thứ tư của dev chỉ có **5** ngày dương ở phần sau → bị **bỏ** (ngưỡng ≥ 30). Dưới ngưỡng đó
`precision@k` nhảy bậc quá thô để đọc — xem §7 mục 9.

### 4.4 — ★ Kết quả P7b: cổng lật ngược giả định thiết kế của chính nó

Ba nhánh được thiết kế làm **phép kiểm persona**, kỳ vọng bỏ g1/g4 thì mô hình **tụt**. Đo ra: nó **tốt lên
ở mọi ô**.

**`copula` (gốc)** — mỗi ô: `p@k` · onset · incident · `lift_role`

| contam | `day_du` | `phan_du` | **`ca_nhan`** | chênh `p@k` |
|---|---|---|---|---:|
| ① | 18,59% · 11,90% · 42/42 · **7,6×** | 24,96% · 21,43% · 42/42 · 5,4× | **24,96% · 21,43% · 42/42 · 1,2×** | **+6,37** |
| ② | 23,06% · 0,00% · 41/42 · 1,1× | 27,71% · 7,14% · 36/42 · 4,8× | 32,36% · 7,14% · 36/42 · 1,1× | +4,65 |
| ③ | 18,07% · 0,00% · 41/42 · 10,0× | 24,27% · 19,05% · 42/42 · 5,6× | 24,44% · 16,67% · 41/42 · 1,0× | +6,20 |

Bỏ **g1** (đếm tuyệt đối) và **g4** (peer) làm `p@k` **tăng 6,4 điểm**, onset **tăng gần gấp đôi**, và
`lift_role` **rơi từ 7,6× xuống 1,2×**.

> 🔴 **Kết luận cũ ở đây đã bị BÁC BỎ — đừng đọc tiếp câu dưới như một kết luận.** Bản đầu viết *"g1 và g4
> không đóng góp tín hiệu"*. Phép so này bỏ **đồng thời** hai nhóm nên **không quy được cho nhóm nào**.
> Ablation tách hai biến ở **§5.2** cho thấy: thủ phạm là **g1**; **g4 trung tính**. Câu dưới giữ lại để
> thấy lập luận sai đã đi qua đâu.
>
> ~~**Kết luận:** g1 và g4 **không đóng góp tín hiệu — chúng đóng góp persona và nhiễu**.~~ Cổng sinh ra để
> *phát hiện* mô hình cưỡi persona, và câu trả lời nó đưa ra là **bỏ hai nhóm đặc trưng đi**.

Ô mạnh nhất toàn bảng là `copula` · ① · `ca_nhan`: **24,96%** · onset **21,43%** · **42/42** insider ·
tập trung **1,2×** — tức gần như không dồn vào ai.

**Hai phát hiện phụ:**

| | |
|---|---|
| **Làm sạch tập huấn luyện phá onset** | `copula` ① → ②: `p@k` **tăng** 18,59 → 23,06 nhưng onset **sập** 11,90 → **0,00%**. Lần thứ ba `p@k` và onset đi ngược nhau |
| **`knn` suy giảm theo thời gian** | rolling-origin 12,77 → 10,82 → **5,56** (trung vị 10,82%). `copula` phẳng: 17,02 → 16,02 → 15,08 (trung vị **16,02%**). Đây đúng là thứ split-theo-user không thấy được |

### 4.5 — Bảng chốt: cả ba mô hình dưới biến thể ① *(biến thể **chính** theo §8c)*

| mô hình | nhánh | p@k | **onset** | incident | `lift_role` |
|---|---|---:|---:|---:|---:|
| **`copula`** | **`ca_nhan`** | **24,96%** | **21,43%** | **42/42** | **1,25×** |
| `copula` | `phan_du` | 24,96% | 21,43% | 42/42 | 5,39× |
| `copula` | `day_du` | 18,59% | 11,90% | 42/42 | 7,59× |
| `vae` | `ca_nhan` | **28,74%** | **0,00%** | 40/42 | 1,26× |
| `vae` | `phan_du` | 25,65% | 11,90% | 41/42 | 8,12× |
| `vae` | `day_du` | 20,65% | 19,05% | 41/42 | 6,19× |
| `knn` | `ca_nhan` | 15,15% | **0,00%** | 28/42 | 9,34× |
| `knn` | `phan_du` | 15,83% | **0,00%** | 28/42 | 10,68× |
| `knn` | `day_du` | 12,39% | **0,00%** | 30/42 | 15,08× |

⚠️ `vae ca_nhan` có `p@k` **cao nhất bảng** (28,74%) và onset **0,00%** — đúng cái bẫy PCA ở §3.1, lần thứ
hai trong cùng một phase. Chốt theo `p@k` là chọn nhầm lần thứ hai.

### 4.6 — ★ Độ ổn định: tiêu chí quyết định, không phải giá trị trung bình

Một mô hình chỉ dùng được nếu chỉ số then chốt **không lật** khi ta đổi những thứ đáng lẽ chỉ là nhiễu.

| onset qua | `copula` | `vae` | `knn` |
|---|---|---|---|
| **3 contamination** (`ca_nhan`) | 21,43 → 7,14 → 16,67 | **0,00 → 26,19 → 16,67** | 0,00 → 0,00 → 0,00 |
| **3 nhánh** (contamination ①) | 11,90 → 21,43 → 21,43 | **19,05 → 11,90 → 0,00** | 0,00 → 0,00 → 0,00 |

`vae` quét từ **0%** tới **26%** chỉ vì đổi tập fit. `copula` giữ dải hẹp hơn và **không bao giờ về 0**.

> 🔴 **Bảng trên đọc SAI nguồn dao động của VAE — xem §6.7.** VAE là mô hình **ngẫu nhiên** và mọi ô trong
> bảng này chạy **một seed duy nhất**, nên chênh lệch giữa các cột **trộn lẫn nhiễu khởi tạo với tác động
> của cấu hình**. Đo lại 5 seed: `ca_nhan` cho onset **4,29% ± 1,06** — tức **ổn định ở mức kém**, không
> phải bất ổn. Và seed gốc `20260805` là **ngoại lai ở cả hai nhánh**. Kết luận đúng ở §6.7.
> `copula` là **tất định**, nên các dòng của nó trong bảng này vẫn đọc được như cũ.

⚠️ Con số hấp dẫn nhất toàn bộ P7 là `vae` · ② · `ca_nhan` = **33,91%** · onset **26,19%** · **42/42**.
**Không được chọn nó.** §8c chốt biến thể ① là **chính**, ② chỉ để đo độ nhạy — lấy ② vì nó đẹp hơn chính
là quyết định dựa trên nhãn mà R3 cấm.

---

## §5 — P7c: quyết định, và P8 → P11

### 5.1 — ★ Chốt P7c

> **Mô hình chính: `copula` (Gauss) · nhánh `ca_nhan` (g3+g5) · contamination ①.**

| Tiêu chí | | Đọc |
|---|---:|---|
| `p@581` | **24,96%** | **2,7×** mốc persona dev 9,33% |
| onset `p@k'` | **21,43%** = 9/42 | ⚠️ **KHÔNG phải cao nhất** — hạng **5/32**. Xem bảng ngay dưới |
| incident recall | **42/42** | bắt đủ mọi insider *(mọi nhánh của copula đều đạt — xem §4.5; "duy nhất" ở §2.3 là **trong 8 mô hình của P7a**, không phải trong các cấu hình của P7b)* |
| `lift_role` | **1,25×** | gần như không dồn cảnh báo vào một role nào |
| rolling-origin | **20,63%** | nghiêm ngặt, đúng nhánh `ca_nhan` — xem đính chính bên dưới |
| ổn định onset | không về 0 ở **9/9** ô | xem §4.6 |

> 🔴 **ĐÍNH CHÍNH (2026-08-06): tính từ *"ổn định"* đang gánh việc của một bảng.** Bản trước viết
> *"onset cao nhất trong các cấu hình **ổn định**"* mà **không liệt kê cái gì cao hơn và vì sao bị loại**.
> Trong **32** cấu hình *tất định · contamination ①*, cấu hình đã chốt xếp **hạng 5**:
>
> | cấu hình *(k = 581)* | onset | `p@581` | `lift_role` | incident | **vì sao bị loại** |
> |---|---:|---:|---:|---:|---|
> | `knn`·rank·day_du·khởi_phát | **12/42** | 15,15% | 1,68× | 36/42 | `p@k` thấp · **rolling suy giảm 12,77 → 5,56** |
> | `pca`·rank·day_du·khởi_phát | **11/42** | 24,10% | **5,92×** | 40/42 | **dồn cảnh báo theo role gần 6×** |
> | `knn`·rank·day_du·thô | **11/42** | **10,84%** | **15,98×** | 30/42 | `p@k` chỉ nhỉnh hơn trần persona **9,33%**; dồn **16×** |
> | `ecod`·rank·day_du·khởi_phát | **10/42** | 19,10% | 1,11× | 38/42 | `p@k` **−5,86** điểm và incident **−4** so với cấu hình chốt |
> | **`copula`·goc·ca_nhan·thô** ✅ | **9/42** | **24,96%** | 1,25× | **42/42** | — |
>
> ⇒ Cấu hình đã chốt **không phải cực đại của onset**; nó là **thoả hiệp tốt nhất trên cả bốn tầng metric**.
> Đó là một phát biểu khác, và là phát biểu đúng.
>
> ★ **Và bảng này lộ ra một chỗ hụt:** **cả bốn** cấu hình có onset cao hơn đều dùng ma trận **`rank`** —
> đúng thứ §3.4 đã đo là *"đổi LOẠI tín hiệu"*. Ensemble của P8 lại ghép `copula` + `vae` **cùng** trên
> `goc`. Xem `ENSEMBLE-PLAN.md` §6.8.

> 🔴 **Đính chính con số rolling-origin.** Bản trước ghi **16,02%**. Sai: `gate.py` hard-code rolling-origin
> trên nhánh **`day_du` (88 cột)**, không phải `ca_nhan` (42 cột) — nên con số đó **không đo cấu hình đã
> chốt**. Codex chỉ ra đúng lỗi này. Đo lại nghiêm ngặt (đúng nhánh, **và refit cả tiền xử lý tại từng
> mốc**): **19,45 → 24,68 → 20,63%**, trung vị **20,63%**. Kết luận **mạnh hơn** bản sai, nhưng nó không
> làm bản sai bớt sai. Xem §6.4.

**`knn` — loại.** onset **0,00% ở cả 9 ô**, và rolling-origin suy giảm 12,77 → **5,56**.

**`vae` — giữ làm ứng viên thứ hai cho P8, chưa loại.** Nó thuộc họ **tái tạo**, cho tín hiệu *khác loại*
với copula — đúng thứ một ensemble cần. Và qua **5 seed** nó **thắng `p@k`**: trên **ma trận nghiêm ngặt**
(cùng ma trận copula dùng) `ca_nhan` cho **32,22% ± 4,33** so với 25,13% của copula.

> ⚠️ **Đọc đúng dòng.** Con số **29,36% ± 5,06** ở §6.7 là bản **lọc-từ-88 cột** — **không** so được với
> 25,13% của copula, vì hai bên khác ma trận (§6.0). Bản trước của mục này đặt hai số đó cạnh nhau, đúng
> kiểu so lệch ma trận mà §6.0 cấm.

⚠️ **Ba điều kiện phải xử lý trước khi đưa vào ensemble** (§6.7):
1. **onset chỉ 4,76% ± 2,92** (ma trận nghiêm ngặt) — thấp hơn copula **4–5×**, và thấp một cách *nhất quán*
   chứ không phải dao động.
2. **± 4–5 điểm phương sai theo seed** → mọi so sánh một-lần-chạy giữa VAE và copula là vô nghĩa; phải báo
   cáo VAE dạng **trung bình ± độ lệch qua ≥ 5 seed**, không bao giờ một con số.
3. ✅ **Đã đo tương quan điểm với copula** (§6.8): Spearman toàn bộ **0,9258** nhưng **chỉ 0,3010** trên
   ngày dương; hợp hai bên bắt **279** ngày dương so với 146 của copula. **Ensemble đáng làm** — ghép
   **đúng cách** (trung bình **điểm** của 5 seed thành một tín hiệu, rồi mới gộp phân vị) cho `p@581`
   **30,98%** với onset **19,05%**, tức chỉ mất **2,38** điểm onset. Xem §6.8.

### 5.2 — ⚠️ Hệ quả ngược lên bước 5: **nhóm 1**, không phải nhóm 4

> 🔴 **Đính chính một kết luận tôi đã phát biểu sai trong bốn tài liệu.** Bản trước của mục này viết
> *"nhóm 4 đo ra là có hại"*. **Sai**: phép so `day_du → phan_du` bỏ **đồng thời g1 và g4**, nên không quy
> được chênh lệch cho riêng nhóm nào. Codex chỉ ra đúng lỗi này. Ablation tách hai biến — **đăng ký hướng
> đọc trước khi chạy** — cho câu trả lời **ngược lại**:

| nhánh | cột | `p@581` | onset | `lift_role` |
|---|---:|---:|---:|---:|
| `ca_nhan` = g3+g5 | 42 | **24,96%** | **21,43%** | **1,25×** |
| `g1_ca_nhan` = **+ g1** | 62 | **18,93%** ↓ | **9,52%** ↓↓ | **4,98×** ↑ |
| `g4_ca_nhan` = **+ g4** | 57 | 24,78% ≈ | 21,43% = | 1,28× ≈ |

**Thủ phạm là nhóm 1 (24 cột đếm tuyệt đối), không phải nhóm 4.** Thêm g1 vào làm `p@k` mất **6,03 điểm**,
onset mất **11,91 điểm**, và tập trung theo role **gấp bốn**. Thêm g4 vào **gần như không đổi gì** — nhóm 4
là **trung tính**, không có hại.

Điều này hợp lý về lý thuyết theo cách mà kết luận sai trước đó thì không: **g1 là đếm tuyệt đối**
(`n_http`, `n_email`, …) — một người dùng web nhiều thì *luôn* dùng web nhiều, nên các cột đó mã hoá thẳng
*"người này là ai"*. g4 tuy cũng dựa trên `role` nhưng đã được chuẩn hoá **tương đối so với đồng cấp**, nên
phần persona bị trừ đi phần lớn.

⚠️ Vẫn phải giữ một hạn chế: ablation này chỉ chạy trên **`copula`, contamination ①**. Chưa biết g1 có hại
với mọi mô hình hay chỉ với mô hình dựa trên phụ thuộc. Đó là câu hỏi cho P10, và phải đăng ký trước.

Về cổng R2: nhóm 4 bị gắn cờ **0/19** ở P6. Cách đọc đúng bây giờ là *"nhóm 4 không có cột nào mạnh bất
thường"* — và ablation xác nhận nó cũng **không gây hại**. Cách đọc *"nhóm 4 không mang tín hiệu"* mà bản
trước của mục này đưa ra là **suy diễn quá xa** từ một cổng đơn biến.

### 5.3 — P8 → P11

| Giai đoạn | Việc | Ràng buộc |
|---|---|---|
| **P7c** | ✅ chốt `copula`/`ca_nhan`/① — ghi decision log | tối đa **3 vòng** tinh chỉnh rồi **đóng băng** |
| **P8** *(→ [`ENSEMBLE-PLAN.md`](ENSEMBLE-PLAN.md))* | **Ensemble + risk score** — nơi giảm FP | ⚠️ **cấm** tối ưu chỉ theo `precision@k` (§3.1). ⚠️ **Cấm cộng thẳng** điểm Mahalanobis của copula với NLL tái tạo của VAE — hai thang không cùng ý nghĩa; phải **hiệu chỉnh về phân vị** trước. ⚠️ VAE phải vào dạng **trung bình ≥5 seed** (§6.7), và phải **đo tương quan điểm với copula trước**: nếu hai bên xếp hạng gần giống nhau thì ensemble không mua thêm gì. Mở thêm **nhóm 6 threat-informed**, báo cáo **bảng riêng** — ⚠️ nhóm 6 nếu đọc dữ liệu người khác thì phải khai `dung_du_lieu_nguoi_khac = có` và qua phép kiểm chéo user (§FEATURE-PLAN §2). Mục tiêu vận hành: **5 alert/ngày** (§6.5), không phải `@581`. ⚠️ Giả thuyết phải kiểm với **mẫu lớn hơn**: onset của insider **khởi phát muộn** (0/5 ở cả ba mô hình) — **không** phải "onset suy giảm theo thời gian", điều đó đã bị bác bỏ (§6.4) |
| **P10'** | **Ablation — CHẠY TRÊN DEVELOPMENT, TRƯỚC P9** | 🅑 cụm metadata · `nhom_qua_nho`/`trong_so_shrinkage`/`scale_zero_*` · `n_events_chuan` 5 nguồn vs 7 kênh · họ `n_nguoi_nhan_*` · `min_peer_size` · `M0` · **nhánh onset-only** (§11b) · **g1 với các mô hình khác copula** (§5.2) · **trọng số theo user vs theo user-ngày** (§2.3c) |
| **P9** | **Mở locked test — ĐÚNG MỘT LẦN, MỘT LÔ CỐ ĐỊNH** | `k = 385`, mốc **13,17%**. Bảng chính phải có `p@k'` khởi phát và TTFA. Chạy **một lô** gồm mô hình chính + mọi ablation **đã đăng ký trước**. **Không** đổi mô hình theo kết quả test |
| **P11** | Đối chứng ngoài | CERT **r5.2** trước, **LANL** sau |

> 🔴 **Đảo thứ tự P9 ↔ P10 — sửa một rủi ro trong kế hoạch cũ.** Bản trước xếp *P9 mở locked test → P10
> ablation*. Nếu P10 chạy ablation **trên** locked test thì locked test **không còn locked**: mỗi ablation
> là một lần nhìn nhãn test. Cách đúng: **ablation chạy hết trên development trước**, đăng ký toàn bộ danh
> sách và metric, rồi mở test **một lần** cho **một lô cố định**.

> ⚠️ **P11 với LANL đang được mô tả quá lạc quan.** CERT r5.2 vẫn cùng họ dữ liệu **tổng hợp** — nó kiểm
> *cross-version*, chưa phải bằng chứng ngoài đời thật. Còn LANL là **bài toán khác**: hoạt động red-team
> trên mạng, **không** có đủ cấu trúc USB/file/email/LDAP, nên **không ánh xạ trực tiếp** được 42 cột g3/g5.
> Trước khi chạy phải chốt bốn điều: (a) đặc trưng nào **tồn tại ở cả hai** dataset; (b) đơn vị chấm là
> `user-day`, `host-day` hay `account-hour`; (c) nhãn LANL tương ứng sự cố nào; (d) chuyển **mô hình** hay
> chỉ chuyển **phương pháp**. Chưa chốt bốn điều đó thì "chạy LANL" chưa phải một kế hoạch.

---

## §6 — Phép kiểm PHẢN CHỨNG sau P7c

> **Mục tiêu của mục này là làm kết luận §5.1 ĐỔ, không phải xác nhận nó.**
> Sau khi chốt cấu hình, mọi phép đo thêm đều có nguy cơ biến thành *"tìm cấu hình đẹp hơn"* — mà ta đã nhìn
> nhãn quá nhiều lần trên cùng **42** insider của dev. Nên các vòng còn lại chỉ được dùng để **cố bác bỏ**.
> Cài ở `ueba/phan_chung.py`, chạy bằng `python models/kiem_chung.py`, kết quả ở `kiem_chung.json`.

### 6.0 — ⚠️ Trước hết: hai cách dựng ma trận của **cùng một nhánh** cho hai con số khác nhau

| Cách | cột | `p@581` |
|---|---:|---:|
| fit tiền xử lý trên **88 cột** rồi **lọc** lấy cột của nhánh | 42 | **24,96%** |
| fit **từ đầu** trên đúng cột store của nhánh | 42 | **25,13%** |

Bản đầu là số đang dùng khắp §4–§5. Nhưng nó **không sạch**: bộ lọc dư thừa và scaler của bản 88 cột đã
nhìn thấy g1/g2/g4, nên *chọn cột nào sống sót* là một quyết định có thông tin của cả 88 cột.
**Mọi phép kiểm ở §6 dùng bản nghiêm ngặt.**

### 6.1 — ★ Xáo ngày trong từng user: tín hiệu nằm ở **NGÀY**, không ở **AI**

Giữ nguyên persona của mỗi người, chỉ phá liên hệ *hành vi ↔ ngày* (hoán vị nhãn trong nội bộ user), 200 lần:

| | `p@581` |
|---|---:|
| thực tế | **25,13%** |
| xáo ngày trong user | **4,83%** `[3,44% … 6,37%]` |

→ **80,8% precision không giải thích được bằng persona.** Nếu mô hình chỉ xếp hạng *người*, xáo ngày sẽ
không làm nó tệ đi — bất kỳ ngày nào của insider cũng được. Nó sập.

⚠️ Nhưng phần còn lại **có thật**: 4,83% vẫn gấp **12×** tỉ lệ nền 0,4023%. Tức có một thành phần persona
cỡ **19,2%** của precision. Không được nói *"đã loại trừ persona"*, chỉ được nói *"persona không phải nguồn
tín hiệu chính"*.

### 6.2 — ★ Cảnh báo trước tấn công: **tiền triệu**, không phải persona

| Khoảng cách tới ngày tấn công đầu | ô | cảnh báo | **từ bao nhiêu insider** |
|---|---:|---:|---:|
| **1–14 ngày trước** | 408 | **6,373%** (26) | **15/42** |
| 15–30 ngày trước | 467 | 0,214% (1) | 1/42 |
| 31–60 ngày trước | 790 | 0,506% (4) | 3/41 |
| >60 ngày trước | 3.470 | 0,375% (13) | 6/35 |
| **user lành** | 138.190 | **0,268%** | — |

Nếu là **persona**, tỉ lệ phải cao **đều** ở mọi khoảng cách — insider thì lúc nào cũng là insider. Thực tế
nó **bằng mức nền từ 15 ngày trở đi** (0,214% / 0,506% / 0,375% so với 0,268% của user lành) và chỉ vọt lên
trong **14 ngày cuối**.

⚠️ **Cột cuối là cột bắt buộc phải có, và tôi đã thiếu nó ở bản đầu.** 26 cảnh báo mà dồn vào 2–3 người thì
đó là hiện tượng của vài ca, không phải quy luật. Đo ra: chúng đến từ **15/42 insider** — phân tán, nên
không phải hiệu ứng của vài cá biệt.

> ⚠️ **Phát biểu phải dừng ở đâu.** Bản đầu của mục này đặt tiêu đề *"tiền triệu, KHÔNG PHẢI persona"* —
> **quá chắc chắn**. Dữ liệu chỉ cho phép nói:
>
> **Hình dạng này phù hợp với tín hiệu gần thời điểm tấn công hơn là với persona cố định. Nó chưa chứng
> minh nhân quả, chưa chứng minh cảnh báo sớm, và không loại trừ việc persona và tiền triệu cùng tồn tại.**
>
> Bốn thứ còn thiếu để nói mạnh hơn: **bootstrap theo insider** · kết quả **tách theo kb1/kb2/kb3** ·
> **matching** theo tenure/role/ngày · **pseudo-onset ngẫu nhiên** làm đối chứng âm. Chưa chạy cái nào.
>
> Và một cách giải thích thứ ba không loại được bằng dữ liệu này: **nhãn không đầy đủ** — `answers/` đánh
> dấu *hành động độc hại cụ thể*, không đánh dấu *mọi hành vi chuẩn bị*. Nếu vậy thì một phần trong 26 "FP"
> đó là **dương thật bị tính nhầm**.

### 6.3 — ★ User-OOF: **phân tầng + hiệu chỉnh phân vị**, 5 fold × 5 lần chia

Fit trên 80% user, chấm 20% user **chưa từng thấy**, refit `TienXuLy` trong từng fold.

> 🔴 **Bản đầu của mục này báo 28,06% và con số đó SAI CAO ~4,3 điểm.** Hai lỗi:
>
> **(1) Fold không phân tầng.** Chia ngẫu nhiên đều cho fold lệch nhau **4,6×** về số ngày dương
> (**207 vs 45**), vì kb2 tạo 26–35 ngày dương/người trong khi trung vị toàn bộ chỉ là **4**. Sau khi phân
> tầng theo kịch bản (cùng quy ước với `split_users.csv`): **94–132**.
>
> **(2) Ghép thẳng điểm của 5 copula khác nhau.** Mỗi fold fit một copula riêng, nên khoảng cách Mahalanobis
> của fold A **không cùng thang** với fold B — xếp hạng toàn cục trên đó là so **năm thước đo khác nhau**.
> Phải đổi sang **phân vị so với phân phối điểm của tập TRAIN của chính fold đó** (thứ duy nhất biết được
> lúc triển khai).
>
> ⚠️ **Dấu hiệu tôi đã bỏ qua:** một con số OOF **cao hơn in-sample** (28,06 > 25,13) đáng ngờ ngay từ đầu.
> Tôi lại viết *"không sụp — thậm chí cao hơn"* và coi đó là điểm mạnh.

| | in-sample nghiêm ngặt | **OOF đã sửa** |
|---|---:|---:|
| `p@581` | 25,13% | **23,72%** `[22,72% … 24,61%]` qua 5 lần chia |
| *(bản thô, ghép thẳng — không dùng)* | — | *24,06%* |
| onset | 21,43% | **18,93%** |
| incident | 42/42 | **42/42** |
| macro recall | — | **48,90%** |

**Không sụp.** OOF thấp hơn in-sample **1,4 điểm** — đúng chiều kỳ vọng, và vẫn **2,5×** mốc persona 9,33%.
Đây là bằng chứng rằng copula **áp dụng được cho người chưa thấy**, điều locked test ở P9 sẽ đòi hỏi.

### 6.4 — ★ Rolling-origin **nghiêm ngặt**, đúng nhánh `ca_nhan`

Tại mỗi mốc `t0`: refit **cả tiền xử lý lẫn mô hình** chỉ trên `day ≤ t0`, rồi chấm `day > t0`.

| Mốc | train | test | k | `p@k` | onset *(nhãn toàn cục)* | CI95 |
|---|---:|---:|---:|---:|---:|---|
| 2010-10-25 | 69.657 | 74.759 | 329 | **19,45%** | **13,64%** (3/22) | `[4,7 – 33,3]` |
| 2010-12-18 | 90.416 | 54.000 | 231 | **24,68%** | **13,33%** (2/15) | `[3,7 – 37,9]` |
| 2011-02-11 | 110.493 | 33.923 | 126 | **20,63%** | **0,00%** (0/5) | `[0,0 – 43,4]` |
| 2011-04-07 | — | — | 5 | **bỏ** — dưới 30 ngày dương | — | — |

Trung vị **20,63%**, min 19,45%, max 24,68% — **không suy giảm theo thời gian**, và cao hơn con số 16,02%
mà bản trước trích nhầm từ nhánh `day_du`.

> ✅ **ĐÃ GIẢI THÍCH XONG — và nó không phải "biến động".** *(vòng soát 2026-08-06)*
>
> Bản trước của mục này ghi rằng mốc đầu cho **19,45% · 20,06% · 20,36%** (= **64 / 66 / 67** trên
> `k = 329`) qua ba lần chạy, gọi đó là *"lần thứ ba dự án gặp biến động không tái lập được"* và xếp thành
> **việc chặn P9**. Đo lại thì **ba con số là ba CÁCH DỰNG MA TRẬN**, không phải một phép chạy ba lần:
>
> | Cách dựng, cùng mốc `2010-10-25`, `k = 329` | cột | `p@k` | |
> |---|---:|---:|---:|
> | **A** — nghiêm ngặt: fit tiền xử lý trên đúng cột nhánh, **refit tại mốc** | 44 | **19,45%** | 64/329 |
> | **B** — fit 88 cột rồi lọc *(đường ống `gate.py` cũ)* | 43 | **20,36%** | **67/329** |
> | **C** — nghiêm ngặt nhưng **không** refit tiền xử lý tại mốc | 42 | **27,05%** | 89/329 |
>
> **B khớp chính xác con số 20,36%** vốn bị coi là "lần chạy thứ ba". Và bản A — bản đang dùng — tái lập
> **bit-chính-xác 7/7 lần**, cùng `md5` vector điểm, qua bốn trạng thái tiến trình khác nhau: sạch · sau
> `xao_ngay` 200 hoán vị · sau `user_oof` 5 fold · **sau khi nạp torch và chạy VAE trên GPU**. Ma trận cũng
> ổn định: `n_cot = 44`, `n_dong_hang = 1` (không có đồng hạng ở biên `k`), `cond = 8,9·10³`, hạng đầy
> 44/44 — nên hai giả thuyết thay thế *"cliff của `np.linalg.pinv`"* và *"phá hoà ở biên `k`"* đều **bị loại
> bằng số**, chứ không bằng lập luận.
>
> → Câu *"biến động chỉ xuất hiện khi có phép kiểm khác chạy trước trong cùng tiến trình"* ở bản trước
> **đã bị bác bỏ bằng đo đạc** — **cho riêng `p@k` của rolling-origin**.
>
> 🔴 **ĐÍNH CHÍNH CÙNG NGÀY (2026-08-06, muộn): flake của `test_p6_tuong_lai[g2]` VẪN CÒN SỐNG.**
> Bản sáng nay của mục này viết *"hai flake trước cũng chạy lại 4/4 sạch"*. Tuyên bố đó **thiếu cơ sở**:
> em chỉ chạy **hai tệp test** với nhau, không chạy **toàn bộ** bộ test. Chạy đủ:
>
> | Cách chạy | Kết quả |
> |---|---|
> | chỉ `test_cat_du_lieu_tuong_lai...` | **3/3 xanh** |
> | **toàn bộ `pytest tests/`** | **1 đỏ / 3 lần** — `[g2]`, lệch ở 4 cột họ `domain` |
>
> ⇒ Flake **phụ thuộc thứ tự / trạng thái tiến trình**, và **chưa giải thích được**.
> Đã loại được một giả thuyết hôm nay: *"`sort_values` mặc định không ổn định gây sai `shift(1)`"* —
> **sai**, vì sau `drop_duplicates()` thì bộ ba `(user, muc, tenure)` là **duy nhất** nên không có hoà.
>
> ⚠️ **Vì vậy "hạ khỏi danh sách chặn P9" chỉ áp dụng cho flake rolling-`p@k`, KHÔNG áp dụng cho flake
> này.** `g2` **không** nằm trong cấu hình đã chốt (`ca_nhan` = g3+g5) nên nó không ảnh hưởng kết quả
> hiện tại — nhưng nó **vẫn là điều kiện chặn P9**, vì locked test mở đúng một lần.
>
> ⚠️ **Không** truy được 20,06% thuộc biến thể nào — dự án không phải git repo nên không dựng lại được
> trạng thái mã lúc đó. Giả thuyết tiết kiệm nhất giờ là **nhầm trạng thái mã**, không phải phi tất định.
>
> **Bài học không phải "phải điều tra kỹ hơn".** Nếu mỗi JSON kết quả mang sẵn `diem_md5` + `n_cot` thì hai
> con số khác nhau **lộ ngay** là hai ma trận khác nhau. Guard đó **đã cài** (`co_ban.dau_van_tay`, ghi vào
> `train.py` và `cuon_nghiem_ngat`) — 12 ký tự đổi lấy một vòng điều tra.

★ **Và phép đo đẻ ra một con số mới đáng giữ: không refit tiền xử lý tại mỗi mốc làm `p@k` phồng lên
7,60 điểm** (19,45 → **27,05%**, dòng C). Đó là lượng rò rỉ mà việc refit mua lại được — trước giờ mục này
chỉ nói định tính *"bản đó scaler biết phân phối của tương lai"*.

> 🔴 **ĐÍNH CHÍNH LỚN: "onset suy giảm theo thời gian" phần lớn là HIỆN VẬT ĐO LƯỜNG.** *(2026-08-06)*
>
> Bản trước ghi *"onset suy giảm 15,38 → 11,76 → **0,00%**, xu hướng đi xuống là nhất quán"* và xếp thành
> **ràng buộc chính của P8**. Bốn phép đo cho thấy phát biểu đó **không đứng vững**.
>
> **① Chỉ số đang đếm cả nhãn GIẢ, và càng về sau càng bẩn.** `precision_ngay_khoi_phat` gọi
> `nhan_ngay_khoi_phat` trên **lát cắt test**, mà hàm đó định nghĩa *"ngày dương đầu tiên trong bảng được
> truyền vào"*. Insider đã tấn công **từ trước mốc** vì thế vẫn được gán một "ngày khởi phát" mới — chính
> là ngày giữa chiến dịch đầu tiên rơi vào cửa sổ:
>
> | Mốc | `k'` chỉ số cũ dùng | khởi phát **thật** | nhãn giả |
> |---|---:|---:|---:|
> | 2010-10-25 | 26 | 22 | **4** *(15%)* |
> | 2010-12-18 | 17 | 15 | **2** *(12%)* |
> | 2011-02-11 | 10 | **5** | **5 — một nửa** |
>
> **② Sửa nhãn thì "xu hướng" gần như biến mất:** **13,64% → 13,33% → 0,00%.** Hai mốc đầu **bằng nhau
> trong sai số**; chỉ còn mốc cuối, và nó là **0/5**.
>
> **③ Ba khoảng tin cậy chồng nhau hoàn toàn** — `[4,7–33,3]`, `[3,7–37,9]`, `[0,0–43,4]`. Mỗi khoảng chứa
> điểm ước lượng của hai khoảng kia. Với `n = 5`, bắt thêm **một** ngày là nhảy **20 điểm**.
>
> **④ Ba tập lồng nhau, và các ca bắt được bị CẮT khỏi cửa sổ chứ không bị bỏ sót.** Ngày khởi phát mốc 3
> ⊂ mốc 2 ⊂ mốc 1. Hai trong ba ca bắt được ở mốc 1 (`FMG0527` 05/01 · `MAR0955` 08/02, đều kb1) rơi vào
> **phần train** ở mốc 3 nên **không còn được chấm nữa**.
>
> ★ **Phép kiểm phân tách** (`phan_chung.onset_khoi_phat_muon`) — chấm **cùng 5 ngày khởi phát muộn** bằng
> **cả ba** mô hình, kể cả mô hình huấn luyện ít nhất:
>
> | mô hình huấn luyện đến | train | bắt |
> |---|---:|---:|
> | 2010-10-25 | 69.657 | **0/5** |
> | 2010-12-18 | 90.416 | **0/5** |
> | 2011-02-11 | 110.493 | **0/5** |
>
> **Ba mô hình bằng nhau tuyệt đối.** Mô hình huấn luyện nhiều hơn **không** tệ hơn — tập mục tiêu chỉ co
> lại thành 5 ngày mà **không mô hình nào bắt được**.

⚠️ **Câu đúng, và nó là một câu KHÁC:** không phải *"onset suy giảm theo thời gian"* mà là
***"copula bắt onset của insider khởi phát MUỘN kém hơn insider khởi phát sớm — 0/5"***. Đây mới là giả
thuyết P8 phải kiểm, và nó cần **mẫu lớn hơn** trước khi thành ràng buộc: 5 ca thì `[0,0 – 43,4]` không
loại trừ được cả mức 13% của hai mốc đầu.

⚠️ **Và tên gọi "nghiêm ngặt" vẫn hơi quá.** Ba điều phép kiểm này **chưa** làm:
- **Ba tập test lồng nhau** (`te = ~tr`), không độc lập — nên ba con số không phải ba quan sát độc lập.
  Đúng ra phải dùng cửa sổ tương lai **không chồng lấn** hoặc next-horizon cố định.
- Mỗi mốc cho **44 cột** trong khi cấu hình cuối có **42** — danh sách đặc trưng **đổi theo thời gian**.
- Refit tiền xử lý nhưng **không dựng lại feature store**: các tham số thiết kế đặc trưng như `eps` của
  chế độ 🅐 vẫn **đóng băng từ toàn bộ development**.

  → Tên chính xác hơn: *"rolling-origin nghiêm ngặt ở tầng **mô hình + tiền xử lý**, trên một feature store
  đã dựng theo nguyên tắc nhân quả"*.

### 6.5 — ★ Tải vận hành: `precision@581` **không phải** ngưỡng triển khai

`k = 581` là **số ngày dương của chính tập đang đo** — chỉ biết được khi đã có nhãn. Nó là **thước đo để so
sánh mô hình**, không phải ngưỡng dùng được: SOC thật không biết trước kỳ tới có bao nhiêu ngày tấn công.

**Phân phối tải thực tế của top-581** (410 ngày lịch):

| | trung bình | P50 | P90 | P95 | P99 | max |
|---|---:|---:|---:|---:|---:|---:|
| alert/ngày | 1,42 | 1 | 4 | 5 | **11** | **19** |
| FP/ngày | 1,06 | — | — | 5 | — | **19** |

**162/410 ngày không có cảnh báo nào.** Báo *"trung bình 1,42 alert/ngày"* một mình sẽ che mất việc có ngày
analyst nhận **19** cảnh báo.

**Đường cong ngân sách — đây mới là ngưỡng dùng được:**

| alert/ngày | k | precision | recall ngày |
|---:|---:|---:|---:|
| 2 | 492 | **25,81%** | 21,86% |
| **5** | 1.230 | **25,37%** | **53,70%** |
| 10 | 2.459 | 15,41% | 65,23% |
| 20 | 4.919 | 8,38% | 70,91% |

★ Kết quả vận hành đáng giá nhất: **từ 2 lên 5 cảnh báo/ngày, precision gần như không đổi (25,81 → 25,37%)
nhưng recall tăng hơn gấp đôi (21,86 → 53,70%)**. Nên **5 alert/ngày là điểm vận hành rõ ràng tốt hơn 2**.
Trên 5 thì precision bắt đầu sập.

> ⚠️ **Bảng này vẫn CHƯA phải cơ chế chạy online — hai chỗ phải nói rõ.**
>
> **(1) Nó vẫn dùng phân phối điểm của cả kỳ.** Cách tính là: xếp hạng **toàn bộ 410 ngày** rồi lấy top
> `k = 1.230`. Tức ngưỡng cuối cùng được xác định **sau khi đã thấy điểm của cả tương lai**. SOC thật hôm
> nay không biết điểm của ba tháng sau. Đây là **đường cong ngân sách offline**, không phải ngưỡng triển khai.
>
> **(2) "5 alert/ngày" là mức chuẩn hoá cho TOÀN TỔ CHỨC, không phải cho dev.** Trên development,
> `k = 1.230 / 410 ngày ≈ **3** cảnh báo/ngày` — vì dev chỉ có ~40% dân số. Ghi "5" mà không nói rõ sẽ làm
> người đọc tưởng analyst nhận 5 cảnh báo mỗi ngày trên tập này.
>
> **Phép kiểm vận hành đúng, để làm ở P8:** tại mỗi mốc rolling — fit ngưỡng trên **điểm lịch sử** → **đóng
> băng** ngưỡng → áp vào giai đoạn tương lai → báo alert/ngày, FP/ngày, P95, max. Thêm **cooldown** (tối đa
> một cảnh báo/user/7 ngày) và so với phương án **top-N mỗi ngày**. Chỉ sau đó mới được gọi là ngưỡng vận hành.

### 6.6 — Ablation `g1` ↔ `g4`: xem **§5.2**

### 6.7 — ★ VAE qua **5 seed**: lập luận loại VAE của tôi đã sai nguồn quy kết

> 🔴 **Đính chính.** §4.6 kết luận *"VAE bất ổn — onset quét 0,00 → 26,19% chỉ vì đổi tập fit"*. VAE là mô
> hình **ngẫu nhiên** và tôi chỉ chạy **một seed**, nên mọi so sánh giữa các cấu hình đều **trộn lẫn nhiễu
> khởi tạo với tác động của cấu hình**. Codex chỉ đúng lỗi này. Chạy lại **5 seed × 2 nhánh**:

| nhánh | n | `p@581` trung bình | onset trung bình |
|---|---:|---|---|
| `day_du` | 5 | **24,51% ± 4,02** `[17,90% … 27,88%]` | **10,48% ± 6,21** `[2,38% … 19,05%]` |
| `ca_nhan` | 5 | **29,36% ± 5,06** `[24,27% … 35,97%]` | **4,29% ± 1,06** `[2,38% … 4,76%]` |
| **`ca_nhan` — ma trận nghiêm ngặt** | 5 | **32,22% ± 4,33** | **4,76% ± 2,92** |

⚠️ Hai dòng đầu chạy qua `train.py`, tức đường ống **"fit 88 cột rồi lọc"**. Dòng thứ ba fit **trực tiếp
trên g3+g5**, cùng ma trận mà copula dùng — nên **chỉ dòng thứ ba mới so được** với copula. Kết luận không
đổi: onset vẫn quanh **4–5%**, thấp hơn copula (21,43%) khoảng **4–5 lần**.

⚠️ **Seed gốc `20260805` là ngoại lai ở CẢ HAI nhánh** — và đó chính là seed mà toàn bộ §4 dựa vào:

| | seed gốc | dải 5 seed |
|---|---:|---|
| `day_du` onset | **19,05%** | `[2,38 – 19,05]` — nằm ở **cực trên** |
| `ca_nhan` onset | **0,00%** | `[2,38 – 4,76]` — nằm **ngoài dải, phía dưới** |

Nên phát biểu *"onset của VAE quét 0 → 26% do đổi tập fit"* là **sai nguồn quy kết**: phần lớn dao động đó
là **nhiễu seed**, không phải tác động của contamination hay nhánh.

**Nhưng quyết định loại VAE khỏi vị trí mô hình chính vẫn đứng — với lý do tốt hơn:**

| | copula `ca_nhan` | VAE `ca_nhan` (5 seed) |
|---|---:|---|
| `p@581` | 25,13% | **29,36% ± 5,06** — *cao hơn* |
| onset | **21,43%** | **4,29% ± 1,06** — *thấp hơn 5×, và ổn định thấp* |
| tính tất định | **tất định** | ± 5 điểm `p@k` giữa các seed |

VAE **thắng `p@k`** nhưng onset của nó **thấp một cách nhất quán** (4,29% ± 1,06 — không phải bất ổn, mà là
**ổn định ở mức kém**). Và với ±5 điểm phương sai theo seed, **mọi so sánh một-lần-chạy giữa VAE và copula
đều vô nghĩa** — kể cả bảng §4.5 của chính tài liệu này.

→ Đây là lần thứ **ba** trong P7 mà `p@k` và onset chỉ về hai mô hình khác nhau (sau PCA ở §3.1 và
`vae ca_nhan` ở §4.5).

### 6.8 — ★★ Tương quan copula ↔ VAE: ensemble **đáng làm**, nhưng cách ghép ngây thơ **lặp lại cái bẫy PCA**

Câu hỏi quyết định trước P8: hai mô hình có tìm ra thứ **khác nhau** không? Đo trên 5 seed VAE.

**⚠️ Chỉ số đầu tiên suýt làm tôi kết luận ngược:**

| | giá trị |
|---|---:|
| Spearman **toàn bộ 144.416 dòng** | **0,9258** |
| Spearman **chỉ trên 581 ngày dương** | **0,3010** |

Đọc dòng đầu một mình thì hai mô hình gần như trùng nhau và ensemble vô nghĩa. **Sai** — tương quan toàn bộ
bị chi phối bởi **99,6% dòng ÂM**, nơi cả hai đều cho điểm thấp và đồng ý với nhau một cách tầm thường.
Trên **những dòng thật sự quan trọng**, tương quan chỉ **0,26**.

> 🔴 **Bản đầu của mục này ghép SAI CÁCH, và nó đổi kết luận.** Tôi tính
> `metric(copula + VAE_seed_i)` cho từng `i` rồi **lấy trung bình 5 metric**. Đó là *"hiệu năng trung bình
> của một ensemble 2 mô hình"*, **không phải** ensemble của 5 seed. Trung bình **điểm** làm giảm nhiễu seed;
> trung bình **metric** thì không. Cách đúng: hiệu chỉnh phân vị từng seed → **trung bình thành MỘT tín hiệu
> VAE** → mới ghép với copula.

**Chúng bắt được những thứ khác nhau** *(VAE = ensemble 5 seed đã gộp điểm)*:

| | ngày dương bắt được |
|---|---:|
| copula (tất định) | **146** |
| VAE-ensemble | **215** |
| chỉ copula bắt | 64 |
| chỉ VAE bắt | 133 |
| **hợp** | **279** |

Chồng lấn top-581 là **287** ô, **Jaccard 0,328** — hai danh sách trùng nhau **một phần ba**.

⚠️ **"Hợp bắt 279" KHÔNG so trực tiếp được với "146 của copula".** Tập hợp có **875** cảnh báo, tức lớn hơn
ngân sách `k = 581` rất nhiều; precision của nó chỉ **31,89%**. Hợp là **trần về độ bổ sung tín hiệu**,
không phải kết quả ở cùng ngân sách. Con số so được là dòng dưới đây.

**Ghép đúng cách, ở CÙNG ngân sách `k = 581`:**

| | `p@581` | onset |
|---|---:|---:|
| copula một mình | 25,13% | **21,43%** |
| **gộp phân vị với VAE-ensemble** | **30,98%** ↑ **+5,85** | **19,05%** ↓ −2,38 |

★ **Ghép đúng cách giữ lại được onset.** Bản ghép sai trước đó cho onset **13,81%** (mất 7,6 điểm); bản đúng
chỉ mất **2,38 điểm** trong khi `p@k` tăng **5,85**. Nói cách khác: phần lớn "cái bẫy PCA" mà tôi cảnh báo ở
bản trước **là hiện vật của cách ghép sai**, không phải tính chất của ensemble.

> 🔴 **ĐÃ BỊ BÁC MỘT PHẦN BỞI §6.11 — đọc trước khi trích dòng dưới.** Ngoài mẫu, `+5,85` điểm co lại
> còn **+0,16**, onset **không mất gì**, và cái giá thật rơi vào một trục mà đoạn dưới **không theo dõi**:
> tập trung `role` **4,88×** so với trần **2,00**. Đoạn dưới đúng khi đòi *một ràng buộc*; nó sai khi đoán
> ràng buộc đó là onset.
>
> **Hệ quả cho P8 — nhẹ hơn bản trước nhưng vẫn là ràng buộc:** ensemble **đáng làm**, nhưng vẫn phải
> **theo dõi onset như một ràng buộc**, không phải một ghi chú: đánh đổi −2,38 điểm onset để lấy +5,85 điểm
> `p@k` là **một quyết định phải nói rõ**, không được để nó xảy ra âm thầm. Và mọi con số VAE trong ensemble
> phải là **ensemble ≥5 seed gộp ĐIỂM**, không bao giờ một lần chạy và không bao giờ trung bình metric.

### 6.9 — ⚠️ Nguy cơ **overfit lựa chọn mô hình** — thứ `so_vong.json` không đếm được

Mô hình không dùng nhãn khi fit. **Nhưng người thì dùng nhãn để chọn mô hình.** Tới giờ đã nhìn nhãn qua:

**8** mô hình × **2** ma trận × **3** contamination × **5** nhánh × **2** loại điểm — cộng các phép kiểm ở
§6 — tất cả trên **cùng 42 insider** của development.

`so_vong.json` ghi *"vòng 1/3"*, nhưng nó chỉ là một **bộ đếm thủ công**: nó không đếm số lần nhìn nhãn,
cũng không đếm số quyết định đã bị đổi vì nhìn nhãn. Nó chặn được người cố tình tinh chỉnh nhiều vòng, nó
**không** đo được phơi nhiễm so sánh bội thật sự.

> **Hệ quả tác nghiệp, đã áp dụng từ §6:** các vòng còn lại **không** được dùng để *tìm cấu hình đẹp hơn*.
> Chỉ được dùng để **cố làm cấu hình đã chốt đổ**. Đó là lý do §6 gồm toàn phép kiểm thiết kế để bác bỏ,
> và tại sao ablation ở §5.2 chỉ có **2 nhánh** với hướng đọc **khai báo trước**, thay vì quét cả 6 tổ hợp
> rồi chọn số đẹp.

### 6.10 — ⚠️ Điều các phép kiểm này **KHÔNG** chứng minh

| Câu hỏi | Trạng thái |
|---|---|
| Mô hình có nhận ra **ngày** có hành vi độc hại không? | ✅ có — §6.1, §6.3 |
| Có dùng được cho **người chưa thấy** không? | ✅ có — §6.3 |
| Có còn đúng khi chỉ nhìn **quá khứ** không? | ✅ `p@k` có; ⚠️ **onset thì chưa** — §6.4 |
| Có **cảnh báo sớm** không? | ❌ **chưa chứng minh được** — xem dưới |
| Có loại trừ hoàn toàn persona không? | ❌ không — còn ~19,2% — §6.1 |
| Có tổng quát ra ngoài CERT không? | ❌ chưa biết — P11 |

> 🔴 **`TTFA = 0` KHÔNG có nghĩa là cảnh báo sớm.** Đặc trưng gộp theo **cả ngày**, nên điểm của ngày `D`
> dùng luôn các sự kiện độc hại **của chính ngày `D`**. Phát hiện "đúng ngày" nghĩa là **sau khi việc đã xảy
> ra trong ngày đó**. Bài toán hiện tại phải gọi đúng tên: **xếp ưu tiên cuối ngày**, không phải **cảnh báo
> sớm**.
>
> Riêng với kb2 (kéo **45–59** ngày) thì bắt đúng ngày đầu vẫn có giá trị thật ở mức **chiến dịch** — sớm so
> với toàn cuộc tấn công, dù không sớm so với ngày đó. Phải nói **cả hai vế**, không được chỉ nói vế thuận.
>
> Muốn tuyên bố cảnh báo sớm thì phải đổi đơn vị chấm: cửa sổ **theo giờ**, hoặc **prefix theo sự kiện**
> (chỉ dùng dữ liệu trước sự kiện độc hại đầu tiên). Đó là một thiết kế khác, chưa làm.

---

### 6.11 — ★★ P8 GĐ3: §6.8 nói *"ensemble đáng làm"*. Ngoài mẫu, nó **không**.

§6.8 là mục duy nhất của §6 đưa ra một **khuyến nghị hướng tới tương lai** thay vì một phép kiểm. Nó dựa trên số **in-sample** và kết luận: `p@k` **+5,85** đổi lấy onset **−2,38** ⇒ *đáng làm, nhưng phải theo dõi onset như một ràng buộc*. GĐ3 chạy đúng cấu hình đó qua **5 fold user-OOF** và trả về hai điều.

#### Điều thứ nhất: lợi ích biến mất

| | in-sample | **OOF** | khoảng cách |
|---|---:|---:|---:|
| `copula` `p@k` | 25,37% | **24,72%** | +0,65 |
| `vae` `p@k` | 30,49% | **27,72%** | +2,76 |
| `F1` `p@k` | 25,85% | **24,88%** | +0,98 |

`F1` hơn `copula` đúng **+0,16** điểm ngoài mẫu, và onset **bằng nhau** (9/42 so với 9/42).

⚠️ **Không phải vì mô hình không tổng quát.** Khoảng cách in-sample ↔ OOF nhỏ ở cả ba (`copula` +0,65, `F1` +0,98, `VAE` +2,76). Cả ba đều tổng quát tốt. Cái biến mất là **khoảng cách giữa chúng** — và đó chính là điều §6.8 đo trên in-sample rồi ngoại suy.

> ★ **Bài học về phương pháp:** §6.8 so hai con số in-sample với nhau và kết luận về **hiệu** của chúng. Hai ước lượng đều lệch lên, nhưng **lệch không bằng nhau** — `VAE` lệch +2,76 còn `copula` chỉ +0,65. Hiệu của hai số lệch khác nhau là một đại lượng **không có nghĩa**, và không phép kiểm nào ở §6 bắt được vì tất cả đều đo **từng mô hình một**.

#### Điều thứ hai: cái giá nằm ở một trục §6.8 **không theo dõi**

§6.8 dặn *"theo dõi onset như một ràng buộc"*. Onset **không hề mất** ngoài mẫu. Thứ mất là **tập trung cảnh báo** — trục mà §6.8 không nhắc tới một lần nào:

| *(cùng nhánh `ca_nhan`, cùng 42 cột, cùng fold)* | lift `role` | top-5 user | onset |
|---|---:|---:|---:|
| `copula` một mình | **1,19×** | 9,43% | 9/42 |
| `VAE` 5 seed | **5,55×** | 14,80% | 5/42 |
| **gộp phân vị (F1)** | **4,88×** | 12,36% | 9/42 |

**Trần đã đăng ký: lift `role` ≤ 2,00 · top-5 ≤ 12,00%.** `F1` trượt **cả hai**.

`VAE` một mình đạt `p@k` cao hơn `copula` **+3,01** điểm — mức cải thiện lớn nhất đo được ở tầng mô hình
trong cả bước 6 lẫn bước 7 — nhưng nó **trượt 3/7** guardrail. Đây chính là lý do hợp đồng đo lường có
**bốn tầng** chứ không một: một mô hình có thể mua `p@k` bằng cách hy sinh những thứ mà `p@k` không nhìn thấy.

⚠️ **Đừng nhầm `+3,01` này với `+3,01` của tầng risk score** (§12.4 của `REPORT.md`, `ENSEMBLE-PLAN` §6.6).
Hai con số **trùng nhau ngẫu nhiên** và đo hai thứ hoàn toàn khác: một là `VAE` so với `copula` ở cùng ngân
sách OOF, một là `S_tich_luy` R3 so với hàng tức thời ở cùng số cảnh báo.

> 🔴 §6.8 đúng khi nói *"phải có một ràng buộc, không được để đánh đổi xảy ra âm thầm"*. Nó **sai** ở chỗ đoán ràng buộc đó là onset. Đánh đổi thật là **precision đổi lấy độ hẹp của tập người bị nhắm** — `VAE` đạt `p@k` cao nhất trong ba (27,72%) bằng cách dồn cảnh báo vào một `role` (5,55×). Đó là dạng rò rỉ persona mà `Weaknesses.md` §7 đo được **75,7%**, và nó xuất hiện **ở tầng mô hình** chứ không ở tầng đặc trưng — xem `FEATURE-PLAN.md` §13.6.

#### Hệ quả đã đăng ký trước

Đăng ký `dang_ky_p8b.json` §1.1 định nghĩa *"sụp"* = trượt ≥ 1 trong 7 guardrail **trên số OOF**. `copula` qua sạch cả năm ngưỡng tuyệt đối; `VAE` trượt 3 (onset, top5, lift_role); `F1` trượt 2 (top5, lift_role). ⇒ **dòng 1: *"vấn đề ở VAE"*** ⇒ **bỏ nhánh `copula + vae + X`** ở GĐ5.

★ Điều này **không** phủ định §6.7. §6.7 sửa một lập luận **sai nguồn quy kết** (*"VAE bất ổn"* — thật ra là nhiễu seed) và nó vẫn đúng. GĐ3 loại `VAE` khỏi ensemble bằng một lý do **khác hẳn và đo được**: không phải bất ổn, mà là **tập trung persona**. Đường đi từ §4.6 *(sai)* → §6.7 *(sửa)* → §6.11 *(đúng lý do)* là ví dụ rõ nhất trong dự án về việc **một kết luận đúng vì lý do sai vẫn phải bị bác**.

⚠️ **Và điều này KHÔNG nói `copula` đơn là đủ tốt.** Nó chỉ nói `copula + VAE` không hơn `copula`. Câu hỏi *"có mô hình nào bổ sung thật cho `copula` không"* vẫn mở, và GĐ4 (`--phep tham_do`, sàng **không nhãn**) là phép còn lại duy nhất trả lời được.

---

### 6.12 — 🔴 P8 GĐ4: cấu hình đã chốt **trượt cổng ổn định không-nhãn của chính dự án**

§5.1 chốt `copula` Gauss · nhánh `ca_nhan` · contamination ① · điểm `tho`. GĐ4 của bước 7 cho cấu hình đó đi qua **cổng ① — hợp lệ & ổn định, hoàn toàn không nhãn** — và nó **trượt**.

| tầng 4A | giá trị | ngưỡng | |
|---|---:|---:|---|
| `tai_lap` | True | — | ✅ |
| `co_nan` | False | — | ✅ |
| `ty_le_phan_biet` | 0,2738 | ≥ 0,01 | ✅ |
| **`top5_ty_le`** *(tập trung cảnh báo)* | **0,2800** | ≤ 0,2500 | ❌ |

Nó trượt **đúng một mục**; ba mục còn lại đều qua.

#### Ngưỡng không sai hiệu chuẩn — đã kiểm

Đo `top5` của **cả 48 ứng viên** chạy được: trung vị **0,2055**, **30/48** qua ngưỡng. Cấu hình đã chốt xếp thứ **34/48** từ thấp lên — nó nằm ở **nửa tệ hơn**.

#### Và một mẫu hình hệ thống trên trục `bien_doi_diem`

| | trung vị `top5` | qua ngưỡng |
|---|---:|---:|
| **`khoi_phat`** | **0,1418** | **24/24** |
| `tho` | 0,3400 | 6/24 |

> ★ `diem_khoi_phat` chuẩn hoá mỗi user so với trung vị trượt của **chính họ**, nên một người vốn luôn cao thôi không còn chiếm bảng. **Phân tán cảnh báo là hệ quả CẤU TẠO.**

#### Ba điều mục này KHÔNG nói

⚠️ **Không** nói `khoi_phat` phát hiện tốt hơn — phép đo này **không nhìn nhãn**, nên nó không có ý kiến gì về `p@k` hay onset.

⚠️ **Không** nói §5.1 chọn sai. §5.1 chọn theo `p@k`/onset **có nhãn**, ở `k = 581`, trên toàn dev. GĐ4 đo **tập trung cảnh báo** ở `k = 275` trên một lát probe 2,4 tháng. **Khác trục, khác cổng, khác `k`** — hai kết quả không mâu thuẫn nhau.

⚠️ **Không** được coi việc đổi hạt giống *(`dang_ky_p8d`, băm trước khi chạy lại)* là đã xử lý xong. Nó làm GĐ4 chạy tiếp được; nó **không xoá** việc cấu hình sản xuất không qua nổi cổng ổn định.

#### Nhưng nó nói một điều, và điều đó nhất quán với §6.11

Đây là lần thứ **ba** trong bước 7 mà **tập trung cảnh báo** là thứ hạ một cấu hình, và lần này là ở một **giao thức hoàn toàn không nhãn**:

| | phép đo | nhìn nhãn | kết quả |
|---|---|---|---|
| §6.11 | 7 guardrail trên OOF | có | `F1` trượt `top5` + `lift_role`; nguồn là `VAE` |
| `FEATURE-PLAN` §13.6 | cùng 42 cột, ba mô hình | có | `copula` 1,19× · `VAE` 5,55× |
| **§6.12** | cổng ① tầng 4A | **không** | `tho` 6/24 qua · `khoi_phat` 24/24 |

> ★★ Ba giao thức độc lập, cùng chỉ vào một trục. `MODEL-PLAN` §3.1 nói *"không được báo `precision@k` một mình"* vì lý do lý thuyết; **tập trung cảnh báo** nay là chỉ số đã ba lần bắt được thứ mà `p@k` không thấy.

⇒ Chi tiết và shortlist: [`ENSEMBLE-PLAN.md`](ENSEMBLE-PLAN.md) §6.12.

---

## §7 — Nhật ký đính chính

Mọi mục dưới đây là chỗ **phép đo lật lại tuyên bố của chính báo cáo này**. Ghi lại vì trong dự án này,
lịch sử của một kết luận sai cũng là dữ liệu.

| # | Tuyên bố ban đầu | Phép đo cho thấy | Mức |
|---|---|---|---|
| 1 | *"ECOD(gốc) ≡ ECOD(rank), vì CDF thực nghiệm chính là thứ hạng"* | **Sai** — 14,46% vs 12,91%. Chỉ **hai thành phần đuôi** bất biến (Spearman 0,99995); thành phần **theo skew** thì không, vì **16/88** cột đổi dấu skew. Lý do: ma trận hoà nhiều (13 cột nhị phân + nhiều cột đếm) nên phép đổi thứ hạng **không làm phẳng** được phân phối biên | 🔴 |
| 2 | *"Mất cân bằng phương sai có hại → rank sẽ giúp"* | **Sai** — rank làm `p@k` **tệ đi** ở mọi mô hình | 🟠 |
| 3 | *"Rank tệ vì cột phương sai lớn chính là cột nhiều tín hiệu"* | **Cũng sai** — Spearman giữa phương sai cột và `p@581` riêng của cột đó là **−0,05** | 🟠 |
| 4 | — | **Kết luận đúng (§3.4):** rank **đổi loại tín hiệu**, không đổi chất lượng. 59 cột ↔ "đang bị tấn công"; 29 cột ↔ "ngày khởi phát" | ✅ |
| 5 | Cặp chẩn đoán "HBOS ↔ COPOD" | COPOD ≈ ECOD (cùng tác giả, bản kế nhiệm) → cặp vô nghĩa. Thay bằng **copula Gauss** và **đổi tên** | 🟠 |
| 6 | `diem_khoi_phat` điền hằng số 0,0 cho ngày đầu | **Cổng metadata bắt ngay lượt chạy đầu**: `== 0` ⇔ `tenure == 90`, **584/584** ô — đúng lớp lỗi §13.4.10. Sửa: so với **trung vị dân số** thay vì hằng số | 🔴 |
| 7 | VAE 200 epoch cho p@581 = 23,92% | Chạy tới hội tụ (**epoch 408**, patience): p@581 tụt còn **20,65%** nhưng onset **↑ 19,05%** và incident **↑ 41/42**. Lấy bản hội tụ theo đúng cam kết đăng ký trước — quay về 200 vì số đẹp hơn là **chọn theo nhãn** | 🟠 |
| 8 | §8c biến thể ③ *"fit trên vùng neo tenure 1–60"* | **Bất khả thi từ vòng 6**: risk set bắt đầu từ tenure 90 nên `tenure < 60` chọn **0 dòng**. Chỉ lộ ra khi `LedoitWolf` ném lỗi. Định nghĩa lại thành `tenure ∈ [90, 150)`; thêm `assert` mặt nạ ≥ 1.000 dòng | 🔴 |
| 9 | Rolling-origin nhận mốc có **≥ 5** ngày dương | Mốc thứ tư của dev chỉ có **k = 5** → `precision@5` nhảy bậc **20 điểm**, kết quả 0,00% là hiện vật thuần tuý và nó kéo `min` của cả bảng xuống. Nâng ngưỡng lên **30**, và **ghi rõ mốc bị bỏ** thay vì lặng lẽ loại. Hệ quả: trung vị `copula` 15,55% → **16,02%**, `knn` 8,19% → **10,82%** — tức kết luận *"kNN gãy dưới mốc"* của tôi là **sai**, do chính ngưỡng lỏng đó | 🟠 |
| 10 | Cổng chạy VAE với `epochs` mặc định 200 | **Confound**: ô `day_du` đã có sẵn bản **hội tụ** (408 epoch) nên sẽ bị bỏ qua, còn 8 ô kia chạy 200 epoch → chênh lệch giữa các nhánh **trộn lẫn** tác động của nhánh đặc trưng với tác động của độ dài huấn luyện. Bắt được trước khi đọc bảng; đặt trần 1000 cho **mọi** ô để patience quyết định đồng đều | 🟠 |

### Vòng phản biện với Codex (2026-08-05) — 4 điểm

| # | Tuyên bố của tôi | Phép đo cho thấy | Mức |
|---|---|---|---|
| 11 | *"**Nhóm 4** đo ra là có hại"* — viết thành phát hiện tiêu đề trong **bốn** tài liệu | **Sai về logic**: phép so `day_du → phan_du` bỏ **đồng thời g1 và g4**, không quy được cho nhóm nào. Ablation tách hai biến (§5.2): thủ phạm là **nhóm 1**; nhóm 4 **trung tính** (24,78% vs 24,96%, onset y hệt) | 🔴 |
| 12 | Rolling-origin **16,02%** làm bằng chứng ổn định cho cấu hình `ca_nhan` | `gate.py` hard-code nhánh **`day_du`** — con số đó **không đo cấu hình đã chốt**. Đo lại nghiêm ngặt: trung vị **20,63%**. *Kết luận mạnh hơn, nhưng điều đó không làm bản sai bớt sai* | 🔴 |
| 13 | Dùng ma trận "fit 88 cột rồi lọc lấy 42" cho nhánh `ca_nhan` | Bộ lọc dư thừa và scaler của bản 88 cột **đã nhìn thấy g1/g2/g4** → *chọn cột nào sống sót* là quyết định có thông tin của cả 88 cột. Bản nghiêm ngặt cho **25,13%** thay vì 24,96%. §6 dùng bản nghiêm ngặt | 🟠 |
| 14 | *"`lift_role` 1,25× nên mô hình gần như không học persona"* | **Chưa đủ** — `lift_role` chỉ trả lời *"cảnh báo có dồn vào một **role** không"*, không trả lời *"mô hình có nhận ra chính những **user** insider không"*. Codex đo: **67/436** FP rơi vào ngày âm của insider = **15,37%**, trong khi ngày âm insider chỉ chiếm **3,92%** → lift **3,92×**. Tôi tái lập đúng con số | 🟠 |

### Vòng phản biện Codex #2 (2026-08-05) — 6 điểm

| # | Tuyên bố của tôi | Phép đo cho thấy | Mức |
|---|---|---|---|
| 15 | **User-OOF = 28,06%** | **Sai cao ~4,3 điểm.** Fold **không phân tầng** (lệch 4,6× số ngày dương: 207 vs 45) **và** ghép thẳng điểm của 5 copula khác thang. Sửa cả hai + lặp 5 lần chia: **23,72%** `[22,72–24,61]`. ⚠️ Dấu hiệu tôi bỏ qua: OOF **cao hơn** in-sample là chuyện đáng ngờ ngay từ đầu, tôi lại coi là điểm mạnh (§6.3) | 🔴 |
| 16 | **Ensemble ghép 5 seed** | **Ghép sai cách**: tôi trung bình **metric** của 5 ensemble 2-mô-hình, không phải ensemble của 5 seed. Trung bình **điểm** mới giảm nhiễu seed. Sửa lại: onset chỉ mất **2,38** điểm chứ không phải **7,6** — tức phần lớn "cái bẫy" tôi cảnh báo **là hiện vật của cách ghép sai** (§6.8) | 🔴 |
| 17 | *"tiền triệu, **không phải** persona"* | **Quá chắc chắn** với 26 cảnh báo. Bổ sung số insider tạo ra chúng (**15/42** — phân tán, nên giả thuyết mạnh hơn tôi tưởng), nhưng hạ giọng thành *"phù hợp với tín hiệu gần thời điểm tấn công hơn là persona cố định"*, và liệt kê 4 phép kiểm còn thiếu (§6.2) | 🟠 |
| 18 | *"19,2% là **persona**"* | Phần dư sau khi xáo **không phải** một phép tách sạch — nó gộp cả persona **lẫn** khác biệt về **mật độ nhãn** giữa các user (kb2 có 26–35 ngày dương/người, trung vị toàn bộ là 4). Phát biểu đúng: *"baseline xáo giải thích ~19,2% precision quan sát được"* (§6.1) | 🟠 |
| 19 | *"rolling-origin **nghiêm ngặt**"* | Vẫn quá mạnh: ba tập test **lồng nhau**, mỗi mốc cho **44 cột** thay vì 42, và **eps** vẫn đóng băng từ toàn bộ dev. Đổi tên thành *"nghiêm ngặt ở tầng mô hình + tiền xử lý, trên feature store dựng theo nguyên tắc nhân quả"* (§6.4) | 🟠 |
| 20 | *"**5 alert/ngày** là điểm vận hành"* | Vẫn xếp hạng **toàn bộ 410 ngày** rồi lấy top-k ⇒ dùng phân phối điểm của **cả tương lai**. Là **đường cong offline**, không phải ngưỡng online. Và "5" là mức **toàn tổ chức**; trên dev là **≈3** alert/ngày (§6.5) | 🟠 |

### Vòng soát rò rỉ dữ liệu (2026-08-06) — 4 điểm

| # | Tuyên bố của tôi | Phép đo cho thấy | Mức |
|---|---|---|---|
| 21 | *"`p@k` mốc rolling đầu **không tái lập được** — lần thứ ba, phải điều tra trước P9"* | **Không phải biến động.** 19,45 / 20,36% là **hai cách dựng ma trận** (44 vs 43 cột); dòng C cho thấy còn một biến thể thứ ba (**27,05%**, 42 cột, không refit tiền xử lý). Bản đang dùng tái lập **bit-chính-xác 7/7** qua bốn trạng thái tiến trình kể cả sau VAE trên GPU. Hạ khỏi danh sách chặn P9; cài `diem_md5`/`cot_md5` để lớp lỗi này tự tố cáo (§6.4) | 🔴 |
| 27 | *"hai flake trước cũng chạy lại **4/4 sạch**"* — viết cùng ngày, cùng mục 21 | **Thiếu cơ sở, và sai.** Em chỉ chạy **hai tệp test** với nhau chứ không chạy **toàn bộ** bộ test. Chạy đủ: `test_p6_tuong_lai[g2]` **đỏ 1/3 lần** ở chế độ toàn bộ, **xanh 3/3** khi chạy riêng ⇒ flake **phụ thuộc thứ tự/trạng thái** và **vẫn còn sống**. Giả thuyết *"sort không ổn định"* đã bị loại (sau `drop_duplicates` thì `(user, muc, tenure)` là duy nhất). **`g2` không nằm trong cấu hình đã chốt** nên không ảnh hưởng kết quả, nhưng **vẫn là điều kiện chặn P9** (§6.4) | 🔴 |
| 22 | `diem_khoi_phat` *"đóng băng trung vị từ dev, P9 truyền vào"* | **Lời hứa không có gì thực hiện.** `nen_dan_so=None` tự ước lượng trên chính tập đang chấm, `train.py` **không ghi giá trị đó ra đĩa** ở đâu, và không `assert` nào bắt nếu quên truyền → ở P9 sẽ là **fit một transform trên locked test**. Đây là transform **duy nhất** trong đường ống không có artefact (so với `tien_xu_ly.json`, `feature_design.json`). Ảnh hưởng **584/144.416 ô** — nhưng đúng 584 ô ở `tenure == 90` | 🔴 |
| 23 | `check_doc` **963/963, 0 vấn đề** | **Cổng mù cả một mảng.** `REPORT.md` — tài liệu trình mentor — không được nối với JSON nào của bước 6, nên vẫn mang **28,06% · 261,8 · 29,74% / 13,81%** sau khi tài liệu này đã đính chính. §5.1 mục 3 của **chính tài liệu này** cũng còn 0,9101 / 0,2637, nguồn là `tuong_quan.json` — artefact **mồ côi** | 🔴 |
| 24 | `iqr_zero` dùng để chia chế độ 🅐/🅑 của nhóm 3 | Đo trên **cả 1.000 user**, trong khi `eps` cùng tệp đã được lọc về dev — **cùng loại "rò rỉ locked test"** mà `g3_personal.py` từng gọi tên. Đo lại chỉ trên **600 user dev**: **phân hoạch không đổi** (vẫn 7 cột 🅑 / 4 cột 🅐), lệch lớn nhất **1,19 điểm**, khoảng trống quanh ngưỡng **51,46 điểm** — nhỏ hơn khoảng trống **43 lần**. **Vi phạm nguyên tắc, không vi phạm kết quả** | 🟠 |
| 28 | *"onset **cao nhất** trong các cấu hình ổn định"* (§5.1) | **Không phải cao nhất** — hạng **5/32** trong các cấu hình tất định · contamination ①, và **cả 4 cấu hình trên nó dùng ma trận `rank`**. Tính từ *"ổn định"* đang thay cho một bảng chưa được viết. Phát biểu đúng: **thoả hiệp tốt nhất trên bốn tầng metric**, không phải cực đại onset. ★ Hệ quả: P8 ghép `copula` + `vae` **cùng** trên `goc`, **bỏ qua trục `rank`** mà §3.4 của chính tài liệu này đã đo là *"đổi LOẠI tín hiệu"* | 🔴 |
| 29 | *"`cong_hop_le_on_dinh` đã viết và đã test"* ⇒ ngầm hiểu là đã dùng | **Test đơn vị xanh KHÔNG chứng minh hàm được gọi.** Hàm có test riêng và xanh suốt, nhưng **không chỗ nào gọi nó** — `--phep tham_do` chưa tồn tại. Cả một nhánh thí nghiệm biến mất trong khi **174 test vẫn xanh**. ⇒ Từ nay mọi nhánh CLI phải có **test đường ống**: chạy được end-to-end và sinh artefact **không rỗng** | 🔴 |
| 30 | *"đã có `assert` nên con số đăng ký được code cưỡng chế"* | **`assert` đếm nhầm đại lượng.** `assert n_fit_that == n_cau_hinh_fit` đếm số **ứng viên** có `bien_doi_diem == "tho"` — một đại lượng suy ra từ chính cấu trúc danh sách, nên nó bằng 44 **dù runtime fit 44 hay 88 lần**. Nó xanh vĩnh viễn. ⇒ Quy tắc: `assert` đối chiếu đăng ký phải đọc **bộ đếm của thứ đã xảy ra**, không đọc lại thứ vừa dựng ra | 🔴 |
| 31 | *"cờ `ablation_chi_de_chan_doan = True` khoá bảng ablation"* | Cờ được đặt trong khi **không dòng ablation nào được tính**. Một lá cờ báo *"tôi không làm sai"* không chặn được gì — nó chỉ làm người đọc tin rằng có một bảng đã được kiểm soát. ⇒ Quy tắc: khoá phải nằm **cùng dòng với con số nó khoá** (`eligible_for_promotion` gắn vào từng dòng), không nằm ở một trường riêng cạnh đó | 🟠 |
| 32 | §6.8 *"ensemble **đáng làm**"* | **Kết luận rút từ HIỆU của hai số in-sample.** Cả `copula` lẫn `VAE` đều lệch lên so với ngoài mẫu, nhưng **lệch không bằng nhau** (`VAE` +2,76 · `copula` +0,65), nên hiệu `+5,85` là một đại lượng **không có nghĩa** — ngoài mẫu nó còn **+0,16**. ⚠️ Không phép kiểm nào ở §6 bắt được, vì **tất cả đều đo từng mô hình một**; cần một phép đo **cùng fold cùng ô cho cả ba**. ⇒ §6.11 | 🔴 |
| 33 | §6.8 *"phải theo dõi **onset** như một ràng buộc"* | **Đúng về nguyên tắc, sai về trục.** Ngoài mẫu onset **không mất gì** (9/42 ↔ 9/42). Cái mất là **tập trung cảnh báo** — lift `role` **4,88×** so với trần **2,00** — một trục §6.8 không nhắc tới lần nào. ⇒ Quy tắc: khi khai báo *"phải theo dõi một ràng buộc"*, phải liệt kê **đủ bốn tầng** của §3.1 chứ không chọn ra một tầng theo trực giác | 🟠 |
| 34 | §5.1 *"chốt `copula`/`ca_nhan`/`tho`"* — ngầm hiểu là cấu hình đã qua mọi phép kiểm | **Chưa từng có phép kiểm ổn định KHÔNG NHÃN nào chạy trên nó** cho tới P8 GĐ4, và khi chạy thì nó **trượt** (`top5` 0,2800 > 0,25). ⇒ Bước 6 chọn bằng bốn tầng metric **có nhãn**; nó không có khái niệm về ổn định bootstrap / ổn định thời gian / tập trung ở ngân sách nhỏ. Hai bộ tiêu chí, và chỉ một bộ từng được áp | 🔴 |
| 35 | *"tập trung cảnh báo là chỉ số phụ"* | Nó đã **ba lần** hạ một cấu hình, ở **ba giao thức độc lập** — §6.11 (OOF có nhãn) · `FEATURE-PLAN` §13.6 (cùng cột, khác mô hình) · §6.12 (cổng ① **không nhãn**). Không chỉ số nào khác trong dự án có thành tích đó. ⇒ Nâng lên ngang hàng với `p@k` và onset trong mọi bảng báo cáo từ P9 | 🟠 |
| 26 | *"**onset suy giảm** 15,38 → 11,76 → 0,00% — ràng buộc chính của P8"* | **Phần lớn là hiện vật đo lường.** `precision_ngay_khoi_phat` tự suy nhãn trên **lát cắt**, sinh ra nhãn khởi phát **giả** cho insider đã tấn công từ trước mốc — **4/26 · 2/17 · 5/10** (mốc cuối một nửa). Nhãn toàn cục cho **13,64 → 13,33 → 0,00%**, hai mốc đầu bằng nhau; CI95 Wilson **chồng nhau hoàn toàn**; ba tập **lồng nhau** và 2/3 ca bắt được ở mốc 1 bị **cắt vào phần train**. Phép kiểm phân tách: cùng 5 ngày khởi phát muộn → **0/5 ở cả ba mô hình**. Câu đúng là câu khác: *"onset của insider khởi phát **muộn** kém hơn"*, và cần mẫu lớn hơn (§6.4) | 🔴 |
| 25 | *"nhóm 4 nằm **ngoài** mọi cổng chống rò rỉ thời gian vì được miễn trừ"* | **Chính tôi đọc sai, ở vòng soát này.** Docstring của `kiem_khong_dung_tuong_lai` viết vậy, nhưng **mọi chỗ gọi đều truyền danh sách miễn trừ rỗng** và g4 **qua được** phép kiểm — xáo ngày `> t` không đổi được thống kê peer của ngày `< t`. Suýt nữa tôi nối trường manifest mới vào làm danh sách miễn trừ mặc định, việc đó sẽ làm `test_nhom_4_...` **rỗng ruột mà vẫn xanh**. Khoảng trống thật chỉ là **khai báo**: tính chất "đọc dữ liệu người khác" không được ghi ở đâu. Đã thêm trường `dung_du_lieu_nguoi_khac` + phép kiểm **chéo user** đối xứng, đối chiếu **hai chiều** (g3/g5 khai `không` → không đổi ✓ · g4 khai `có` → có đổi ✓) | 🟠 |

⚠️ **Chỗ tôi phản biện lại Codex, và dữ liệu ủng hộ tôi:** Codex đọc con số gộp *"cảnh báo trên ngày
pre-attack 0,837% vs user lành 0,267%, lift 3,14×"* như dấu hiệu persona chưa loại trừ. Phân rã theo khoảng
cách (§6.2) cho thấy **3,14× đó gần như hoàn toàn do khoảng 1–14 ngày trước tấn công tạo ra**; từ 15 ngày
trở đi tỉ lệ **bằng mức nền**. Persona thì phải cao **đều** ở mọi khoảng cách. Cộng với §6.1 (xáo ngày làm
precision sập 25,13% → 4,83%), kết luận đúng là: **persona tồn tại nhưng chiếm ~19,2%, không phải nguồn
tín hiệu chính**. Một con số gộp không phân biệt được hai giả thuyết — phải phân rã mới thấy.

**Ba điều rút ra:**

1. **Bốn trong tám mục trên do phép đo phát hiện, không do đọc lại code.** Cùng khuôn mẫu với vòng 5–6 của
   `FEATURE-PLAN.md`: lỗi nguy hiểm ở đề tài này không làm mã gãy.
2. **Mục 6 và 8 là hai lỗi mà cổng tự động bắt được** — cổng lối tắt metadata và `assert` mặt nạ. Mục 8 cho
   thấy giá trị của việc **gây lỗi sớm và nói rõ lý do**: nếu không có `assert`, thông báo mà người dùng
   nhận được là *"Found array with 0 sample(s)"* từ `LedoitWolf`, không liên quan gì tới nguyên nhân.
3. **Mục 2 và 3 sai vì đo nhầm chỉ số**, không vì đo sai. Cả hai đều dựa trên `p@k` trong khi câu hỏi thật
   nằm ở `p@k'`. Đây là lý do §13.1 đòi **bốn tầng metric** chứ không một.

---

## §8 — Guardrail cưỡng chế bằng code

| Ràng buộc | Cưỡng chế ở đâu |
|---|---|
| **R3 — không chạm locked test** | `train.py` chặn cứng `--tap test`, cùng kiểu `TienXuLy.fit` |
| **Tối đa 3 vòng tinh chỉnh** | `models/ket_qua/so_vong.json`; vòng 4 bị từ chối |
| **Không số gõ tay** | mọi `k`/mốc/mẫu số đọc từ `CFG`, ghi vào từng JSON kết quả |
| **Tái lập** | seed cố định; ghi seed + phiên bản thư viện vào JSON |
| **Lối tắt metadata** | `quet_loi_tat_metadata` chạy trên `diem_khoi_phat` mỗi lượt |
| **Mặt nạ fit rỗng** | `assert` ≥ 1.000 dòng trong `_loc_contamination` |
| **Early stopping không nhìn nhãn** | VAE dừng theo **validation ELBO**; tách valid **theo user** |

**Năm guardrail thêm ở vòng soát rò rỉ 2026-08-06.** Cả năm đều sinh ra từ một lỗi **đã xảy ra thật** trong
chính dự án này, không phải từ một danh sách kiểm tra chung:

| Ràng buộc | Cưỡng chế ở đâu | Lỗi nó chặn |
|---|---|---|
| **Transform không được fit ngoài dev** | `khoi_phat.nen_dan_so_tu_dev()` + `_assert_la_dev` suy tập **từ chính `df`**, không từ một tham số quên được; `train.py` ghi `nen_dan_so_khoi_phat` vào JSON | §7 mục 22 — ở P9 sẽ ước lượng trung vị **trên locked test**, và không có artefact nào để truyền vào |
| **Nhãn khởi phát không được tự suy trên lát cắt** | `precision_ngay_khoi_phat(nhan=)`; `cuon_nghiem_ngat` truyền nhãn tính **một lần trên toàn dev**, và ghi `n_nhan_gia` để chênh lệch **nhìn thấy được** | §7 mục 26 — mốc cuối có **5/10** mục tiêu là nhãn giả |
| **Tỉ lệ trên mẫu nhỏ phải kèm mẫu số + CI** | `metrics.khoang_wilson`; JSON ghi `n_onset_bat`/`k_onset`/`onset_ci95`; `kiem_chung.py` **không in tỉ lệ trần trụi** | *"onset 0,00%"* trên `n = 5` từng được đọc thành xu hướng. Wilson chứ không Wald — Wald cho `[0, 0]` từ **0** quan sát |
| **Hai lần chạy khác số phải tự tố cáo nguyên nhân** | `co_ban.dau_van_tay` → `diem_md5` + `cot_md5` + `n_cot` trong mọi JSON kết quả | §7 mục 21 — ba cách dựng ma trận từng bị đọc thành "biến động không tái lập được" |
| **Đọc dữ liệu người khác phải KHAI BÁO và kiểm được** | cột `dung_du_lieu_nguoi_khac` trong `feature_manifest.csv` + `assert`; `leakage.kiem_khong_dung_nguoi_khac` đối chiếu **hai chiều** | §7 mục 25 — tính chất đó trước đây chỉ tồn tại trong một câu docstring, và câu đó còn nói sai |

⚠️ **Một guardrail bị CÂN NHẮC rồi BÁC BỎ, ghi lại vì suýt sai:** dùng `dung_du_lieu_nguoi_khac` làm danh
sách **miễn trừ** cho phép kiểm thời gian. Nhóm 4 **qua được** phép kiểm đó, nên miễn trừ nó sẽ làm
`test_nhom_4_...` **rỗng ruột mà vẫn xanh** — biến một cổng thành một mẫu xanh vô nghĩa, đúng thứ §6.9 cảnh
báo. Một trường khai báo và một danh sách miễn trừ **không phải cùng một thứ**.

---

## §9 — Phụ lục tái lập

| Tệp | Vai trò |
|---|---|
| `ueba/models/` | 8 bộ phát hiện + ma trận thứ hạng + biến đổi khởi phát; `co_ban.dau_van_tay` sinh `diem_md5`/`cot_md5` |
| `ueba/models/khoi_phat.py` | biến đổi điểm khởi phát + **`nen_dan_so_tu_dev`** (artefact đóng băng, §8) |
| `ueba/metrics.py` | bốn tầng metric + **`khoang_wilson`**; ⚠️ `nhan_ngay_khoi_phat` **đổi nghĩa trên lát cắt** — đọc cảnh báo trong docstring |
| `ueba/danh_gia.py` | cổng mở rộng: tập trung cảnh báo, rolling-origin |
| `ueba/phan_chung.py` | ★ **7 phép kiểm phản chứng** (§6) + **`onset_khoi_phat_muon`** (phép tách của §6.4) |
| `ueba/leakage.py` | ba lớp chống rò rỉ: **thời gian** (xáo · cắt) · **lối tắt metadata** · **chéo user** (`kiem_khong_dung_nguoi_khac`) |
| `ueba/manifest.py` | allowlist R1 + `dung_du_lieu_nguoi_khac` (§8) |
| `models/train.py` | ★ CLI huấn luyện |
| `models/gate.py` | ★ CLI cổng P7b |
| `models/kiem_chung.py` | ★ CLI phép kiểm phản chứng → `kiem_chung.json` (**gộp** vào khoá, không ghi đè) |
| `models/report.py` | gộp kết quả → `model_summary.json` |
| `tests/test_p7_models.py` | bất biến tầng mô hình + guard `nen_dan_so` |
| `tests/test_p7_phan_chung.py` | bất biến phép kiểm phản chứng + hồi quy **nhãn khởi phát trên lát cắt** |
| `tests/test_p6_tuong_lai.py` | chống rò rỉ thời gian **và** chéo user (đối chiếu hai chiều với manifest) |

```bash
conda activate tf-gpu
cd E:\VIN_SOC\Tasks\phase2-ueba

python models/train.py --list                  # 8 mo hinh + uoc tinh thoi gian
python models/train.py --all                   # 16 luot P7a
python models/report.py --json                 # bang so sanh
python models/gate.py --model copula,knn,vae --json   # P7b
python models/kiem_chung.py                    # 7 phep kiem phan chung (§6), ~130s
python models/kiem_chung.py --phep cuon        # chay le — GOP vao JSON, khong ghi de
pytest tests/ -q                               # 154 xanh
python dataset_selection/check_doc.py          # 1.034 gia tri, 0 van de
```

> **Lưu ý an toàn:** readme của CERT ghi *"Most of the domain names are randomly generated, so some may
> point to malicious websites"* → **không mở bất kỳ URL nào lấy từ dataset**.
