# Plan xây dựng báo cáo Phase 2 chi tiết

> **Trạng thái plan:** đã kiểm kê nguồn ngày 2026-08-14. Chờ P9 sinh kết quả locked test; P10 sẽ bổ sung sau.
>
> **Mục tiêu:** tạo một báo cáo Markdown tổng hợp từ lúc mở Phase 2 đến P9/P10, đủ dễ hiểu cho mentor
> không trực tiếp phát triển, đồng thời giữ được bằng chứng kỹ thuật và công sức nghiên cứu trong phụ lục.

---

## 1. Nguyên tắc viết

1. **Kể theo câu hỏi nghiên cứu, không kể theo danh sách file.** Mỗi bước phải trả lời: vì sao làm, đã đo gì,
   kết quả nói gì, quyết định nào được rút ra và giới hạn nào còn lại.
2. **Tách kết quả hiện hành khỏi lịch sử đã bị bác bỏ.** Kết luận cũ vẫn được kể để thể hiện quá trình sửa,
   nhưng phải gắn nhãn `đã bị thay thế` hoặc `đã bị bác`.
3. **Không điền trước kết quả P9/P10.** Chỉ để placeholder mô tả trường dữ liệu cần điền và nguồn JSON sẽ dùng.
4. **Không dùng số lượng test/vòng sửa như thành tích đứng riêng.** Mỗi con số phải gắn với rủi ro mà nó
   kiểm soát: leakage thời gian, persona, provenance, OOF, tái lập, mở nhãn một lần...
5. **Phần chính mentor-facing, phụ lục technical-facing.** Mentor đọc phần chính vẫn hiểu được; người phản
   biện có thể lần theo công thức, JSON, hash và code ở phụ lục.
6. **Mọi tuyên bố mạnh phải có phạm vi.** Ví dụ: `A cải thiện precision ngày độc hại trên development`,
   không viết `A cải thiện UEBA nói chung` khi incident và TTFA không tăng.

---

## 2. Thứ tự ưu tiên nguồn sự thật

Khi hai tài liệu mâu thuẫn, dùng nguồn theo thứ tự sau:

1. `models/ket_qua/p9.json` + `docs/P9.md` — chỉ sau khi P9 hoàn tất hợp lệ.
2. `docs/P8-V2.md` + `bootstrap_10k.json` + `dang_ky_p8e.json`.
3. `docs/ENSEMBLE-PLAN.md` + `ensemble.json` — dùng cho lịch sử P8 gốc.
4. `docs/MODEL-PLAN.md` + `model_summary.json` + `kiem_chung.json`.
5. `docs/FEATURE-PLAN.md` + feature JSON/artifact.
6. `docs/PROBLEM-DEFINITION.md`, nhưng áp dụng amendment burn-in 90 đã ghi ở `FEATURE-PLAN.md`.
7. `docs/Weaknesses.md` và `docs/CERT-R42.md`.
8. `README.md`, `PLAN.md`, `../docs/REPORT.md` chỉ dùng làm bản đồ/lịch sử; không lấy trạng thái hiện tại
   nếu xung đột với các nguồn phía trên.

---

## 3. Trạng thái đã xác minh trước khi viết

### 3.1. Tài liệu và số liệu

- `check_doc.py`: **1.266 giá trị, 0 vấn đề**.
- Ý nghĩa giới hạn: chứng minh giá trị từ JSON xuất hiện đúng trong tài liệu; **không** chứng minh mọi câu
  kết luận trong tài liệu còn hiệu lực sau các vòng mới.

### 3.2. Kiểm thử code

- Chạy ngoài sandbox với thư mục tạm riêng: **213 passed, 1 xpassed**, tổng **214 test**.
- XPASS là `test_p6_tuong_lai[g2]`: test đang quarantine do từng flake nhưng lần này chạy qua.
- Không được viết `214 test xanh`; phát biểu đúng hiện tại là `213 pass + 1 XPASS đang được theo dõi`.

