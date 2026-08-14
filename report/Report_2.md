# BÁO CÁO PHASE 2 — Bản trình bày cho mentor

> **Mục đích:** bản rút gọn để trình bày trong khoảng **18–22 phút**, sau đó demo 5–6 phút.  
> **Báo cáo kỹ thuật đầy đủ:** [`Report_1.md`](Report_1.md).  
> **Trạng thái:** Policy A đã được chốt trên development và xác nhận trên tập test P9 ngày 2026-08-14.

---

## 1. Dữ liệu và phạm vi

Mục tiêu của Phase 2 là xây dựng một hệ thống **User and Entity Behavior Analytics (UEBA)** để xếp hạng
các hành vi insider đáng điều tra trong ngân sách cảnh báo hữu hạn của SOC.

Đơn vị chấm điểm là **một user trong một ngày** — ký hiệu `(user, ngày)`. Hệ thống hiện ưu tiên cảnh báo
cuối ngày, chưa phải hệ thống phát hiện real-time theo từng sự kiện.

| Hạng mục | Giá trị |
|---|---:|
| Dataset | CERT Insider Threat r4.2 |
| Sự kiện thô | **32.770.222** |
| User | **1.000** |
| Máy tính | **1.003** |
| Thời gian | **500 ngày**, khoảng 17 tháng |
| Nguồn hành vi | logon · USB/device · HTTP · email · file |
| Insider | **70 người**, 3 kịch bản |
| Sự kiện được gán độc hại | **7.323** |
| Ngày có ít nhất một sự kiện độc hại | **966** |
| Lưới user-ngày đầy đủ | **464.687 ô** |
| Risk set đánh giá chính thức | **241.331 ô** |

**Thông điệp chính:** dữ liệu đủ dài để xây baseline cá nhân, có nhiều kênh hành vi và có nhãn chi tiết;
tuy nhiên đây là dữ liệu mô phỏng nên phải kiểm tra artifact trước khi tin kết quả mô hình.

---

## 2. Ba bài toán phải tách riêng

UEBA trong dự án không chỉ có một mục tiêu. Ba bài toán sau có thể cho kết quả khác nhau:

| Bài toán | Câu hỏi | Metric chính |
|---|---|---|
| **Xếp hạng ngày** | Trong các cảnh báo analyst xem, bao nhiêu cảnh báo thuộc ngày có hành vi độc hại? | precision top-N/ngày |
| **Phát hiện sự cố** | Có bắt được ít nhất một ngày của mỗi insider không? | incident recall |
| **Phát hiện sớm** | Có bắt được ngày đầu hoặc giai đoạn đầu của chiến dịch không? | onset recall, TTFA |

Một model có thể tăng precision nhưng không bắt thêm insider và cũng không phát hiện sớm hơn. Đây là lý do
không chọn mô hình chỉ bằng một cột precision hoặc ROC-AUC.

---

## 3. CERT r4.2 và cơ chế nhãn

### 3.1. Nguồn gốc

CERT r4.2 là dữ liệu mô phỏng insider threat do CERT Division thuộc Software Engineering Institute,
Carnegie Mellon phối hợp ExactData tạo ra. Đây không phải log nhân viên thật.

Ưu điểm:

- Không vướng quyền riêng tư.
- Có nhãn đến mức sự kiện.
- Có lịch sử dài và nhiều kênh hành vi.
- Có LDAP để xác định role và cấu trúc tổ chức.

Giới hạn:

- Hành vi bình thường và tấn công đều do simulator sinh.
- Tỷ lệ insider **7%** cao hơn nhiều so với môi trường SOC thực tế.
- Một số user có hành vi gần như hằng số theo ngày.
- Kịch bản và nội dung có thể để lộ dấu vân tay nhân tạo.

### 3.2. Năm nguồn hành vi

