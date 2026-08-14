# DAGMM — đánh giá trước huấn luyện và đăng ký thực nghiệm

**Trạng thái:** DAGMM baseline P7 và DAGMM v2 đều đã bị loại; dừng thử nghiệm/tuning DAGMM trên development  
**Phạm vi:** Development / CERT r4.2  
**Lưu ý:** các metric của từng seed không phải kết luận cuối. Chỉ artefact aggregate percentile-rank 5 seed mới được dùng để so sánh với Gaussian Copula/VAE và xét ensemble.

## 0. Kết quả cuối và quyết định dừng DAGMM (2026-08-13)

Baseline `ca_nhan` aggregate không đạt mục tiêu: P@581 5,16%, incident recall
14/42, scenario 3 bằng 0 và Top-K pairwise overlap trung bình chỉ 0,50. Baseline
không được đưa vào ensemble chính.

DAGMM v2 là experiment mới, không ghi đè artefact baseline: `day_du` 88 cột,
encoder `88 -> 96 -> 32 -> 8`, 6 Gaussian, estimation dropout 0,2, ridge `1e-5`,
120 epoch/patience 15 và năm seed `20260820..20260824`. Pilot một seed chỉ kiểm tra
kỹ thuật, tuyệt đối không dùng để chọn model.

V2 chỉ được giữ nếu đạt một trong hai đường vào đã khóa trước khi chạy đủ seed:

1. Standalone đồng thời đạt P@581 >= 24,9569%, incident recall >= 95%, macro
   recall >= 25% và onset P@581 >= 10%.
2. Khi thêm vào baseline Copula+VAE bằng median percentile-rank, không chỉ số nào
   trong bốn chỉ số trên giảm và P@581 hoặc macro recall tăng ít nhất 1 điểm phần trăm.

Không đạt cả hai thì dừng DAGMM và không tuning tiếp trên nhãn development.

### Kết quả DAGMM v2

V2 đã chạy đủ năm seed `20260820..20260824` và được aggregate bằng median
percentile-rank. Kết quả P@581 là **4,82%**, không đạt bất kỳ ngưỡng standalone
nào đã đăng ký trước.

Khi thêm DAGMM v2 vào ensemble Copula+VAE bằng median percentile-rank, cả bốn
chỉ số đều giảm so với baseline Copula+VAE:

| Chỉ số | Chênh lệch khi thêm DAGMM v2 |
| --- | ---: |
| Precision@581 | -4,99 điểm phần trăm |
| Incident recall | -4,76 điểm phần trăm |
| Macro recall | -7,04 điểm phần trăm |
| Onset Precision@581 | -1,03 điểm phần trăm |

Theo rule `standalone OR ensemble_uplift`, artefact
`dagmm_v2__goc__c1__day_du__aggregate.json` có `decision.status = rejected`.
Điều này bác bỏ giả thuyết rằng tăng số feature, latent dimension và số Gaussian
components sẽ tạo tín hiệu bổ sung cho ensemble hiện tại. Nguyên nhân khả dĩ là
feature user-day của CERT có nhiều count/ratio rời rạc và tied values, không tạo
các cụm latent trơn phù hợp với giả định GMM; đồng thời reconstruction và density
energy của DAGMM không mang tín hiệu bổ sung cho Copula/VAE. Đây là diễn giải kỹ
thuật, không phải kết luận nhân quả.

**Quyết định:** không đưa DAGMM v1 hoặc v2 vào ensemble/dashboard như model được
đề xuất; không tiếp tục tuning trên nhãn development. Chỉ xem xét lại DAGMM nếu
có feature representation hoặc protocol đánh giá độc lập mới.

## 1. Quyết định cần kiểm chứng

Đưa **Deep Autoencoding Gaussian Mixture Model (DAGMM)** vào vòng thử nghiệm P7 tiếp theo trên nhánh feature `ca_nhan` (g3 + g5), sau Gaussian Copula. Mục tiêu không phải thêm một model có tên khác, mà kiểm tra giả thuyết sau:

> DAGMM có thể tạo tín hiệu bổ sung cho Gaussian Copula và VAE khi hành vi bình thường có nhiều cụm/routine khác nhau. Một user-day có thể tái tạo khá tốt nhưng vẫn thuộc vùng mật độ thấp trong latent space; DAGMM có thể xếp hạng trường hợp đó cao hơn.

Giả thuyết bị bác bỏ nếu score DAGMM quá tương quan/trùng Top-K với các model hiện có, không ổn định theo seed, hoặc không cải thiện một tổ hợp rank đã đăng ký trước. Không chọn DAGMM chỉ vì precision development đẹp hơn ở một lần chạy.

## 2. Cách DAGMM phát hiện bất thường

DAGMM ghép hai ý tưởng trong cùng một mô hình:

1. Encoder nén vector hành vi `x` thành latent vector `z`; decoder tái tạo `x_hat`.
2. Ngoài `z`, mô hình dùng lỗi tái tạo tương đối Euclidean và cosine giữa `x`/`x_hat` để tạo biểu diễn ước lượng `u = [z, e_euclid, e_cosine]`.
3. Estimation network ước lượng Gaussian mixture trên `u`. **Energy** thấp nghĩa là mẫu gần các cụm hành vi bình thường; energy cao là score bất thường.

