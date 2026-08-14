# BÁO CÁO PHASE 2 — Xây dựng hệ thống UEBA trên CERT r4.2

> **Trạng thái tài liệu:** bản nháp chi tiết, cập nhật sau khi **P9 đã hoàn tất** ngày 2026-08-14.
> Locked test đã được mở đúng một lần; policy A đã được xác nhận theo stop rule đăng ký trước. Phần việc
> phần đóng gói artefact và phân tích lỗi trên development cũng đã hoàn tất; công việc còn lại là demo,
> bàn giao và tùy thời gian mới chạy P10. Không tiếp tục chọn model bằng locked test của r4.2.
>
> **Phạm vi:** từ lúc mở Phase 2, lựa chọn và kiểm tra dataset, feature engineering, thử nghiệm mô hình,
> ensemble P8/P8-v2, phép xác nhận P9 và kế hoạch giải thích/đóng gói sau P9.

---

## §0. Tóm tắt điều hành

### 0.1. Đề bài

Mục tiêu của Phase 2 là xây dựng một hệ thống **User and Entity Behavior Analytics (UEBA)** kết hợp nhiều
thuật toán phát hiện bất thường, nhằm:

1. Ưu tiên đúng các hành vi insider đáng điều tra.
2. Giảm số cảnh báo giả trong ngân sách xử lý hữu hạn của SOC.
3. Không đánh đổi precision lấy việc bỏ sót toàn bộ một kịch bản hoặc dồn cảnh báo vào một nhóm người.

Hệ thống hiện làm việc ở mức **`(user, ngày)`**. Mỗi ngày, mỗi user nhận một điểm bất thường; chính sách
vận hành chọn tối đa một số cảnh báo cố định trong ngày. Đây là **xếp ưu tiên cuối ngày**, chưa phải phát
hiện real-time theo từng sự kiện.

### 0.2. Dữ liệu và phạm vi hiện tại

| Hạng mục | Giá trị |
|---|---:|
| Dataset | CERT Insider Threat r4.2 |
| Sự kiện thô | **32.770.222** |
| User | **1.000** |
| Máy tính | **1.003** |
| Thời gian | **500 ngày**, khoảng 17 tháng |
| Nguồn hành vi | logon · USB/device · HTTP · email · file |
| Insider | **70** người, 3 kịch bản |
| Sự kiện được gán độc hại | **7.323** |
| Ngày có ít nhất một sự kiện độc hại | **966** |
| Feature store | **464.687** ô `(user, ngày)` |
| Risk set chính thức | **241.331** ô sau burn-in đánh giá 90 ngày |

### 0.3. Những gì đã hoàn thành

- Chọn và kiểm chứng CERT r4.2 theo tiêu chí UEBA U1–U5.
- Chạy bốn phép sàng suy biến và tám phép kiểm điểm yếu.
- Khóa đơn vị đánh giá, nhãn, split theo user và hệ metric.
- Dựng **109 feature**, qua preprocessing còn **88 cột** đầu vào mô hình.
- Thử nghiệm **8 mô hình thuộc 3 họ** dưới nhiều ma trận, nhánh feature và giao thức kiểm chứng.
- Chọn Copula Gaussian trên nhánh hành vi cá nhân làm baseline chính.
- Thử ensemble P8 theo đăng ký trước; giữ lại cả kết luận âm và lỗi đã phát hiện.
- Mở P8-v2 có kiểm soát; chọn chính sách A:

```text
A = max(percentile(Copula_gốc), percentile(VAE_gốc))
    → chọn top-N cảnh báo trong từng ngày
```

- Hoàn tất P9 trên locked test đúng một lần; A vượt Copula **+3,66 điểm precision**, CI95 loại 0.
- Khóa toàn bộ artefact P9 bằng registration hash, source hash, score hash và marker mở nhãn một lần.
- Đóng gói policy A thành bundle `1.0.0`, tái dựng bit-exact **820/820 alert** P9 và hoàn tất phân tích
  TP/FP/FN trên development.

### 0.4. Kết quả development hiện hành

Trên user-OOF development, dưới chính sách top-3 cảnh báo/ngày:

| Chính sách | Precision | Onset operational recall | Incident recall | Macro |
|---|---:|---:|---:|---:|
| Copula | **18,88%** | **35/42** | **42/42** | 63,08% |
| **A: max(Copula, VAE)** | **23,19%** | **35/42** | **42/42** | 64,38% |

Chênh lệch precision của A so với Copula là **+4,31 điểm phần trăm**. Paired bootstrap 10.000 lượt theo
user cho CI95 **[+1,88; +6,03]**; xác suất hai phía nhỏ hơn độ phân giải 1/10.000 và vẫn đạt sau hiệu chỉnh
Holm trong họ hai chính sách đã đăng ký.

Tuy nhiên, kết luận phải được giới hạn đúng:

- A **không bắt thêm insider mới**: incident vẫn 42/42.
- A **không phát hiện sớm hơn**: `onset_operational_recall` giữ 35/42, TTFA không cải thiện.
- **83/86** true-positive bổ sung thuộc KB2 — kịch bản dài và chi phối số ngày dương.
- Vì vậy, A mới chứng minh cải thiện **xếp hạng ngày độc hại trên development**, chưa chứng minh cải thiện
  UEBA nói chung.

### 0.5. Trạng thái P9/P10

- **P9 — ✅ ĐÃ CHẠY 2026-08-14, locked test mở đúng một lần.** Registration `df85715e80a9` (mắt 8) ghi
  trước khi mở nhãn; marker `started → completed`, không có lần mở thứ hai. **A − Copula = +3,66 điểm,
  CI95 [+1,73, +5,60], `p` 0,0002** → stop rule `chenh_duong_va_CI_loai_0` → **xác nhận ngoài mẫu, giao
  policy A**. Cổng tái lập: cả ba vector **bit-exact** qua hai tiến trình sạch. Chi tiết §13.
- **Sau P9 — ✅ đã hoàn tất phần kỹ thuật chính:** policy A đã được tái dựng thành bundle `1.0.0`; cả ba
  vector Copula/VAE/max và danh sách 820 alert khớp bit-exact với artefact P9. `P9-ERROR-ANALYSIS` đã chạy
  trên development để giải thích kết quả, không chọn lại policy.
- **P10 onset-only:** vẫn là nhánh đã đăng ký trước; được hoãn nguyên vẹn nếu không đủ thời gian, không bị
  thay thế hoặc đổi tên thành error analysis.

> 🔴 **Locked test đã dùng.** Không còn tập độc lập nào trong r4.2. Mọi xác nhận tiếp theo phải đến từ
> **dữ liệu mới** — P11 với r5.2 — chứ không phải từ việc đo lại r4.2.

---

## §0b. Đọc tài liệu này thế nào

Báo cáo dài và được viết để **tra cứu**, không để đọc tuần tự trong một buổi họp. Ba lối vào:

| Bạn muốn | Đọc |
|---|---|
| Bức tranh trong 5 phút | §0 → §13.5 *(kết quả P9)* → §15 *(hạn chế)* → §19 *(kết luận)* |
| Vì sao tin được kết quả | §7 *(hợp đồng đo lường)* → §8b *(bảng nối các con số)* → §10 *(phản chứng)* → §16 *(tái lập)* |
| Chi tiết kỹ thuật một tầng | §8 feature · §9 mô hình · §11–§12 ensemble · §14 giải thích |

**Lộ trình khi trình bày trực tiếp** — thứ tự mục và thời điểm chuyển sang terminal nằm ở
[`docs/DEMO.md` §0](../docs/DEMO.md). Nó được giữ ở **một chỗ duy nhất** để hai tài liệu không lệch nhau;
báo cáo chỉ trỏ tới, không chép lại.

⚠️ **Ba quy ước đọc số**, chi tiết ở Phụ lục B: mọi precision phải kèm **tập** và **giao thức** *(§8b có
bảng nối)* · `onset` không bao giờ đứng trần, luôn ghi đủ tên đại lượng · precision tổng không bao giờ
đứng một mình, luôn kèm macro và bảng KB1/KB2/KB3.

---

## §1. Vì sao cần mở Phase 2

### 1.1. Bài học từ Phase 1

Phase 1 làm việc trên tầng alert của AIT-ADS. Kết quả quan trọng nhất không phải một mô hình mới, mà là phát
hiện dataset gần như đã được giải sẵn bởi rule: phần lớn alert thuộc các rule có hành vi gần tất định. Một
baseline đạt ROC-AUC rất cao nhưng khi đo bằng thước vận hành chỉ giảm được một phần khối lượng và xóa sạch
một số pha tấn công.

Bài học được mang sang Phase 2:

- Không dùng ROC-AUC làm chỉ số chính cho bài toán cực mất cân bằng.
- Phải sàng xem dataset có bị giải sẵn trước khi đầu tư feature/model.
- Phải đo theo ngân sách analyst và theo từng kịch bản.
- Kết luận âm có giá trị nếu nó được tạo ra bởi giao thức đã khóa trước.

### 1.2. Vì sao AIT-ADS không phù hợp cho UEBA

UEBA cần một danh tính user ổn định và đủ lịch sử để học baseline. AIT-ADS thiếu ba điều:

1. Các trường user chỉ xuất hiện ở tỷ lệ rất thấp, nên chữ **U** trong UEBA không tồn tại đầy đủ.
2. Mỗi môi trường chỉ kéo dài khoảng **4–6 ngày**, quá ngắn để tách burn-in, baseline và test.
3. Dữ liệu chính là alert đã qua detector, không phải telemetry hành vi thô.

AIT-LDSv2 bổ sung log thô nhưng vẫn dùng cùng testbed ngắn 4–6 ngày, nên không giải quyết được vấn đề thời
gian. Vì vậy Phase 2 phải đổi dataset.

---

## §2. Định nghĩa UEBA trong dự án này

### 2.1. UEBA làm gì?

UEBA không chỉ hỏi “log này có khớp một chữ ký tấn công không?”. Nó hỏi:

> Hành vi hôm nay của user này có khác đáng kể so với lịch sử của chính họ, so với vai trò của họ và so
> với quan hệ bình thường giữa nhiều kênh hay không?

Pipeline khái quát:

```text
Log hành vi thô
→ tổng hợp theo user-ngày
→ tạo feature lịch sử/cá nhân/đa kênh
→ mô hình unsupervised sinh anomaly score
→ ensemble hiệu chỉnh và gộp score
→ top-N cảnh báo mỗi ngày
→ analyst điều tra
```

### 2.2. Mô hình có dùng nhãn để học không?

Không. Các mô hình được fit theo kiểu **unsupervised/one-class**. `y_event`, `la_insider`, `kich_ban` và
các nhãn khác không được phép xuất hiện trong ma trận feature hoặc quá trình fit.

Nhãn vẫn cần cho hai việc sau khi mô hình đã sinh score:

- Đánh giá một cảnh báo là đúng hay sai.
- So sánh các policy trên development và, đúng một lần, trên locked test.

Do người nghiên cứu vẫn nhìn nhãn development để chọn mô hình, hệ thống có thể bị **overfit lựa chọn**, dù
bản thân thuật toán fit không nhãn. Đây là lý do locked test và đăng ký trước vẫn bắt buộc.

### 2.3. Ba bài toán dễ bị gọi chung

| Bài toán | Câu hỏi | Metric tiêu biểu |
|---|---|---|
| Xếp hạng ngày | Trong số cảnh báo analyst xem, bao nhiêu ngày thật sự có hành vi độc hại? | precision top-N/ngày |
| Phát hiện sự cố | Có bắt được ít nhất một ngày của mỗi insider không? | incident recall |
| Phát hiện sớm | Có bắt ngay giai đoạn đầu của chiến dịch không? | recall ngày khởi phát, TTFA |

Một mô hình có thể giỏi bài toán thứ nhất nhưng kém hai bài toán còn lại. PCA ở P7 là ví dụ: precision cao
nhất nhưng không bắt được ngày khởi phát nào ở giao thức tương ứng.

---

## §3. Chọn dataset cho UEBA

### 3.1. Bộ tiêu chí U1–U5

| Mã | Điều kiện | Ý nghĩa |
|---|---|---|
| U1 | Danh tính user bền vững | lập baseline cho đúng thực thể |
| U2 | Thời gian đủ dài | có burn-in, history và đánh giá tách biệt |
| U3 | Nhiều chiều hành vi | phát hiện tổ hợp tín hiệu yếu |
| U4 | Nhãn mức thực thể/sự kiện | đánh giá incident và thời gian |
| U5 | Thông tin nhóm đồng cấp | so user với người có vai trò tương tự |

CERT r4.2 đạt đủ năm tiêu chí: có 1.000 user, 17 tháng dữ liệu, năm nguồn hành vi, nhãn insider và LDAP
theo tháng. LANL có dữ liệu doanh nghiệp thật nhưng ẩn danh mạnh, thiếu email/file/USB và thiếu cấu trúc peer
group; phù hợp làm đối chứng khác hơn là dataset chính cho pipeline này.

### 3.2. Vì sao chọn r4.2 thay vì bản khác trong họ CERT

- Có **70 insider**, đủ để chia development/test và báo cáo theo ba kịch bản.
- Quy mô vừa đủ để lặp nhiều phép ablation trên máy hiện có.
- Có đầy đủ cấu trúc LDAP và năm nguồn hành vi.
- r5.2 có **99 insider/2.000 user** và thêm kịch bản 4, phù hợp cho bước đối chứng P11 sau này.

Điểm đánh đổi: r4.2 là bản “dense needles”, có tỷ lệ insider **7%**, cao hơn môi trường thật nhiều bậc. Mọi
con số precision vì thế có xu hướng lạc quan.

---

## §4. CERT r4.2 và cơ chế nhãn

### 4.1. Nguồn gốc

CERT Insider Threat Test Dataset do CERT Division thuộc Software Engineering Institute, Carnegie Mellon,
phối hợp ExactData tạo ra. Dữ liệu là **mô phỏng hoàn toàn**, không phải log nhân viên thật.

Ưu điểm:

- Không vướng quyền riêng tư.
- Có nhãn chi tiết đến sự kiện.
- Cho phép biết khá chính xác ai làm gì và khi nào.

Nhược điểm:

- Hành vi bình thường và hành vi tấn công đều do simulator sinh.
- Có thể chứa dấu vân tay nhân tạo mà mô hình thực tế sẽ không gặp.
- Tỷ lệ tấn công cao và kịch bản được tổ chức quá sạch.

### 4.2. Năm nguồn hành vi

| Nguồn | Ví dụ thông tin | Vai trò UEBA |
|---|---|---|
| `logon` | đăng nhập/đăng xuất, máy, thời gian | ngoài giờ, máy lạ, nhịp làm việc |
| `device` | cắm/rút USB | lấy dữ liệu hoặc cài công cụ |
| `http` | URL/domain, số lượt web | hoạt động web mới hoặc tăng bất thường |
| `email` | người gửi/nhận, nội bộ/ngoài, tệp đính kèm | trao đổi ra ngoài, phát tán email |
| `file` | đường dẫn, loại file, thao tác | đọc/sao chép dữ liệu |

Kênh URL, domain và content chỉ được dùng để tạo thống kê gộp không định danh. Các từ khóa hoặc domain gắn
trực tiếp với kịch bản bị cấm trong nhánh chính.

### 4.3. Hai tầng nhãn

**Tầng user/cửa sổ:** `insiders.csv` cho biết user nào là insider, thuộc kịch bản nào, thời gian bắt đầu và
kết thúc.

**Tầng sự kiện:** 70 file chi tiết liệt kê chính xác các sự kiện độc hại. Từ đó dựng:

```text
y_event(user, day) = 1
nếu ngày đó có ít nhất một sự kiện nằm trong danh sách độc hại.
```

Không dùng `y_window` làm nhãn chính vì **926/1.892 = 48,9%** ngày nằm trong cửa sổ nhưng không có sự kiện
độc hại. Dùng `y_window` sẽ biến gần một nửa ngày bình thường thành positive giả.