### 3.3. P9

- Đã có `models/ket_qua/dang_ky_p9.json` và code `p9_cham.py`, `p9_cham_diem.py`, `p9_tai_lap.py`,
  `bao_cao_p9.py`, `tests/test_p9.py`.
- Chưa có `p9.json`, score artifact, marker hoàn tất hoặc `docs/P9.md`.
- Không có kết quả locked test để báo cáo tại thời điểm lập plan.
- Không tự chạy P9 trong công việc viết báo cáo; chờ quy trình P9 đang được triển khai hoàn tất.

---

## 4. Các chỗ dễ lấy nhầm thông tin

| Nguồn | Nội dung cũ/dễ gây nhầm | Cách xử lý trong báo cáo mới |
|---|---|---|
| `README.md` | chứa cả trạng thái P8 cũ và các bản cập nhật nối tiếp | chỉ dùng timeline; lấy kết luận hiện hành từ P8-v2/P9 |
| `PLAN.md` | phần đầu vẫn ghi đang ở bước 5/P8 và lộ trình cũ | dùng decision log có ngày; không dùng status header |
| `PROBLEM-DEFINITION.md` | một số đoạn thân bài còn nói burn-in 60 | dùng amendment chính thức **90 ngày đánh giá, 60 ngày neo** |
| `MODEL-PLAN.md` | header còn trạng thái GĐ4–GĐ5 chưa chạy | dùng phần kết quả sau và P8-v2 để xác định trạng thái hiện hành |
| `ENSEMBLE-PLAN.md` | kết luận P8 gốc là âm; không chứa toàn bộ kết luận P8-v2 | kể P8 gốc như lịch sử; kết luận hiện tại lấy từ `P8-V2.md` |
| `../docs/REPORT.md` | còn nói risk score giảm FP `+3,01` trên ensemble đã bị loại | phải đính chính: trên `copula`, risk score **−0,49 điểm** và bị loại |
| nhiều tài liệu | các tên `onset` từng dùng cho hai đại lượng khác nhau | chỉ dùng `onset_head_precision_at_42` và `onset_operational_recall` |

---

## 5. Kiến trúc báo cáo chính

### §0. Tóm tắt điều hành

- Đề bài mentor giao.
- Hệ thống đã xây đến đâu.
- Ba kết quả quan trọng nhất đã được xác nhận trên development.
- Trạng thái P9/P10.
- Một đoạn kết luận ngắn, cập nhật lại sau P9.

### §1. Bối cảnh: vì sao mở Phase 2

- Phase 1 làm gì và vì sao AIT-ADS không phù hợp cho UEBA.
- Ba thiếu hụt: gần như không có user identity, chỉ 4–6 ngày, đầu vào là alert thay vì telemetry hành vi.
- Tài sản mang sang: bài học AUC cao không đồng nghĩa dùng được; quy trình sàng suy biến; kinh nghiệm triage.

### §2. Đề bài và câu hỏi nghiên cứu

- Phát hiện insider bằng nhiều thuật toán unsupervised.
- Giảm FP theo ngân sách analyst.
- Phân biệt ba câu hỏi: xếp hạng ngày, phát hiện incident, phát hiện sớm.
- Nêu rõ phạm vi hiện tại: end-of-day warm-start UEBA, không phải cảnh báo real-time.

### §3. Chọn dataset

- Tiêu chí U1–U5.
- So AIT-ADS, AIT-LDSv2, CERT r4.2, LANL.
- Vì sao chọn CERT r4.2; vì sao vẫn cần r5.2/P11 làm đối chứng.

### §4. CERT r4.2

- Nguồn CERT/SEI + ExactData; dữ liệu mô phỏng hoàn toàn.
- 32.770.222 sự kiện, 1.000 user, 1.003 máy, 500 ngày, 5 nguồn.
- Hai tầng nhãn: `insiders.csv` và 7.323 sự kiện độc hại.
- Ba kịch bản và hình dạng thời gian khác nhau.
- Cảnh báo `dense needles`: 70/1.000 insider là phi thực tế.