| Nguồn | Dữ liệu tiêu biểu | Vai trò UEBA |
|---|---|---|
| `logon` | đăng nhập, đăng xuất, máy và thời gian | ngoài giờ, máy lạ, thay đổi nhịp làm việc |
| `device` | cắm và rút USB | sao chép dữ liệu hoặc cài công cụ |
| `http` | lượt web, domain | novelty và thay đổi hành vi web |
| `email` | người nhận, email ngoài tổ chức, attachment | trao đổi dữ liệu ra ngoài |
| `file` | đường dẫn, loại file, thao tác | đọc hoặc sao chép dữ liệu |

URL, domain và content định danh trực tiếp kịch bản không được dùng trong nhánh chính. Hệ thống chỉ dùng
thống kê gộp như số lượt, số domain hoặc số hoạt động mới.

### 3.3. Hai tầng nhãn

**Nhãn mức user/cửa sổ:** `insiders.csv` cho biết ai là insider, kịch bản và khoảng thời gian tấn công.

**Nhãn mức sự kiện:** 70 file chi tiết xác định chính xác những sự kiện được simulator coi là độc hại.
Từ đó dựng:

```text
y_event(user, day) = 1
nếu ngày đó có ít nhất một sự kiện độc hại được gán nhãn.
```

Dự án không dùng `y_window` làm nhãn chính vì:

- Có **1.892** ngày nằm trong cửa sổ tấn công.
- Chỉ **966** ngày thật sự có sự kiện độc hại.
- **926/1.892 = 48,9%** ngày trong cửa sổ không có sự kiện độc hại.

Nếu dùng `y_window`, gần một nửa ngày không có sự kiện độc hại sẽ bị biến thành positive.

### 3.4. Ba kịch bản

| Kịch bản | Insider | Nội dung | Ngày dương | Tỷ trọng |
|---|---:|---|---:|---:|
| **KB1** | 30 | đăng nhập ngoài giờ, dùng USB và đưa dữ liệu ra ngoài | **85** | **8,8%** |
| **KB2** | 30 | nhân viên bất mãn tăng dần việc lấy dữ liệu trước khi rời tổ chức | **861** | **89,1%** |
| **KB3** | 10 | quản trị viên cài keylogger, lấy thông tin và giả mạo/phá hoại | **20** | **2,1%** |

Hình dạng thời gian khác nhau rõ rệt:

- KB1 ngắn và thưa: trung vị 3 ngày độc hại mỗi insider.
- KB2 dài: trung vị 28 ngày độc hại mỗi insider.
- KB3 chỉ có đúng 2 ngày mỗi insider.

Do KB2 chiếm gần 90% positive, precision tổng phải luôn đặt cạnh macro và kết quả từng kịch bản.

---

## 4. Các điểm yếu quan trọng của dữ liệu

### 4.1. Lưới đầy đủ, ngày làm việc và ngày nghỉ

Dự án sử dụng ba lớp dữ liệu:

| Lớp | Số ô | Vai trò |
|---|---:|---|
| Lưới đầy đủ | **464.687** | giữ cấu trúc thời gian, gồm cuối tuần và ngày lễ |
| Ngày làm việc | **330.452** | loại các ô được đánh dấu vắng mặt |
| Risk set | **241.331** | ngày làm việc sau burn-in, dùng cho mọi metric chính thức |

**Không xóa ngày nghỉ khỏi lịch sử.** Cuối tuần và ngày lễ vẫn tồn tại trong lưới đầy đủ để biểu diễn đúng
khoảng trống thời gian và phục vụ quá trình dựng feature. Tuy nhiên, chúng không được coi là ứng viên cảnh
báo trong risk set.

Lý do loại khỏi tập đánh giá:

1. Trong CERT, toàn bộ ngày vắng mặt đều là cuối tuần hoặc ngày lễ; dataset không có nghỉ phép hay nghỉ ốm.
2. Những ngày này gần như là các hàng toàn số 0 theo cấu tạo của simulator.
3. Nếu đưa vào đánh giá, mô hình có thể học lịch làm việc thay vì học bất thường của user.
4. Một lượng lớn negative tất định sẽ làm sai tỷ lệ nền, precision và tải top-N/ngày.
5. SOC thực tế vẫn có làm việc cuối tuần, nghỉ phép và đi công tác; khả năng xử lý các trường hợp đó chưa
   được dataset này kiểm chứng.

