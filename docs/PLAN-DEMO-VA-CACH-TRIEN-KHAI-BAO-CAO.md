# Plan demo và cách triển khai báo cáo
> ⚠️ **TỆP NÀY VIẾT TRƯỚC P9 VÀ ĐÃ ĐƯỢC THAY THẾ MỘT PHẦN** *(2026-08-14)*.
>
> Giữ lại làm hồ sơ kế hoạch. Ba chỗ **không còn đúng**:
>
> 1. Nó gọi phần phân tích lỗi là **"P10"**. Tên đó **đã đổi**: phân tích lỗi là
>    [`P9-ERROR-ANALYSIS.md`](P9-ERROR-ANALYSIS.md); **`P10` vẫn là nhánh onset-only §11b**,
>    được **hoãn nguyên vẹn**.
> 2. Nó nói *"giữ locked test độc lập"* ở **thì hiện tại**. Test **đã được mở đúng một lần** ở
>    P9 ngày 2026-08-14. Cách nói đúng: *test được giữ khoá tới P9 và đã mở đúng một lần để
>    đánh giá cuối; demo chỉ **replay** lại kết quả đó bằng policy đã đóng băng*.
> 3. §4 nói *"show một số **log gốc**"*. Demo **không** đọc sự kiện thô — nó đọc **dữ liệu hành
>    vi đã tổng hợp theo user-ngày** và feature store.
>
> Kịch bản demo hiện hành: [`DEMO.md`](DEMO.md) và `report/BAO-CAO-PHASE2.md` §18.

## 1. Mục đích

- Trình bày toàn bộ tiến trình Phase 2 theo một câu chuyện thống nhất, trong đó trục chính là: **feature engineering → thử nghiệm mô hình → ensemble → locked test P9 → phân tích P10**.
- Giúp mentor hiểu bài toán, phương pháp và kết quả mà không cần trực tiếp tham gia phát triển.
- Thể hiện khối lượng công việc bằng các quyết định nghiên cứu, phép kiểm và lỗi đã phát hiện/sửa, thay vì chỉ liệt kê số file hoặc số lần chạy.
- Chuẩn bị một demo có thể truy vết từ **log gốc → feature → điểm mô hình → điểm ensemble → alert → nhãn đánh giá**.

## 2. Phạm vi trình bày

Mở đầu bằng bối cảnh từ lúc bắt đầu Phase 2, nhưng dành phần lớn thời gian cho giai đoạn từ feature engineering đến hiện tại:

1. Bài toán UEBA và CERT-r4.2.
2. Đơn vị phân tích `(user, ngày)` và cách dùng nhãn.
3. Feature engineering và các vòng chống leakage/artefact.
4. Thử nghiệm nhiều họ mô hình unsupervised.
5. Chọn Copula và VAE, sau đó nghiên cứu ensemble.
6. P8-v2 trên development/OOF.
7. P9 trên locked test.
8. P10: phân tích lỗi, giới hạn và khả năng triển khai.

## 3. Cấu trúc báo cáo/slide

### 3.1. Bài toán và mục tiêu

- Xây dựng UEBA để ưu tiên các hành vi insider bất thường.
- Mỗi quan sát là một cặp `(user, ngày)`.
- Mô hình huấn luyện hoàn toàn unsupervised.
- `y_event` không được đưa vào feature hoặc quá trình fit; nó chỉ được mở ở bước đánh giá.
- Đầu ra thực tế là danh sách cảnh báo theo ngân sách SOC, không chỉ là nhãn 0/1.

### 3.2. Dataset và ba kịch bản

- **KB1:** lấy/rò rỉ dữ liệu ra ngoài.
- **KB2:** nhân viên bất mãn thực hiện phá hoại kéo dài.
- **KB3:** dùng keylogger để đánh cắp thông tin xác thực.

Các khó khăn phải nêu:

- Chỉ có 70 insider trên 1.000 user.
- Dữ liệu mất cân bằng mạnh.
- KB2 chiếm phần lớn ngày độc hại.
- KB3 chỉ có hai ngày trên mỗi insider nên rất dễ bỏ sót.
- Dữ liệu mô phỏng có nguy cơ tạo persona hoặc artefact không giống môi trường thật.