### 4.4. Ba kịch bản trong r4.2

| Kịch bản | User | Mô tả nghiệp vụ | Hình dạng thời gian |
|---|---:|---|---|
| KB1 | 30 | đăng nhập ngoài giờ, dùng USB, lấy và tải dữ liệu ra ngoài | ngắn, thưa; 85 ngày dương |
| KB2 | 30 | nhân viên bất mãn tăng dần việc dùng USB/lấy dữ liệu trước khi rời tổ chức | dài; 861 ngày dương |
| KB3 | 10 | quản trị viên cài keylogger lên máy cấp trên, dùng thông tin thu được để giả mạo/phá hoại | 2 ngày/người; 20 ngày dương |

KB2 chiếm gần 90% positive theo ngày. Nếu chỉ báo precision tổng, một mô hình chỉ giỏi KB2 có thể trông như
giỏi cả ba. Vì vậy recall từng kịch bản và macro trung bình ba kịch bản luôn phải đi cùng kết quả tổng.

#### Hình dạng thời gian đo trực tiếp

| Kịch bản | Người | Cửa sổ tấn công, ngày *(min–median–max)* | Ngày có sự kiện độc hại *(min–median–max)* | Tổng ô dương | Tỷ trọng |
|---|---:|---:|---:|---:|---:|
| KB1 | 30 | 1–**7**–11 | 1–**3**–5 | **85** | **8,8%** |
| KB2 | 30 | 45–**56,5**–59 | 26–**28**–35 | **861** | **89,1%** |
| KB3 | 10 | **2–2–2** | **2–2–2** | **20** | **2,1%** |

Số liệu này giải thích sự bất cân xứng của metric:

- Một insider KB2 có trung vị 28 ngày dương, nên bỏ lỡ vài ngày vẫn có nhiều cơ hội được tính “incident đã
  bắt”.
- Một insider KB3 chỉ có hai cơ hội; bỏ một ngày là mất 50% recall ngày của người đó.
- KB1 có cửa sổ trung vị 7 ngày nhưng chỉ 3 ngày thật sự có hành vi độc hại.

---

## §5. Sàng suy biến trước khi xây mô hình

### 5.1. Vì sao phải sàng?

Một dataset có nhãn không đồng nghĩa nó tạo ra bài toán nghiên cứu hợp lệ. Nếu một từ khóa hoặc một trường
metadata bắt gần hết insider, mô hình phức tạp chỉ đang học lại rule có sẵn.

### 5.2. Bốn phép thử

| Phép thử | Kết quả chính | Ý nghĩa |
|---|---|---|
| Chuỗi lộ liễu | KB1 và KB3 có thể bị bắt trọn bởi một số URL/từ khóa | phải cấm kênh định danh nội dung |
| Một điều kiện | “rời tổ chức” đạt 45,2% precision ở recall 100% mức user | artifact mạnh nhưng chưa phải phát hiện |
| Baseline thủ công hành vi | precision@70 **12,9%**, lift 1,8× | bài toán hành vi chưa bị giải sẵn |
| 5-fold theo user | **12,9% ± 5,3%** | baseline không chuyển hoàn hảo sang người khác |

Kết toán đúng: nếu cho phép đọc URL/content, **40/70 = 57,1%** insider của KB1+KB3 có thể được giải bằng
rule một dòng. Thiết kế chính vì thế cấm các dấu hiệu định danh như `wikileaks`, `keylog`, `sabatoge`,
`isreal` và các domain cụ thể liên quan kịch bản.

Kết luận không phải “CERT khách quan”, mà là:

> CERT r4.2 vẫn dùng được cho bài toán hành vi nếu khóa độ phân giải feature và báo cáo rõ các artifact.

---

## §6. Tám phép kiểm điểm yếu và thay đổi thiết kế

### 6.1. Nhãn mức ngày

- `y_event`: **966** ngày thật sự có sự kiện độc hại.
- `y_window`: **1.892** ngày nằm trong cửa sổ.
- 48,9% `y_window` là ngày trống.

Quyết định: dùng `y_event` làm ground truth chính.

### 6.2. Lưới thời gian đầy đủ

Panel sự kiện thưa có 330.452 ngày làm việc. Dựng lưới theo toàn bộ thời gian tại chức cho ra **464.687**
ô. Toàn bộ ngày vắng mặt đều là cuối tuần hoặc ngày lễ; dataset không có một ngày nghỉ phép/ốm nào.

Quyết định: dùng `panel_full.parquet` để cửa sổ thời gian không lấn sai về quá khứ. Đồng thời ghi giới hạn:
nghỉ phép — một nguồn FP lớn ngoài thực tế — vắng hoàn toàn trong dữ liệu.

### 6.3. ICC cao nhưng hành vi gần hằng số

ICC trung vị **0,81** nghĩa là phần lớn khác biệt đến từ user khác nhau hơn là ngày khác nhau. Tuy nhiên,
**792/930** user lành có `n_http` hằng số theo ngày. ICC cao ở đây phần nào do mỗi user được simulator gán
một hằng số khác nhau.

Hệ quả:

- Z-score cá nhân dễ chia cho zero.
- Bất thường trong CERT dễ hơn môi trường thật.
- Dùng robust median/IQR và chế độ riêng khi IQR bằng zero.

### 6.4. Peer group

Eta-squared rất cao cho thấy metadata tổ chức giải thích phần lớn khác biệt hành vi. Nhưng khi chấm theo
ngày, chỉ peer group `role` có ích tương đối; team, department và functional unit làm tín hiệu kém hơn.

Quyết định: nhánh peer chính chỉ dùng `role`, với leave-one-out và shrinkage cho nhóm nhỏ.

Kết quả precision@k mức ngày của từng mức peer:

| Baseline peer | Precision mức ngày |
|---|---:|
| **Role** | **6,74%** |
| Toàn dân số | 1,26% |
| Ngẫu nhiên | 0,29% |
| Team | 0,11% |
| Department | **0,00%** |
| Functional unit | 0,11% |

Eta-squared có feature lên tới **0,999**, nghĩa là role/đơn vị tổ chức gần như giải thích toàn bộ phương sai
của một số hành vi. Nhưng bảng trên cho thấy “giải thích được hành vi” không tự động đồng nghĩa “phát hiện
được ngày độc hại”.

### 6.5. Rò rỉ persona

Chỉ dùng những ngày **trước** khi tấn công, Gradient Boosting có giám sát đã đạt precision@70 **75,7%**,
AUC **0,901**, lift **10,8×** ở mức user. Điều này chứng minh simulator tạo ra “chân dung insider” khác
người lành từ trước sự kiện.

Quyết định:

- Không dùng mức user làm thước chính.
- Chấm ở mức `(user, ngày)`.
- Tạo trần persona: một oracle biết đúng ai là insider nhưng không biết ngày nào.
- Kiểm soát tập trung cảnh báo theo user/role ở tầng mô hình.

Ba feature mức user mạnh nhất trong phép persona chỉ dùng ngày trước tấn công:

| Feature trung bình/ngày | Insider | Người lành | AUC đơn biến |
|---|---:|---:|---:|
| `n_device_connect` | **1,35** | 0,56 | **0,783** |
| `n_file` | **1,83** | 1,31 | **0,755** |
| `n_logon_logoff` | **1,56** | 1,15 | 0,591 |

Insider cắm USB khoảng **2,4 lần** người lành và thao tác file nhiều hơn khoảng **40%** từ trước cửa sổ tấn
công. Đây là bằng chứng định lượng rằng persona không chỉ là một rủi ro lý thuyết.

### 6.6. Cold start và burn-in

Insider có đủ lịch sử trước tấn công, nhưng các feature xu hướng dài nhất cần:

```text
60 ngày tạo baseline neo + 30 ngày quan sát xu hướng = 90 ngày.
```

Quyết định cuối:

- `burn_in_danh_gia = 90` ngày làm việc.
- `so_ngay_neo = 60` ngày; không tăng neo lên 90.
- Hệ thống chính là **warm-start UEBA**; cold-start phải báo cáo riêng.

### 6.7. Sáu thay đổi bắt buộc

1. Đơn vị chính là `(user, ngày)`, nhãn `y_event`.
2. Peer group chính chỉ dùng `role`.
3. Robust scaling thay z-score thông thường ở kênh suy biến.
4. Cấm dấu hiệu URL/content định danh kịch bản.
5. Baseline dùng lịch sử đủ dài và tách rõ mốc đánh giá với vùng neo.
6. Dùng panel đầy đủ để tính cửa sổ.

---

## §7. Hợp đồng bài toán và đánh giá

### 7.1. Ba mẫu số

| Tập | Số ô | Mục đích |
|---|---:|---|
| Feature store | **464.687** | tính feature, gồm cuối tuần/lễ |
| Ngày làm việc | 330.452 | trung gian |
| Risk set | **241.331** | mọi metric chính thức |

Risk set loại 90 ngày làm việc đầu của từng user. Nó còn **979 user** đủ điều kiện và giữ nguyên toàn bộ
966 ngày dương.

### 7.2. Split development/locked test

Split được thực hiện theo **user**, 60/40 và phân tầng theo kịch bản. File `split_users.csv` được sinh một
lần rồi khóa. Sau lọc risk set:

| Tập | User đủ điều kiện | Ô | Positive | Nền | Trần persona |
|---|---:|---:|---:|---:|---:|
| Development | **584** | **144.416** | **581** | 0,4023% | **9,33%** |
| Locked test | **395** | **96.915** | **385** | 0,3973% | **13,17%** |

Split theo user ngăn cùng một persona xuất hiện ở cả dev và test. Nó không thay thế kiểm tra theo thời gian;
rolling-origin vẫn cần để chắc rằng tương lai không đi vào quá khứ.

### 7.3. Hai tầng ngân sách

**Benchmark toàn cục:** lấy top-k trên cả kỳ, với `k` bằng số positive của tập. Dùng để so với các bước cũ.

**Chính sách vận hành:** lấy top-N riêng trong từng ngày. Đây là kết quả chính từ P8-v2 vì:

- Analyst có tải hữu hạn mỗi ngày.
- Không dùng phân phối điểm của tương lai để quyết định hôm nay.
- Chặn burst cảnh báo theo cấu tạo.

### 7.4. Các metric chính

Với `I` là tập chỉ số được policy chọn và `y_i ∈ {0,1}`:

```math
Precision(I) = (Σ_{i∈I} y_i) / |I|
```

Nếu chọn 1.000 alert và 230 alert thuộc ngày độc hại thì precision là 23%.

**Incident recall:**

```math
IncidentRecall = số insider có ≥1 alert đúng / tổng insider trong tập
```

**Onset operational recall:** trong các ngày độc hại đầu tiên của từng insider, bao nhiêu ngày lọt top-N
của chính ngày đó. Đây khác với `onset_head_precision_at_42`, vốn chỉ chấm top-42 toàn cục.

**Time to first alert — TTFA:**

```math
TTFA(u) = ngày alert đúng đầu tiên của u − ngày độc hại đầu tiên của u
```

Đơn vị là ngày làm việc. User không bị bắt phải báo riêng, không được loại khỏi câu kết luận.

**Macro recall:** trung bình cộng recall của ba kịch bản, mỗi kịch bản trọng số ngang nhau.

### 7.5. Ba chỉ số tập trung cảnh báo

Ba chỉ số này quyết định việc loại cấu hình ở P8, nên phải định nghĩa chính xác. Gọi `I` là tập alert,
`k = |I|`, và `r(u)` là role của user `u`.

**`top5` — mức dồn alert vào ít user.** Đếm số alert của từng user trong `I`, lấy năm user nhiều alert
nhất, chia cho tổng số alert:

```math
top5 = (Σ 5 giá trị lớn nhất của đếm_alert_theo_user) / k
```

⚠️ **`top5` của dev và test không so trực tiếp được.** Nó có một sàn cơ học phụ thuộc số user trong tập:
ngay cả khi alert rải hoàn toàn đều, năm user cao nhất đã chiếm `5 / n_user`. Với dev *(584 user)* sàn đó
là **0,86%**; với test *(395 user)* là **1,27%**. Hai con số `top5` của hai tập là hai thước khác nhau, chỉ
so được **trong cùng một tập** giữa các mô hình.

**`lift_role` — role bị dồn nhiều nhất, so với tỉ trọng DÂN SỐ của role đó:**

```math
lift_role = (n_alert của role đông nhất / k) / (tỉ trọng dân số của role đó)
```

**`persona_excess` — cùng ý tưởng nhưng mẫu số là tỉ lệ TẤN CÔNG, không phải dân số:**

```math
persona_excess = (n_alert của role đông nhất / k) / (n_ô_dương của role đó / tổng ô dương)
```

⚠️ **`persona_excess` thay `lift_role`, vì mẫu số của `lift_role` sai đối tượng.** `ITAdmin` có attack lift
**2,24×** — tấn công thật sự dồn ở đó, toàn bộ 6 insider KB3 nằm trong role này. Nên khi `vae` bị ghi
`lift_role` **5,55×** so với trần 2,00× thì đó là so sai mẫu số; con số đúng là `5,55 / 2,24` = **2,48×**.
Một mô hình dồn cảnh báo vào role mà tấn công thật sự đang ở đó **không** phải đang đoán persona.
`persona_excess` **không xác định** khi role đó không có ô dương nào — trường hợp này chỉ báo cáo, không
đưa vào rào.

**Trần rò rỉ persona** là mức precision@k mà một bộ phân loại **có giám sát** đạt được khi **chỉ** dùng các
ngày trước cửa sổ tấn công — tức mức có thể đạt bằng việc đoán *chân dung người* thay vì phát hiện *hành
vi*. Ba con số cho ba việc khác nhau, **không được dùng lẫn**: **10,56%** chỉ để mô tả toàn bộ risk set ·
**9,33%** để so khi **chọn** trên development *(k = 581)* · **13,17%** để **phán** trên test *(k = 385)*.

**Macro theo kịch bản:**

```math
MacroRecall = [Recall(KB1) + Recall(KB2) + Recall(KB3)] / 3
```

Metric này cho ba kịch bản trọng số ngang nhau, không để KB2 át kết quả.

**Persona excess:** tỷ lệ alert tập trung vào role chi phối, chuẩn hóa theo tỷ lệ positive thật của role đó.
Giá trị gần 1 nghĩa là mức tập trung tương xứng với nhãn; cao nhiều lần cho thấy policy có thể đang đoán
persona/role thay vì ngày bất thường.

### 7.5. Bootstrap theo user

Các ngày của cùng một insider không độc lập. Vì vậy bootstrap phải lấy lại mẫu theo **user**, không theo
từng dòng. Với top-N/ngày, policy phải được áp lại bên trong mỗi lượt bootstrap; không được chọn một tập
alert cố định rồi chỉ resample nhãn.

---

## §8. Feature engineering

### 8.1. Mục tiêu

Log thô không thể đưa trực tiếp vào hầu hết mô hình tabular. Feature engineering biến log thành một bảng mà
mỗi hàng trả lời ba câu:

1. User hôm nay làm bao nhiêu việc?
2. Hôm nay khác lịch sử của chính user và đồng nghiệp cùng role thế nào?
3. Nhiều kênh có cùng bất thường một lúc hay không?

Pipeline:

```text
logon/device/http/email/file
→ tổng hợp user-ngày
→ g1, g2, g3, g4, g5
→ loại metadata/cột chết/dư thừa
→ biến đổi đuôi nặng và scale
→ ma trận gốc hoặc ma trận thứ hạng
```

### 8.2. Năm nhóm feature đã dựng

