# Đầu bảng và phép gộp — `copula` · `vae` · `copula+vae`

> ⚠️ **Tệp này được SINH tự động** từ `models/ket_qua/dinh_bang.json` bằng `python models/bao_cao_dinh_bang.py`. Không con số nào gõ tay. Sửa tay sẽ bị ghi đè.

> Nguồn điểm: `p8__oof_ensemble.npz` — OOF 5 fold theo user, đã hiệu chỉnh phân vị theo train của **từng** fold (`7dfba6121b40e9f3`).


> 🔴 🔴 **ĐÂY LÀ CHẨN ĐOÁN, KHÔNG PHẢI THÍ NGHIỆM ĐÃ ĐĂNG KÝ.**
> Quet nhieu `k`. KHONG duoc dung de thang cap. Moi so o day DA BI NHIN va phai duoc khai trong dang ky ke tiep.
> `k` của hợp đồng đo lường vẫn là **966** / **581** / **385** (docs/PROBLEM-DEFINITION.md — KHONG doi).


---


## 0. Câu hỏi khởi nguồn


> *"Trong SOC thực tế, việc lựa chọn alert sẽ luôn ưu tiên các vị trí đầu bảng, vì nó đưa ra một score đủ cao để vượt ngưỡng. Ensemble tuy các chỉ số gần ngang `copula` nhưng xếp hạng tốt hơn ở đầu bảng — vậy hoàn toàn có thể chọn ensemble."*


Câu hỏi này là về **hàm mục tiêu**, không về con số — nên phải kiểm tiền đề trước. Tiền đề là *"ensemble xếp hạng tốt hơn ở đầu bảng"*.


## 1. Đường `p@k` theo `k` (OOF, 144.416 ô, 581 ô dương)


Paired bootstrap **theo user** (1000 lần, seed 7) — tái lấy mẫu **một lần** rồi chấm **cả hai** trên cùng mẫu, nên đây là CI của **hiệu**, không phải hiệu của hai CI.


| `k` | `copula` | `vae` | `F1` = copula+vae | **F1 − copula**, CI95 | **vae − copula**, CI95 |
|---:|---:|---:|---:|:---|:---|
| 25 | 44,00% | 44,00% | 28,00% | -16,00 [-32,00, +8,10] — | +0,00 [-28,00, +28,00] — |
| 50 | 26,00% | 50,00% | 34,00% | +8,00 [-8,00, +22,00] — | +24,00 [+0,00, +44,90] — |
| 100 | 20,00% | 47,00% | 30,00% | +10,00 [-3,96, +18,18] — | +27,00 [+10,10, +40,40] **có** |
| 200 | 28,00% | 40,50% | 23,50% | -4,50 [-11,23, +1,98] — | +12,50 [+2,00, +24,00] **có** |
| 385 | 25,45% | 35,32% | 27,53% | +2,08 [-1,82, +7,51] — | +9,87 [+3,37, +16,92] **có** |
| **581** | 23,24% | 32,87% | 29,09% | +5,85 [+2,58, +9,90] **có** | +9,64 [+4,60, +15,21] **có** |
| **966** | 27,74% | 30,12% | 27,33% | -0,47 [-3,10, +3,59] — | +2,38 [-0,83, +7,47] — |
| 1.230 | 24,72% | 27,72% | 24,88% | +0,16 [-2,03, +2,32] — | +3,01 [-0,33, +6,48] — |
| 2.000 | 18,25% | 21,95% | 18,70% | +0,45 [-0,51, +1,45] — | +3,70 [+1,22, +6,32] **có** |

### 1.1 Tiền đề **không đứng vững**


| | số lần **đổi dấu** khi `k` tăng | số mốc `k` có bằng chứng |
|---|---:|---:|
| `F1` − `copula` | **5** | **1/9** |
| `vae` − `copula` | **0** | **5/9** |

Lợi thế của `F1` **đổi dấu 5 lần** và chỉ có bằng chứng ở **1/9** mốc. Ở chỗ *"đầu bảng"* đúng nghĩa đen — `k = 25` — **ensemble THUA** 16,00 điểm.


Một lợi thế có thật thì **không đổi dấu**. Con số này là **một điểm trên một đường dao động** — cho tự chọn `k` sau khi nhìn đường thì làm ensemble đẹp hay xấu tuỳ ý. Đó chính là *chọn theo kết quả*.


### 1.2 Nhưng trực giác chỉ đúng vào **`vae`**, không phải ensemble