Tóm lại:

```text
Giữ ngày nghỉ trong lưới lịch sử
→ loại khỏi tập ứng viên cảnh báo
→ chỉ đánh giá trên ngày làm việc sau burn-in.
```

### 4.2. ICC cao nhưng nhiều hành vi gần hằng số

ICC trung vị **0,81** cho thấy khác biệt giữa các user lớn hơn biến động theo ngày của cùng user. Tuy nhiên,
**792/930** user lành có `n_http` hằng số theo ngày. ICC cao một phần do simulator gán cho mỗi user một mức
hoạt động gần cố định.

Hệ quả:

- Z-score cá nhân thường gặp độ lệch chuẩn hoặc IQR bằng zero.
- Bất thường trong CERT có thể dễ phát hiện hơn dữ liệu doanh nghiệp thật.
- Pipeline phải dùng robust median/IQR, percentile mid-rank và chế độ riêng cho feature suy biến.

### 4.3. Peer group

Role giải thích hành vi tốt hơn team, department và functional unit trong bài toán mức ngày:

| Peer baseline | Precision mức ngày |
|---|---:|
| **Role** | **6,74%** |
| Toàn dân số | 1,26% |
| Ngẫu nhiên | 0,29% |
| Team | 0,11% |
| Department | 0,00% |
| Functional unit | 0,11% |


### 4.4. Rò rỉ persona

Chỉ dùng dữ liệu **trước khi tấn công**, một Gradient Boosting có giám sát đã phân biệt insider với người
lành với:

- precision@70: **75,7%**;
- AUC: **0,901**;
- lift so với nền: **10,8×**.

Điều này cho thấy simulator tạo ra “chân dung insider” khác người lành từ trước sự kiện. Ví dụ insider cắm
USB trung bình **1,35 lần/ngày**, so với **0,56** ở người lành.

Quyết định:

- Split development/test theo user.
- Chấm ở mức `(user, ngày)`, không dùng mức user làm metric chính.
- Kiểm soát mức tập trung alert theo user và role.
- Không tuyên bố persona đã biến mất hoàn toàn.

### 4.5. Cold start và burn-in

Feature dài nhất cần:

```text
60 ngày làm việc để tạo baseline neo
+ 30 ngày để quan sát xu hướng
= 90 ngày burn-in đánh giá.
```

Risk set chỉ bắt đầu từ `tenure ≥ 90`. Đây là hệ thống **warm-start UEBA**. Nó chưa giải quyết trường hợp
nhân viên mới không có đủ lịch sử.

---

## 5. Hợp đồng bài toán và đánh giá

### 5.1. Split development/test

User được chia 60/40 và phân tầng theo kịch bản. Một user chỉ xuất hiện trong đúng một tập.

| Tập | User đủ điều kiện | Ô | Positive | Tỷ lệ nền | Trần persona |
|---|---:|---:|---:|---:|---:|
| Development | **584** | **144.416** | **581** | 0,4023% | **9,33%** |
| Test P9 | **395** | **96.915** | **385** | 0,3973% | **13,17%** |

Policy được lựa chọn hoàn toàn trên development. Tập test được giữ khóa đến P9 và chỉ mở một lần để xác
nhận policy cuối.

### 5.2. Hai loại ngân sách

**Global top-k:** lấy top-k trên toàn kỳ, với `k` bằng số positive. Đây là benchmark phụ để so các cấu hình.

**Top-N/ngày:** mỗi ngày chỉ phát tối đa N cảnh báo. Đây là policy vận hành chính vì giữ tải analyst ổn
định và không dùng phân phối điểm của tương lai để quyết định hôm nay.

Ngân sách tương đương 5 alert/ngày trên toàn bộ 1.000 user được chia theo split:

- Development 60% user: **top-3/ngày**.
- Test 40% user: **top-2/ngày**.

### 5.3. Metric chính