| Nhóm | Số cột | Ý nghĩa |
|---|---:|---|
| g1 — đếm/tần suất | **24** | số logon, HTTP, file, email, USB, ngoài giờ... |
| g2 — first-seen | **13** | máy/domain/người nhận mới, số ngày từ lần gần nhất... |
| g3 — lệch cá nhân | **37** | lệch khỏi baseline trượt/neo của chính user |
| g4 — lệch peer | **19** | lệch khỏi người cùng role trong ngày |
| g5 — đồng hiện/xu hướng | **16** | nhiều kênh cùng bất thường, EWMA và slope |

Tổng cộng **109 cột** trong feature store. Nhóm threat-informed chưa được trộn vào nhánh chính.

### 8.3. G1 — đếm và tần suất

Ví dụ:

- `n_http`: số truy cập HTTP.
- `n_device_connect`: số lần cắm USB.
- `n_file`: số thao tác file.
- `n_email_external`: số email ra ngoài.
- Các tỷ lệ hoặc số hoạt động ngoài giờ.

Ưu điểm là dễ giải thích và gần log gốc. Nhược điểm là chúng dễ mã hóa persona: một user vốn luôn làm nhiều
việc có thể luôn nhận điểm cao dù hôm nay không khác thường.

Phản hồi từ P7 cho thấy thêm g1 vào nhánh cá nhân làm precision giảm và cảnh báo tập trung theo role mạnh
hơn. Đây là ví dụ một nhóm feature sạch ở kiểm tra đơn biến nhưng gây hại trong tổ hợp đa biến.

### 8.4. G2 — first-seen

First-seen đo novelty: user có làm điều chưa từng làm hoặc lâu rồi chưa làm không. Ba dạng chính:

- Toàn đời: giá trị chưa từng xuất hiện trong toàn bộ quá khứ.
- Cửa sổ 60 ngày: giá trị không xuất hiện gần đây.
- Khoảng cách: bao nhiêu ngày kể từ lần cuối.

Rủi ro: novelty toàn đời tự giảm theo tenure. User càng làm lâu càng có tập “đã thấy” lớn hơn, nên ít bị
gắn mới. Không được dùng cờ burn-in để mã hóa trực tiếp dải tenure.

### 8.5. G3 — lệch so với chính mình

#### Robust z-score

Với lịch sử `W_{u,t}` của user `u` trước ngày `t`:

```math
rz(u,t) = [x(u,t) − median(W_{u,t})] / [IQR(W_{u,t}) + ε]
```

Trong dữ liệu thật của CERT, IQR bằng zero ở rất nhiều ô. Vì vậy không thể chỉ thêm một epsilon rồi coi kết
quả là liên tục có ý nghĩa. Thiết kế dùng hai chế độ:

- Kênh có tản mát đủ: robust z-score.
- Kênh gần rời rạc/hằng số: novelty, lệch mode và percentile mid-rank.

#### Percentile mid-rank

Nếu nhiều giá trị bằng nhau, percentile dùng hạng trung bình của khối đồng hạng. Bản cũ dùng tỷ lệ
`(history ≤ today).mean()`, khiến một hành vi hằng số nhận percentile 1 mỗi ngày — người nhàm chán nhất lại
bị chấm cao nhất. Lỗi này chạy không exception và chỉ lộ khi đo phân phối feature.

#### Baseline trượt và baseline neo

- **Trượt:** dùng lịch sử gần nhất, thích nghi với thay đổi bình thường nhưng có thể bị KB2 kéo dài làm bẩn.
- **Neo:** dùng 60 ngày đầu làm chân dung cố định, tránh học chiến dịch thành bình thường nhưng có thể lỗi
  thời nếu hành vi thật thay đổi lâu dài.

Cả hai được giữ để mô hình nhìn thấy hai quan điểm; không mặc định neo luôn mạnh hơn.

### 8.6. G4 — lệch so với peer group

Peer baseline so user với những người cùng `role` trong ngày. Khi tính cho user `u`, phải **leave-one-out**:

```text
peer(u,t) = những người cùng role trong ngày t, loại chính u
```

Nếu giữ `u` trong nhóm, giá trị của họ kéo baseline về phía chính họ và làm bất thường bị giảm. Nhóm nhỏ
được shrink về phân phối dân số để tránh median/IQR nhảy mạnh do chỉ có một vài người.

Kết quả sau kiểm kê: g4 không có cột nào vượt cổng đơn biến R2. P7 cũng cho thấy thêm g4 vào nhánh g3+g5
gần như không đổi kết quả. Peer feature vì thế là nhóm hợp lý về lý thuyết nhưng trung tính trên dataset này.

### 8.7. G5 — đồng hiện và xu hướng

Nếu cộng thẳng số sự kiện, HTTP chiếm **86,8%** và át các kênh còn lại. Vì vậy mỗi kênh phải được đưa về
đơn vị so sánh trước khi gộp.

**EWMA** cho chuỗi bất thường `z_t`:

```math
EWMA_t = α z_t + (1−α) EWMA_{t−1}
```

`α` lớn phản ứng nhanh với thay đổi mới; `α` nhỏ giữ trí nhớ dài hơn.

**Slope** là hệ số `β` của hồi quy trên cửa sổ lịch sử:

```math
z_{t-j} ≈ a + βj
```

`β > 0` nghĩa là xu hướng bất thường tăng. Các cửa sổ 7/14/30 ngày cho nhiều tốc độ phản ứng.

Điểm yếu đã đo: nhiều feature EWMA/slope có precision xếp hạng cao nhưng không bắt ngày khởi phát. Đây là lý do nhánh
onset-only P10 đã được đăng ký để kiểm tra việc loại chúng có cải thiện khởi phát hay không.

### 8.8. Ba quy tắc chống leakage

**R1 — độ phân giải:** cho phép thống kê gộp không định danh; cấm feature đại diện cho URL/domain/token cụ
thể gắn với kịch bản.

**R2 — cổng điều tra trên development:** feature đơn biến vượt trần persona dev 9,33% phải được audit, không
tự động coi là tốt. Locked test không được dùng kể cả để quyết định bỏ feature.

**R3 — locked test:** mọi lựa chọn feature, preprocessing, model và policy phải kết thúc trước khi mở test.

### 8.9. Hợp đồng preprocessing

Thứ tự cuối cùng:

```text
0. Loại metadata
1. Loại cột chết
2. log1p cho đếm/đuôi nặng
3. Điền trung tính cho không-có-sự-kiện
4. RobustScaler fit trên dev + winsorize [-10,10]
5. Loại cột dư thừa Spearman ≥ 0,95
```

Kết quả, đối chiếu trực tiếp với `features/feature_manifest.csv` và
`features/tien_xu_ly.json`:

| Trạng thái | Số cột | Nguồn kiểm |
|---|---:|---|
| Đầu ra của builder — g1 `24` · g2 `13` · g3 `37` · g4 `19` · g5 `16` | **109** | số dòng của manifest |
| ⓪ loại metadata theo *provenance*: `nhom_qua_nho` · `trong_so_shrinkage` · 4 cột `scale_zero_*` | −6 | `COT_METADATA` trong `preprocess.py` |
| ① loại cột chết — `chua_tung_thay_n_logon_logoff`, độ phủ 0,09% | −1 | `tien_xu_ly.cot_chet` |
| **Cột ứng viên còn sống** | **102** | `tien_xu_ly.cot_song` — khớp đúng |
| ⑤ loại cột dư thừa Spearman ≥ 0,95 | −15 | `tien_xu_ly.cap_bi_loai` |
| Cột **của manifest** còn lại | 87 | |
| ③ **cờ `khong_co_su_kien` do chính preprocessing TẠO RA** — không nằm trong 109 | +1 | bước ③ của hợp đồng |
| **Đầu vào cuối cùng của mô hình** | **88** | `len(tien_xu_ly.cot)` — khớp đúng |

⚠️ Điểm dễ hiểu nhầm nằm ở dòng áp chót: **cờ `khong_co_su_kien` không phải một feature của builder**. Nó
được sinh ở bước ③ để đánh dấu ô không có sự kiện nào trong ngày, nên nó **không** nằm trong 109 cột của
manifest và phải cộng thêm sau. Nếu bỏ qua chi tiết này thì phép tính trông như sai một đơn vị.

Các percentile `[0,1]` và cờ nhị phân không bị scale lại. Mọi tham số preprocessing fit trên development;
test chỉ được transform bằng artifact đã khóa.

### 8.10. Những lỗi quan trọng đã phát hiện và sửa

#### Lỗi 1 — phép kiểm leakage chưa thực sự kiểm builder

Builder từng bỏ qua dữ liệu được truyền vào và tự đọc panel từ cache. Vì vậy xáo tương lai không đổi quá
khứ — nhưng không phải vì feature đúng, mà vì test không chạm dữ liệu thật. Sau sửa, builder bắt buộc dùng
nguồn được tiêm và feature được đối chiếu từng ô.

#### Lỗi 2 — baseline neo nhìn tương lai trong burn-in

Median/IQR của 60 ngày đầu từng được áp ngược cho chính những ngày đầu, khiến ngày thứ 5 dùng ngày 6–59.
Dù các dòng này ngoài risk set, nó mâu thuẫn với khai báo nhân quả và đã được che đúng.

#### Lỗi 3 — epsilon fit trên toàn bộ user

`ε` của robust z từng được suy từ toàn dataset, gồm locked-test user. Nay tham số phải fit chỉ trên dev và
đóng băng trong artifact.

#### Lỗi 4 — sentinel 999 phá hình học

Giá trị “rất lâu chưa thấy” bằng 999, sau robust scaling, khiến ba cột khoảng cách chiếm **96,82%** tổng
phương sai; effective dimension chỉ **2,38**. Sau median imputation, `log1p` và winsorize, effective dimension
tăng lên **10,83** và không nhóm nào gần như chiếm trọn ma trận.

#### Lỗi 5 — giá trị điền tái dựng tenure

Bỏ cờ “thiếu lịch sử” chưa đủ. Một số feature chưa tính được có giá trị điền đặc biệt, cho phép mô hình nhận
ra chính xác dải tenure 60–89. `slope_truot_30 == 0` từng đạt precision **98,78%**, recall **100%** cho dải
này. Giải pháp đúng là bắt đầu đánh giá sau cửa sổ dài nhất: 90 ngày.

#### Lỗi 6 — leakage phụ thuộc cặp feature × model

Trên cùng 42 cột g3+g5, Copula tập trung theo role thấp còn VAE tập trung cao nhiều lần. Không cột nào đổi;
chỉ mô hình đổi. Vì vậy kiểm feature đơn lẻ không thể bảo đảm không rò rỉ persona; guardrail tập trung phải
đặt ở tầng model/policy.

### 8.11. Kết quả audit định lượng trên feature store

#### Cổng R2 theo nhóm

Cổng R2 quét 103 cột có hướng bất thường trên development, với `k=581` và trần persona **9,33%**:

| Nhóm | Số cột | Cột bị gắn cờ | Tỷ lệ |
|---|---:|---:|---:|
| g1 — đếm thô | 24 | **0** | 0,0% |
| g2 — first-seen | 13 | **0** | 0,0% |
| g3 — lệch cá nhân | 37 | **9** | 24,3% |
| g4 — lệch peer | 19 | **0** | 0,0% |
| g5 — đồng hiện/xu hướng | 16 | **10** | **62,5%** |
| **Tổng** | 109 *(103 có hướng)* | **19** | — |

Tín hiệu đơn biến mạnh không nằm ở đếm thô hoặc first-seen. Nó chủ yếu xuất hiện sau khi so với baseline cá
nhân và gộp nhiều kênh theo thời gian.

#### Mức suy biến IQR

| Feature gốc | IQR cá nhân = 0 | IQR peer = 0 |
|---|---:|---:|
| `n_http` | **99,73%** | **98,67%** |
| `n_email` | 95,04% | 91,96% |
| `n_logon_logoff` | 86,40% | **95,76%** |
| `n_file` | 80,01% | 94,02% |
| `n_device_connect` | 78,40% | 90,95% |
| `n_attachments` | 26,48% | 15,87% |
| `n_domain` | 0,015% | 0,029% |

**7/11** feature có IQR cá nhân bằng zero ở hơn nửa số ô; peer baseline cũng có **6/11** feature vượt 50%.
Vì vậy chuyển từ baseline cá nhân sang peer không tự giải quyết được hiện tượng phân phối suy biến.

#### Precision đơn biến và khả năng bắt khởi phát

| Feature | Nhóm | p@581 | `onset_head_precision_at_42` | Ngày khởi phát bắt được |
|---|:--:|---:|---:|---:|
| `lech_mode_n_http` | g3 | **46,55%** | **0,00%** | **0/42** |
| `phan_vi_n_http` | g3 | 38,73% | 13,88% | 6/42 |
| `chua_tung_thay_n_http` | g3 | 35,02% | 9,90% | 4/42 |
| `ewma_truot_30` | g5 | 33,73% | **0,00%** | 0/42 |
| `ewma_neo_14` | g5 | 33,56% | **0,00%** | 0/42 |
| `n_cap_kenh_cung_bat_thuong` | g5 | 19,47% | **34,17%** | 14/42 |
| `n_events_chuan_neo` | g5 | 13,94% | **35,71%** | **15/42** |
| `n_events_chuan_truot` | g5 | 10,67% | **30,95%** | 13/42 |

Hai thứ hạng gần như đảo chiều. Feature mạnh nhất theo precision tổng không bắt ngày khởi phát nào, trong
khi ba feature đồng hiện cùng ngày có precision tổng thấp hơn nhưng bắt 13–15/42 ngày khởi phát.

#### Dư thừa

Có **17 cặp** Spearman `|r| ≥ 0,95` trên 108 cột đo được. Một số cặp mạnh nhất:

| Cặp | `|r|` |
|---|---:|
| `n_pc_moi` ↔ `co_pc_moi` | **0,9999** |
| `n_domain_moi` ↔ `co_domain_moi` | 0,9993 |
| `n_device_connect` ↔ `n_device_disconnect` | **0,9982** |
| `pz_n_device_connect` ↔ `pz_n_device_disconnect` | 0,9971 |
| `n_logon_logon` ↔ `do_dai_ngay` | 0,9801 |
| `n_file` ↔ `n_file_doc` | 0,9790 |
| `slope_truot_7` ↔ `slope_neo_7` | 0,9744 |
| `n_email` ↔ `n_http` | 0,9585 |

Connect gần như luôn đi cùng disconnect trong cùng ngày, nên một artifact gốc tự nhân thành nhiều cặp dư
thừa ở các nhóm phái sinh. Sau preprocessing, 15 cột được loại theo thứ tự ưu tiên không dùng nhãn.

#### Thiếu giá trị và đồng hạng

| Nhóm | NaN trung bình | Positive có ít nhất một NaN |
|---|---:|---:|
| g1 | 0,01% | 2 |
| g2 | 0,18% | **36** |
| g3 | **0,00%** | 0 |
| g4 | **0,00%** | 0 |
| g5 | **0,00%** | 0 |

Tổng hợp đúng là **36**, không phải 2+36, vì hai ô của g1 nằm trong 36 ô g2.

Ngoài ra, **57/103** feature phải báo precision dưới dạng khoảng vì có tie lớn tại biên top-k:

| Feature | Ô đồng hạng ở biên | Biên độ precision |
|---|---:|---:|
| `chua_tung_thay_n_logon_logoff` | **144.283** | **77,11 điểm** |
| `n_kenh_hoat_dong` | 20.859 | 66,61 điểm |
| `khac_mode_peer_n_http` | 4.154 | 65,75 điểm |
| `chua_tung_thay_n_logon_logon` | 144.155 | 55,08 điểm |

Điều này ngăn việc báo một con số precision giả chính xác cho feature nhị phân hoặc có độ phủ thấp.

#### Hình học trước và sau sửa preprocessing

| Trạng thái | Nhóm chi phối phương sai | PC1 | Effective dimension | max `|x|` |
|---|---:|---:|---:|---:|
| Sentinel 999, chưa winsorize | g2 **96,82%** | 57,6% | **2,38** | khoảng 997 |
| Bỏ sentinel 999 | g2 66,76% | 57,0% | 2,88 | 312 |
| **log1p + winsorize** | g5 43,0% · g3 35,5% | **19,2%** | **10,83** | **10,00** |