`vae` − `copula` **không đổi dấu lần nào** và có bằng chứng ở **5/9** mốc:


| `k` | chênh `vae` − `copula` | CI95 |
|---:|---:|:---|
| 100 | **+27,00** | [+10,10, +40,40] |
| 200 | **+12,50** | [+2,00, +24,00] |
| 385 | **+9,87** | [+3,37, +16,92] |
| 581 | **+9,64** | [+4,60, +15,21] |
| 2.000 | **+3,70** | [+1,22, +6,32] |

Nếu *"ưu tiên đầu bảng"* là nguyên tắc vận hành thì kết luận trung thực là **`vae`**, không phải ensemble — và ensemble **thua `vae` ở mọi `k`**. Lập luận đầu bảng bênh vực **thành phần**, không bênh vực **hỗn hợp**.


## 2. `vae` một mình có qua guardrail không? **Không — trượt 3/7**, tệ hơn cả ensemble


*(OOF, `k` = 1.230, nền = `copula_OOF`; metric đọc từ `ensemble.json -> phan_chung.oof_ensemble.metric`)*


| rào | ngưỡng | `copula` | `vae` | `F1` |
|---|---|---:|---:|---:|
| `p@k` | ≥ copula 24,72% | 24,72% | 27,72% ✓ | 24,88% ✓ |
| **`onset_head_precision_at_42`** | ≥ 8/42 | 9/42 | 5/42 ✗ | 9/42 ✓ |
| `incident` | ≥ 41/42 | 42/42 | 42/42 ✓ | 42/42 ✓ |
| `macro` | ≥ 65% | 68,31% | 68,58% ✓ | 66,34% ✓ |
| `kb` giảm | ≤ 10 điểm | — | -2,0 -7,1 +8,3 | -2,0 -0,4 +8,3 |
| **`top5`** | ≤ 12% | 9,43% | 14,80% ✗ | 12,36% ✗ |
| **`lift_role`** | ≤ 2,0× | 1,19× | 5,55× ✗ | 4,88× ✗ |

- `vae` trượt **3/7**: **onset, top5, lift_role**

- `F1` trượt **2/7**: **top5, lift_role**


⚠️ `onset` ở bảng này là **precision@42** — lấy top-42 ô, đếm bao nhiêu ô là ngày khởi phát. **Không** so được với cột `onset_recall_n` trong `dinh_bang.json`, vốn là *trong 42 ngày khởi phát, bao nhiêu lọt top-`k`*. Hai đại lượng khác nhau; bản đầu của tệp sinh này đã đặt trùng tên và in ra 42/42 thay vì 9/42.


### 2.1 🔴 Cảnh báo dồn vào **role nào** — phát hiện mới


| `k` | `copula` | `vae` | `F1` |
|---:|---|---|---|
| 25 | ITAdmin 6,26× | ITAdmin 9,39× | ITAdmin 6,26× |
| 50 | ITAdmin 5,22× | ITAdmin 7,82× | ITAdmin 5,74× |
| 100 | ProductionLineWorker 1,05× | ITAdmin 6,52× | ITAdmin 5,48× |
| 200 | Salesman 1,31× | ITAdmin 5,61× | ITAdmin 4,95× |
| 385 | Salesman 1,12× | ITAdmin 4,61× | ITAdmin 4,54× |
| 581 | Salesman 1,19× | Salesman 1,19× | Salesman 1,19× |
| 966 | Salesman 1,18× | ITAdmin 4,97× | Salesman 1,28× |
| 1.230 | Salesman 1,19× | ITAdmin 5,55× | ITAdmin 4,88× |
| 2.000 | Salesman 1,16× | ITAdmin 6,96× | ITAdmin 6,18× |

`vae` và `F1` dồn vào **`ITAdmin`** ở cả hai đầu của dải `k`, còn `copula` dồn vào một role đông người với lift ≈ 1 (tức gần đúng tỉ trọng dân số). Ghép với **điều 2** (rò rỉ persona: chỉ dùng ngày **trước** tấn công vẫn đạt precision 75,7%), một mô hình có đầu bảng dồn vào `ITAdmin` đang làm **một phần việc đoán persona** — *"chức danh này trông đáng ngờ"*. Đó đúng là hình dạng mà hợp đồng đo lường sinh ra để chặn.


⚠️ Và lưu ý `lift_role` **tự nó cũng phụ thuộc `k`**: ở một số mốc cả ba mô hình cùng cho một con số. Nên rào tập trung đọc ở **một** `k` không mô tả hết hành vi — một điểm yếu của chính guardrail, cần ghi vào §7.