Vì thế, DAGMM không chỉ hỏi “tái tạo có sai không?” như VAE. Nó còn hỏi “biểu diễn và lỗi tái tạo này có nằm trong một routine mật độ cao không?”. Khác với Gaussian Copula, DAGMM không ép toàn bộ sự phụ thuộc đa biến vào một phân phối Gaussian duy nhất trong không gian feature gốc.

## 3. Vì sao chọn DAGMM trước khi train

| Tiêu chí | Bằng chứng từ dự án | Lý do chọn DAGMM |
| --- | --- | --- |
| Dữ liệu đầu vào | P7 `ca_nhan` có 42 feature hành vi đã tiền xử lý trên 144.416 user-day development. | Phù hợp với biểu diễn bảng số cố định chiều; không cần URL/text/raw identifier. |
| Hành vi bình thường đa dạng | Cùng một user có thể có routine làm việc khác nhau; Gaussian Copula dùng một mô hình phụ thuộc Gaussian toàn cục. | Mixture trong latent space là giả thuyết hợp lý để tách nhiều cụm routine. |
| Bổ sung cho model hiện có | VAE chú trọng tái tạo; Copula đã là ứng viên ensemble chính nhưng có giả định Gaussian dependency và nhiều feature rời rạc/tied. | DAGMM kết hợp lỗi tái tạo với mật độ latent, nên có thể phát hiện loại lệch chuẩn khác. Đây là giả thuyết cần đo bằng tương quan score/Jaccard Top-K, không phải mặc định. |
| Khả năng chạy CPU | DAGMM là MLP trên vector user-day, không cần dựng graph theo ngày hay unroll chuỗi dài. | Phù hợp CPU và tránh vấn đề ngày ít user của VGAE. |
| Phù hợp ensemble | Dự án đã có nguyên tắc chuẩn hoá rank, đo tương quan/Jaccard và không cộng raw score. | Nếu tín hiệu bổ sung, DAGMM có thể vào trial ensemble rank-based đã đăng ký; nếu không, bị loại. |

Điều này **không** có nghĩa DAGMM chắc chắn tốt hơn: nó vẫn có autoencoder, do đó có thể tương quan mạnh với VAE và không mang thêm giá trị cho ensemble.

## 4. Các rủi ro cần kiểm soát

| Rủi ro | Cách kiểm soát đã chốt |
| --- | --- |
| Insider/anomaly lẫn trong development unsupervised | Không dùng nhãn insider khi fit hoặc early stopping. Nhãn chỉ được mở ở bước đánh giá cuối. |
| Rò rỉ định danh/thời gian | Chỉ dùng matrix feature P7 `ca_nhan` đã chuẩn hoá; loại `user_id`, ngày, role, nhãn, URL/text thô và các cột định danh. Validation tách theo user, không random row split. |
| Gaussian mixture suy biến | Thêm covariance ridge `1e-6`; fail rõ ràng nếu score không hữu hạn, component rỗng, hay log-likelihood/energy NaN/Inf. Không được âm thầm bỏ user-day khi đánh giá. |
| Quá khớp hoặc kết quả may rủi theo seed | Train 5 seed cố định, lưu score từng seed và aggregate bằng median rank; báo độ biến thiên metric giữa seed. |
| Tuning theo nhãn development | Chốt kiến trúc, số mixture, K cảnh báo và tiêu chí accept trước train; không đổi để đuổi theo P@K sau khi thấy nhãn. |
| Nhầm lẫn score khác thang đo | Khi ensemble chỉ dùng percentile/rank score theo từng model, không cộng trực tiếp energy DAGMM với score model khác. |

## 5. Cấu hình đăng ký trước (baseline DAGMM-P7)

Đây là **một baseline duy nhất** để kiểm tra tính phù hợp. Nó không phải grid-search theo nhãn.

| Hạng mục | Giá trị chốt trước train |
| --- | --- |
| Population | Development / CERT r4.2; cùng 144.416 user-day P7 dùng để so sánh Gaussian Copula và VAE. |
| Input | 42 feature P7 nhánh `ca_nhan` (g3 + g5) sau tiền xử lý; không có nhãn insider/role/user ID/ngày. |
| Encoder / decoder | `42 → 48 → 16 → 4` và đối xứng `4 → 16 → 48 → 42`, ReLU. |
| Estimation input | `z` 4 chiều + relative Euclidean reconstruction error + cosine reconstruction error (6 chiều). |
| Estimation network | MLP `6 → 16 → 4`; softmax responsibility. |
| Gaussian mixture | 4 components, full covariance, ridge `1e-6`. Số 4 là capacity baseline cố định, không suy ra từ role hay nhãn insider. |
| Tối ưu | Adam, learning rate `1e-3`, batch `512`, tối đa 80 epoch, early stopping patience 10 theo validation không nhãn. |
| Seeds | `20260810` đến `20260814` (5 seed), cùng quy ước đã chạy cho DAGMM P7. |
| Score cuối | Energy theo DAGMM; aggregate score bằng median của percentile-rank 5 seed. Lưu score từng seed để audit. |
| Alert budget | `K = 581`, cùng budget đã dùng trong so sánh P7; chỉ là ngân sách triage development, không phải ngưỡng production. |