### §5. Sàng suy biến trước khi đầu tư

- Bốn phép thử và baseline thủ công.
- 40/70 insider có thể bị giải bằng luật chuỗi nếu đọc URL/content.
- Vì thiết kế chính cấm kênh định danh nội dung, baseline hành vi vẫn chỉ 12,9% ở mức user.
- Kết luận có điều kiện: dataset dùng được cho nghiên cứu hành vi, không phải dataset khách quan hoàn hảo.

### §6. Tám phép kiểm điểm yếu

- `y_event` so với `y_window`.
- Panel đầy đủ và hiện tượng không ai nghỉ phép.
- ICC cao nhưng hành vi trong-user gần hằng số.
- Eta²/peer group và quyết định chỉ giữ `role`.
- Rò rỉ persona 75,7% trước tấn công.
- Cửa hậu URL/content.
- Hệ quả: sáu thay đổi thiết kế bắt buộc.

### §7. Định nghĩa bài toán và hợp đồng đánh giá

- Đơn vị `(user, ngày)`; mô hình fit không nhãn; `y_event` chỉ để đánh giá.
- Feature store, ngày làm việc, risk set — ba mẫu số khác nhau.
- Amendment burn-in: 90 ngày đánh giá; 60 ngày neo.
- Split theo user 60/40, đóng băng.
- Development: 144.416 ô, 581 dương, mốc persona 9,33%.
- Locked test: 96.915 ô, 385 dương, mốc persona 13,17%.
- Top-N/ngày là hợp đồng vận hành chính; top-k toàn cục là benchmark phụ từ P8-v2/P9.
- Các metric: precision, onset operational recall, incident recall, TTFA, macro, recall theo kịch bản,
  top5, persona_excess và tải cảnh báo.

### §8. Feature engineering

- Pipeline log → panel user-day → g1…g5 → preprocessing → ma trận model.
- Giải thích từng nhóm feature bằng ngôn ngữ nghiệp vụ.
- R1/R2/R3 chống leakage.
- 109 cột store → 88 cột đầu vào sau metadata/dead/redundancy.
- Các công thức cần giải thích: robust z, percentile mid-rank, EWMA, slope, rolling/anchor, leave-one-out,
  shrinkage và feature khởi phát.
- Bảy vòng sửa từ v1 đến v7.1; chọn 6–8 lỗi tiêu biểu để kể sâu, phần còn lại đưa phụ lục.
- Kết luận quan trọng: leakage/persona là thuộc tính của cặp `(feature × model)`, không chỉ của feature.

### §9. Tầng mô hình P7

- Vì sao chọn 8 mô hình thuộc các họ CDF/cây, tái tạo, khoảng cách.
- Tóm tắt giả định của ECOD, HBOS, Copula, IForest, PCA, VAE, kNN, LOF.
- Hai ma trận gốc/rank và hai loại điểm thô/khởi phát.
- Bảng kết quả P7a và lý do không chọn theo precision đơn lẻ.
- PCA 33,91% nhưng 0/42 onset — ví dụ chính về metric một chiều.
- P7b: nhánh `day_du`, `phan_du`, `ca_nhan`; contamination; rolling-origin.
- Chốt Copula + g3/g5 + contamination ① như baseline.

### §10. Kiểm chứng mô hình

- Xáo ngày trong user.
- Cảnh báo trước tấn công và phần persona còn lại.
- User-OOF 5 fold và refit preprocessing trong fold.
- Rolling-origin theo thời gian.
- VAE 5 seed; phân biệt ổn định thấp về onset với bất ổn ngẫu nhiên.
- Giới hạn: end-of-day, chưa chứng minh real-time early warning.

### §11. P8 gốc — ensemble và risk score