Sau sửa, tỷ lệ lớn nhất chạm biên winsorize chỉ **0,0211%**; phân vị 99,9 của `|rz|` còn dưới khoảng 6,8,
cho thấy biên `[-10,10]` không cắt mất một khối dữ liệu lớn.

### 8.12. Kết luận feature engineering

Bước feature không chỉ tạo ra 109 cột. Kết quả quan trọng hơn là một pipeline có:

- Đơn vị và lịch sử rõ ràng.
- Cổng độ phân giải và provenance.
- Phép kiểm tương lai thay đổi nhưng quá khứ không đổi.
- Preprocessing fit chỉ trên dev.
- Artifact có thể đọc lại và kiểm tra hình học.
- Phản hồi ngược từ model để phát hiện persona đa biến.

---

## §8b. Bảng nối: vì sao có nhiều con số precision của Copula

Các phần sau trích nhiều giá trị precision khác nhau của cùng một mô hình. Chúng **đều đúng** nhưng thuộc
các giao thức khác nhau, nên bảng này phải đọc trước để không hiểu nhầm là số liệu thay đổi tuỳ tiện.

| Giá trị | Tập | Giao thức | Ngân sách | Vai trò trong báo cáo |
|---:|---|---|---|---|
| 24,96% | development | P7, fit và chấm cùng tập | `k` = 581 toàn cục | chọn cấu hình mô hình |
| 25,13% | development | đo nghiêm ngặt sau P7 | `k` = 581 toàn cục | kiểm phản chứng |
| 25,37% | development | P8, fit và chấm cùng tập | `k` toàn cục | chẩn đoán độ lạc quan in-sample |
| 24,72% | development | OOF 5 fold theo user | `k` toàn cục | **nền guardrail** của ensemble P8 |
| 18,88% | development | OOF 5 fold theo user | **top-3/ngày** | nền của policy vận hành ở P8-v2 |
| 17,20% | **test** | held-out, mô hình fit trên toàn dev | **top-2/ngày** | **nền của kết quả cuối P9** |

Ba điều rút ra:

1. **Chỉ so được các số cùng hàng giao thức.** So `25,13%` của P7 với `17,20%` của P9 là so hai thước.
2. **Con số tuyệt đối giảm khi giao thức chặt hơn**, đúng như mong đợi: fit-và-chấm-cùng-tập lạc quan hơn
   OOF, và OOF lạc quan hơn held-out.
3. **Đại lượng được đăng ký và kiểm định luôn là *chênh lệch* giữa hai policy trong cùng một giao thức**,
   không phải giá trị tuyệt đối của một policy.

---

## §9. Tầng mô hình P7

### 9.1. Vì sao thử tám mô hình?

Không tái sử dụng máy móc bốn thuật toán Phase 1. Danh sách được chọn để kiểm ba giả thuyết:

| Họ | Mô hình | Câu hỏi |
|---|---|---|
| CDF/cây/phụ thuộc | ECOD, HBOS, Copula, IForest | tương tác giữa feature có mang tín hiệu không? |
| Tái tạo | PCA, VAE | phi tuyến có cải thiện được gì so với tuyến tính? |
| Khoảng cách | kNN, LOF | mất cân bằng phương sai và mật độ cục bộ ảnh hưởng thế nào? |

### 9.2. Tóm tắt thuật toán

**ECOD:** cộng điểm đuôi của từng feature. Ít siêu tham số, bất biến tương đối với biến đổi đơn điệu, nhưng
khó mô hình hóa tương tác.

**HBOS:** histogram từng feature rồi cộng log-density; giả định độc lập mạnh, chủ yếu làm đối chứng.

**Gaussian Copula:** biến mỗi biên về chuẩn qua empirical CDF rồi dùng khoảng cách Mahalanobis có
Ledoit–Wolf shrinkage:

```math
z_j = Φ⁻¹(F_j(x_j))
```

```math
score(x) = (z−μ)^T Σ⁻¹ (z−μ)
```

Nó làm mất khác biệt thang đo và tập trung vào cấu trúc phụ thuộc. Giả định Gaussian/ellipse không hoàn hảo
với feature rời rạc và nhiều tie, nên kết quả thực nghiệm phải được trình bày cùng giới hạn.

**Isolation Forest:** điểm cao khi mẫu bị cô lập qua ít lát cắt ngẫu nhiên. Mạnh với outlier theo trục,
nhưng có thể bị dấu vân tay tenure nếu preprocessing sai.

**PCA reconstruction:** chiếu xuống không gian tuyến tính rồi dùng lỗi tái tạo. Nhanh, dễ giải thích nhưng
có thể ưu tiên tín hiệu kéo dài thay vì ngày khởi phát.

**VAE:** encoder học phân phối latent và decoder tái tạo đầu vào. Dùng Gaussian negative log-likelihood,
không dùng MSE trần để tránh 59 cột phương sai cao át 29 cột thấp. Early stopping chia validation theo
user. Vì ngẫu nhiên, mọi kết quả phải gộp ít nhất 5 seed ở tầng điểm.

**kNN:** khoảng cách tới láng giềng thứ k; bất thường nếu xa phần còn lại.

**LOF:** so mật độ cục bộ của điểm với láng giềng; giả định mạnh và không phù hợp với mọi giao thức
fit→probe vì một số triển khai mang tính transductive.

### 9.3. Hai ma trận và hai loại score

- **Gốc:** ma trận sau preprocessing.
- **Rank:** thứ hạng từng feature, giảm ảnh hưởng phương sai nhưng thay đổi loại tín hiệu.
- **Thô:** anomaly score trực tiếp.
- **Khởi phát:** score hôm nay trừ median score 30 ngày trước của chính user.

Biến đổi rank không đơn giản làm tốt hơn. Với kNN/PCA, precision tổng giảm nhưng
`onset_head_precision_at_42` tăng mạnh; với VAE, chỉ số đó từng giảm. Rank đổi loại tín hiệu mô hình nhìn thấy.

### 9.4. P7a — vì sao không chọn bằng một cột

| Mô hình, ma trận gốc | p@581 | `onset_head_precision_at_42` | Incident |
|---|---:|---:|---:|
| PCA | **33,91%** | **0,00%** | 30/42 |
| VAE | 20,65% | 19,05% | 41/42 |
| Copula | 18,59% | 11,90% | **42/42** |
| ECOD | 14,46% | 16,67% | 31/42 |
| kNN | 12,39% | 0,00% | 30/42 |
| IForest | 7,23% | 14,29% | 19/42 |
| HBOS | 6,02% | 0,00% | 10/42 |
| LOF | 3,44% | 2,38% | 11/42 |

PCA đứng đầu precision nhưng không định vị được ngày khởi phát nào. Chọn PCA chỉ vì 33,91% sẽ tối ưu một
metric và bỏ mục tiêu an ninh quan trọng.

### 9.5. P7b — ba nhánh feature

| Nhánh | Feature | Mục đích |
|---|---|---|
| `day_du` | g1+g2+g3+g4+g5 | đầy đủ |
| `phan_du` | g2+g3+g5 | bỏ đếm tuyệt đối và peer |
| `ca_nhan` | g3+g5 | chỉ lệch cá nhân và đa kênh |

Copula tốt lên khi bỏ g1/g4. Cấu hình được chốt ở P7:

```text
Copula Gaussian
+ nhánh ca_nhan (g3+g5)
+ contamination ①: fit toàn dev không dùng nhãn
+ score thô
```

Ở giao thức chọn P7, cấu hình đạt p@581 **24,96%**, `onset_head_precision_at_42` **21,43%**, incident
**42/42** và tập trung role khoảng **1,25×**. Đây là một lựa chọn cân bằng, không phải cực đại riêng của
khởi phát hay precision.

#### Kết quả Copula theo ba contamination và ba nhánh

Mỗi ô dưới đây lần lượt là `p@581 · onset_head · incident · lift_role`:

| Contamination | `day_du` | `phan_du` | `ca_nhan` |
|---|---|---|---|
| ① toàn dev, không nhãn | 18,59% · 11,90% · 42/42 · **7,59×** | 24,96% · 21,43% · 42/42 · 5,39× | **24,96% · 21,43% · 42/42 · 1,25×** |
| ② bỏ top 1% rồi refit | 23,06% · **0,00%** · 41/42 · 1,1× | 27,71% · 7,14% · 36/42 · 4,8× | **32,36%** · 7,14% · 36/42 · 1,1× |
| ③ chỉ tenure 90–150 | 18,07% · **0,00%** · 41/42 · 10,0× | 24,27% · 19,05% · 42/42 · 5,6× | 24,44% · 16,67% · 41/42 · 1,0× |

Contamination ② cho precision đẹp nhất (**32,36%**) nhưng incident chỉ 36/42 và khởi phát 7,14%. Vì biến
thể ① đã được đăng ký làm chính, không được chọn ② chỉ vì thấy kết quả cao hơn.

#### Ablation tách g1 và g4

| Nhánh Copula | Số cột | p@581 | `onset_head_precision_at_42` | lift_role |
|---|---:|---:|---:|---:|
| `ca_nhan` = g3+g5 | 42 | **24,96%** | **21,43%** | **1,25×** |
| `g1_ca_nhan` = +g1 | 62 | **18,93%** | **9,52%** | **4,98×** |
| `g4_ca_nhan` = +g4 | 57 | 24,78% | 21,43% | 1,28× |

Thêm g1 làm mất **6,03 điểm precision**, mất **11,91 điểm khởi phát** và tăng tập trung role gần bốn lần.
Thêm g4 gần như trung tính. Vì vậy kết luận đúng là **g1 gây hại với Copula**, không phải “g1 và g4 đều
gây hại”.

#### Những cấu hình khởi phát cao hơn cấu hình chốt

| Cấu hình | Khởi phát bắt được | p@581 | lift_role | Incident | Lý do không chọn |
|---|---:|---:|---:|---:|---|
| kNN · rank · day_du · khởi phát | **12/42** | 15,15% | 1,68× | 36/42 | precision thấp; rolling giảm 12,77→5,56 |
| PCA · rank · day_du · khởi phát | **11/42** | 24,10% | **5,92×** | 40/42 | tập trung role cao |
| kNN · rank · day_du · thô | **11/42** | 10,84% | **15,98×** | 30/42 | sát trần persona, tập trung 16× |
| ECOD · rank · day_du · khởi phát | **10/42** | 19,10% | 1,11× | 38/42 | kém precision và incident |
| **Copula · gốc · ca_nhan · thô** | **9/42** | **24,96%** | **1,25×** | **42/42** | cấu hình chốt |

Copula không cực đại hóa khởi phát; nó là thỏa hiệp tốt nhất giữa bốn tầng metric theo tiêu chí đã khóa.

---

### 9.6. VAE: hàm mất mát khi huấn luyện và điểm bất thường là hai thứ khác nhau

Đây là chỗ dễ bị hỏi nhất, nên nói rõ ngay.

**Khi huấn luyện**, mô hình là một VAE tiêu chuẩn: hàm mất mát gồm **Gaussian NLL cộng số hạng KL**, có hệ
số `beta` cho biến thể β-VAE, mặc định `beta = 1,0` *(`ueba/models/tai_tao.py`)*. Nói cách khác, nó **là**
VAE theo đúng nghĩa thông thường, không phải một autoencoder ngẫu nhiên đội tên VAE.

**Khi chấm điểm bất thường**, chỉ dùng phần **reconstruction probability** — kỳ vọng `−log p(x|z)` ước lượng
bằng Monte Carlo với `L = 16` mẫu, **không cộng KL**. Đây là phương pháp *reconstruction probability* của
An và Cho (2015), không phải một lược bỏ tuỳ tiện: điểm bất thường cần đo *mức bất ngờ của quan sát*, còn
KL đo *độ lệch của phân phối hậu nghiệm so với tiên nghiệm*, là một đại lượng về mô hình chứ không về điểm
dữ liệu.

Hệ quả cho phần giải thích ở §14 và trong demo:

- Phân rã điểm **Copula** là **chính xác**: dạng toàn phương `Σⱼ Dⱼ·(prec·D)ⱼ` cộng lại đúng bằng khoảng
  cách Mahalanobis, sai số dưới `1e-9`.
- Phân rã điểm **VAE** chỉ **mô tả**: nó tách sai số tái tạo đã chuẩn hoá `(x − x̂)² / exp(logvar)` theo
  từng cột, gộp qua cả năm seed. Số hạng `0,5·logvar` bị bỏ vì **hằng số theo dòng** nên không giải thích
  được vì sao *ô này* điểm cao. ⚠️ Và vì `p_vae` là **trung bình của phân vị** — mà phân vị là biến đổi
  hạng đơn điệu của NLL — nên các đóng góp theo cột **không cộng tuyến tính** lên `p_vae`. Chúng giải thích
  **NLL thô**, không giải thích trực tiếp giá trị phân vị.

---

## §10. Các phép kiểm phản chứng sau P7

### 10.1. Xáo ngày trong user

Giữ persona của user nhưng phá liên kết score–ngày. Baseline xáo giải thích được khoảng **19,2%** tín hiệu;
phần còn lại giảm đi, cho thấy score không chỉ nhận diện “ai”. Persona chưa bị loại hoàn toàn.

| Điểm | p@581 |
|---|---:|
| Copula thật | **25,13%** |
| Xáo ngày trong từng user, 200 lượt | **4,83%** |
| Dải xáo | **[3,44%; 6,37%]** |

Xáo vẫn cao hơn nền 0,4023% khoảng 12 lần, nên không được nói persona đã biến mất hoàn toàn.

### 10.2. Cảnh báo trước cửa sổ tấn công

Cảnh báo tiền tấn công tập trung trong 1–14 ngày cuối trước thời điểm khởi phát; từ 15 ngày trở lên trở về gần nền. Điều
này phù hợp với tín hiệu tiền triệu hơn là persona cố định, nhưng không chứng minh cảnh báo sớm theo giờ.

| Khoảng cách tới ngày tấn công đầu | Số ô | Tỷ lệ bị cảnh báo | Alert | Insider đóng góp |
|---|---:|---:|---:|---:|
| **1–14 ngày trước** | 408 | **6,373%** | 26 | **15/42** |
| 15–30 ngày trước | 467 | 0,214% | 1 | 1/42 |
| 31–60 ngày trước | 790 | 0,506% | 4 | 3/41 |
| >60 ngày trước | 3.470 | 0,375% | 13 | 6/35 |
| User lành | 138.190 | **0,268%** | — | — |

Mức 1–14 ngày cao khoảng **23,8 lần** user lành; từ ngày 15 trở đi các tỷ lệ lại gần nền.

### 10.3. User-OOF

Chia user thành fold; trong mỗi fold phải fit lại cả preprocessing, model và percentile calibration chỉ bằng
user train. Copula đạt khoảng **23,72%**, CI **[22,72; 24,61]**, incident 42/42. Kết quả giảm nhẹ nhưng không
sụp khi chấm user chưa thấy.

So với in-sample nghiêm ngặt **25,13%**, OOF giảm khoảng **1,41 điểm**, nhỏ hơn nhiều so với khoảng cách tới
trần persona dev 9,33%.

### 10.4. Rolling-origin

Fit trên quá khứ và chấm tương lai theo nhiều mốc; preprocessing cũng phải refit ở từng mốc. Precision trung
vị khoảng **20,63%**. Một bản đo cũ từng dùng sai nhánh và đã bị đính chính; báo cáo chỉ giữ bản nghiêm ngặt.

Ba mốc đủ mẫu lần lượt đạt **19,45% → 24,68% → 20,63%**. Không có xu hướng suy giảm đơn điệu. Bản cũ
`17,02 → 16,02 → 15,08` thuộc nhánh `day_du`, không đo cấu hình g3+g5 đã chốt.