**Precision:** trong các alert được chọn, bao nhiêu alert thuộc ngày có `y_event=1`.

```math
Precision = TP / (TP + FP)
```

**Incident recall:** tỷ lệ insider có ít nhất một ngày được cảnh báo đúng.

**Onset operational recall:** tỷ lệ ngày độc hại đầu tiên của insider lọt top-N trong chính ngày đó.

**TTFA:** số ngày làm việc từ ngày độc hại đầu tiên đến alert đúng đầu tiên.

**Macro theo kịch bản:** trung bình recall ngày của KB1, KB2 và KB3, cho ba kịch bản trọng số ngang nhau.

**Top5 và role concentration:** kiểm tra alert có bị dồn vào một vài user hoặc một role hay không. Đây là
guardrail chống việc model chỉ học persona.

### 5.4. Bootstrap theo user

Các ngày của cùng một insider không độc lập. Vì vậy bootstrap lấy lại mẫu theo nguyên block user. Trong mỗi
lượt bootstrap, policy top-N/ngày phải được áp lại; không được chỉ bootstrap các hit đã chọn sẵn.

---

## 6. Feature engineering

### 6.1. Năm nhóm feature

| Nhóm | Số cột | Ý nghĩa |
|---|---:|---|
| g1 — đếm/tần suất | 24 | số logon, HTTP, email, file, USB, ngoài giờ |
| g2 — first-seen | 13 | máy, domain hoặc người nhận mới; thời gian từ lần gần nhất |
| g3 — lệch cá nhân | 37 | lệch khỏi baseline trượt và baseline neo của chính user |
| g4 — lệch peer | 19 | lệch khỏi người cùng role trong ngày |
| g5 — đồng hiện/xu hướng | 16 | nhiều kênh cùng bất thường, EWMA và slope |

Hệ thống feature đầy đủ khai báo **109 cột**. Policy A cuối cùng chỉ dùng nhánh **g3+g5**:

```text
53 feature đầu vào của bundle
→ preprocessing đã fit trên development
→ 42 cột số đưa vào Copula và VAE.
```

### 6.2. Các loại tín hiệu chính

**Baseline trượt:** thích nghi với hành vi gần đây, nhưng có thể bị chiến dịch KB2 kéo dài làm bẩn.

**Baseline neo:** dùng 60 ngày đầu làm chân dung cố định, tránh học tấn công thành bình thường nhưng có thể
lỗi thời nếu hành vi thật thay đổi lâu dài.

**Robust z-score:** dùng median và IQR thay cho mean và standard deviation.

**Percentile mid-rank:** xử lý đúng feature có nhiều giá trị bằng nhau. Giá trị hằng số không còn bị chấm
percentile 1 mỗi ngày.

**EWMA và slope:** mô tả mức bất thường tích lũy và xu hướng tăng trong 7/14/30 ngày.

**Đồng hiện đa kênh:** đo việc nhiều kênh cùng bất thường trong một ngày, tránh HTTP chi phối chỉ vì có số
lượng sự kiện lớn.

### 6.3. Ba quy tắc chống leakage

1. Cấm URL, domain và token định danh trực tiếp kịch bản.
2. Feature đơn biến vượt trần persona trên development phải được audit, không tự động coi là tốt.
3. Mọi lựa chọn feature, preprocessing và model phải kết thúc trước khi mở test.


### 6.4. Precision và onset không đồng nghĩa

| Feature | Precision global | Ngày onset bắt được |
|---|---:|---:|
| `lech_mode_n_http` | **46,55%** | **0/42** |
| `ewma_truot_30` | 33,73% | 0/42 |
| `n_cap_kenh_cung_bat_thuong` | 19,47% | **14/42** |
| `n_events_chuan_neo` | 13,94% | **15/42** |

Feature mạnh nhất theo precision tổng có thể không bắt được ngày khởi phát nào. Vì vậy model và ensemble
không được tối ưu chỉ theo precision.

---

## 7. Thử nghiệm mô hình P7

### 7.1. Tám mô hình thuộc ba họ