## 3. Năm toán tử hợp nhất — `k` = 1.230


> 🔴 **`F1` là `mean_percentile` — trung bình CỘNG phân vị.** Không phải trung bình điều hoà, và **không** phải cổng AND. Bản trước của tệp này gọi sai cả hai. `max_percentile` = `F2`.


> ⚠️ `max_percentile` **đã đăng ký trước** làm giả thuyết `P10'` ngày 2026-08-06. `min_percentile` và `product` thì **không** — chúng là **chẩn đoán**, `eligible_for_promotion: false`.


| toán tử | `p@k` | `onset_head_p@42` | `top5` | `lift_role` | **`persona_excess`** | role modal | thăng cấp |
|---|---:|---:|---:|---:|---:|---|:--|
| `copula` | 24,72% | 9/42 | 9,43% | 1,19× | **1,08×** | Salesman | ✅ |
| `vae` | 27,72% | 5/42 | 14,80% | 5,55× | **2,48×** | ITAdmin | ✅ |
| `mean_percentile` | 24,88% | 9/42 | 12,36% | 4,88× | **2,17×** | ITAdmin | ✅ |
| `max_percentile` | 29,43% | 9/42 | 10,49% | 1,22× | **1,10×** | Salesman | ✅ |
| `min_percentile` | 23,58% | 8/42 | 14,23% | 5,39× | **2,40×** | ITAdmin | ⊘ chẩn đoán |
| `product` | 24,80% | 9/42 | 12,44% | 4,90× | **2,18×** | ITAdmin | ⊘ chẩn đoán |

### 3.1 Bốn làn — `alert` · `TP` · `FP` · `precision`


> 🔴 Làn thứ tư *(`khong_ben_nao`)* **thiếu ở bản trước**. Số học tự bày: `mean` có 306 TP nhưng ba làn chỉ cộng được 302. Bốn ô dương kia nằm ở một làn mà **không mô hình nào xếp vào top-`k`** — ensemble tự nâng lên.


| toán tử | làn | alert | TP | FP | precision | TP theo kịch bản |
|---|---|---:|---:|---:|---:|---|
| `mean_percentile` | copula_only | 243 | 51 | 192 | **21,0%** | kb2 51 |
| `mean_percentile` | challenger_only | 184 | 40 | 144 | **21,7%** | kb1 1 · kb2 39 |
| `mean_percentile` | ca_hai | 764 | 211 | 553 | **27,6%** | kb1 44 · kb2 160 · kb3 7 |
| `mean_percentile` | khong_ben_nao | 39 | 4 | 35 | **10,3%** | kb2 4 |
| `max_percentile` | copula_only | 287 | 66 | 221 | **23,0%** | kb2 66 |
| `max_percentile` | challenger_only | 228 | 90 | 138 | **39,5%** | kb1 1 · kb2 89 |
| `max_percentile` | ca_hai | 715 | 206 | 509 | **28,8%** | kb1 44 · kb2 155 · kb3 7 |
| `max_percentile` | khong_ben_nao | 0 | 0 | 0 | — | — |
| `min_percentile` | copula_only | 203 | 41 | 162 | **20,2%** | kb2 41 |
| `min_percentile` | challenger_only | 150 | 30 | 120 | **20,0%** | kb1 1 · kb2 29 |
| `min_percentile` | ca_hai | 764 | 211 | 553 | **27,6%** | kb1 44 · kb2 160 · kb3 7 |
| `min_percentile` | khong_ben_nao | 113 | 8 | 105 | **7,1%** | kb2 8 |
| `product` | copula_only | 243 | 51 | 192 | **21,0%** | kb2 51 |
| `product` | challenger_only | 183 | 39 | 144 | **21,3%** | kb1 1 · kb2 38 |
| `product` | ca_hai | 764 | 211 | 553 | **27,6%** | kb1 44 · kb2 160 · kb3 7 |
| `product` | khong_ben_nao | 40 | 4 | 36 | **10,0%** | kb2 4 |

1. 🔴 **Làn `khong_ben_nao` là cống thoát precision.** `min` tiêu **113/1.230 suất** ở precision **7,1%** — **dưới** nền `copula` 24,72%. `mean` tiêu 39 suất ở 10,3%. `max` tiêu **0**.
2. ★ Làn `challenger_only` của `max` đạt precision **39,5%** — cao nhất mọi làn của mọi toán tử. Đúng làn mà `mean` đang giết *(giữ 40 thay vì 90 ô dương)*.
3. ★ Làn `copula_only` của cả ba toán tử là **100% kb2**; kb1 và kb3 **chỉ** xuất hiện ở làn đồng thuận ⇒ **tính bổ trợ nằm trọn ở kb2** — kịch bản chiếm 89,1% ô dương.