- Đăng ký trước và chuỗi hash.
- FIT → CALIB → TEST; hai khái niệm ngân sách.
- Mean-percentile Copula+VAE không hơn Copula có ý nghĩa ngoài mẫu.
- GĐ4/GĐ5 sàng đối tác không nhãn và vì sao chọn mô hình “khác” không đồng nghĩa chọn mô hình “tốt”.
- Kết luận âm của P8 gốc phải được giữ nguyên như một kết quả nghiên cứu.

### §12. P8-v2 — mở lại có kiểm soát

- Năm lý do cấu trúc cho phép mở lại, không dùng lý do “kết quả tệ”.
- Bốn đính chính tầng 0: risk score đổi dấu, mean không phải AND, persona_excess, ba contamination.
- Hai cấu hình duy nhất A/B.
- Kết quả A/B, bootstrap 10.000, Holm.
- A thắng trên development: 23,19% so với 18,88%, chênh +4,31 điểm, CI95 [+1,88,+6,03].
- Onset 35/42 và incident 42/42 không tăng; 83/86 TP bổ sung thuộc kb2; TTFA không cải thiện.
- Kết luận đúng phạm vi: A cải thiện xếp hạng ngày độc hại trên development.

### §13. P9 — locked test một lần

Phần này được dựng sẵn theo schema nhưng **không có số cho đến khi P9 hoàn tất**:

1. Đăng ký và hash.
2. Kiểm tra tái lập trên dev.
3. Quy trình không nhãn sinh score test.
4. Marker mở nhãn đúng một lần.
5. Kết quả top-N/ngày của Copula và A.
6. Paired bootstrap 10.000 theo user.
7. Incident, onset, TTFA, macro, kb1/kb2/kb3, top5, persona_excess.
8. Benchmark phụ k=385.
9. Áp stop rule nguyên văn.
10. Kết luận xác nhận/không đủ bằng chứng/kết quả âm.

### §14. P10 — phân tích sau P9

Để placeholder cho:

- Nhánh onset-only đã đăng ký trước.
- Error analysis TP/FP/FN.
- Phân rã theo kịch bản, role, tenure và loại feature.
- Ablation cần thiết, không mở lại tìm model tùy ý.
- Giải thích vì sao P9 thắng hoặc thất bại.

### §15. Hạn chế và external validity

- Dữ liệu mô phỏng và dense needles.
- Persona được simulator gán.
- Hành vi nền quá tất định.
- Không có nghỉ phép.
- KB2 chi phối ngày dương.
- Incident recall có thể bão hòa do cửa sổ dài.
- End-of-day không phải online early warning.
- Chưa tổng quát ra ngoài CERT r4.2; P11/r5.2 là việc tiếp theo.

### §16. Công sức kỹ thuật và khả năng tái lập

- Kiến trúc artifact/JSON/hash.
- Tách scoring không nhãn và đánh giá có nhãn.
- Test theo phase và guardrail.
- Nhật ký đính chính: không che lỗi, giữ kết luận âm.
- Bảng ánh xạ claim → JSON → script → test.

### §17. Demo mentor

- Liên kết sang `PLAN-DEMO-VA-CACH-TRIEN-KHAI-BAO-CAO.md`.
- Demo ba ca TP/FP/FN từ log → feature → điểm Copula/VAE → max → top-N → label.
- Chuẩn bị đầu ra cố định và ảnh/video dự phòng.

### §18. Kết luận và hướng tiếp theo

- Viết bản tạm trước P9.
- Thay bằng kết luận khóa sau P9.
- Bổ sung P10 và P11 như phạm vi tiếp theo, không trộn chúng vào kết quả đã có.

---

## 6. Cách biểu diễn công thức

Mỗi công thức dùng bốn tầng giải thích:

1. Công thức toán học.
2. Giải nghĩa từng ký hiệu.
3. Một ví dụ số nhỏ.
4. Ý nghĩa an ninh và lỗi thường gặp.

