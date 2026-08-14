# `policy_A` — chính sách A đóng gói *(phiên bản 1.0.0)*

> ⚠️ **Sinh tự động bởi `models/bundle_hoan_tat.py`. Không con số nào gõ tay.**

## 1. Đây là cái gì — và **không** phải cái gì

**A** = `max_percentile(copula_gốc, vae_gốc)` → **top-N/ngày**. Đây là chính sách đã được
**P9 xác nhận ngoài mẫu** trên locked test *(đăng ký `df85715e80a9`)*.

🔴 **Gọi đúng tên.** Các object model của lần chạy P9 **không được lưu** và **không lấy lại
được** — dự án chưa bao giờ có `torch.save`/`joblib` trước tuần này. Nên bundle này **không
phải** *"model gốc của P9"*. Câu đúng là:

> **Bundle được tái dựng từ công thức đã đăng ký, và đã chứng minh cho điểm BIT-EXACT với
> `p9__test.npz`.**

Đó là khác biệt giữa *"chúng tôi giữ lại mô hình"* và *"chúng tôi dựng lại được mô hình"*.
Thứ hai mới là thứ ta có — và nó vẫn đủ mạnh, vì nghiệm thu chứng minh được.

**Bằng chứng** *(`models/ket_qua/nghiem_thu_A.json`, chạy lại bằng `models/nghiem_thu_A.py`)*:

| vector | bit-exact | ô lệch | max │Δ│ |
|---|:---:|---:|---:|
| `copula` | ✅ | 0 | 0.000000000 |
| `vae` | ✅ | 0 | 0.000000000 |
| `max_percentile` | ✅ | 0 | 0.000000000 |

Danh sách cảnh báo: **820** so với
**820** — giống hệt:
**CÓ**.

---

## 2. Chạy thế nào

```bash
conda activate tf-gpu
python models/cham_alert.py --bundle artefacts/policy_A \
       --vao <feature_store.parquet> --alerts-moi-ngay 3 --ra alerts.csv
```

⚠️ **Không cần** feature store của development. Bundle **tự chứa** *(cổng kiểm:
`tests/test_artefact_A.py::test_cli_khong_doc_store_cua_development`)*.

### Kiểm mình chạy đúng chưa

`vi_du/vao.parquet` *(359 ô · 3 ngày)* → `vi_du/ra.csv`
*(5 cảnh báo, `--alerts-moi-ngay 2`)*. Chạy lại phải ra **đúng** tệp đó.

---

## 3. 🔴 Ba chế độ ngân sách — **không có mặc định**

Không chọn chế độ ⇒ **báo lỗi**. CLI **không đoán**.

| chế độ | `N` | P9 xác nhận? |
|---|---|:---:|
| `--che-do locked-replay` | đọc từ bundle *(= 2)* + assert `hash_hang` | ✅ |
| `--alerts-moi-ngay K` | hằng số người vận hành đặt | ❌ |
| `--che-do ty-le-ngay` | `N_d = max(1, round(0.008515 × số ô ngày `d`))` | ❌ |

**Vì sao không có mặc định.** `N` suy từ **trung bình ô/ngày** phụ thuộc **cách chia lô**. Trên
locked test, ô mỗi ngày phân bố **lưỡng cực** *(p25 = 17 ô ở vùng burn-in, trung vị 353)*, nên
trung bình **235,8** không mô tả ngày nào cả:

```
chấm CẢ 411 ngày   → N = 2      ← P9 dùng số này
chấm RIÊNG một ngày           → N = 3      ← cùng ngày, cùng điểm, khác kết quả
```

⚠️ Thứ P9 xác nhận là **top-2/ngày cố định trên cửa sổ test**.
`ty-le-ngay` là **quy tắc triển khai mở rộng cho quần thể mới**, **chưa** được xác nhận ngoài
mẫu — nó bất biến với lô, nhưng đó là một tính chất khác với *"đã được chứng minh"*.

---

## 4. 🔴 CPU chạy được, nhưng **không** tái dựng được P9

`VAE.diem()` rút `randn_like` **16 lần mỗi dòng** từ RNG toàn cục
*(Monte-Carlo reconstruction probability)*, và `manual_seed` **chỉ** gọi trong `fit`. Bundle vì
thế lưu `rng_state.npz`. Mà **`randn_like` trên CUDA dùng RNG của CUDA**; CPU có chuỗi khác.

**Đo thật** *(`models/ket_qua/cpu_vs_cuda.json`, chế độ `ty-le-ngay`,
96.915 ô · 411 ngày)*:

| | CUDA | CPU |
|---|---:|---:|
| cảnh báo | 923 | 923 |
| chỉ bên này có | 7 | 7 |

**Chồng lấn danh sách: 99,24%.**

⇒ `locked-replay` **cần CUDA**. Trên CPU bundle vẫn chạy và vẫn **tất định**, nhưng cho danh
sách **khác** — con số ở trên là độ lệch thật, không phải ước lượng.