| Họ | Mô hình |
|---|---|
| Phân phối/cây/phụ thuộc | ECOD, HBOS, Gaussian Copula, Isolation Forest |
| Tái tạo | PCA, VAE |
| Khoảng cách/mật độ | kNN, LOF |

Kết quả P7 trên **cùng một lát**: ma trận gốc, **nhánh feature đầy đủ** *(cả 109 cột)*, contamination ①,
benchmark global `k=581`. Tám mô hình phải được so trên cùng cấu hình thì bảng mới có nghĩa:

| Mô hình | Precision | Onset head | Incident |
|---|---:|---:|---:|
| PCA | **33,91%** | **0,00%** | 30/42 |
| VAE | 20,65% | 19,05% | 41/42 |
| Copula | 18,59% | 11,90% | **42/42** |
| ECOD | 14,46% | 16,67% | 31/42 |
| kNN | 12,39% | 0,00% | 30/42 |
| Isolation Forest | 7,23% | 14,29% | 19/42 |
| HBOS | 6,02% | 0,00% | 10/42 |
| LOF | 3,44% | 2,38% | 11/42 |

PCA có precision cao nhất nhưng không bắt được ngày khởi phát nào. Copula được chọn vì cân bằng giữa
precision, onset, incident và mức tập trung theo role.

⚠️ **Con số Copula ở §7.2 khác bảng này** *(24,96% so với 18,59%)* vì đó là một **nhánh feature khác**:
bảng trên dùng nhánh đầy đủ để so tám mô hình cho công bằng, còn cấu hình được chốt dùng nhánh
**cá nhân g3+g5**. Hai con số không mâu thuẫn — chúng đo hai lát dữ liệu khác nhau. Mọi precision trong
báo cáo này đều phải đọc kèm **tập** và **giao thức**.

### 7.2. Cấu hình Copula được chốt

```text
Gaussian Copula
+ ma trận gốc
+ nhánh cá nhân g3+g5
+ fit toàn development không dùng nhãn
+ score thô.
```

Tại giao thức lựa chọn P7, cấu hình đạt:

- precision@581: **24,96%**;
- onset head: **9/42**;
- incident: **42/42**;
- role concentration khoảng **1,25×**.

Copula không cực đại hóa một metric riêng; nó là cấu hình cân bằng theo tiêu chí đã khóa.

---

## 8. Các phép kiểm độ tin cậy

| Phép kiểm | Kết quả | Cách đọc |
|---|---|---|
| Xáo ngày trong user | precision giảm **25,13% → 4,83%** | score không chỉ nhận diện “ai”, nhưng persona chưa biến mất |
| Cảnh báo trước tấn công | 1–14 ngày trước có tỷ lệ alert **6,373%**, cao khoảng 23,8× user lành | có tín hiệu tiền triệu, chưa phải cảnh báo sớm real-time |
| User-OOF | precision khoảng **23,72%**, incident 42/42 | không sụp trên user chưa từng thấy |
| Rolling-origin | **19,45% → 24,68% → 20,63%** | chưa thấy suy giảm đơn điệu theo thời gian |
| VAE qua 5 seed | precision **32,22% ± 4,33**, onset **4,76% ± 2,92** | precision tốt nhưng onset thấp ổn định |

Những phép kiểm này làm Copula đáng tin hơn làm baseline, nhưng chưa chứng minh khả năng tổng quát ngoài
CERT r4.2.

---

## 9. P8 gốc — ensemble và policy cảnh báo

### 9.1. Mean ensemble không cải thiện đáng kể

P8 ban đầu đổi điểm từng model thành percentile rồi lấy trung bình:

```math
S_mean = (P_copula + P_vae) / 2
```

Trên user-OOF global:

| Policy | Precision |
|---|---:|
| Copula | **24,72%** |
| Mean ensemble | **24,88%** |

Chênh chỉ **+0,16 điểm**. Mean còn làm alert tập trung theo role mạnh hơn vì VAE có persona concentration
cao. Kết luận: trung bình hai model không tạo cải thiện vận hành đáng tin cậy.