### 10.5. VAE qua năm seed

Trên ma trận nghiêm ngặt g3+g5, VAE đạt p@581 trung bình **32,22% ± 4,33**, nhưng
`onset_head_precision_at_42` chỉ **4,76% ± 2,92**. VAE không đơn giản là “bất ổn”; khả năng định vị đầu
bảng khởi phát của nó **ổn định ở mức thấp**. Nó vì thế phù hợp làm tín hiệu bổ sung hơn là baseline chính.

| Nhánh VAE | p@581 trung bình | Khởi phát trung bình |
|---|---:|---:|
| `day_du`, pipeline lọc từ 88 cột | **24,51% ± 4,02** | **10,48% ± 6,21** |
| `ca_nhan`, pipeline lọc từ 88 cột | **29,36% ± 5,06** | **4,29% ± 1,06** |
| `ca_nhan`, ma trận nghiêm ngặt | **32,22% ± 4,33** | **4,76% ± 2,92** |

Hai dòng đầu không được so trực tiếp với Copula nghiêm ngặt vì preprocessing ban đầu đã nhìn 88 cột.

### 10.6. Điều chưa được chứng minh

- `TTFA=0` không phải cảnh báo trước sự kiện; feature ngày D đã dùng hành vi của chính ngày D.
- Chưa chứng minh tổng quát ngoài CERT.
- Incident 42/42 có thể được làm dễ bởi KB2 dài.
- Persona còn lại và cấu trúc simulator vẫn có thể ảnh hưởng.

---

## §11. P8 gốc — ensemble và risk score

### 11.1. Mục tiêu

P8 thử ghép Copula với VAE, đồng thời thử một tầng risk score tích lũy và cơ chế phát cảnh báo. Mọi cấu hình
được đăng ký và nối bằng chuỗi hash để tránh sửa ngược sau khi thấy số.

### 11.2. Kết quả ensemble trung bình

Ensemble cũ hiệu chỉnh mỗi mô hình về percentile rồi lấy **trung bình cộng**. Nó từng bị gọi nhầm là F1 và
có lúc bị diễn giải như AND; thực tế:

```math
S_mean = [P_copula + P_vae] / 2
```

Trên user-OOF tại ngân sách toàn cục:

- Copula: khoảng **24,72%**.
- Mean ensemble: khoảng **24,88%**.
- Chênh chỉ **+0,16 điểm**, không có bằng chứng cải thiện.
- Ensemble trượt guardrail tập trung: nguồn chính là VAE dồn cảnh báo theo role.

Kết luận: hai mô hình đều có thể tổng quát, nhưng hiệu giữa chúng không đủ lớn và phép gộp trung bình làm
pha loãng tín hiệu đơn phương.

#### In-sample và OOF phải đặt cạnh nhau

| Điểm | In-sample p@k | OOF p@k | Độ lạc quan |
|---|---:|---:|---:|
| Copula | 25,37% | **24,72%** | +0,65 điểm |
| VAE 5 seed | 30,49% | **27,72%** | +2,77 điểm |
| Mean ensemble | 25,85% | **24,88%** | +0,97 điểm |

Nếu lấy hiệu in-sample, mean hơn Copula **+0,48 điểm**; ngoài mẫu chỉ còn **+0,16 điểm**. VAE lạc quan hơn
Copula khoảng bốn lần, nên hiệu của hai số in-sample bị lệch dù từng model nhìn riêng không sụp.

#### Guardrail ngoài mẫu

| Điểm OOF, cùng 42 cột | lift_role | Top-5 user | Khởi phát bắt được |
|---|---:|---:|---:|
| Copula | **1,19×** | 9,43% | 9/42 |
| VAE | **5,55×** | **14,80%** | 5/42 |
| Mean ensemble | **4,88×** | **12,36%** | 9/42 |

Ngưỡng đã đăng ký là lift_role ≤2,00 và top5 ≤12,00%. Mean trượt cả hai; VAE trượt nặng hơn. Precision tăng
của VAE được mua một phần bằng cách dồn cảnh báo vào một role.

### 11.3. Sàng đối tác không nhãn GĐ4/GĐ5

GĐ4 tìm mô hình khác Copula mà không nhìn nhãn. Cổng không nhãn chặn mô hình suy biến hoặc bất ổn nhưng
không biết mô hình có bắt đúng tấn công hay không. Nó chọn HBOS — tín hiệu khác và ổn định, nhưng yếu.

GĐ5 chấm `Copula + HBOS` bằng OOF:

- Precision **10,65%** so với Copula **24,72%**.
- Chênh **−14,065 điểm**.
- CI95 **[−19,107; −8,156]**, trọn dưới zero.

Đây không chỉ là “không thấy lợi ích” mà là bằng chứng suy giảm. Bài học: **khác nhất không đồng nghĩa bổ
sung tốt nhất**; không thể sàng chất lượng chỉ bằng tín hiệu không nhãn.

Quy mô phép sàng:

- **56** ứng viên logic được đăng ký; **48** cấu hình chạy được, LOF bị loại cấu trúc ở giao thức fit→probe.
- **27/56** dòng qua cổng hợp lệ/ổn định không nhãn.
- Hạt giống Copula đã chốt trượt `top5=0,2800` so với ngưỡng 0,25; trong 48 cấu hình, **30/48** qua và
  trung vị top5 là **0,2055**.
- Điểm khởi phát phân tán hơn: **24/24** cấu hình `khoi_phat` qua ngưỡng top5, trong khi điểm thô chỉ
  **6/24**.
- Ứng viên được chọn `HBOS/rank/day_du/khoi_phat` ổn định với Spearman **0,9859**, nhưng ổn định ở một tín
  hiệu yếu và làm ensemble giảm 14,065 điểm.

### 11.4. Risk score cũ

Tầng risk score từng được báo tăng **+3,01 điểm** khi chạy trên mean ensemble. Nhưng mean ensemble sau đó bị
loại. Đo lại đúng baseline Copula:

- Precision giảm **0,49 điểm**.
- `onset_operational_recall` mất 5 trường hợp.
- KB2 cũng không tăng.

Vì vậy risk score cũ bị loại khỏi policy P9. Con số +3,01 vẫn được giữ như lịch sử của một cấu hình đã bị
loại, không được dùng làm kết luận hiện hành.

### 11.5. Cơ chế phát cảnh báo

Ngưỡng giá trị đóng băng bị drift và tạo burst tới nhiều alert/ngày. Cooldown 7 ngày xóa nhiều true positive
hơn false positive vì insider thường tấn công liên tiếp. Top-N/ngày cho tải ổn định và được giữ làm cơ chế
vận hành chính.

#### Đường cong ngân sách offline của Copula

| Mức chuẩn hóa toàn tổ chức | k trên dev | Precision | Recall ngày |
|---:|---:|---:|---:|
| 2 alert/ngày | 492 | **25,81%** | 21,86% |
| **5 alert/ngày** | **1.230** | **25,37%** | **53,70%** |
| 10 alert/ngày | 2.459 | 15,41% | 65,23% |
| 20 alert/ngày | 4.919 | 8,38% | 70,91% |

Từ 2 lên 5 alert/ngày, precision gần như giữ nguyên trong khi recall ngày tăng hơn gấp đôi. Trên 5, precision
giảm mạnh. Đây là lý do mức 5 alert/ngày toàn tổ chức được dùng làm mốc ngân sách, rồi chuẩn hóa xuống
top-3/ngày trên dev và top-2/ngày trên test.

#### Phân phối tải nếu dùng ngưỡng toàn kỳ

| Chỉ số | Alert/ngày |
|---|---:|
| Trung bình | 1,42 |
| P50 | 1 |
| P90 | 4 |
| P95 | 5 |
| P99 | **11** |
| Max | **19** |

Có **162/410 ngày** không có alert, nhưng một ngày có thể nhận 19 alert. Trung bình 1,42 vì thế che khuất
burst. Top-N/ngày loại burst theo cấu tạo.

#### Backtest drift và cooldown

- Ngưỡng giá trị có `do_troi` thay đổi khoảng **0,98 → 1,09 → 0,71 → 0,39** và có horizon burst tới 16
  alert/ngày.
- Top-N/ngày giữ tải cố định và lift ngang mức ngưỡng, với `do_troi` khoảng **0,98–1,19**.
- Cooldown 7 ngày xóa khoảng **15–20 TP** để chỉ bỏ **2–5 FP** mỗi horizon, tương đương tỷ lệ thiệt hại gần
  **5:1**; vì vậy cooldown bị loại.

---

## §12. P8-v2 — mở lại có kiểm soát

### 12.1. Vì sao được mở lại?

P8-v2 không được mở vì “kết quả P8 xấu”. Nó được mở vì các khuyết tật cấu trúc phát hiện sau khi P8 đóng:

- Risk score đo trên cấu hình đã bị loại.
- Một tham số ma trận đăng ký nhưng không có code đọc.
- Copula/rank gần tương đương Copula/gốc, nên một kết luận ablation cũ thực chất là tie-breaking.
- VAE/rank chưa từng được đo trong phép sàng có liên quan.
- Phép gộp max-percentile đã được ghi trước như một giả thuyết P10'.

Phạm vi được khóa ở đúng hai policy A/B, không mở thêm model mới.

### 12.2. Vì sao max-percentile khác mean?

```math
S_A(i) = max(P_copula(i), P_vae(i))
```

Max giữ tín hiệu mạnh đơn phương: nếu Copula hoặc VAE rất tin một ô là bất thường, ô đó không bị mô hình
còn lại kéo xuống. Mean yêu cầu cả hai cùng tương đối cao và có thể tiêu suất ở một “làn thứ tư” — ô không
thuộc đầu bảng của bên nào nhưng trung bình vừa đủ.

Max không có nghĩa là lấy hợp top-k một cách không giới hạn; sau khi tính max vẫn áp cùng top-N/ngày, nên
ngân sách không đổi.

### 12.3. Hai policy đã đăng ký

| Policy | Công thức |
|---|---|
| **A** | `max(Copula_gốc, VAE_gốc)` + top-N/ngày |
| **B** | `max(Copula_gốc, VAE_rank)` + top-N/ngày |

Mọi thứ khác giữ nguyên: g3+g5, user folds, năm seed, epochs, calibration, ngân sách và metric.

### 12.4. Kết quả OOF vận hành

| Policy | Precision | `onset_operational_recall` | Incident | Macro | Top5 | KB1/KB2/KB3 |
|---|---:|---:|---:|---:|---:|---|
| Copula | 18,88% | 35/42 | 42/42 | 63,08% | 12,21% | 88% / 35% / 67% |
| **A** | **23,19%** | **35/42** | **42/42** | **64,38%** | 13,26% | 90% / 45% / 58% |
| VAE gốc | 21,56% | 31/42 | 41/42 | 61,86% | 14,97% | 86% / 42% / 58% |
| **B** | 17,41% | 34/42 | 41/42 | 58,59% | 13,43% | 86% / 32% / 58% |
| VAE rank | 13,75% | 30/42 | 40/42 | 52,63% | 18,63% | 76% / 24% / 58% |

B bị loại vì precision thấp hơn nền và mất một incident trong khi biên đăng ký bằng zero.

### 12.5. Bootstrap 10.000 và Holm

| So với Copula | Chênh precision | CI95 | Kết luận |
|---|---:|---|---|
| **A** | **+4,31** | **[+1,88; +6,03]** | có bằng chứng, qua Holm |
| B | −1,46 | [−2,36; +1,46] | không có bằng chứng |
| VAE gốc, chẩn đoán | +2,69 | [+0,41; +5,38] | ngoài họ policy promotable |
| VAE rank, chẩn đoán | −5,13 | [−7,41; −1,38] | bằng chứng suy giảm |

Giá trị `p` của A được artifact in là `0.0000`; phát biểu thống kê đúng là **`p < 0,0001`** theo độ phân
giải 10.000 lượt, không phải xác suất bằng zero.

So với bootstrap 1.000 lượt đã bị nhìn trước đăng ký, điểm ước lượng không đổi nhưng CI rộng nhẹ:

| Policy | 1.000 lượt | 10.000 lượt |
|---|---|---|
| A | +4,31 `[+1,96; +6,11]` | **+4,31 `[+1,88; +6,03]`** |
| B | −1,46 `[−2,28; +1,38]` | −1,46 `[−2,36; +1,46]` |
| VAE rank | −5,13 `[−7,16; −1,14]` | −5,13 `[−7,41; −1,38]` |

Kết luận không đổi; 1.000 lượt hơi lạc quan về độ chặt của đuôi phân phối.

### 12.6. A cải thiện được gì và không cải thiện được gì?

So với Copula, A:

- Tăng true-positive từ 232 lên 285 ở cùng ngân sách.
- Có 86 TP thêm nhưng mất 33 TP cũ.
- Không thêm insider mới.
- 83/86 TP thêm thuộc KB2; KB3 không có TP thêm.
- TTFA trung vị giữ 0; số bắt trong ≤7 ngày còn kém một trường hợp.
- `persona_excess` khoảng 0,98×, không cho thấy dồn role bất thường ở metric này.

Do đó phát biểu chuẩn là:

> Trên development, max-percentile cải thiện precision của danh sách ngày độc hại, chủ yếu bằng cách tăng
> độ phủ các ngày lặp trong KB2. Nó giữ incident và `onset_operational_recall` của Copula, nhưng chưa tăng phát hiện sự cố hoặc
> phát hiện sớm.

#### Phân rã bốn làn ở cùng top-N/ngày

| Làn của max-percentile | Alert | TP | FP | Precision |
|---|---:|---:|---:|---:|
| Chỉ Copula cao | 284 | 45 | 239 | 15,8% |
| Chỉ VAE cao | 279 | **86** | 193 | **30,8%** |
| Cả hai cùng cao | 666 | **154** | 512 | 23,1% |
| Không bên nào cao | **0** | 0 | 0 | — |

Làn VAE-only có precision cao nhất và chính là nguồn bổ sung của max. Ngược lại mean-percentile từng tiêu
**105** suất cho làn “không bên nào”, chỉ có **8 TP**, precision **7,6%** — một làn tiêu hết suất mà gần như không đổi lại được gì.

#### TTFA development

| Policy | TTFA trung vị | Không phát hiện | Bắt ≤1 ngày | ≤3 ngày | ≤7 ngày | ≤14 ngày |
|---|---:|---:|---:|---:|---:|---:|
| Copula | 0,0 | 0/42 | 40 | 41 | **42** | 42 |
| A | 0,0 | 0/42 | 40 | 41 | **41** | 42 |

Hai policy tương đương ở đa số mốc; tại ≤7 ngày A kém một insider. Con số này củng cố việc không gọi A là
cải thiện phát hiện sớm.

### 12.7. Backtest theo thời gian

Trong ba chân trời đủ mẫu, max hơn Copula cả precision và số positive bắt được. Tuy nhiên cả hai vẫn drift
nếu dùng ngưỡng giá trị; top-N/ngày mới là cơ chế giữ tải. Số ngày khởi phát ở từng horizon quá nhỏ để kết luận về
phát hiện sớm.

| Chân trời test | Copula precision / TP | A precision / TP |
|---|---:|---:|
| 2010-12-03 | 33,33% / 30 | **36,67% / 33** |
| 2011-01-12 | 39,58% / 38 | **47,92% / 46** |
| 2011-02-21 | 34,00% / 34 | **43,00% / 43** |
| 2011-04-02 | không đủ mẫu | không đủ mẫu |

Số ngày khởi phát thật trong bốn cửa sổ chỉ **5 · 10 · 1 · 1**, nên bảng backtest không đủ lực thống kê để
so khởi phát hoặc incident.

### 12.8. Trạng thái đóng P8-v2

- A là policy duy nhất được mang sang P9.
- B, risk score cũ, mean/min/product và các model mới không được mở lại.
- A vẫn là kết quả exploratory trên development.
- Baseline an toàn trước P9 vẫn là Copula + top-N/ngày.