---

## 5. Thành phần

| tệp | nội dung |
|---|---|
| `tien_xu_ly.json` | artefact `TienXuLy` — **của chính lần tái dựng này** |
| `copula.npz` | `moc_` · `tam_` · `prec_` |
| `vae_seed1.pt` | `state_dict` + kiến trúc + epoch dừng thực tế *(206)* |
| `vae_seed2.pt` | `state_dict` + kiến trúc + epoch dừng thực tế *(219)* |
| `vae_seed3.pt` | `state_dict` + kiến trúc + epoch dừng thực tế *(500)* |
| `vae_seed4.pt` | `state_dict` + kiến trúc + epoch dừng thực tế *(411)* |
| `vae_seed5.pt` | `state_dict` + kiến trúc + epoch dừng thực tế *(455)* |
| `moc_diem.npz` | phân phối điểm trên tập fit — ⚠️ **thiếu nó thì điểm thô không đổi được sang phân vị và chính sách mất nghĩa** |
| `rng_state.npz` | trạng thái RNG bắt ngay trước khi chấm *(xem §4)* |
| `schema_vao.json` | **53 cột**: tên · thứ tự · dtype · quy tắc từ chối |
| `moi_truong.json` | Python 3.10.19 · PyTorch 2.5.1+cu121 · CUDA 12.1 · git · `source_hashes` |
| `cau_hinh.json` | chính sách · ba chế độ · phá hoà · `hash_dang_ky_p9` |
| `SHA256SUMS` | ⚠️ tệp **riêng** — không tự tham chiếu *(hash của chính nó sẽ không bao giờ hội tụ)* |
| `vi_du/` | input mẫu + output cố định |

⚠️ **`copula.npz` chứa dữ liệu, không chỉ tham số.** `moc_` là **toàn bộ ma trận dev sau tiền
xử lý**. Đó là **biểu diễn dẫn xuất** từ dữ liệu huấn luyện — đối xử như dữ liệu khi chia sẻ
bundle ra ngoài.

---

## 6. Cổng an toàn — **TỪ CHỐI**, không sửa lặng lẽ

- **`cot_thieu`** — TU CHOI
- **`cot_thua`** — TU CHOI
- **`cot_nhan`** — TU CHOI neu thay y_event/kich_ban/la_insider/y_window/n_malicious — KHONG drop, vi du an da mac loi loader sach dau ra ma van doc panel co nhan
- **`trung_khoa`** — TU CHOI neu (user, day) trung
- **`nan_inf`** — TU CHOI neu con NaN/Inf SAU tien xu ly

⚠️ *"Thấy cột nhãn thì **từ chối**"* chứ **không** `drop` — dự án đã mắc đúng lỗi loader sạch
đầu ra nhưng vẫn đọc panel có nhãn.

---

## 7. Phá hoà, và giới hạn của nó trên dữ liệu mới

P9 dùng *"giu THU TU DONG cua risk set chuan (kind='stable')"*.
Với một tệp **mới**, thứ tự dòng là **tuỳ ý** ⇒ quy tắc đó **không xác định**.

- `locked-replay` assert `hash_hang` nên giữ đúng thứ tự đã đăng ký.
- Chế độ vận hành **sắp `(user, day)`** *(tất định)* và **ghi rõ đã sắp** trong output.
- CLI **đếm số ô đồng điểm ở biên `N`** mỗi lần chạy — trên locked test là **1 ô**, tức quy
  tắc này **có** ảnh hưởng thật, nhưng ở quy mô một ô.

---

## 8. Đầu ra

`user` · `day` · `p_copula` · `p_vae` · `p_max` · `model_quyet_dinh` · `hang_trong_ngay` ·
`diem_vi_tri_N+1` · `margin`

`margin` = khoảng cách tới ô đầu tiên **bị loại** trong cùng ngày — cho analyst biết cảnh báo
này sát biên đến đâu. Xem `docs/P9-ERROR-ANALYSIS.md` §7 về **ba tầng giải thích** được phép
dùng *(và vì sao "đặc trưng này đẩy điểm lên" là **sai** với `copula`)*.

---

## 9. Bốn caveat bắt buộc nói kèm mọi con số

1. `28/28` incident trên locked test **đã bão hoà** — không còn phân biệt được mô hình.
2. Kết quả có thể **được làm dễ** bởi cấu trúc r4.2 *(mô phỏng · insider 7,0% so với <0,1%
   thực tế · KB2 dài · hành vi nền tất định)*.
3. A chỉ được trình bày là **cải thiện xếp hạng ngày độc hại** — **KHÔNG** phải phát hiện thêm
   hay phát hiện sớm hơn.
4. Luôn kèm bảng KB1/KB2/KB3.

*Nguồn: `nghiem_thu_A.json` · `cpu_vs_cuda.json` · `cau_hinh.json` · `dang_ky_p9.json`.*
