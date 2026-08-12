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
| **`onset`** *(precision@42)* | ≥ 8/42 | 9/42 | 5/42 ✗ | 9/42 ✓ |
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


## 3. Vì sao `F1` thừa hưởng **điểm yếu** mà không thừa hưởng **điểm mạnh**


Trung bình điều hoà chỉ cao khi **cả hai** phân vị cùng cao — nó là một **cổng AND**. Ở `k` = 1.230:


| | số ô |
|---|---:|
| `vae` xếp vào top-`k` nhưng **bị `F1` loại** | **282** |
| — trong đó là ô **dương** | **90** |
| `copula` xếp vào top-`k` nhưng bị `F1` loại | 223 |
| cả ba cùng chọn | 764 |

Cổng AND **dập mất 90 ô dương mà chỉ `vae` tìm ra** — đúng phần thế mạnh — và giữ lại vùng hai mô hình đồng ý, mà vùng đó lại là vùng dồn cảnh báo. Đây là cơ chế của kết quả ở §2.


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
| **`copula`** | onset **9/42**, phân tán (lift 1,19×) | `p@k` đầu bảng thấp |
| **`vae`** | `p@k` đầu bảng, phủ **30/42** insider ngay ở `k`=100 | onset **5/42**, dồn (lift 5,55×) |

1. **Hai hàng đợi thay vì gộp điểm** — `hop_nhat.hang_doi_theo_ngay` đã làm đúng việc này cho tức thời/tích luỹ. `copula` gánh onset, `vae` gánh độ phủ, mỗi bên một phần ngân sách. Không gộp thì không có cổng AND để dập. **Rẻ nhất, dùng lại máy móc đã có.**
2. **Gộp có trần theo user/role** — chặn phần dồn của `vae` tại chỗ, thay vì để nó vào rồi hy vọng `copula` pha loãng.
3. **Phép gộp khác** (`F2`/`F3`/max/rank-average). ⚠️ `F2` và `F3` đang nằm trong `sensitivity_khong_duoc_thay_chinh` của `dang_ky_p8.json` — chỉ được chạy làm độ nhạy, **không được thăng cấp** nếu không đăng ký lại.


## 5. Ràng buộc trước khi dùng bất cứ số nào ở trên


- 🔴 Các số này **đã bị nhìn**. Không rút lại được. Đăng ký kế tiếp phải **khai** chúng như dữ kiện đã biết.
- 🔴 Đổi tiêu chí chọn **sau khi** đã thấy mô hình nào thắng dưới tiêu chí đó là điều chuỗi đăng ký sinh ra để chặn. Phải **phát biểu mô hình vận hành trước**, đăng ký, rồi mới đo.
- 🔴 `p@k` một mình vẫn không đủ (`MODEL-PLAN.md` §3.1). `vae` là ví dụ sống: nó thắng `p@k` ở 5/9 mốc và vẫn trượt 3/7 rào.
- **Locked test mở đúng một lần.** Quét `k` như trên là phơi nhiễm so sánh bội; đăng ký phải chốt trước **bao nhiêu cấu hình** được thử và **cái nào** được thăng.