Các công thức bắt buộc: precision@k/top-N, incident recall, onset operational recall, TTFA, macro recall,
lift/persona_excess, robust z, percentile mid-rank, EWMA, slope, Gaussian copula/Mahalanobis, VAE loss,
percentile calibration, max-percentile và paired cluster bootstrap.

---

## 7. Quy tắc placeholder P9/P10

- Dùng marker rõ: `⏳ CHỜ ARTIFACT P9` hoặc `⏳ CHỜ P10`.
- Không dùng `0`, `TBD` trong bảng số vì dễ bị đọc như kết quả.
- Ghi sẵn tên khóa JSON dự kiến, nhưng không ghi giá trị.
- Khi P9 xong, chạy bộ sinh báo cáo từ JSON thay vì chép tay.
- Nếu P9 vi phạm protocol/hash/marker, báo cáo ghi `P9 không hợp lệ`, không vá số.
- Sau khi P9 được điền, phần kết luận P8-v2 phải giữ nguyên là development/exploratory.

---

## 8. Hai phiên bản đầu ra

### Bản đầy đủ

- Một file Markdown chi tiết, dùng làm hồ sơ nghiên cứu.
- Có công thức, bảng, timeline, decision log rút gọn, nguồn và phụ lục tái lập.
- Dự kiến dài; ưu tiên đúng và truy vết được hơn ngắn.

### Bản mentor/slide

- Rút từ bản đầy đủ, không viết độc lập để tránh lệch số.
- Khoảng 15–20 slide, 20 phút trình bày.
- Mỗi slide chỉ một thông điệp; bảng chi tiết chuyển phụ lục.

---

## 9. Trình tự triển khai

### Giai đoạn A — làm ngay khi P9 đang chờ

- [ ] Tạo `docs/BAO-CAO-PHASE2.md` với §0–§18.
- [ ] Điền §1–§12 và §15–§17 từ nguồn đã xác minh.
- [ ] Dựng placeholder có schema cho §13–§14.
- [ ] Tạo bảng claim → source → trạng thái.
- [ ] Không viết kết luận cuối vượt quá development.

### Giai đoạn B — ngay khi P9 hoàn tất

- [ ] Xác minh marker, hash, registration và score artifact trước khi đọc con số.
- [ ] Chạy `check_doc.py`, test và bộ sinh `docs/P9.md`.
- [ ] Điền §13 từ JSON.
- [ ] Áp stop rule đã đăng ký, không diễn giải lại theo hướng có lợi.
- [ ] Cập nhật §0 và §18.

### Giai đoạn C — sau P10

- [ ] Điền §14.
- [ ] Chọn ba trường hợp TP/FP/FN cho demo.
- [ ] Thêm hình/biểu đồ phục vụ trình bày.
- [ ] Khóa bản báo cáo Phase 2 và sinh slide từ chính báo cáo đó.

---

## 10. Tiêu chí hoàn thành báo cáo

1. Không còn trạng thái cũ được trình bày như kết luận hiện hành.
2. Mọi bảng số chính có nguồn JSON hoặc artifact cụ thể.
3. Mọi metric ghi rõ mẫu số, tập dữ liệu và giao thức.
4. Development và locked test không bị trộn.
5. Top-k toàn cục và top-N/ngày không bị trộn.
6. Hai định nghĩa onset không bị trộn.
7. Kết quả tổng luôn đặt cạnh kb1/kb2/kb3 và macro.
8. Phần hạn chế xuất hiện trong thân báo cáo, không bị giấu ở phụ lục.
9. Báo cáo đủ để dựng demo log end-to-end mà không phải tự suy lại pipeline.
10. Mentor đọc phần chính có thể trả lời: bài toán là gì, vì sao phương pháp đáng tin, kết quả hiện có nói
    gì, chưa nói được gì, và bước tiếp theo là gì.