---

## §13. P9 — locked test đúng một lần

> **✅ ĐÃ CHẠY — 2026-08-14.** Registration `dang_ky_p9.json` hash `df85715e80a9`, liên kết thứ **8** của chuỗi băm
> băm, ghi **trước** khi nhãn test được mở. Marker `p9_da_mo.json`: `started` 00:42:01 → `completed`
> 00:55:14, **không có lần mở thứ hai**. Kết quả sinh tự động ở [`docs/P9.md`](../docs/P9.md).

### 13.1. Policy duy nhất

```text
g3 + g5
→ preprocessing fit trên DEV
→ Copula gốc
→ VAE gốc, 5 seed
→ percentile calibration bằng DEV
→ max-percentile
→ top-N/ngày
```

`N_test = 2` alert/ngày, suy từ cùng tỷ lệ ngân sách trên số ô/ngày của test. Benchmark toàn cục `k=385`
vẫn tính nhưng là kết quả phụ.

### 13.2. Tách hai tiến trình

**Tiến trình không nhãn:** fit trên dev, chấm test, ghi `(user, day)` và các score. Loader phải đọc
`khoa_risk_set.parquet`, không đọc panel mang label.

**Tiến trình có nhãn:** xác minh hash, tạo marker exclusive với trạng thái `started`, sau đó mới đọc nhãn,
join one-to-one theo `(user, day)`, chấm metric và chuyển marker thành `completed`.

Việc tách tiến trình biến lời hứa “không nhìn nhãn” thành một ràng buộc có thể kiểm, thay vì chỉ là quy ước.

### 13.3. Cổng tái lập trước khi mở test

Hai tiến trình sạch chạy lại score dev. Cho phép tolerance đã đăng ký:

- Spearman ≥ 0,9999.
- Overlap top-N ≥ 99,5%.
- Tỷ lệ ngày có danh sách khác ≤ 1%.
- Max lệch percentile ≤ 0,005.

Nếu không đạt, P9 bị chặn; phải tạo mắt đăng ký mới với hash code mới, không sửa ngược đăng ký hiện tại.

### 13.4. Stop rule đã khóa

| Kết quả A − Copula trên test | Quyết định |
|---|---|
| Chênh > 0 và CI95 loại 0 | xác nhận ngoài mẫu, giao policy A |
| Chênh > 0 nhưng CI95 chứa 0 | chưa đủ bằng chứng, giao Copula |
| Chênh ≤ 0 | kết quả âm, giao Copula |

Không chọn lại model, không đổi ngưỡng và không mở test lần hai sau khi thấy kết quả.

### 13.5. Kết quả

Locked test: **96.915** ô · **395** user · **385** ô dương · **28** insider · **28** ngày khởi phát.
Chính sách phát **top-2/ngày** → **820** alert.

Hai ngày trong risk set chỉ có một ô hợp lệ, nên tổng thực tế là
`409 × 2 + 2 × 1 = 820`, không phải 822. Ở cùng ngân sách 820 alert, kết quả có thể đọc trực quan như sau:

| Chính sách | TP | FP | Precision | Ý nghĩa |
|---|---:|---:|---:|---|
| Copula | 141 | 679 | 17,20% | baseline đã khóa |
| VAE | 168 | 652 | 20,49% | precision tốt nhưng chỉ bắt 13/28 onset và 26/28 incident |
| **A = max-percentile** | **171** | **649** | **20,85%** | giữ bao phủ của Copula và nhận thêm tín hiệu từ VAE |

So với Copula, A thay **30 FP bằng 30 TP** trong cùng danh sách 820 alert. Precision tăng tương đối khoảng
**21,3%** (`20,85 / 17,20 − 1`), nhưng đại lượng được đăng ký và kiểm định vẫn là chênh lệch tuyệt đối
**+3,66 điểm phần trăm**.

| Metric | Copula test | **A** test | Chênh / ghi chú |
|---|---:|---:|---|
| **Precision top-2/ngày** | **17,20%** (141/820) | **20,85%** (171/820) | **+3,66 điểm** · CI95 bootstrap user **[+1,73, +5,60]** · `p` **0,0002** |
| `onset_operational_recall` | **22/28** | 21/28 | −1; mẫu số 28 ngày khởi phát |
| Incident recall | **28/28** | **28/28** | cả hai đạt trần |
| TTFA — trung vị | 0,0 | 0,0 | không phát hiện: 0/28 ở cả hai |
| TTFA — ≤1 / ≤3 / ≤7 / ≤14 ngày | 24 / 27 / 28 / 28 | 25 / 27 / 27 / 28 | A sớm hơn ở ≤1, kém 1 ở ≤7 |
| TTFA — trung vị theo KB | 0 / 0 / 0 | 0 / **1** / 0 | A chậm 1 ngày ở KB2 |
| **Macro** | 53,18% | **57,76%** | +4,58 điểm |
| KB1 | 23/36 (63,9%) | **25/36 (69,4%)** | +2 ô |
| KB2 | 113/341 (33,1%) | **141/341 (41,3%)** | **+28 ô** — phần tăng chính |
| KB3 | 5/8 (62,5%) | 5/8 (62,5%) | không đổi |
| Top5 | 19,39% | **19,27%** | A **không** dồn hơn nền |
| Persona excess | 0,51× | 0,51× | modal role `ProductionLineWorker` ở cả hai |
| Benchmark global `k`=385 | 27,79% | 38,70% | **phụ**, không quyết policy · trần persona test 13,17% |

⚠️ **Đọc bảng này kèm ba lưu ý.** `28/28` incident là **trần bão hoà** — nó không phân biệt được mô hình
nào, chỉ nói mỗi insider có ít nhất một ngày lọt danh sách. Phần tăng của A **tập trung ở KB2** (+28 ô
trên tổng +30, tức **93,3%**), đúng như đã thấy trên development; A không thêm incident mới mà thêm ngày
đúng của những incident Copula vốn đã bắt được. Và `vae` đơn đạt benchmark global cao nhất (**42,08%**)
nhưng **incident 26/28** và `onset_operational_recall` **13/28** — thêm một lần nữa cho thấy vì sao
`precision@k` một mình không đủ.

### 13.6. Kết luận P9

Bootstrap **10.000** lượt theo user, chính sách top-2/ngày **áp lại bên trong từng lượt tái lấy mẫu**:

> **A − Copula = +3,66 điểm · CI95 [+1,73, +5,60] · `p` = 0,0002 — CI loại 0.**

Rơi vào nhánh `chenh_duong_va_CI_loai_0` của stop rule đã khoá:

> ## ✅ **XÁC NHẬN NGOÀI MẪU. Giao policy A.**

Kết luận này được **đọc thẳng từ registration**, không diễn giải lại sau khi thấy số — mã chấm điểm chọn
nhánh bằng `if`, và ba nhánh đã được viết ra trước khi nhãn test được đọc.

**Cổng tái lập trước khi mở test (§13.3) — không cần dùng tới tolerance.** Cả ba vector đều **bit-exact**
qua hai tiến trình sạch: `0/144.416` ô lệch, `0/410` ngày có danh sách khác, Spearman `1,000000000`.
Phát biểu đúng là **toàn bộ quy trình fit → hiệu chỉnh → chấm theo cùng thứ tự** tái lập bit-exact giữa hai
tiến trình sạch. Điều này chưa chứng minh một VAE đã lưu sẽ cho score bất biến khi gọi lặp lại, đổi batch,
đảo thứ tự dòng hoặc chuyển GPU sang CPU, vì `VAE.diem()` dùng Monte Carlo reconstruction. Đây là cổng
phải kiểm riêng khi đóng gói policy A, không được suy rộng từ phép tái lập P9.

**Development → test.** Chênh `A − Copula` **+4,31 → +3,66** (−0,65 điểm). Mức tuyệt đối rơi ở cả hai
(17,20% và 20,85% so với 18,88% và 23,19%) vì ngân sách test chặt hơn — top-2/ngày thay vì top-3. Thứ
đang được kiểm định là **chênh**, và nó giữ được khoảng **85%** hiệu ứng development (`3,66 / 4,31`).

**A không thắng mọi trục.** Onset giảm từ **22/28** xuống **21/28**; TTFA trung vị không đổi; KB3 không
cải thiện. Vì vậy câu kết luận chính xác là: A cải thiện **xếp hạng ngày độc hại và giảm FP trong ngân sách
analyst**, đồng thời giữ incident recall, nhưng không chứng minh phát hiện sớm tốt hơn Copula.

---

## §14. Sau P9 — giải thích và P10 onset-only

> **Trạng thái:** `P9-ERROR-ANALYSIS` **đã chạy xong**; **P10** onset-only vẫn **hoãn nguyên vẹn**. Hai việc
> này tách tên và tách mục đích: error analysis giải thích TP/FP/FN trên development, P10 là nhánh feature đã
> đăng ký trước ngày mở test. Cả hai **không** được dùng để sửa policy A sau khi nhìn locked test.
>
> ⚠️ Ràng buộc này giờ chặt hơn trước, vì locked test **đã được mở**: bất kỳ thay đổi policy nào sau §13 đều
> là chọn theo test, và không còn tập độc lập nào trong r4.2 để kiểm lại.

### 14.1. Nhánh onset-only đã đăng ký trước

Mười feature EWMA/slope làm mốc đánh giá phải lùi từ 60 lên 90 ngày, nhưng ở phép audit chúng không bắt
được ngày khởi phát. Nhánh onset-only bỏ nhóm feature xu hướng này và dùng risk set riêng bắt đầu từ ngày 60.

Các mẫu số đã được khóa trước khi chạy:

- Toàn bộ: 270.775 ô.
- Development: 162.010 ô.
- Test tương ứng lịch sử: 108.765 ô — **cột này nay vô hiệu**, vì locked test đã dùng. P10 chỉ còn chạy được
  trên development.

Precision thường của nhánh chính và onset-only không so trực tiếp được vì mẫu số, nền và trần persona khác
nhau. Mục tiêu là xem liệu bỏ feature chậm có tăng khả năng định vị khởi phát hay không.

Đây là trục **chưa cải thiện qua bất kỳ phép thử nào**: onset giữ nguyên qua mọi cấu hình đã chạy, trong
khi incident đã bão hòa. Ba lần mở rộng họ mô hình đều cho kết quả âm.

⚠️ Điều đó **không** chứng minh nút thắt nằm ở feature. Việc thêm mô hình không cải thiện onset mới chỉ
loại được **một** giả thuyết. Nút thắt cũng có thể nằm ở nhãn mức ngày, ở ngân sách top-N, ở độ phân giải
cuối ngày của dữ liệu, ở cấu trúc simulator, hoặc đơn giản ở chỗ chỉ có 42 ngày khởi phát trên
development — một mẫu quá nhỏ để phân biệt.

Phát biểu đúng là: các lần mở rộng mô hình chưa cải thiện onset, và điều đó tạo động lực **kiểm giả thuyết**
rằng nhóm feature xu hướng cùng mốc burn-in 90 đang hạn chế khả năng định vị khởi phát. §11b là phép kiểm
đó, không phải kết luận của nó. Vì vậy nếu thiếu thời gian thì hoãn nguyên vẹn, không làm nửa vời.

### 14.2. P9-ERROR-ANALYSIS — không gọi là P10

Phân tích chạy trên development, ngân sách top-3/ngày trên 410 ngày, tổng **1.229 alert**. Phần test chỉ
trích lại số đã tồn tại trong `p9.json`, không tạo thêm phép lựa chọn hay phép đo mới. Quy tắc chọn ví dụ
được đăng ký trước khi nhìn kết quả: điểm cao nhất, gần biên `N/N+1` nhất và một ca rút bằng seed cố định.

| | Copula | A max-percentile |
|---|---:|---:|
| TP | 232 | **285** |
| ô A thêm | — | 86 |
| ô A mất | — | 33 |
| FP | 997 | 944 |

Tổng alert không đổi vì top-N/ngày chặn tải theo cấu tạo. A loại **246** FP cũ và thêm **193** FP mới.

Phát biểu chính xác: **A không phát thêm một cảnh báo nào và không phát hiện thêm insider nào**; nó thay
đổi *thành phần* của cùng **1.229** suất, và qua đó tăng ròng **53** ngày độc hại được bắt, đồng thời
giảm **53** FP. Đây là **đánh đổi trong một ngân sách cố định**, không phải mở rộng năng lực phát hiện.

### 14.3. Bốn câu hỏi và câu trả lời đo được

**A thêm ngày ở giai đoạn nào của chiến dịch?** Tính vị trí tương đối trong chuỗi ngày dương của chính user
đó: **47 ô ở một phần ba đầu, 32 ô ở giữa, 7 ô ở một phần ba cuối**, trung vị 0,32. A nghiêng về
nửa đầu chiến dịch. Đó là hướng có giá trị vận hành, nhưng **vẫn không phải phát hiện sớm hơn**: onset đo
ngày khởi phát, và ở đó A không hơn. A làm dày hồ sơ của chiến dịch đã bị bắt.

**VAE bổ sung tín hiệu nào?** So trung bình feature đã tiền xử lý giữa nhóm A thêm được và nhóm cả hai cùng
bắt, các cột lệch nhất là `chua_tung_thay_n_http`, `phan_vi_n_http`, `phan_vi_n_file` và
`phan_vi_n_logon_logoff`. Đây là **mô tả tương quan**, không phải quy nhân quả: điểm Copula là Mahalanobis
trên quan hệ nhiều cột, nên không cột nào "gây ra" điểm.

**TP thêm đổi lấy những FP nào?** Phân rã bốn làn cho thấy cơ chế:

| Làn | alert | TP | precision |
|---|---:|---:|---:|
| chỉ Copula chọn | 284 | 45 | 15,85% |
| chỉ VAE chọn | 279 | 86 | **30,82%** |
| cả hai cùng chọn | 666 | 154 | 23,12% |
| không bên nào chọn | **0** | 0 | — |

Làn thứ tư **bằng 0 đúng theo cấu tạo**: `max(a, b)` luôn bằng `a` hoặc `b` nên không thể nâng một ô nằm
ngoài top-`k` của cả hai model. Đó khác hẳn `mean` và `min` ở P8, vốn tiêu 39 và 113 suất ở precision 10,3%
và 7,1%, tức dưới cả nền.

Cần phân biệt rõ hai mệnh đề. Việc **làn thứ tư rỗng** là đúng theo cấu tạo của phép `max`. Việc điều đó
làm `max` **tốt hơn** thì **không** suy ra được từ đó: `mean` và `min` tiêu suất ở precision dưới nền là một
**quan sát thực nghiệm trên dữ liệu này**, không phải một định lý — trên một tập dữ liệu mà các ô ở làn thứ
tư lại có ích, kết luận sẽ ngược. Cách phát biểu đúng là: `max` **giữ lại tín hiệu mạnh của từng model thay
vì pha loãng nó**, và việc nó thực sự tốt hơn được xác nhận bằng **kết quả P9** — tăng 3,66 điểm precision,
CI95 `[+1,73; +5,60]`, `p` = 0,0002 — chứ không bằng lập luận cấu tạo.
Làn "chỉ VAE chọn" có precision cao nhất — đó chính là nguồn của mức lợi ích.

**Vì sao A mất một onset?** Ca duy nhất là user `KRL0501` ngày 2010-11-22, kịch bản KB2. `max` chỉ nâng điểm chứ
không bao giờ hạ, nên ô này **không** bị A cho điểm thấp hơn: VAE chấm thấp hơn Copula nên `p_max` giữ
nguyên giá trị của Copula, và ô bị đẩy xuống **hạng 4 trong khi `N` = 3** bởi các ô khác cùng ngày được nâng
nhiều hơn. Ngân sách cố định nên nâng ai đó lên là đẩy ai đó xuống. Không sửa được bằng cách chỉnh `max`;
muốn giữ onset phải đổi cơ chế phát, chẳng hạn hai hàng đợi, và đó là đổi policy đã xác nhận.