### 3.2 `persona_excess` — mẫu số đúng là **tỉ lệ tấn công**, không phải dân số


| role | tỉ trọng dev | ô dương | **attack lift** | insider | kịch bản |
|---|---:|---:|---:|---:|---|
| AdministrativeStaff | 0,1% | 26 | **52,12×** | 1 | kb2×1 |
| HardwareEngineer | 1,0% | 29 | **4,78×** | 1 | kb2×1 |
| TestEngineer | 1,9% | 29 | **2,63×** | 2 | kb1×1 · kb2×1 |
| SystemsEngineer | 1,9% | 28 | **2,50×** | 1 | kb2×1 |
| ITAdmin | 3,8% | 50 | **2,24×** | 8 | kb1×1 · kb2×1 · kb3×6 |
| ComputerScientist | 3,3% | 34 | **1,76×** | 2 | kb1×1 · kb2×1 |

`lift_role` hiện tại chia cho **tỉ trọng dân số**. Nhưng tấn công **thật sự** dồn vào vài role — `ITAdmin` có attack lift **2,24×** và chứa **toàn bộ 6 insider kb3**. Nên `vae` bị ghi 5,55× so với trần 2,0× là **so sai mẫu số**; con số đúng là `persona_excess` = **2,48×**.


Điều kiện hỗ trợ để một role vào **rào**: **≥ 20** ô dương **và** **≥ 1,0%** ô dev. Role có **0** ô dương → mẫu số bằng 0 → `excess` **không xác định**, tách thành đại lượng chỉ-báo-cáo. **Không làm trơn** — làm trơn sẽ che đúng cái đuôi cần thấy.


### 3.3 Contamination — **ba** con số, không phải một


| | | |
|---|---:|---|
| ① thực thể | **7,19%** | insider trên user |
| ② **nhãn ngày** | **0,402%** | *cái objective one-class thật sự nhìn* |
| ③ ô thuộc insider | **4,31%** | kể cả ngày lành *(3,91% là ngày chưa tấn công)* |

🔴 Nói *"dataset 7% insider"* để lập luận về rủi ro của một mô hình one-class là **sai ~18×**. (1) thuc the va (2) nhan ngay KHAC NHAU ~18 lan. Objective one-class nhin (2). Rui ro cua (3) la khac: hypersphere hoc PERSONA insider nhu binh thuong -> GIAM phat hien, khong phai tang FP.


## 3b. Trục `goc | rank` — nó làm gì cho `copula`, và làm gì cho `vae`


*(lát cắt **y het GD4 — phan vi 0,40/0,70/0,78** · fit 99.802 · probe 32.303 · `k` = 275 · **KHÔNG NHÃN** · `vae` 5 seed)*


> ⚠️ **`lift_role` KHÔNG đo được ở đây**: can `panel.role_tinh()` -> phai nap bang CO NHAN. `tap_trung_khong_nhan` cam dua no vao cong nay.


| | Spearman goc↔rank | trùng top-`k` | `top5` goc | `top5` rank | cổng (≤ 0,25) |
|---|---:|---:|---:|---:|:---|
| `copula/ca_nhan/tho` | 0,998909 | 272/275 *(98,9%)* | 0,2800 | **0,2764** | **trượt** → **trượt** |
| `copula/ca_nhan/khoi_phat` | 0,994591 | 269/275 *(97,8%)* | 0,2036 | **0,2073** | đạt → **đạt** |
| `copula/day_du/tho` | 0,999091 | 273/275 *(99,3%)* | 0,2400 | **0,2400** | đạt → **đạt** |
| `copula/day_du/khoi_phat` | 0,996537 | 275/275 *(100,0%)* | 0,1455 | **0,1455** | đạt → **đạt** |
| `vae/ca_nhan/tho` | 0,911036 | 153/275 *(55,6%)* | 0,2691 | **0,1964** | **trượt** → **đạt** |
| `vae/ca_nhan/khoi_phat` | 0,671128 | 157/275 *(57,1%)* | 0,1782 | **0,1164** | đạt → **đạt** |