Nếu baseline không đạt các tiêu chí bên dưới, dừng ở kết luận “không phù hợp trong cấu hình đã đăng ký”. Mọi thử nghiệm kiến trúc khác phải được ghi thành một experiment mới, không ghi đè kết quả baseline.

### Artefact aggregate P7

Chạy `models/aggregate_dagmm_p7.py` để tái tạo/cache score của năm seed, gộp median percentile-rank, rồi ghi:

- `models/ket_qua/dagmm__goc__c1__ca_nhan__aggregate.json`: metric aggregate, độ biến thiên seed, Spearman/Jaccard với Copula/VAE và metric trial trio.
- `data/ueba-dashboard/scores/dagmm__dev.parquet`: score aggregate cho dashboard local.

Không trung bình năm JSON metric. Mỗi seed phải có vector score trên cùng 144.416 user-day trước khi aggregate.

## 6. Kế hoạch đánh giá sau train

### 6.1. Kiểm tra kỹ thuật trước khi mở nhãn

- Tất cả risk user-day phải có đúng một score hữu hạn; không drop hàng im lặng.
- Lưu checksum input/score, hyperparameter, seed, số epoch best và thời gian fit.
- Chạy fit cùng seed trên một probe cố định; score rank phải tái lập trong sai số số học chấp nhận được.
- Kiểm tra số component hiệu dụng và covariance; nếu component suy biến hoặc energy NaN/Inf, lần chạy đó là lỗi chứ không được đưa vào aggregate.

### 6.2. Metric development

Chỉ sau khi score đã khoá mới dùng evaluation hiện có để báo cùng định dạng với Gaussian Copula:

- Precision@581, onset recall, incident recall, macro recall và alert concentration theo role.
- Độ ổn định giữa 5 seed: trung bình/độ lệch chuẩn của các metric và overlap Top-581.
- Spearman correlation và Jaccard Top-581 giữa DAGMM với Gaussian Copula, VAE, LSTM-VAE, IForest, LOF, STL và VGAE — chỉ tính trên **cùng population score**.
- So sánh theo thời gian/rolling-origin nếu evaluator có đủ artefact; không suy diễn production từ development.

### 6.3. Điều kiện vào trial ensemble

DAGMM chỉ được thử trong ensemble khi đồng thời:

1. Qua toàn bộ kiểm tra kỹ thuật và score ổn định qua seed.
2. Không gần như trùng tín hiệu với model đã chọn: nếu Spearman `> 0.95` với một thành viên ensemble thì không thêm model đó chỉ để tăng số lượng.
3. Có ít nhất một công thức **được xác định trước** (ví dụ median-rank của Gaussian Copula + VAE + DAGMM) đạt không kém baseline theo incident recall, macro recall và onset recall trên split đánh giá đã khóa.
4. Báo cáo đầy đủ cả trade-off precision/alert concentration; không chọn theo một metric đơn lẻ.

Không dùng raw energy để trộn với raw score Copula/VAE. Ensemble phải chuẩn hoá percentile/rank và được đánh giá out-of-fold/temporal như quy tắc trong `docs/ENSEMBLE-PLAN.md`.

## 7. Diễn giải kết quả được phép sau này

| Kết quả sau train | Kết luận được phép |
| --- | --- |
| Metric tốt, tương quan/Top-K khác Copula và VAE, ổn định qua seed | “DAGMM là ứng viên ensemble development có tín hiệu bổ sung; cần xác nhận trên locked test.” |
| Metric tốt nhưng gần trùng một model mạnh | “DAGMM có hiệu năng development, nhưng chưa chứng minh giá trị bổ sung cho ensemble.” |
| Metric thấp hoặc không ổn định | “Baseline DAGMM-P9 không được đề xuất với cấu hình đã đăng ký.” |
| Lỗi score/covariance hoặc mất hàng | “Kết quả không hợp lệ; sửa tính đúng đắn trước khi đánh giá hiệu năng.” |

Không được dùng các kết quả trên để khẳng định phát hiện insider trong production. Toàn bộ kết luận chỉ áp dụng cho Development / CERT r4.2 cho đến khi có locked test độc lập.

## 8. Tài liệu tham chiếu

- Bo Zong et al., *Deep Autoencoding Gaussian Mixture Model for Unsupervised Anomaly Detection*, ICLR 2018: <https://openreview.net/pdf?id=BJJLHbb0->.
- `docs/MODEL-PLAN.md` — cấu hình, kết quả và lưu ý của Gaussian Copula trong dự án.
- `docs/ENSEMBLE-PLAN.md` — nguyên tắc so sánh score, gate bổ sung tín hiệu và đánh giá ensemble.