### 14.4. Một cảnh báo an toàn phải theo dõi

FP mà A **thêm mới** dồn vào `ITAdmin`: **63/193 = 32,64%**, so với chỉ 14,23% trong nhóm FP bị loại.
Đây đúng là role mà `DINH-BANG-VA-GOP.md` đã gắn cờ cho VAE, và đúng hình dạng rò rỉ persona mà hợp đồng đo
lường sinh ra để chặn.

Nó **không** làm A trượt hợp đồng vận hành: trên locked test `top5` và `persona_excess` của A vẫn nằm trong
mức của Copula (§13). Nhưng nó là lý do cụ thể để **không nới `N` lên mà không đo lại** — cơ chế mang lại
lợi ích của A cũng là cơ chế mang rủi ro này.

Hai phân rã khác không cho thấy bất thường: TP A thêm trải trên tám role, và tenure trung vị của nhóm đó là
217,0 so với 229,0 của toàn bộ ô dương, tức không bắt theo tuổi lịch sử.

### 14.5. Phân bố theo kịch bản

Trong 86 ô A thêm được: **KB1 3 ô, KB2 83 ô, KB3 0 ô**. Lợi ích tập trung gần như hoàn toàn ở KB2,
đúng như đã thấy trên development ở P8-v2 và đúng như caveat bắt buộc số 4.

Trên tập test, mẫu số từng kịch bản **suy được** từ `p9.json`: `recall_kich_ban` là số hữu tỉ nên khôi phục
được cả tử lẫn mẫu — `23/36`, `113/341`, `5/8` — và ba mẫu số cộng lại đúng bằng **385** ô dương. Bảng
KB ở §13.5 vì vậy tái lập được, không phải gõ tay.

Thứ **không** suy được từ `p9.json` là phân rã *ô nào* A thêm và *ô nào* A mất theo kịch bản: việc đó cần
thành viên từng ô, trong khi artefact chỉ lưu recall gộp. Bảng “A thêm bao nhiêu ô mỗi KB” vì vậy chỉ có
cho development.

### 14.6. Câu hỏi chưa trả lời được

Incident 42/42 trên development và 28/28 trên test có phải bão hòa do cửa sổ tấn công dài hay không —
**error analysis không trả lời được câu này**. Cả hai cấu hình đều đạt trần nên không còn độ phân giải để so.
Câu trả lời chỉ đến từ một dataset khác, tức P11 với r5.2.

---

## §15. Hạn chế và giá trị ngoại suy

### 15.1. Dữ liệu mô phỏng

CERT r4.2 không phản ánh đầy đủ nhiễu của doanh nghiệp thật. Các hành vi bình thường có tính script cao;
một số user thực hiện chính xác gần cùng số hoạt động mỗi ngày. Mô hình phát hiện bất thường vì thế có thể
đạt kết quả lạc quan hơn thực tế.

### 15.2. Dense needles

Tỷ lệ insider 7% cao hơn SOC thật rất nhiều. Precision không thể được áp dụng trực tiếp vào vận hành. Ngay cả FP
trên 1.000 user/ngày trong CERT cũng có xu hướng lạc quan vì positive dày hơn.

### 15.3. Persona của simulator

Insider khác người lành từ trước tấn công. Dù đánh giá mức ngày, chia theo user và bỏ g1/g4 đã giảm rủi ro,
persona chưa thể được tuyên bố loại bỏ hoàn toàn. P8 cho thấy cùng feature, VAE và Copula có mức tập trung
persona khác nhau.

### 15.4. Không có nghỉ phép

Toàn bộ ngày vắng mặt là cuối tuần/lễ. Hệ thống chưa học cách tránh FP sau kỳ nghỉ, đổi lịch, đi công tác,
luân chuyển vai trò hoặc sự kiện tổ chức — các nguồn drift phổ biến ngoài thực tế.

### 15.5. KB2 chi phối metric ngày

KB2 chiếm phần lớn positive và kéo dài nhiều tuần. Một insider KB2 có hàng chục cơ hội được bắt, trong khi
KB3 chỉ có hai. Precision tổng phải luôn đặt cạnh macro, incident, recall ngày khởi phát và từng kịch bản.

### 15.6. End-of-day chứ không real-time

Feature của ngày D dùng toàn bộ hoạt động ngày D. Alert “đúng ngày đầu” có thể chỉ xuất hiện sau khi hành vi
độc hại trong ngày đã xảy ra. Muốn tuyên bố early warning real-time phải đổi đơn vị thành giờ hoặc prefix
theo sự kiện — một bài toán khác.

### 15.7. Batch-transductive và peer feature

Một số peer statistic có thể dùng telemetry của tất cả user cùng ngày. Đây phù hợp với chấm lô cuối ngày,
nhưng không phải inductive thuần. Nhánh hiện hành g3+g5 không dùng peer g4, nên policy P9 giảm phụ thuộc vào
điểm này.

### 15.8. Chưa có external validation

Cho đến P11/r5.2 hoặc một dataset doanh nghiệp thật, không được trình bày 42/42 incident hay precision
development như năng lực triển khai chung của UEBA.

### 15.9. Từ policy đánh giá sang policy vận hành còn một khoảng cách

P9 xác nhận **top-2/ngày cố định trên toàn cửa sổ test**. Con số 2 được suy từ trung bình 235,8 ô/ngày,
nhưng phân phối số ô theo ngày rất lệch: nhiều ngày burn-in gần rỗng, trong khi ngày ổn định có khoảng
353–395 ô. Nếu suy lại `N` từ từng batch, cùng một ngày có thể nhận top-2 khi nằm trong cả cửa sổ nhưng
top-3 khi được chấm riêng. Vì vậy CLI triển khai không được suy `N` ngầm từ toàn batch.

Ba chế độ phải tách bạch: `locked-replay` dùng đúng `N=2` và đúng hash hàng để tái dựng P9; người vận hành
có thể đặt số alert/ngày cố định; hoặc dùng tỷ lệ tính riêng từng ngày. Chế độ tỷ lệ theo ngày là mở rộng
không phụ thuộc cách chia lô, nhưng **chưa được P9 xác nhận**.

Ngoài ra, VAE ước lượng reconstruction score bằng Monte Carlo. Cổng G0 đo trực tiếp cho thấy gọi lại,
đảo dòng, đổi cỡ lô hoặc chấm từng ngày đều **không bit-exact**; Spearman khoảng 0,990 và overlap alert
khoảng 98,70–99,10%. Khôi phục đúng RNG state trước khi chấm mới tái dựng bit-exact P9.

Bundle `policy_A` vì thế lưu `rng_state.npz`; `locked-replay` cần CUDA, đúng thứ tự dòng và batch size
8192. Trên CPU, chế độ tỷ lệ-ngày vẫn tất định và vẫn cho **923 alert** như CUDA, nhưng lệch **7 alert mỗi
phía**, overlap **99,24%**.
CPU là chế độ vận hành mở rộng, không phải bản tái dựng P9. Những giới hạn này đã được ghi thẳng vào README
của bundle thay vì che bằng một tuyên bố “chạy được trên mọi thiết bị”.

---

## §16. Công sức kỹ thuật và khả năng tái lập

### 16.1. Tài sản đã xây dựng

| Lớp | Tài sản |
|---|---|
| Dữ liệu | chuyển CSV lớn sang Parquet/zstd, kiểm số dòng, panel đầy đủ |
| Nhãn | mapping user/window/event, risk set và split đóng băng |
| Feature | manifest allowlist, builder g1–g5, feature store, audit R2/store |
| Preprocessing | artifact fit-dev, provenance, dead/redundancy, hình học |
| Model | tám model nội bộ, train/gate/report, OOF và rolling-origin |
| Ensemble | percentile calibration, nhiều toán tử gộp, top-N/ngày, bootstrap |
| P9 | đăng ký hash, scoring không nhãn, marker mở nhãn một lần, stop rule |
| Tài liệu | dataset, weaknesses, problem, feature, model, ensemble, P8-v2, P9 và báo cáo Phase 2 |
| Artefact A | bundle `policy_A` phiên bản 1.0.0, CLI chấm feature store, schema, provenance, RNG state và ví dụ cố định |

### 16.2. Vì sao giữ nhật ký lỗi?

Các lỗi được ghi lại không phải để làm báo cáo dài hơn. Chúng cho thấy phép kiểm nào thực sự có giá trị:

- Một test có thể xanh vì không chạm artifact thật.
- Một assert có thể đếm thứ được khai báo thay vì thứ thực sự xảy ra.
- Một feature sạch đơn biến có thể tạo persona đa biến trong model.
- Hai kết quả đều OOF chưa chắc so được nếu khác fold/ma trận/ngân sách.
- Một kết luận đúng vì lý do sai vẫn phải bị bác và viết lại.

Giữ lịch sử giúp người đọc phân biệt kết quả cuối với đường thử đã bị loại, đồng thời tránh lặp lại lỗi.

### 16.3. Trạng thái kiểm tra

Hai cổng tự động, chạy lại được bằng hai lệnh:

```bash
pytest tests/ -q
python dataset_selection/check_doc.py
```

Tại lần chạy ngày **2026-08-14**, sau khi hoàn tất tầng demo: `check_doc` **1.372 giá trị, 0 vấn đề**;
pytest **240 passed, 1 xpassed**, trong đó **16** test riêng cho artefact A và **11** test riêng cho tầng
demo.

⚠️ **Hai con số này thay đổi theo thời gian và điều đó là mong muốn.** `check_doc` tăng mỗi khi một tài
liệu mới được đưa vào cổng; số test tăng mỗi khi một bất biến mới được khóa lại. Chúng là **ảnh chụp**, không
phải mục tiêu. Cách đọc đúng là chạy lại hai lệnh trên, không phải đối chiếu với con số in ở đây.

Cổng tài liệu đã được mở rộng hai lần trong tuần bàn giao. Trước đó `check_doc` dừng ở **1.266** giá trị và
**không bao gồm báo cáo này** — đúng lỗ hổng đã bịt cho `docs/REPORT.md` ngày 06/08, khi toàn bộ phần bước 6
của báo cáo mentor nằm ngoài cổng và đã lệch thật. Lần chạy đầu sau khi mở rộng phát hiện **6 giá trị lệch**
trong bốn tài liệu, tất cả đều là lỗi thật của người viết chứ không phải cảnh báo giả.

`check_doc` xác nhận giá trị JSON xuất hiện đúng trong tài liệu; nó **không** tự nhận biết một câu kết luận
cũ đã bị kết quả mới thay thế. Với các tài liệu sinh tự động, thứ nó thực sự bắt là **tài liệu cũ** — bộ sinh
đổi mà tài liệu chưa chạy lại. Báo cáo này vì vậy vẫn cần thứ tự ưu tiên nguồn và audit thủ công.

### 16.4. Chuỗi nguồn của một kết quả

Mỗi claim quan trọng nên truy theo chuỗi:

```text
registration JSON
→ source code đã hash
→ score/result artifact
→ bộ sinh Markdown
→ check_doc
→ bảng trong báo cáo
```

Ví dụ lựa chọn A dùng `dang_ky_p8e.json`, `tang12_max.json`, `p8v2_B.json`, `bootstrap_10k.json` và bộ sinh
`bao_cao_p8v2.py`. Phép xác nhận dùng `dang_ky_p9.json`, `p9__test.npz`, `p9.json`, marker
`p9_da_mo.json` và `bao_cao_p9.py`; không dựa vào việc chép tay con số vào tài liệu.

---

## §17. Timeline Phase 2

| Giai đoạn | Công việc | Kết quả/điểm ngoặt |
|---|---|---|
| 30/07 | mở Phase 2, chọn dataset | loại AIT-ADS cho UEBA; chọn CERT r4.2 |
| 30/07 | sàng suy biến + weaknesses | phát hiện URL/content, persona 75,7%, nền tất định |
| 31/07 | problem definition | khóa user-day, split user, metric và locked test |
| 01–05/08 | feature engineering | 109 feature, 88 vào model, burn-in 90, bảy vòng sửa |
| 05–07/08 | P7 models | thử 8 model; chọn Copula g3+g5; chạy phản chứng |
| 06–11/08 | P8 | ensemble mean không cải thiện; sàng HBOS cho kết quả âm |
| 12–13/08 | P8-v2 | sửa khuyết tật; A max-percentile thắng development; B bị loại |
| 13–14/08 | chuẩn bị P9 | đăng ký, hash, test, tách score/label |
| 14/08 | P9 | mở locked test đúng một lần; A vượt Copula +3,66 điểm, CI95 loại 0 |
| 14/08 sau P9 | đóng gói + giải thích | bundle A 1.0.0 tái dựng bit-exact; `P9-ERROR-ANALYSIS` hoàn tất |
| phần còn lại | demo + bàn giao | chạy ví dụ cố định, hoàn thiện báo cáo, demo và tài liệu bàn giao |
| hoãn nếu thiếu thời gian | P10 onset-only | giữ nguyên đăng ký; chỉ chạy trên development |

Khối lượng công việc nên được đọc qua số quyết định đã được kiểm chứng, không chỉ số ngày. Nhiều kết quả đẹp
ban đầu đã bị hạ hoặc viết lại khi giao thức đúng hơn được áp dụng.

---

## §18. Kịch bản demo cho mentor

### 18.1. Mục tiêu demo

Cho thấy hệ thống không phải một bảng precision tĩnh. Mentor cần nhìn được đường đi từ log đến alert và hiểu
vì sao alert được ưu tiên.

### 18.2. Luồng demo 5–7 phút

```text
1 user + 1 ngày
→ hành vi đã tổng hợp theo user-ngày
→ feature g3/g5 đã dựng
→ tiền xử lý đã đóng băng
→ điểm Copula
→ điểm VAE trung bình 5 seed
→ phân vị của từng model so với phân phối trên tập fit
→ max-percentile
→ hạng trong ngày và ngân sách top-N
→ được chọn hoặc không
→ sau cùng mới đối chiếu y_event
```

Lưu ý cách gọi: demo đọc **dữ liệu hành vi đã tổng hợp theo user-ngày** và feature store, **không** đọc sự
kiện thô. Và `p_copula`, `p_vae`, `p_max` là **điểm phân vị** so với phân phối điểm trên tập fit, **không**
phải xác suất tấn công — `p_max = 1` chỉ có nghĩa là ô đó cao hơn gần như toàn bộ tập fit. Bất thường không
đồng nghĩa với độc hại, nên FP ở đầu bảng là kết quả **mong đợi của bài toán**, không phải lỗi của mô hình.

Demo vận hành có thể dùng `models/cham_alert.py` với bundle `artefacts/policy_A`. Nên chạy trước ví dụ cố định
`vi_du/vao.parquet → ra.csv`, sau đó mới mở rộng sang một ngày cụ thể. Bản demo CPU phù hợp để minh họa luồng
chấm; nếu muốn tái dựng **đúng bit** danh sách P9 thì phải dùng chế độ `locked-replay` trên CUDA, đúng thứ tự dòng,
batch size và RNG state đã khóa.

### 18.3. Ba ca bắt buộc

**True positive:** chỉ ra hành vi tổng hợp trong ngày và feature nào lệch so với baseline neo của chính
user đó, mô hình nào đóng góp score, và ngày đó thuộc kịch bản gì. Demo đọc dữ liệu đã tổng hợp theo
`(user, ngày)` và feature store, **không** đọc sự kiện thô.

**False positive:** giải thích vì sao hành vi lạ nhưng label bằng zero; phân biệt báo động giả thật với
ground truth có thể không bao phủ mọi hành vi đáng ngờ.

**False negative:** chỉ ra ngày độc hại vì sao không lọt ngân sách. Với phép `max` chỉ có **hai** nguyên
nhân khả dĩ: cả hai model đều chấm chưa đủ cao, hoặc các ô khác trong cùng ngày được nâng cao hơn và đẩy
nó ra ngoài top-N. ⚠️ Không thể do *“một model kéo xuống”* — `max` chỉ nâng điểm, không bao giờ hạ.