**`copula`: `rank` là một phép KHÔNG LÀM GÌ.** Spearman 0,998909, trùng top-`k` 98,9%. Lý do là **cấu tạo**: copula Gauss = điểm chuẩn tắc `Φ⁻¹` của **thứ hạng biên** + Mahalanobis — nó **đã là** một phép đổi thứ hạng, nên bôi thêm `MaTranThuHang` là `rank(rank(x)) = rank(x)`. ⇒ Dòng ablation `→ rank` `+0,73` điểm ở `k`=1.230 (**≈9 ô**) đo một **quy ước phá hoà**, không đo một cải thiện. *(`ENSEMBLE-PLAN.md` §7 mục 39)*


**`vae`: `rank` là một mô hình KHÁC.** Spearman 0,911036, chỉ trùng 55,6% đầu bảng — và `top5` **0,2691 → 0,1964**, tức từ **trượt** cổng thành **đạt**.


Điều này **không ngẫu nhiên**: `co_ban.MaTranThuHang` sinh ra vì 59 cột `rz_*` chiếm **98,4%** phương sai, nên mọi mô hình dựa trên **khoảng cách** chỉ thực sự dùng 59/88 cột — và docstring của nó liệt kê rõ *"và cả VAE nếu dùng loss MSE trần"*. `vae` **là** mô hình phép đổi này được thiết kế để cứu. Mà GĐ4 đo trục `goc|rank` trên **7 mô hình không có `vae`** (`vae_mien_cong_1`) ⇒ **ô trống của bảng rơi đúng vào mô hình đang trượt vì dồn cảnh báo.**


⚠️ Cái này **chưa** chứng minh được gì về `p@k` hay `onset` — cả hai cần nhãn. Và `rank` **sẽ không** sửa `onset` của `vae`: đó là tính chất **thời điểm**, không phải **thang đo**.


🟡 **Phép sàng 1 seed đã phóng đại.** Lượt sàng rẻ cho `vae/ca_nhan/tho` `top5` **0,2800 → 0,1418** *(giảm 49%)*; đường ống sản xuất **5 seed** cho **0,2691 → 0,1964** *(giảm 27%)*. Gộp seed **tự nó đã phân tán bớt**, nên phần `rank` đóng góp nhỏ hơn con số sàng. Kết cục cổng **không đổi** — vẫn là trượt → đạt — nhưng **con số của phép sàng không được trích dẫn**.


## 4. Ba hướng khai thác mạnh / bù yếu


| | mạnh | yếu |
|---|---|---|
| **`copula`** | `onset_head_p@42` **9/42**, phân tán (lift 1,19×) | `p@k` đầu bảng thấp |
| **`vae`** | `p@k` đầu bảng, phủ **30/42** insider ngay ở `k`=100 | `onset_head_p@42` **5/42**, dồn (lift 5,55×) |

1. **Hai hàng đợi thay vì gộp điểm** — `hop_nhat.hang_doi_theo_ngay` đã làm đúng việc này cho tức thời/tích luỹ. `copula` gánh onset, `vae` gánh độ phủ, mỗi bên một phần ngân sách. Không gộp thì không có phép trung bình nào pha loãng. **Rẻ nhất, dùng lại máy móc đã có.**
2. **Gộp có trần theo user/role** — chặn phần dồn của `vae` tại chỗ, thay vì để nó vào rồi hy vọng `copula` pha loãng.
3. **Phép gộp khác** (`F2`/`F3`/max/rank-average). ⚠️ `F2` và `F3` đang nằm trong `sensitivity_khong_duoc_thay_chinh` của `dang_ky_p8.json` — chỉ được chạy làm độ nhạy, **không được thăng cấp** nếu không đăng ký lại.


## 5. Ràng buộc trước khi dùng bất cứ số nào ở trên


- 🔴 Các số này **đã bị nhìn**. Không rút lại được. Đăng ký kế tiếp phải **khai** chúng như dữ kiện đã biết.
- 🔴 Đổi tiêu chí chọn **sau khi** đã thấy mô hình nào thắng dưới tiêu chí đó là điều chuỗi đăng ký sinh ra để chặn. Phải **phát biểu mô hình vận hành trước**, đăng ký, rồi mới đo.
- 🔴 `p@k` một mình vẫn không đủ (`MODEL-PLAN.md` §3.1). `vae` là ví dụ sống: nó thắng `p@k` ở 5/9 mốc và vẫn trượt 3/7 rào.
- **Locked test mở đúng một lần.** Quét `k` như trên là phơi nhiễm so sánh bội; đăng ký phải chốt trước **bao nhiêu cấu hình** được thử và **cái nào** được thăng.