### 3.3. Feature engineering

Pipeline trình bày:

```text
Log thô
→ tổng hợp theo user–ngày
→ đặc trưng hành vi
→ lịch sử cá nhân/đồng cấp
→ biến đổi và chuẩn hóa
→ ma trận đầu vào mô hình
```

Các nhóm feature cần giải thích theo ý nghĩa:

- Khối lượng hoạt động: logon, HTTP, file, USB...
- Hành vi mới: thiết bị, website hoặc kiểu hoạt động chưa từng thấy.
- Lệch khỏi thói quen cá nhân.
- Lệch khỏi nhóm đồng cấp/role.
- Xu hướng thời gian: EWMA, slope, cửa sổ 7/14/30 ngày.
- Khởi phát: nhấn mạnh thời điểm bất thường bắt đầu thay vì lặp cảnh báo mỗi ngày.

Các vấn đề và phép sửa cần show để thể hiện chiều sâu công việc:

- Feature vô tình mã hóa tenure/trạng thái thiếu dữ liệu.
- Giá trị điền như `999` làm méo hình học dữ liệu.
- Rò rỉ persona: mô hình nhận diện “ai là insider” thay vì “ngày nào bất thường”.
- Feature dư thừa hoặc tương quan gần như trùng nhau.
- Khác biệt giữa ma trận gốc, rank và các nhánh feature.
- Những phép kiểm từng xanh giả vì không chạm đúng artefact thực tế.

### 3.4. Thử nghiệm mô hình

Giới thiệu theo họ, không cần sa vào toàn bộ cấu hình:

- Mật độ/thống kê: Copula, ECOD.
- Khoảng cách: KNN.
- Giảm chiều: PCA.
- Tái tạo: VAE.

Các metric phải trình bày cùng nhau:

- `precision@k` hoặc precision top-N/ngày: chất lượng trong ngân sách cảnh báo.
- Onset recall: khả năng bắt insider ở giai đoạn khởi phát.
- Incident recall: số insider được bắt ít nhất một lần.
- Macro theo kịch bản: không để KB2 che lấp KB1/KB3.
- `lift_role`: kiểm tra cảnh báo có bị dồn vào một role hay không.
- TTFA: độ trễ từ lúc tấn công bắt đầu tới cảnh báo đầu tiên.

### 3.5. Vì sao chọn Copula và VAE

- Copula ổn định và bắt khởi phát tốt hơn.
- VAE có precision tiềm năng nhưng onset yếu hơn và biến động theo seed.
- Hai mô hình có thể cung cấp tín hiệu bổ sung trên các ngày độc hại.
- VAE được dùng như tín hiệu bổ sung, không được tuyên bố thay thế Copula.

### 3.6. P8/P8-v2 — ensemble trên development

Kết quả cần trình bày đúng phạm vi:

- Copula gốc: precision khoảng 18,88%.
- Ensemble A `max(copula_gốc, VAE_gốc)`: khoảng 23,19%.
- Onset giữ ở 35/42; incident giữ ở 42/42.
- Phần tăng chủ yếu đến từ KB2; chưa bắt thêm insider và chưa cải thiện TTFA.
- VAE-rank không cải thiện nên bị loại.

Thông điệp:

> Ensemble A cải thiện khả năng xếp hạng cảnh báo trên development, nhưng chưa chứng minh cải thiện độ bao phủ insider hoặc phát hiện sớm. P9 phải kiểm tra khả năng khái quát trên locked test.

### 3.7. P9 — locked test

- Chỉ mang policy A đã chốt vào test.
- Fit preprocessing, Copula và năm seed VAE bằng development.
- Hiệu chỉnh percentile trên development.
- Sinh score test trong tiến trình không đọc nhãn.
- Khóa score, cấu hình và hash trước khi mở nhãn.
- Mở nhãn đúng một lần để so A với Copula theo cùng ngân sách.
- Kết luận dựa trên chênh lệch precision và paired bootstrap CI, đồng thời báo onset, incident, macro, TTFA và role concentration.