### 18.4. Tài sản demo đã dựng

Hướng dẫn thao tác đầy đủ ở [`docs/DEMO.md`](../docs/DEMO.md) — sinh tự động, chỉ chứa lệnh và điểm cần
nói, không lặp lại nội dung báo cáo này.

Ba lệnh, thời gian đo thật: `nghiem_thu_A.py` 7,1 giây · `cham_alert.py --che-do locked-replay` 6,9 giây ·
`demo_chon_ca.py` 5,9 giây. Không lệnh nào phải huấn luyện lại, nên demo chạy trực tiếp được mà vẫn giữ
nguyên nguyên tắc không chạy GPU nặng trước mentor. `models/demo_chuan_bi.py` sinh sẵn `demo/` gồm đầu vào,
danh sách cảnh báo, **bản lưu output của cả ba lệnh** và bảng kết quả ngắn; đó là phương án dự phòng khi
môi trường gặp lỗi.

`models/demo_trace.py` lần vết một ô qua sáu tầng: hành vi đã tổng hợp trong ngày, feature theo họ, điểm
từng model, vị trí trong ngày, đóng góp vào điểm bất thường, và cuối cùng mới đến nhãn. Thứ tự này được
cưỡng chế bằng cấu trúc chương trình chứ không bằng quy ước: các hàm chấm không nhận `y_event`, và có test
dùng `ast` kiểm điều đó trên cây cú pháp.

Phân rã điểm Copula là dạng toàn phương `sum_j D_j (prec D)_j`, cộng lại đúng bằng Mahalanobis với sai số
dưới `1e-9`, và phân vị tính lại từ điểm thô trùng khít giá trị đã lưu trong `p9__test.npz`. Phép kiểm thứ
hai mới là phép kiểm thật: một phân rã có thể tự nhất quán mà vẫn đang giải thích một mô hình khác với mô
hình đã phát ra cảnh báo. Phần VAE gộp qua cả năm seed, bỏ số hạng `0,5·logvar` vì nó hằng số theo dòng nên
không giải thích được vì sao ô này điểm cao, và ghi rõ rằng đóng góp theo cột sống trong không gian NLL nên
không cộng tuyến tính lên trung bình phân vị.

### 18.5. Hai hình

`models/demo_hinh.py` sinh hai hình vào `demo/assets/`, mọi con số lấy từ JSON.

![các chặng đã đo và kết quả từng chặng](../demo/assets/hinh1_cac_chang.png)

Hình thứ nhất cố ý **không** vẽ thành một phễu thu hẹp đơn điệu. Lịch sử thật không phải một đường đi lên:
ba lần mở rộng họ mô hình đều cho kết quả âm, và cải thiện duy nhất đến từ cơ chế gộp điểm. Mỗi chặng vì vậy
mang nhãn kết quả âm hay dương ngay trên hình; nếu bỏ nhãn đó, hình sẽ kể một câu chuyện tiến bộ đều đặn mà
dự án không hề có.

![cơ chế top-N mỗi ngày](../demo/assets/hinh2_top_n_ngay.png)

Hình thứ hai dùng chấm chứ không dùng cột. Điểm `p_max` nằm trong dải rất hẹp nên trục x phải phóng to;
một biểu đồ cột cắt trục gốc sẽ nói dối bằng diện tích, còn chấm thì không ngụ ý diện tích tính từ 0.

Ngày 2010-07-15 được chọn theo đúng quy tắc đã đăng ký trước — ngày của ca true positive điểm cao nhất —
chứ không chọn bằng mắt. Nó **không** phải ngày policy A thắng đẹp nhất: trong ngày đó cả Copula đơn lẫn A
đều dùng hai suất để chọn hai true positive — ngày đó có **năm** ô dương, nên **không** policy nào
bắt hết. Thứ A đổi là thứ hạng của năm ô dương: 1→1 · 6→2 · 2→3 · 28→8 · 46→11.
Đó chính là kết luận đã ghi trong caveat bắt buộc số 3, và ở đây mentor nhìn thấy nó thay vì nghe nói.

### 18.6. Những gì không cần làm

- Không cần xây UI lớn chỉ để demo nghiên cứu.
- Không mở URL thật trong dataset.
- Không chạy lại toàn bộ GPU trước mentor.
- Không dùng một ca đẹp duy nhất để đại diện toàn bộ kết quả.

Nên chuẩn bị script đầu ra cố định, ảnh chụp và video ngắn dự phòng. UI có thể được làm sau nếu dự án chuyển
từ nghiên cứu sang sản phẩm vận hành.

---

## §19. Kết luận hiện tại

Phase 2 đã đi từ một yêu cầu chung “kết hợp nhiều thuật toán để tăng phát hiện và giảm FP” thành một pipeline
được định nghĩa rõ:

- Dữ liệu và nhãn được kiểm tra trước khi mô hình hóa.
- Đơn vị chấm là user-ngày để giảm rò rỉ persona.
- Feature chỉ dùng lịch sử hợp lệ và preprocessing fit trên development.
- Mô hình được so qua nhiều tầng metric, không chỉ precision/AUC.
- Ensemble được đánh giá bằng OOF, bootstrap theo user và policy top-N/ngày.
- Kết quả âm được giữ lại; các cấu hình/risk score không hiệu quả đã bị loại.
- Policy A đã được **xác nhận trên locked test** (§13), không còn là ứng viên development.

Kết luận nghiên cứu hiện tại:

> Max-percentile của Copula và VAE cải thiện precision xếp hạng ngày độc hại so với Copula đơn, và cải
> thiện đó **tổng quát sang locked test** — nhóm user chưa từng được dùng để chọn phương pháp. Nhưng lợi
> ích vẫn tập trung ở KB2 và **không** làm tăng incident hay phát hiện sớm, đúng như đã thấy trên
> development. Phần phân tích sau P9 đã giải thích thành công, thất bại và giới hạn trên development mà
> không tiếp tục tìm model theo test.

### 19.1. Kết luận sau P9

Stop rule đã khoá có ba nhánh. Kết quả rơi vào nhánh thứ nhất:

> ## ✅ **XÁC NHẬN NGOÀI MẪU. Giao policy A.**
>
> `A = max_percentile(Copula_gốc, VAE_gốc) → top-2/ngày`, precision **20,85%** so với Copula **17,20%**;
> chênh **+3,66 điểm**, CI95 bootstrap theo user **[+1,73, +5,60]**, `p` **0,0002**.

**Ba điều phải nói kèm, nếu không con số trên sẽ bị đọc quá mức:**

**a. Cải thiện là ở XẾP HẠNG, không ở PHÁT HIỆN.** Incident recall **28/28 ở cả hai** — A không tìm thêm
được insider nào, vì cả hai đã đạt trần **28/28**. `onset_operational_recall` **21/28 so với 22/28** — A
kém đi một. TTFA trung vị bằng nhau. Phần tăng là **+30 ô dương**, trong đó **+28 thuộc KB2**, kịch bản dài
chiếm 341/385 ô dương của test. Đúng nghĩa: cùng số incident được bắt, thời gian phát hiện tổng thể gần
tương đương nhưng A mất một onset; đổi lại analyst nhận **ít nhiễu hơn trong danh sách phải xử**.

**b. `28/28` là trần bão hoà, không phải bằng chứng năng lực.** Một hit trong một cửa sổ tấn công dài cũng
được tính là "phát hiện incident". Chỉ số này không phân biệt được mô hình nào, và nó **có nguy cơ được làm
dễ** bởi chính cấu trúc CERT r4.2: dữ liệu mô phỏng, tỉ lệ insider **7,09%** trên chính tập test *(28/395
user)* — cao hơn nhiều bậc so với một tổ chức thật — và KB2 kéo dài nhiều tuần.

*(Tỉ lệ này khác nhau chút ít tuỳ mẫu số: 7,00% trên toàn bộ 1.000 user của r4.2, 7,19% trên development
(42/584), 7,09% trên test (28/395). Khi trích một con số, phải nói kèm mẫu số của nó.)*

**c. Đây là xác nhận trên MỘT dataset tổng hợp, không phải trên hệ thống thật.** Locked test loại được
thiên lệch lựa chọn *(A được chọn trên development, xác nhận trên user chưa từng thấy)* — nhưng nó **không**
loại được thiên lệch của bản thân dataset. Vế đó chỉ có P11 với r5.2 trả lời được.

### 19.2. Kết luận phần việc sau P9

> **✅ ĐÃ HOÀN TẤT PHÂN TÍCH VÀ ĐÓNG GÓI.** Trên development với cùng 1.229 suất cảnh báo, A tăng ròng
> **53 TP** và giảm ròng **53 FP** so với Copula. Làn chỉ-VAE đạt precision **30,82%**, xác nhận VAE mang tín hiệu
> bổ sung; tuy nhiên **83/86 TP mới thuộc KB2**, nên lợi ích vẫn tập trung vào kịch bản dài. Onset bị mất không phải
> do điểm onset giảm mà vì ba ô khác được max-percentile nâng cao hơn trong cùng ngày và đẩy nó xuống hạng 4.
> Bundle A 1.0.0 đã tái dựng bit-exact kết quả P9. **P10 onset-only vẫn hoãn** và chỉ được báo riêng nếu chạy đủ
> protocol trên development.

---

## §20. Tài liệu tham khảo

**Dữ liệu**

1. Glasser, J. và Lindauer, B. (2013). *Bridging the Gap: A Pragmatic Approach to Generating Insider Threat
   Data.* IEEE Security and Privacy Workshops. — bộ CERT Insider Threat, trong đó có bản **r4.2** dùng ở
   báo cáo này. Mô tả năm kịch bản nằm trong `answers/scenarios.txt` của chính bộ dữ liệu.

**Mô hình đã thử ở P7** *(tám mô hình, ba họ)*

2. Mahalanobis, P. C. (1936). *On the generalised distance in statistics.* — khoảng cách dùng ở bước hai
   của `copula`.
3. Ledoit, O. và Wolf, M. (2004). *A well-conditioned estimator for large-dimensional covariance matrices.*
   Journal of Multivariate Analysis. — ước lượng hiệp phương sai có shrinkage; cần thiết vì 88 chiều trên
   dữ liệu chỉ có ~17 thành phần chính đạt 90% phương sai, nên ma trận gần suy biến.
4. Liu, F. T., Ting, K. M. và Zhou, Z.-H. (2008). *Isolation Forest.* ICDM.
5. Breunig, M. M. và cộng sự (2000). *LOF: Identifying Density-Based Local Outliers.* SIGMOD.
6. Schölkopf, B. và cộng sự (2001). *Estimating the Support of a High-Dimensional Distribution.* Neural
   Computation. — One-Class SVM.
7. Ramaswamy, S., Rastogi, R. và Shim, K. (2000). *Efficient Algorithms for Mining Outliers from Large Data
   Sets.* SIGMOD. — họ k-NN.
8. Shyu, M.-L. và cộng sự (2003). *A Novel Anomaly Detection Scheme Based on Principal Component
   Classifier.* — PCA.
9. Goldstein, M. và Dengel, A. (2012). *Histogram-based Outlier Score (HBOS).* KI.
10. Li, Z. và cộng sự (2022). *ECOD: Unsupervised Outlier Detection Using Empirical Cumulative Distribution
    Functions.* IEEE TKDE.

**VAE và điểm bất thường**

11. Kingma, D. P. và Welling, M. (2014). *Auto-Encoding Variational Bayes.* ICLR. — hàm mất mát khi huấn
    luyện, gồm cả số hạng KL.
12. An, J. và Cho, S. (2015). *Variational Autoencoder based Anomaly Detection using Reconstruction
    Probability.* — **điểm bất thường** dùng ở đây; đây là lý do điểm chấm không cộng KL, xem §9.6.
13. Higgins, I. và cộng sự (2017). *β-VAE.* ICLR. — tham số `beta`, đặt `1,0` ở cấu hình đã chốt.

**Thống kê**

14. Efron, B. (1979). *Bootstrap Methods: Another Look at the Jackknife.* Annals of Statistics. — bootstrap
    theo cặp, lấy mẫu theo **user**, dùng ở P8-v2 và P9.
15. Holm, S. (1979). *A Simple Sequentially Rejective Multiple Test Procedure.* Scandinavian Journal of
    Statistics. — hiệu chỉnh đa phép kiểm khi có nhiều hơn một giả thuyết.

### 20.1. Một con số đã bị gỡ vì không có nguồn

Các bản trước của báo cáo viết rằng tỉ lệ insider trong môi trường thật là **"<0,1%"**. Con số đó **không có
nguồn kiểm chứng được** trong hồ sơ dự án, nên đã được gỡ. Phát biểu được giữ lại là dạng so sánh, không kèm
ngưỡng tuyệt đối:

> Tỉ lệ insider của CERT r4.2 — khoảng **7%** tuỳ mẫu số — cao hơn nhiều bậc so với một tổ chức thật, nên
> mọi precision đo trên bộ dữ liệu này đều lạc quan hơn môi trường vận hành.

Đây là ví dụ của quy tắc ở Phụ lục B: một con số không truy nguyên được thì không được đứng trong báo cáo,
kể cả khi nó "ai cũng biết".

---

## Phụ lục A — Bản đồ tài liệu và nguồn

| Tài liệu | Vai trò |
|---|---|
| [`../docs/CERT-R42.md`](../docs/CERT-R42.md) | nguồn gốc, schema, nhãn và kịch bản |
| [`../docs/Weaknesses.md`](../docs/Weaknesses.md) | tám phép kiểm điểm yếu |
| [`../docs/PROBLEM-DEFINITION.md`](../docs/PROBLEM-DEFINITION.md) | hợp đồng đo lường gốc |
| [`../docs/FEATURE-PLAN.md`](../docs/FEATURE-PLAN.md) | thiết kế feature v7.1 và nhật ký sửa |
| [`../docs/MODEL-PLAN.md`](../docs/MODEL-PLAN.md) | tám model, P7 và phản chứng |
| [`../docs/ENSEMBLE-PLAN.md`](../docs/ENSEMBLE-PLAN.md) | P8 gốc, kết quả âm và guardrail |
| [`../docs/P8-V2.md`](../docs/P8-V2.md) | kết quả development hiện hành |
| [`../docs/P9.md`](../docs/P9.md) | kết quả locked test, stop rule và caveat P9 |
| [`../docs/P9-ERROR-ANALYSIS.md`](../docs/P9-ERROR-ANALYSIS.md) | phân rã TP/FP/FN, bốn làn Copula/VAE và ví dụ cố định |
| [`../docs/PLAN-DEMO-VA-CACH-TRIEN-KHAI-BAO-CAO.md`](../docs/PLAN-DEMO-VA-CACH-TRIEN-KHAI-BAO-CAO.md) | kịch bản demo |
| [`../docs/PLAN-BAO-CAO-PHASE2-CHI-TIET.md`](../docs/PLAN-BAO-CAO-PHASE2-CHI-TIET.md) | quy tắc xây báo cáo này |

## Phụ lục B — Quy tắc đọc con số

1. Luôn ghi tập: toàn bộ, dev hay test.
2. Luôn ghi giao thức: in-sample, user-OOF, rolling-origin hay locked test.
3. Luôn ghi policy: global top-k hay top-N/ngày.
4. Không dùng `onset` trần; ghi đủ tên đại lượng.
5. Đặt precision tổng cạnh macro và từng kịch bản.
6. Không gọi incident 42/42 là bắt toàn bộ ngày tấn công.
7. Không gọi TTFA=0 là cảnh báo trước sự kiện.
8. Không diễn giải `p=0.0000` là xác suất bằng zero.
9. Không chuyển precision CERT thành precision SOC thật.
10. Không dùng kết quả P8/P8-v2 như locked-test confirmation.