### 9.2. Khác biệt tín hiệu không đủ để chọn model bổ sung

Sàng không nhãn chọn HBOS vì tín hiệu khác và ổn định. Nhưng khi ghép `Copula + HBOS` bằng OOF:

- Precision còn **10,65%**, so với Copula 24,72%.
- Chênh **−14,07 điểm**.
- CI95 **[−19,11; −8,16]**.

Bài học: model “khác nhất” chưa chắc là đối tác ensemble tốt nhất.

### 9.3. Cơ chế phát cảnh báo

- Ngưỡng điểm cố định bị drift và tạo burst tới 19 alert/ngày.
- Cooldown 7 ngày loại nhiều TP hơn FP.
- Risk score tích lũy làm precision giảm 0,49 điểm và mất 5 onset khi đo đúng trên Copula.
- Top-N/ngày giữ tải ổn định nên được chọn làm policy vận hành.

---

## 10. P8-v2 — max-percentile

P8-v2 chỉ đăng ký hai policy A/B. Policy chiến thắng là:

```math
P_A(i) = max(P_copula(i), P_vae(i))
```

Sau đó vẫn áp cùng ngân sách top-N/ngày. Phép `max` giữ tín hiệu mạnh của từng model thay vì để model còn
lại kéo trung bình xuống. Tuy nhiên, công thức này không đảm bảo precision sẽ tăng; kết quả phải được kiểm
chứng bằng dữ liệu.

### 10.1. Kết quả development, top-3/ngày

| Policy | Precision | Onset operational | Incident | Macro |
|---|---:|---:|---:|---:|
| Copula | **18,88%** | **35/42** | **42/42** | 63,08% |
| **A = max(Copula,VAE)** | **23,19%** | **35/42** | **42/42** | **64,38%** |

So với Copula:

- Precision tăng **+4,31 điểm**.
- CI95 bootstrap user **[+1,88; +6,03]**.
- TP tăng từ 232 lên 285 trong cùng ngân sách.
- Không thêm insider mới.
- Không tăng onset.
- **83/86** TP được bổ sung thuộc KB2.

Phát biểu đúng trên development:

> A cải thiện chất lượng xếp hạng ngày độc hại, chủ yếu bằng cách tăng độ phủ các ngày lặp trong KB2. Nó
> chưa chứng minh phát hiện thêm sự cố hoặc phát hiện sớm hơn.

---

## 11. P9 — xác nhận trên tập test

### 11.1. Giao thức

Policy A được chốt hoàn toàn trên development. Tập test được giữ khóa đến P9 và chỉ mở đúng một lần.

```text
g3+g5
→ preprocessing fit trên development
→ Copula gốc
→ VAE gốc, 5 seed
→ percentile calibration trên development
→ max-percentile
→ top-2/ngày trên test.
```

Tập test P9 gồm:

- **96.915** ô;
- **395** user đủ điều kiện;
- **385** ngày dương;
- **28** insider;
- **820** alert dưới top-2/ngày.

### 11.2. Kết quả chính

| Policy | TP | FP | Precision | Onset | Incident | Macro |
|---|---:|---:|---:|---:|---:|---:|
| Copula | 141 | 679 | **17,20%** | **22/28** | **28/28** | 53,18% |
| VAE | 168 | 652 | 20,49% | 13/28 | 26/28 | 48,43% |
| **A = max-percentile** | **171** | **649** | **20,85%** | 21/28 | **28/28** | **57,76%** |

Cột **macro** — trung bình recall của ba kịch bản, mỗi kịch bản trọng số ngang nhau — được đưa vào đúng
theo quy tắc đã nêu ở §4 và §5.3. Nó tăng **4,59 điểm**, mạnh hơn cả
mức tăng precision, và cho thấy lợi ích không chỉ dồn vào kịch bản chiếm đa số.

Trong cùng 820 suất, A thay **30 FP bằng 30 TP** so với Copula.

```text
A − Copula = +3,66 điểm phần trăm
CI95 bootstrap theo user = [+1,73; +5,60]
p = 0,0002
```