Nếu P9 chưa hoàn tất khi báo cáo, phải ghi rõ kết quả hiện có chỉ thuộc development. Nếu đã hoàn tất, báo cả kết quả tích cực lẫn tiêu cực.

### 3.8. P10 — phân tích sau kiểm định

- Alert đúng tập trung ở hành vi/feature nào?
- Mô hình bỏ sót kịch bản nào?
- Copula và VAE thực sự bổ sung nhau ở đâu?
- False positive thuộc user, role hoặc loại ngày nào?
- Kết quả có phụ thuộc tenure, persona hoặc artefact mô phỏng không?
- Giới hạn nào ngăn phương pháp triển khai ngay trong môi trường thật?

## 4. Kịch bản demo bằng log

Demo khoảng 5–7 phút, theo đúng một luồng truy vết:

1. Chọn một cặp `(user, ngày)`.
2. Show một số log gốc quan trọng trong ngày đó.
3. Show các feature tương ứng và giải thích chúng hình thành thế nào.
4. Show điểm Copula và điểm VAE.
5. Show cách ensemble tạo điểm cuối.
6. Show ngày này có lọt top-N cảnh báo hay không.
7. Chỉ sau khi score đã cố định mới đối chiếu `y_event`.
8. Chuyển sang bảng tổng hợp precision, onset, incident và kết quả KB1/KB2/KB3.

Chuẩn bị ba ví dụ:

- Một true positive rõ ràng.
- Một false positive có lý do hợp lý.
- Một false negative để giải thích giới hạn.

## 5. Timeline thể hiện khối lượng công việc

```text
Dữ liệu và nhãn
→ panel user–day
→ nhiều phiên bản feature
→ kiểm tra leakage và artefact
→ thử nghiệm nhiều họ model
→ chọn Copula + VAE
→ ensemble P8-v2
→ locked test P9
→ phân tích lỗi P10
```

Bảng tóm tắt nên có:

| Hạng mục | Công việc chính |
|---|---|
| Feature | Nhiều vòng xây dựng, loại leakage và sửa preprocessing |
| Model | Khoảng tám mô hình, nhiều ma trận và seed |
| Đánh giá | Precision, onset, incident, macro, TTFA, role bias |
| Độ tin cậy | OOF, rolling-origin, bootstrap, locked test |
| Kỹ thuật | Test tự động, hash artefact, tách scoring khỏi label |

## 6. Phân bổ thời gian đề xuất cho buổi 20 phút

- 2 phút: bài toán và dataset.
- 6 phút: feature engineering và các vấn đề đã xử lý.
- 4 phút: thử nghiệm mô hình.
- 3 phút: ensemble P8-v2.
- 3 phút: P9/P10 và kết quả.
- 2 phút: hạn chế, kết luận và hướng tiếp theo.

## 7. Thông điệp kết thúc

> Giá trị của giai đoạn này không chỉ nằm ở một con số precision. Nhóm đã xây dựng được pipeline UEBA có kiểm soát leakage, đánh giá theo ngân sách SOC, kiểm tra riêng từng kịch bản và giữ locked test độc lập. P9 xác định cải thiện trên development có thực sự khái quát sang user chưa từng gặp hay không; P10 giải thích các thành công, thất bại và giới hạn của phương pháp.

## 8. Việc sẽ triển khai sau

- [ ] Hoàn tất P9 và ghi kết quả locked test đúng một lần.
- [ ] Thực hiện phần P10 cần thiết để giải thích kết quả.
- [ ] Viết một file báo cáo Markdown tổng hợp toàn bộ Phase 2.
- [ ] Chuyển nội dung báo cáo thành slide mentor-facing.
- [ ] Chọn ba trường hợp TP/FP/FN để demo bằng log thật trong dataset.
- [ ] Chuẩn bị script/demo có đầu ra cố định, dễ chạy lại.
- [ ] Chuẩn bị ảnh chụp hoặc video dự phòng nếu demo trực tiếp gặp lỗi.
- [ ] Tách các bảng chi tiết, kiểm định và lịch sử phiên bản vào phụ lục.