Khoảng tin cậy 95% không chứa 0, nên kết quả đáp ứng stop rule đã đăng ký trước và policy A được xác nhận
trên nhóm user chưa từng dùng để lựa chọn phương pháp.

### 11.3. Kết quả theo kịch bản

| Kịch bản | Copula | A | Thay đổi |
|---|---:|---:|---:|
| KB1 | 23/36 — 63,9% | **25/36 — 69,4%** | +2 ngày |
| KB2 | 113/341 — 33,1% | **141/341 — 41,3%** | **+28 ngày** |
| KB3 | 5/8 — 62,5% | 5/8 — 62,5% | không đổi |

**28/30 TP tăng thêm thuộc KB2**, tương đương 93,3%. Kết quả test lặp lại đúng hình dạng đã thấy trên
development: lợi ích chủ yếu nằm ở kịch bản dài.

### 11.4. Ba giới hạn phải nói cùng kết quả

1. **A cải thiện xếp hạng, không cải thiện incident.** Cả hai policy đều đạt 28/28 incident nên metric này
   đã bão hòa.
2. **A không phát hiện sớm hơn.** Onset của A là 21/28, thấp hơn Copula 22/28; TTFA trung vị đều bằng 0.
3. **Đây là xác nhận trên một dataset mô phỏng.** Split test loại thiên lệch lựa chọn policy nhưng không loại
   artifact của CERT. Cần P11 với r5.2 hoặc dữ liệu mới để kiểm tra khả năng ngoại suy.

### 11.5. Kết luận P9

> **Policy A được xác nhận ngoài mẫu về khả năng cải thiện precision và giảm FP trong cùng ngân sách
> analyst. Chính sách chưa chứng minh phát hiện thêm insider hoặc phát hiện sớm hơn, và phần lớn lợi ích
> tập trung ở KB2.**

---

## 12. Demo kết quả

Hai lệnh trình bày trực tiếp:

```powershell
python models/demo_chon_ca.py
python models/demo_trace.py --tu-demo-ca
```

Lệnh thứ nhất minh họa một ngày có 393 user được chấm, 5 ô dương nhưng chỉ có ngân sách 2 alert. Lệnh thứ
hai lần vết ba trường hợp:

- TP hạng 1 — KB3 ngay ngày khởi phát.
- FN hạng 3 — ngày độc hại bị cắt vì chỉ có hai suất.
- FP điểm cao — hành vi rất bất thường nhưng không nằm trong ground truth độc hại.

Trước buổi demo, hai phép nghiệm thu bundle được chạy và lưu output dự phòng:

```powershell
python models/nghiem_thu_A.py
python models/cham_alert.py --bundle artefacts/policy_A `
  --vao demo/vao_test.parquet --che-do locked-replay `
  --ra demo/alerts_p9_replay.csv
```

Bundle `policy_A` tái dựng đúng toàn bộ tập **820 alert** của P9 mà không cần huấn luyện lại.

---

## 13. Kết luận chung

Phase 2 đã xây dựng được một pipeline UEBA có thể tái lập:

```text
CERT r4.2
→ lưới user-ngày
→ feature cá nhân và xu hướng
→ kiểm soát leakage
→ Copula + VAE
→ max-percentile
→ top-N/ngày
→ alert có thể lần vết và giải thích.
```

Kết quả cuối:

- Policy A đạt precision test **20,85%**, so với Copula **17,20%**.
- Chênh **+3,66 điểm**, CI95 **[+1,73; +5,60]**, `p=0,0002`.
- Giảm 30 FP và tăng 30 TP trong cùng 820 alert.
- Incident không tăng; onset giảm một trường hợp.
- 93,3% phần tăng thuộc KB2.
- Chưa có external validation ngoài CERT r4.2.

Vì vậy, đóng góp chính của dự án hiện tại là:

> **Cải thiện chất lượng danh sách điều tra trong ngân sách cố định, đồng thời giữ một giao thức đánh giá
> minh bạch, chống leakage và có thể tái lập.**

