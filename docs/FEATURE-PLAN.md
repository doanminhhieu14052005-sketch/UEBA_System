# FEATURE-PLAN — Thiết kế đặc trưng (bước 5)

> **Trạng thái:** bản **v7.1** (2026-08-07) — ✅ **BƯỚC 5 XONG**. Nhóm 1–5 **đã dựng** (109 cột → **88**
> cột vào mô hình); §12 **đã cài** (`ueba/preprocess.py`); §11b nhánh onset-only **đã đóng băng**, chạy ở P10.
> **Bảy vòng sửa** — v1→v2 9 điểm, v2→v3 10, v3→v4 4 (phép đo ở P5), v4→v5 5 (kiểm kê store),
> v5→v6 6 (phép kiểm rò rỉ lần đầu chạy thật), v6→v7 5 điểm *(hợp đồng đo lường được MỞ LẠI có kiểm soát,
> burn-in đánh giá 60 → 90)*, **v7→v7.1 2 điểm — tầng mô hình dội ngược**. Xem §14.
>
> ⚠️ ★★ **HAI PHẢN HỒI NGƯỢC TỪ TẦNG MÔ HÌNH — đọc §13.5 và §13.6 trước khi tin bất kỳ cổng nào ở đây.**
> §13.5 *(từ P7)*: nhóm 1 **sạch theo mọi cổng đơn biến** mà vẫn làm mô hình tệ đi ở cả ba chỉ số —
> persona chỉ lộ ra trong **tổ hợp**.
> §13.6 *(từ P8 GĐ3 + GĐ4)*: trên **đúng cùng 42 cột**, `copula` cho tập trung `role` **1,19×** còn
> `VAE` cho **5,55×**; và trên 48 cấu hình, `khoi_phat` qua **24/24** còn `tho` chỉ **6/24**. ⇒ **Câu hỏi *"tập đặc trưng này có rò rỉ persona không"* thiếu một vế cho tới khi nêu rõ
> MÔ HÌNH NÀO đọc nó.** Không cổng nào trong tài liệu này phát hiện được điều đó, vì không cổng nào biết
> mô hình.
>
> ⚠️ **Mốc đánh giá là `burn_in_danh_gia` = 90, không phải 60.** Lý do **cấu trúc**, không phải vì
> "mất 0 ngày dương" (đó là lập luận dựa trên nhãn, R3 cấm khi chọn tham số):
> `so_ngay_neo 60 + max_ngay_xu_huong 30 = 90`. Xem §4.1 và §13.4.10.
> **Đọc trước:** [`Weaknesses.md`](Weaknesses.md) §11 · [`../../docs/REPORT.md`](../../docs/REPORT.md) §12.1.
> Số liệu sinh từ **bốn** nguồn — `probe_feature_design.py` → `feature_design.json` (thiết kế),
> `features/audit_r2.py` → `audit_r2.json` (cổng R2), `features/audit_store.py` → `store_summary.json`
> (store đã dựng), và `models/ensemble.py` → `ensemble.json` (**§13.6**, phản hồi ngược từ P8) — đối chiếu
> tự động bằng `check_doc.py`. **Không số nào gõ tay.**


---

## §0 — Bảng một trang

Đơn vị: `(user, ngày)` trên `panel_full.parquet`. Sáu nhóm đặc trưng, **109 cột** đã khai báo trong
`features/feature_manifest.csv` (nhóm 6 chưa mở).

| Nhóm | Cột ★ | Ràng buộc bắt buộc | Rủi ro chính |
|---|---:|---|---|
| **1. Đếm/tần suất** | **24** | — | 7/11 đếm gốc là hằng số ở người lành |
| **2. First-seen** | **13** | **burn-in 60 ngày**; có **cả bản cửa sổ** lẫn bản toàn đời | kỷ lục toàn đời tự suy giảm theo tenure |
| **3. Lệch so với chính mình** | **37** | **hai chế độ** theo tản mát đo được; **hai baseline**: trượt + **neo** | `IQR = 0` ở **78–99,7%** ô · cửa sổ trượt **bị kb2 làm bẩn** |
| **4. Lệch so với nhóm đồng cấp** | **19** | **leave-one-out** + `min_peer_size` + shrinkage; **cũng hai chế độ** | `IQR_peer = 0` ở **90–98,7%** ô — đúng bệnh của nhóm 3 |
| **5. Đồng hiện đa kênh** | **16** | chuẩn hoá **từng kênh** trước khi gộp; xu hướng có **cả hai baseline** | `n_events` thô có **86,8%** là HTTP |
| **6. Threat-informed** *(nhánh phụ)* | ~5 | **đăng ký trước khi nhìn nhãn**, báo cáo **tách riêng** | dễ bị nhầm là đọc `scenarios.txt` |

★ Số cột **đếm từ store đã dựng**, không phải ước lượng thiết kế. Hai nhóm lệch nhiều so với v3 và
**lệch là đúng**: nhóm 3 phình từ ~29 lên 37 vì mỗi đặc trưng 🅐 sinh **bốn** cột (`rz_truot` · `rz_neo` ·
`troi_dat` · `scale_zero`), nhóm 4 co từ ~26 xuống 19 vì §6.2 đã bỏ hẳn phép chia nên không còn cột `rz`
tương ứng. Chi tiết kiểm kê: **§13.4.1**.

### Ba quy tắc khoá trước khi code

| | Quy tắc | Vì |
|---|---|---|
| **R1** | **Độ phân giải** — được đọc `domain`/`filename` để tính **thống kê gộp không danh tính**; cấm so khớp, cột riêng, embedding, token đại diện cho **một giá trị cụ thể** | `n_domain_moi` **0,79%** vs `domain == wikileaks.org` **100,00%** |
| **R2** | **Cổng điều tra** trên **development**: `k = 581`, ngưỡng **9,33%**, hai hướng — mọi quyết định dựa trên nhãn chỉ dùng dev | xem §2; **không** dùng 966/10,56% ở đây |
| **R3** | **Locked test mở đúng một lần**, ở cuối bước 7 | mọi lựa chọn đặc trưng / ngưỡng / siêu tham số đều là tối ưu theo dữ liệu nhìn thấy |

### Risk set chính thức

| | Trước | **Sau (chính thức)** |
|---|---:|---:|
| Ô `(user, ngày làm việc)` | 330.452 | **241.331** |
| Ngày dương `k` | 966 | **966** *(mất 0)* |
| Tỉ lệ nền | 0,2923% | **0,4003%** |
| **Trần rò rỉ persona** ★ | 6,25% | **10,56%** |

**90** ngày làm việc đầu của mỗi user bị loại khỏi **tập đánh giá** — **89.121** ô, **27,0%**, chứa **0**
ngày dương. Hai lý do độc lập, mỗi lý do đủ mạnh một mình:

1. **Cấu trúc** — đặc trưng xu hướng 30 ngày cần 60 ngày dựng baseline rồi 30 ngày nữa quan sát. Trước
   ngày 90 chúng **không tính được**, và giá trị điền vào **tái dựng lại chính dải tenure đó** (§13.4.10).
2. **Nhãn trá hình** — cờ `dang_khoi_dong` nói thẳng "những ngày này chắc chắn âm" (§4).

⚠️ **Nhưng 60 ngày đầu vẫn là vùng tham chiếu sạch** cho baseline neo (§5). Đó là lý do `so_ngay_neo`
(**60**) là một tham số **riêng**, không tăng theo mốc đánh giá — xem §4.1.

> ⚠️ **Phạm vi đã thu hẹp — phải nói rõ với mentor.** Hệ thống này trả lời *"UEBA phát hiện được gì khi đã
> quen user ít nhất 90 ngày làm việc?"* Nó **không** trả lời *"UEBA làm gì với nhân viên mới?"* — cold-start
> là **use case riêng**, báo cáo tách, không gộp vào con số 10,56%. Xem §11.

---

## §1 — Điều kiện tiên quyết

### Đã chốt

| | Giá trị | Nguồn |
|---|---|---|
| Đơn vị đánh giá | `(user, ngày)` | [`Weaknesses.md`](Weaknesses.md) §7 — rò rỉ persona 75,7% |
| Nhãn | `y_event` | [`Weaknesses.md`](Weaknesses.md) §2 — 48,9% ngày trong cửa sổ không có sự kiện độc hại |
| **Risk set** | **241.331** ô · k = **966** · nền **0,4003%** | §0 |
| **Mốc phải vượt** | theo **tập đang đo**: dev **9,33%** · test **13,17%** *(10,56% chỉ mô tả toàn bộ)* | §0, [`PROBLEM-DEFINITION.md`](PROBLEM-DEFINITION.md) §0 |
| Bảng dữ liệu | `panel_full.parquet` (464.687 dòng) | [`Weaknesses.md`](Weaknesses.md) §3 |

### ⚠️ Ba mẫu số phải luôn gọi đúng tên

| Tên | Số dòng | Dùng khi nào |
|---|---:|---|
| **Feature store** | **464.687** | lưới đầy đủ gồm cuối tuần/lễ — để tính cửa sổ trượt |
| Ngày làm việc | 330.452 | trung gian, **không** dùng báo cáo |
| **Risk set (đánh giá)** ★ | **241.331** | **mọi** precision@k, lift, FP/ngày |

`966 / 464.687 = 0,208%` — con số này **không** phải tỉ lệ nền và không được xuất hiện ở đâu.

Riêng hai tập: dev **144.416** ô · k **581** · nền **0,4023%** · trần **9,33%**; test **96.915** ô ·
k **385** · nền **0,3973%** · trần **13,17%**. **`k` không đổi ở cả hai tập** khi mốc lùi từ 60 lên 90 —
và `split_users.csv` chia theo **user** nên vẫn **giữ nguyên đóng băng**.

### Bước 4 còn nợ

| # | Còn thiếu | Vì sao chặn |
|---|---|---|
| **1** | **Quy tắc phá hoà** ở biên top-k | `n_domain_hiem` ở ngưỡng <1% chỉ có **150** ô khác 0 → phần còn lại của top-966 xếp tuỳ tiện. Đề xuất: khoảng **[bi quan, lạc quan]**, lấy bi quan làm số chính |
| ~~2~~ | ~~Chia development / locked test~~ | ✅ **đã chốt 31/07**: theo **user** 60/40, đóng băng ở `split_users.csv` |
| **3** | Công thức thao tác của **3 lớp A/B/C** | [`../PLAN.md`](../PLAN.md) §8 mới có mô tả |

---

## §2 — Ba quy tắc chống rò rỉ

### R1 — Quy tắc độ phân giải

> Pipeline **được** đọc `domain` / `filename` / nội dung để tính **thống kê tổng hợp không danh tính**
> (số tên miền mới, số tệp theo **loại** chung, số người nhận mới).
> Pipeline **tuyệt đối không** được so khớp chuỗi, tạo cột riêng, embedding, hay token đại diện cho **một
> giá trị cụ thể**. Danh sách 5 chuỗi cấm **chỉ dùng trong audit ngoại tuyến**.

Cấm **danh tính một tệp** (`keylogger.exe`); cho phép **loại tệp tổng quát** (`ext = exe`).

#### ⚠️ R1 là **allowlist**, không phải danh sách cấm

Phát biểu "được tính thống kê gộp" vẫn quá rộng. Ví dụ *"đếm số từ khoá lạ trong email"* nghe như thống kê
gộp nhưng có thể vô tình học đúng `sabatoge` / `isreal` — vẫn là cửa hậu.

> **Feature builder chỉ được tạo cột đã có trong `features/feature_manifest.csv`.** Cột nào không có trong
> manifest thì `assert` fail, không phải cảnh báo.

Mỗi dòng manifest bắt buộc **tám** trường:

| Trường | Ví dụ | Cưỡng chế |
|---|---|---|
| `ten` | `n_domain_vang_60` | duy nhất |
| `truong_tho_duoc_doc` | `http.domain` | — |
| `phep_bien_doi_cho_phep` | `distinct count`, `last-seen date` | — |
| `giu_danh_tinh` | **không** | `assert` — không dòng nào được `có` |
| `dung_du_lieu_tuong_lai` | **không** | `assert` — không dòng nào được `có` |
| **`dung_du_lieu_nguoi_khac`** | **không** *(g4: **có**)* | `assert` giá trị hợp lệ + **kiểm hai chiều** |
| `nhanh` | chính / thăm dò | `assert` — nhóm 6 phải `thăm dò` |
| `huong_bat_thuong` | cao / thấp / hai phía | `assert` giá trị hợp lệ |

> ★ **`dung_du_lieu_nguoi_khac` — thêm 2026-08-06, và nó KHÔNG phải một lệnh cấm.**
>
> Đọc dữ liệu người khác **cùng ngày** là hợp lệ khi vận hành — nhóm đồng cấp chính là cơ chế giảm FP
> chính. Vấn đề là trước đây tính chất đó **không được khai báo ở đâu**: hai cổng chống rò rỉ cũ đều chỉ
> hỏi về **thời gian** (*"có dùng ngày > t không"*), không cổng nào hỏi về **không gian**
> (*"đặc trưng của user `u` có phụ thuộc hành vi user khác không"*).
>
> Phép kiểm mới `leakage.kiem_khong_dung_nguoi_khac` là bản đối xứng của phép xáo thời gian: cố định
> **một người**, hoán vị hành vi của **những người còn lại trong từng ngày**, rồi so đặc trưng của người
> được giữ. Đối chiếu **hai chiều** với khai báo — khai `không` mà đổi ⇒ khai báo sai; khai `có` mà
> **không** đổi ⇒ phép xáo mù hoặc builder không thật sự dùng peer.
>
> Kết quả: **g3 · g5 khai `không` và đúng là không đổi**; **g4 khai `có` và đúng là có đổi**. Đây là căn cứ
> cho một phát biểu mạnh hơn những gì tài liệu từng ghi: với nhánh `ca_nhan` (g3+g5), **mọi phép tính là
> trong-một-user**, nên feature store dù dựng **một lần trên toàn kỳ** vẫn **không** đưa hành vi của user
> locked test vào đặc trưng của user development.
>
> ⚠️ Và một đính chính: docstring cũ của `kiem_khong_dung_tuong_lai` viết *"nhóm 4 dùng dữ liệu người khác
> cùng ngày nên **miễn trừ**"*, làm người đọc tưởng g4 nằm ngoài cổng thời gian. **Không.** Mọi chỗ gọi đều
> truyền danh sách miễn trừ **rỗng**, và g4 **qua được** phép kiểm đó — xáo ngày `> t` không thể đổi thống
> kê peer của ngày `< t` vì peer gom theo `(role, ngày)`. Miễn trừ g4 ở đó sẽ làm test **rỗng ruột mà vẫn
> xanh**, nên trường mới **không** được dùng làm danh sách miễn trừ.

**Hệ quả cho `n_domain_hiem`:** độ hiếm phải tính **as-of** — chỉ từ lịch sử đến ngày `t`, hoặc từ
development. **Cấm** lấy tần suất của cả 18 tháng rồi quay lại chấm ngày đầu; bản dùng trong §2 là **audit
ngoại tuyến**, không được lặng lẽ thành đặc trưng production theo cách đó.

**Bằng chứng** (risk set 241.331 ô, k = 966, nền 0,4003%):

| Đặc trưng | Dạng | Ô | Precision | Lift | Cổng 10,56% |
|---|---|---:|---:|---:|:--:|
| `n_domain_moi ≥ 1` | đếm gộp | 23.577 | 1,01% | 2,5× | ✅ |
| `n_domain_hiem ≥ 1` (<5% nhóm `role`) | đếm gộp | 12.475 | 0,54% | 1,3× | ✅ |
| **`domain == wikileaks.org`** | **phân giải danh tính** | **68** | **100,00%** | **249,8×** | ❌ **chặn** |
| `ext = doc` | loại tệp tổng quát | 31.938 | 1,88% | 4,7× | ✅ |
| `ext = exe` | loại tệp tổng quát | 2.042 | 1,42% | 3,5× | ✅ |
| `logon vào máy không phải máy chính` | đếm gộp | 19.077 | 0,44% | 1,1× | ✅ |

**Ba điều rút ra:** (1) gộp lại thì vô hại, tách ra thì lộ ngay; (2) **token thay thế không cứu được** —
placeholder `__BANNED_01__` tệ hơn tên thật vì phạm trù đó chỉ tồn tại *do ta đã biết đáp án*; (3) không cần
lọc dòng khỏi luồng thô — xoá 2 tên miền cấm chỉ đổi `n_domain_moi` **21 ô**.

### R2 — Cổng điều tra đặc trưng mạnh bất thường

**Đây không phải máy phát hiện rò rỉ.** Một đặc trưng hành vi thật hoàn toàn có thể vượt ngưỡng — và đó có
thể chính là thứ ta muốn tìm.

```
Voi moi dac trung f, KHAI BAO TRUOC huong hop le: cao / thap / hai phia
    p = precision@581 TREN DEVELOPMENT, theo dung huong da khai bao
        (khong duoc chon huong tot nhat SAU khi thay nhan)
    neu p > 9,33%  ->  DIEU TRA      <- tran persona CUA DEV, khong phai 10,56%
```

#### ⚠️ Sửa một sai lầm của v2

v2 viết: *"**bỏ** một đặc trưng dùng được toàn bộ dữ liệu vì bỏ chỉ làm kết quả tệ đi."* **Sai.** Nếu nhìn
điểm trên test rồi bỏ một đặc trưng nhiễu, điểm test **tăng** — ta vẫn đã tối ưu theo test, và test không
còn độc lập. Với 20 đặc trưng vô dụng, tình cờ sẽ có vài cái làm điểm test giảm; bỏ chúng cho kết quả đẹp
hơn mà **không có cải thiện thật nào**.

> **Quy tắc đúng:** R1 **không cần nhãn** nên áp dụng lúc nào cũng được. **R2 và mọi quyết định khác dựa
> trên nhãn** — giữ, bỏ, chỉnh ngưỡng, chọn `min_peer_size`, chọn `m₀`, chọn biên winsorize, chọn cửa sổ —
> **chỉ được dùng development**. Locked test mở đúng **một lần** ở cuối.

#### Năm câu hỏi audit

1. Đặc trưng này có tồn tại trong một SOC thật không?
2. Có tính được tại **thời điểm chấm điểm** không?
3. Nó có chứa trực tiếp danh tính kịch bản hoặc nhãn không?
4. Còn hiệu quả trên **user / khoảng thời gian chưa dùng để thiết kế** không?
5. Còn hiệu quả trên **CERT r5.2** không?

### ⚠️ Kết quả audit R2 — **19/103** cột bị gắn cờ (cập nhật v7, ngưỡng 9,33%)

> **103 chứ không phải 109.** Sáu cột khai `huong_bat_thuong = "-"` — bốn cờ `scale_zero_*`,
> `nhom_qua_nho`, `trong_so_shrinkage` — **không vào cổng R2**. Chúng mô tả *trạng thái của phép tính* chứ
> không mô tả hành vi. Trước P6, `cong_r2` ánh xạ `"-" → x` và **vẫn chấm chúng như hướng "cao"** — một
> quyết định ngầm, đúng loại thứ mà R2 sinh ra để chặn.

#### Phép tách chính — giới hạn vào chính người insider

Chỉ giữ ngày của **những người là insider**. Trong tập đó danh tính không còn phân biệt được gì nữa: mọi
user đều là insider. Nên precision còn lại đo đúng một thứ — đặc trưng có chỉ ra **đúng ngày** không.

Tập này có **6.226** ô, **581** ngày dương, nền **9,33%** — nền ở đây **bằng đúng trần persona của dev**,
không phải trùng hợp mà là định nghĩa. Vì vậy `lift định vị ngày` đọc thẳng được.

| Cột | Nhóm | Precision xếp hạng | Ô luật | Precision luật | Trong insider | Lift *định vị ngày* | `p@k'` **khởi phát** |
|---|:--:|---:|---:|---:|---:|---:|---:|
| `lech_mode_n_http` | g3 | 46,55% | 802 | 55,49% | 75,08% | **8,05×** | **0,00%** |
| `phan_vi_n_http` | g3 | 38,73% | 144.218 | 0,40% | 74,53% | **7,99×** | 13,88% |
| `chua_tung_thay_n_http` | g3 | 35,02% | 414 | 49,03% | 38,48% | **4,12×** | 9,90% |
| `ewma_truot_30` | g5 | 33,73% | 144.416 | 0,40% | 49,40% | **5,29×** | **0,00%** |
| `ewma_neo_14` | g5 | 33,56% | 144.416 | 0,40% | 50,09% | **5,37×** | **0,00%** |
| `ewma_neo_30` | g5 | 33,39% | 144.416 | 0,40% | 48,36% | **5,18×** | **0,00%** |
| `ewma_neo_7` | g5 | 27,54% | 144.416 | 0,40% | 49,05% | **5,26×** | **0,00%** |
| `ewma_truot_14` | g5 | 27,02% | 144.416 | 0,40% | 51,64% | **5,53×** | **0,00%** |
| `lech_mode_n_device_connect` | g3 | 20,09% | 17.818 | 2,45% | 33,26% | **3,56×** | 4,76% |
| `ewma_truot_7` | g5 | 19,79% | 144.416 | 0,40% | 46,82% | **5,02×** | **0,00%** |
| `n_cap_kenh_cung_bat_thuong` | g5 | 19,47% | 1.594 | 11,98% | 35,83% | **3,84×** | **34,17%** |
| `lech_mode_n_device_disconnect` | g3 | 19,46% | 17.849 | 2,41% | 33,05% | **3,54×** | 4,76% |
| `chua_tung_thay_n_device_connect` | g3 | 14,41% | 377 | 22,02% | 20,64% | **2,21×** | 5,31% |
| `chua_tung_thay_n_device_disconnect` | g3 | 14,40% | 381 | 21,78% | 20,64% | **2,21×** | 5,25% |
| `n_events_chuan_neo` | g5 | 13,94% | 144.415 | 0,40% | 49,24% | **5,28×** | **35,71%** |
| `slope_neo_30` | g5 | 12,74% | 142.376 | 0,41% | 42,86% | **4,59×** | **0,00%** |
| `n_events_chuan_truot` | g5 | 10,67% | 144.416 | 0,40% | 45,01% | **4,82×** | **30,95%** |
| `phan_vi_n_device_disconnect` | g3 | 9,88% | 144.363 | 0,40% | 39,06% | **4,19×** | 2,36% |
| `phan_vi_n_device_connect` | g3 | 9,67% | 144.363 | 0,40% | 39,51% | **4,23×** | 2,36% |

Năm cột mạnh nhất **không** bị gắn cờ: `khac_mode_peer_n_http` **9,20%** · `slope_truot_30` 7,57% ·
`phan_vi_n_file` 6,81% · `n_domain_moi` 5,44% · `phan_vi_n_logon_logoff` 4,57%.

**Năm điều rút ra:**

1. ⚠️ **Vòng trước tôi đã kết luận sai, và bảng trên là bản đính chính.** v3 viết *"3/7 là báo động giả của
   phép xếp hạng"*, dựa vào việc `phan_vi_n_http` có precision luật chỉ **0,40%**. Con số đó đo **luật**
   `x ≠ 0` — với một cột liên tục trong `[0, 1]`, luật ấy nổ trên **144.218/144.416** ô, tức không kiểm tra
   gì cả. → **Precision luật chỉ có nghĩa với đặc trưng nhị phân.**
2. **Không cột nào là rò rỉ persona trá hình.** Cả 19 cột đều có lift định vị ngày **2,21–8,05×**. Nếu một
   cột chỉ nhận dạng người, lift của nó sẽ quanh **1,0×**.
3. ⚠️ **Nhóm 4 giờ có 0/19 cột bị gắn cờ.** `khac_mode_peer_n_http` rơi từ 8,40% xuống dưới ngưỡng mới —
   và điều đó **đã được dự đoán trước** ở §13.4.9: khoảng của nó là **[0,00% · 8,40% · 65,75%]**, tức bản
   bi quan chưa bao giờ qua cổng. Một cột mà kết luận đảo chiều khi ngưỡng nhích 1,6 điểm thì đáng lẽ
   không nên được đọc như một phát hiện ngay từ đầu.
4. **Nhóm 5 bị gắn cờ 10/16 vì kịch bản 2 kéo dài.** kb2 chiếm **89,1%** ô dương và kéo **45–59** ngày, nên
   trung bình mũ của những ngày trước cũng đã cao từ giữa cuộc tấn công. Cột `p@k'` cuối bảng cho thấy hệ
   quả trần trụi: **cả 7 cột `ewma_*`/`slope_*` bắt được 0,00% ngày khởi phát** (§13.4.8).
5. **Bản neo mạnh hơn bản trượt ở hầu hết các cặp** — nhưng ⚠️ ở span 30 thì **ngược lại**
   (`ewma_truot_30` 33,73% vs `ewma_neo_30` 33,39%). Kết luận "neo luôn thắng" của v4 **không còn đúng**
   sau khi risk set đổi; xem §7.3.

#### Phép tách phụ — giới hạn vào user có dao động ở kênh gốc

Phép tách này **chỉ dùng được cho đặc trưng nhị phân**, và chỗ nó gãy là bài học riêng (xem điều 1 trên).

| Cột | Ô luật | Precision luật | Lift *người* | Lift *ngày* (theo luật) |
|---|---:|---:|---:|---:|
| `lech_mode_n_http` | 802 | 55,49% | 3,7× | **37,2×** |
| `chua_tung_thay_n_http` | 414 | 49,03% | 3,7× | **32,8×** |
| `phan_vi_n_http` | 144.218 | 0,40% | 3,7× | **1,0×** |
| `lech_mode_n_device_connect` | 17.818 | 2,45% | 4,0× | **1,5×** |
| `lech_mode_n_device_disconnect` | 17.849 | 2,41% | 4,0× | **1,5×** |
| `chua_tung_thay_n_device_connect` | 377 | 22,02% | 4,0× | **13,8×** |
| `chua_tung_thay_n_device_disconnect` | 381 | 21,78% | 4,0× | **13,6×** |
| `phan_vi_n_device_disconnect` | 144.363 | 0,40% | 4,0× | **1,0×** |
| `phan_vi_n_device_connect` | 144.363 | 0,40% | 4,0× | **1,0×** |

**Quyết định — giữ, theo đúng §5 đã chốt trước:** năm câu hỏi audit cho kết quả (1) có tồn tại ở SOC thật ·
(2) tính được tại thời điểm chấm điểm · (3) không chứa danh tính kịch bản hay nhãn · (4) và (5) **chưa biết**,
phải đợi locked test và r5.2. → Giữ trong nhánh chính, và **ablation bỏ toàn bộ nhóm 🅑 là kết quả tiêu đề
của bước 8, không phải phụ lục.**

⚠️ Nhưng nhớ điều 3 của §0: `chua_tung_thay_n_http` **không nổ một lần nào** trên user hằng số — mà đó là
**71,8%** dân số. Trên dữ liệu thật, mọi người đều dao động nên "chưa từng thấy trong 60 ngày" sẽ nổ liên
tục và precision sụp về gần tỉ lệ nền.

### R3 — Locked test

Chia **theo USER** 60/40, phân tầng theo kịch bản, đóng băng ở `split_users.csv` — **không** chia theo thời
gian, vì cùng một user ở cả hai bên thì rò rỉ persona chuyển thẳng sang test. Mọi thứ fit (scaler, ngưỡng,
siêu tham số, danh sách đặc trưng) chỉ được ước lượng trên development. Chi tiết:
[`PROBLEM-DEFINITION.md`](PROBLEM-DEFINITION.md) §3.

⚠️ Split theo user **không thay thế** kiểm tra theo thời gian. Nó chỉ trả lời *"mô hình có dùng được cho một
user chưa từng thấy không"*. Câu *"mọi đặc trưng có thật sự chỉ dùng quá khứ không"* phải kiểm riêng bằng
**backtest rolling-origin bên trong development** (§10) — hai tầng, không thay nhau.

---

## §3 — Nhóm 1: đếm/tần suất (24 cột)

Đếm hoạt động **của chính ngày `t`**.

**Có sẵn trong `panel_full.parquet` (11):** `n_logon_logon` · `n_logon_logoff` · `n_device_connect` ·
`n_device_disconnect` · `n_file` · `n_email` · `email_bytes` · `n_attachments` · `n_email_external` ·
`n_http` · `n_domain`

**Cột mới (13):** `gio_logon_dau` · `gio_logoff_cuoi` · `do_dai_ngay` · `n_logon_ngoai_gio` ·
`n_device_ngoai_gio` · `n_pc` · `n_file_doc`/`pdf`/`txt`/`jpg`/`zip`/`exe` · `ty_le_email_ra_ngoai`

Phân bố `ext`: doc **285.897** · pdf **87.953** · txt **23.033** · jpg **22.895** · zip **22.829** ·
exe **2.974**. Email: **37,6%** đến từ ngoài, **21,4%** có đính kèm.

---

## §4 — Nhóm 2: first-seen (13 cột)

**Ba họ**, không phải một. v2 chỉ có "toàn đời"; nhưng doanh nghiệp thật quan tâm *"lâu rồi không thấy"*
hơn *"chưa từng thấy trong đời"*.

| Họ | Cột |
|---|---|
| **Toàn đời** | `n_domain_moi` · `n_pc_moi` · `n_nguoi_nhan_moi` · `co_domain_moi` · `co_pc_moi` |
| **Cửa sổ 60 ngày** | `n_domain_vang_60` · `n_pc_vang_60` · `n_nguoi_nhan_vang_60` — *xuất hiện lại sau ≥60 ngày làm việc vắng bóng* |
| **Khoảng cách** | `ngay_ke_tu_lan_cuoi_domain` · `..._pc` · `..._nguoi_nhan` (trung vị trong ngày) |
| **Giờ giấc** | `som_hon_p05_60ngay` · `muon_hon_p95_60ngay` |

Bỏ `som_hon_moi_thoi_dai` / `muon_hon_moi_thoi_dai` khỏi mô hình chính; giữ cho ablation.

**Kênh này rẻ và hiếm đúng lúc cần:** 28,4M dòng http chỉ có **475** tên miền phân biệt (**9.043.275** cặp
`(user, ngày, domain)`). `n_pc_moi` hiếm vì lý do khác: **68,0%** user chỉ đăng nhập **đúng một máy** suốt
500 ngày, nhưng có user logon tới **720** máy (ITAdmin) → bắt buộc chuẩn hoá qua `role` (§6).

### Burn-in 60 ngày làm việc — và vì sao không có cờ

| Dải tenure | Số ngày | Domain mới/ngày | % ngày có domain mới | **% ngày dương** |
|---|---:|---:|---:|---:|
| 1–30 | 29.988 | **3,13** | **69,2%** | **0,000%** |
| 31–60 | 29.689 | 0,51 | 34,0% | **0,000%** |
| 61–120 | 58.720 | 0,26 | 19,7% | 0,031% |
| >120 | 212.055 | **0,11** | **8,8%** | **0,447%** |

1. **Tín hiệu:** ở 30 ngày đầu "có cái mới" là chuyện thường (69,2%), không phải bất thường.
2. ⚠️ **Rò rỉ:** hai dải đầu có **0,000%** ngày dương → cờ `dang_khoi_dong` nói thẳng *"những ngày này chắc
   chắn âm"*.

**Vì sao 60 chứ không 120:** burn-in 60 bỏ **59.677** ô (**18,1%**) và mất **0** ngày dương; burn-in 120 bỏ
**35,8%** ô và **mất 18** ngày dương (k → **948**).

**Kiểm trực tiếp, không suy luận:** tenure của ngày dương có min **111**, p05 **128**, trung vị **197**,
max **334**; **18** ngày dương nằm ở dải 111–119. *(v1 viết "111 ⇒ nằm sâu vùng >120" — sai, vì 111 < 120.)*

### 4.1 — ⚠️ Bốn tham số lịch sử, bốn việc khác nhau — **không được gộp**

Đến v6 chỉ có **một** hằng số tên `burn_in = 60` bị dùng cho ít nhất hai vai. Điều đó lộ ra khi mốc đánh giá
phải lùi về 90 (§13.4.10): nếu vẫn là một biến thì việc lùi mốc sẽ **âm thầm** kéo dài luôn vùng neo, tức
đổi định nghĩa `rz_neo_*` và `troi_dat_*` — trong khi **không có lý do lý thuyết nào** bắt vùng neo phải dài
thêm chỉ vì thời điểm bắt đầu chấm điểm lùi về sau.

| Tham số | Câu hỏi nó trả lời | Giá trị | Dùng ở |
|---|---|---:|---|
| `burn_in_danh_gia` | *"từ ngày nào một dòng đủ lịch sử để **được chấm điểm**?"* | **90** | §0 risk set |
| `so_ngay_neo` | *"đoạn hành vi đầu nào làm **chân dung tham chiếu cố định**?"* | **60** | §5.2 |
| `cua_so_truot` | *"baseline trượt nhìn lại **bao nhiêu ngày**?"* | **60** | §5.1, §7.2 |
| `max_ngay_xu_huong` | *"cửa sổ xu hướng **dài nhất** là bao nhiêu?"* | **30** | §7.2 |

Ràng buộc giữa chúng là một **bất biến cấu trúc**, được `assert` trong `panel.risk_set()` chứ không phải một
quy ước ghi trong tài liệu:

```
burn_in_danh_gia  >=  so_ngay_neo  +  max_ngay_xu_huong
       90         >=      60       +         30
```

Vi phạm bất biến này ⇒ tồn tại ô **phải điền giá trị** ⇒ giá trị điền tái dựng lại dải tenure đó ⇒ cờ
`dang_khoi_dong` quay lại dưới dạng khác (§13.4.10). Đây là lý do bất biến nằm trong code, không nằm trong
văn bản.

⚠️ **Burn-in 60 của họ first-seen ở bảng trên là thứ thứ năm và độc lập với cả bốn** — nó là ngưỡng
*"vắng bóng bao lâu thì tính là xuất hiện lại"* (`n_*_vang_60`), không phải một mốc lọc dòng.

---

## §5 — Nhóm 3: lệch so với chính mình (37 cột)

### 5.1 — Hai chế độ theo tản mát đo được

Robust scaling **cũng là một phép chia**. Tỉ lệ ô có `IQR = 0` trên cửa sổ trượt 60 ngày làm việc:

| Đặc trưng | % IQR = 0 (cá nhân) | Chế độ |
|---|---:|---|
| `n_http` | **99,7%** | 🅑 |
| `n_email` | **95,0%** | 🅑 |
| `n_logon_logon` · `n_logon_logoff` | 88,6% · 86,4% | 🅑 |
| `n_file` · `n_device_connect` · `n_device_disconnect` | 80,0% · 78,4% · 78,3% | 🅑 |
| `n_attachments` | 26,5% | 🅐/🅑 theo từng ô |
| `n_email_external` · `n_domain` · `email_bytes` | 0,1% · 0,0% · 0,0% | 🅐 |

**7/11** đặc trưng có IQR = 0 ở hơn nửa số ô. Chia cho `ε` biến một đơn vị lệch thành điểm cực lớn — tức
**biến tính tất định của simulator thành tín hiệu hoàn hảo**.

Khớp với phép đo toàn cục ở bước 4: tỉ lệ người lành **hằng số tuyệt đối** là **79,0%** (`n_device_connect`),
**79,0%** (`n_file`), **65,5%** (`n_logon_logoff`).

> ⚠️ **Bảng trên đo trên CẢ 1.000 user — kể cả 40% của locked test. Đã đo lại chỉ trên dev.**
> *(vòng soát rò rỉ 2026-08-06)*
>
> Đây **cùng loại** với lỗ hổng mà `g3_personal._eps` đã gọi tên và sửa ở P6 (*"eps fit trên cả 40% user
> của test — đúng điều §12 cấm"*). `iqr_zero` thì chưa được lọc, và nó là **căn cứ chia 🅐/🅑** — một phân
> hoạch được **hardcode** trong `g3_personal.py`. Nên câu hỏi đúng không phải *"giá trị có đổi không"* mà là
> ***"phân hoạch có đổi không"***.
>
> Đo lại trên **600 user dev** (`iqr_zero_dev` trong `feature_design.json`):
>
> | | toàn bộ | chỉ dev | lệch |
> |---|---:|---:|---:|
> | `n_http` | 99,73% | **99,73%** | −0,00 |
> | `n_logon_logoff` *(lệch nhiều nhất)* | 86,40% | **85,21%** | **−1,19** |
> | `n_device_disconnect` *(gần ngưỡng nhất, phía 🅑)* | 78,28% | **78,08%** | −0,20 |
> | `n_attachments` *(gần ngưỡng nhất, phía 🅐)* | 26,48% | **26,61%** | +0,14 |
>
> ★ **Phân hoạch không đổi: vẫn đúng 7 cột 🅑 / 4 cột 🅐**, và khoảng trống quanh ngưỡng 0,5 trên dev là
> **51,46 điểm** (26,61% ↔ 78,08%) — lệch lớn nhất giữa hai cách đo chỉ **1,19 điểm**, tức nhỏ hơn khoảng
> trống **43 lần**. Kết luận đúng mực: **vi phạm nguyên tắc, không vi phạm kết quả**. Bảng gốc giữ nguyên
> (nó là số đã trích khắp tài liệu); `iqr_zero_dev` là bằng chứng đi kèm, và từ nay hai giá trị được ghi
> **cùng lúc** trong một lượt chạy `probe_feature_design.py`.

**🅐 có tản mát thật** (**4** đặc trưng khi dựng thật — `n_attachments` ở 26,5% được xếp 🅐 chứ không tách
theo từng ô, xem §13.4.1): `rz = (x − median) / (IQR + ε_x)`, `ε_x` riêng từng đặc trưng
(phân vị 1% của IQR khác 0 của chính nó), winsorize `[−10, 10]`, cờ `scale_zero_x` khi IQR = 0 → `rz = 0`.

**🅑 hằng số** (7 đặc trưng): **không chuẩn hoá**, dùng bộ ba không cần chia —

```
lich su n_http: 143, 143, ..., 143      hom nay: 150
  chua_tung_thay_gia_tri = True     lech_so_voi_mode = +7     phan_vi_lich_su = 1,00
```

#### ⚠️ 5.1b — `phan_vi` phải là **thứ hạng giữa**, không phải `(lịch sử ≤ hôm nay).mean()`

Định nghĩa ngây thơ `(W ≤ x).mean()` **hỏng đúng ở chỗ chế độ 🅑 tồn tại để xử lý**. Với kênh hằng số và
hôm nay đúng bằng hằng số đó, mọi giá trị trong cửa sổ đều `≤` hôm nay → `phan_vi = 1,00`, tức **kịch trần**,
**mỗi ngày**. Người càng nhàm chán càng bị chấm điểm cao — ngược hoàn toàn.

Đo được trên bản đầu tiên (P5, trước khi sửa): `phan_vi_n_http` bằng 1,00 ở **99,2%** số ô; và
`n_events_chuan` của nhóm 5 — vốn là tổng 7 phân vị — nằm trên **6,5/7** ở **66,4%** số ô.

```
phan_vi = [ (W < x).mean() + (W ≤ x).mean() ] / 2
```

Kênh hằng số giờ cho đúng **0,50** — trung tính, nghĩa là *hôm nay không nói lên điều gì*. Đây cũng chính là
quy ước `rank(method="average")` mà **nhóm 4 đã dùng từ đầu**; bản cũ khiến nhóm 3 và nhóm 5 lệch quy ước so
với nhóm 4 mà không ai để ý.

### 5.2 — ⚠️ Hai baseline, vì cửa sổ trượt bị kb2 làm bẩn

Cuộc tấn công kb2 kéo dài 45–59 ngày, mà cửa sổ baseline chỉ 60 ngày. Đo trực tiếp — số ngày tấn công **nằm
trong chính cửa sổ baseline** của một ngày dương:

| Kịch bản | Trung bình | Trung vị | Max | % ngày dương bị nhiễm ≥10 ngày |
|---|---:|---:|---:|---:|
| kb1 | 1,1 / 60 | 1 | 4 | **0,0%** |
| **kb2** | **13,9 / 60** | 14 | **34** | **65,2%** |
| kb3 | 0,5 / 60 | 0 | 1 | **0,0%** |

**kb2 chiếm 89,1% ô dương** — tức ở kịch bản chi phối metric, baseline cá nhân **học chính cuộc tấn công
thành "bình thường"** rồi che mất nó.

→ Tính **cả hai** baseline, báo cáo cả hai + ablation:

| Baseline | Cửa sổ | Tính chất |
|---|---|---|
| `rz_truot_*` | `[t−60, t−1]` ngày làm việc | thích nghi với trôi dạt hợp lệ, **bị kb2 làm bẩn** |
| **`rz_neo_*`** | **tenure 1–60** (vùng burn-in) | **sạch trong CERT** — ngày dương sớm nhất ở tenure **111**, nên vùng này không chứa tấn công. ⚠️ Nhưng đó là **sự thật ta biết nhờ nhãn**, không phải điều SOC thật biết được. Và nó **cũ dần**, không theo kịp trôi dạt hợp lệ |

> Điều này biến **59.677 ô bị loại khỏi đánh giá** thành **vùng tham chiếu**: không chấm điểm được nhưng
> học được. Chênh lệch `rz_truot − rz_neo` tự nó là một đặc trưng (trôi dạt dài hạn).

> ⚠️ **Đừng mặc định `rz_neo` tốt hơn.** Ngoài đời, insider có thể đã xấu từ ngày đầu, nhân viên đổi dự án /
> đổi lịch làm, và baseline 60 ngày đầu có thể quá cũ nên sinh FP liên tục. **Nếu `rz_neo` thắng lớn, đó có
> thể là dấu hiệu persona của CERT bị đóng băng, chứ không phải phương pháp UEBA vượt trội.** Phát biểu đúng:
> `rz_neo` là **phép thử độ bền chống ô nhiễm baseline trong CERT**, không phải baseline sạch mà SOC thật có.

---

## §6 — Nhóm 4: lệch so với nhóm đồng cấp (19 cột)

### 6.1 — Leave-one-out bắt buộc

```
pz_x(u,t) = f( x_{u,t} ; { x_{v,t} : role(v)=role(u), v ≠ u } )
```

42 role có kích thước min **1**, p25 **3**, **trung vị 7**, p75 **26**, max **180**. Với role 7 người, user
chiếm ~14% baseline dùng để chấm chính mình.

### 6.2 — ⚠️ Nhóm đồng cấp dính **đúng** bệnh của nhóm 3

v2 sửa IQR = 0 cho baseline cá nhân nhưng **quên peer baseline**. Đo `IQR = 0` của `(role, ngày)`, chỉ xét
nhóm ≥ 5 người:

| Đặc trưng | IQR = 0 cá nhân | **IQR = 0 peer** |
|---|---:|---:|
| `n_http` | 99,7% | **98,7%** |
| `n_logon_logoff` | 86,4% | **95,8%** |
| `n_file` | 80,0% | **94,0%** |
| `n_email` | 95,0% | **92,0%** |
| `n_device_disconnect` · `n_device_connect` | 78,3% · 78,4% | **91,0% · 91,0%** |
| `n_logon_logon` | 88,6% | 28,8% |
| `n_attachments` | 26,5% | 15,9% |
| `n_email_external` · `n_domain` · `email_bytes` | 0,1% · 0,0% · 0,0% | 0,1% · 0,0% · 0,0% |

**6/11** đặc trưng có `IQR_peer = 0` ở >50% ô. `min_peer_size` chỉ giải quyết *ít người*, **không** giải
quyết *nhiều người nhưng giống hệt nhau* — đó chính là hệ quả của eta² tới **0,999**.

→ Áp **cùng hai chế độ như §5.1**: peer có tản mát → `pz` robust; peer `IQR = 0` → cờ `khac_mode_peer`,
lệch thô có cap, và **thứ hạng thực nghiệm** trong nhóm.

### 6.3 — Nhóm nhỏ: shrinkage định nghĩa đầy đủ

Không trộn `median`/`IQR` rời rạc. **Trộn phân phối thực nghiệm** rồi lấy thứ hạng:

```
F_hon_hop = w · F_role_LOO + (1 − w) · F_dan_so     voi  w = n / (n + m₀)
diem      = phan vi cua x_{u,t} trong F_hon_hop
```

| Số người cùng role (trừ chính mình) | Xử lý |
|---|---|
| ≥ `min_peer_size` | `w ≈ 1` — thuần `role` |
| 1 – 4 | shrinkage như trên |
| 0 | `w = 0` — dân số cùng ngày, cờ `nhom_qua_nho` |

`min_peer_size` và `m₀` là **siêu tham số**, chọn trên **development** (R2/R3), báo cáo ablation ở
`min_peer_size` ∈ {2, 5, 10}. Độ phủ: role <5 người có **13** nhóm / **26** user (**2,6%**); role <10 có
**23** nhóm / **89** user (**8,9%**).

### 6.4 — So sánh trong cùng ngày `t`

Khử hiệu ứng mùa vụ/ngày lễ. Hợp lệ vì chấm điểm cuối ngày — **phải nêu rõ giả định** khi báo cáo.

---

## §7 — Nhóm 5: đồng hiện đa kênh (16 cột)

### 7.1 — ⚠️ Phải chuẩn hoá từng kênh trước khi gộp

`n_events` thô **không dùng được**: **86,8%** là HTTP.

| Kênh | Tỉ trọng `n_events` |
|---|---:|
| `n_http` | **86,8%** |
| `n_email` | 8,0% |
| `n_logon_logon` · `n_file` | 1,4% · 1,4% |
| `n_logon_logoff` | 1,2% |
| `n_device_connect` · `n_device_disconnect` | 0,6% · 0,6% |

EWMA/slope trên `n_events` thô sẽ chỉ là EWMA/slope của HTTP. → Định nghĩa
`n_events_chuan = Σ_kênh (phân vị của kênh đó trong lịch sử cá nhân)`, mỗi kênh đóng góp ngang nhau.

#### ⚠️ 7.1b — "mỗi **kênh** một đơn vị" **không phải** "mỗi **nguồn** một đơn vị"

7 kênh chỉ đến từ **5 nguồn sự kiện**, và hai kênh device gần trùng nhau (`n_device_connect` ↔
`n_device_disconnect`, Spearman **0,9983** ở tầng gốc, **0,9729** ở tầng `phan_vi_` — §13.4.6). Nên nguồn
device thực chất chiếm **2/7 = 28,6%** trọng số của `n_events_chuan` trong khi chỉ là một kênh. Nguồn logon
cũng có 2 kênh nhưng **không** trùng (`phan_vi_n_logon_logon` ↔ `phan_vi_n_logon_logoff` chỉ **0,4488**), nên
đây là ngoại lệ của riêng device.

Đo trên development (`k = 581`): bản 7 kênh cho **10,24%**, bản 6 kênh (gộp device làm một) cho **9,49%** —
hai bản tương quan **0,9642**. Tức **bản "đúng nguyên tắc" lại tệ hơn 0,75 điểm**, nhiều khả năng vì kb1 và
kb3 sống ở kênh USB nên trọng số dư cho device tình cờ có lợi.

> **Quyết định: giữ bản 7 kênh**, vì định nghĩa hiện tại có một bất biến đã được test khoá
> (`n_events_chuan_truot` **bằng đúng** tổng `phan_vi_*` của nhóm 3) — bất biến đó giữ nhóm 3 và nhóm 5
> không trôi khỏi nhau, đáng giá hơn 0,75 điểm. Nhưng **không được để §7.1 tiếp tục tuyên bố "không kênh nào
> át kênh nào" mà không có ngoại lệ này**, và bản 5 nguồn đi vào **ablation ở bước 8**.

### 7.2 — Các cột (16, đã dựng ở P5)

7 kênh gộp thành `n_events` **đúng bằng** 7 kênh thoái hoá của chế độ 🅑 — nên chốt 1 dưới đây không phải
trường hợp hiếm mà là trường hợp **phổ biến**.

| Cột | Định nghĩa |
|---|---|
| `n_kenh_hoat_dong` | số nguồn trong 5 nguồn có hoạt động hôm nay (0–5) |
| `n_cap_kenh_cung_bat_thuong` | `C(m,2)` với `m` = số kênh **vượt hẳn** (`>`, không phải `≥`) phân vị 95% cá nhân |
| `n_events_chuan_truot` · `n_events_chuan_neo` | Σ phân vị 7 kênh, mỗi baseline một bản — miền `[0, 7]`, trung tính 3,5 |
| `ewma_truot_{7,14,30}` · `ewma_neo_{7,14,30}` | trung bình mũ của `n_events_chuan_*`, **chỉ dùng ngày `< t`** |
| `slope_truot_{7,30}` · `slope_neo_{7,30}` | độ dốc hồi quy của `n_events_chuan_*`, **chỉ dùng ngày `< t`** |
| `so_ngay_lien_tiep_tang_truot` · `..._neo` | chuỗi ngày `n_events_chuan_*` tăng liên tiếp (**có** tính hôm nay) |

**Ba chốt kỹ thuật:**

1. **`>` chứ không `≥`.** Với kênh hằng số, P95 bằng đúng giá trị cố định — dùng `≥` thì mọi ngày bình
   thường đều thành "bất thường". Đo được: `>` cho trung bình **0,038** kênh/ngày vượt ngưỡng và **97,4%**
   số ngày không kênh nào; `≥` cho **5,844** kênh/ngày và chỉ **0,1%** số ngày im lặng — **báo động gấp
   152,4 lần**.
2. **Kênh có `IQR = 0`** đóng góp qua cờ `chua_tung_thay_gia_tri` (§5.1 🅑), không qua phân vị. Và phân vị
   dùng ở đây là **thứ hạng giữa** theo §5.1b — nếu không, kênh hằng số kịch trần 1,00 và `n_events_chuan`
   đo được nằm trên 6,5/7 ở **66,4%** số ô.
3. **EWMA/slope dùng cả hai baseline** như §5.2 — bản trượt và bản neo — vì kb2 làm bẩn xu hướng y hệt.
   → **mọi cột xu hướng có đủ hai bản.** Hai cột cùng ngày (`n_kenh_hoat_dong`,
   `n_cap_kenh_cung_bat_thuong`) chỉ có bản trượt: chúng mô tả *hôm nay* chứ không phải xu hướng, và ở đó
   nhiễm baseline chỉ làm chúng **khó** kích hoạt hơn — lệch về phía bỏ sót, không về phía báo giả.

### 7.3 — Kiểm chứng ở P5

**Chuẩn hoá từng kênh có hiệu lực.** Tương quan Spearman giữa từng kênh và đại lượng gộp, trên **241.331** ô:

| Kênh | Tỉ trọng `n_events` | `r` với `n_events` thô | `r` với `n_events_chuan_truot` |
|---|---:|---:|---:|
| `n_http` | 86,8% | **0,974** | 0,161 |
| `n_email` | 8,0% | **0,955** | 0,233 |
| `n_logon_logon` | 1,4% | 0,229 | 0,208 |
| `n_file` | 1,4% | 0,190 | 0,207 |
| `n_logon_logoff` | 1,2% | 0,163 | 0,223 |
| `n_device_connect` | 0,6% | 0,209 | 0,189 |
| `n_device_disconnect` | 0,6% | 0,209 | 0,190 |

Bản thô tách làm hai cụm rõ rệt (0,955–0,974 với hai kênh lớn, dưới 0,23 với năm kênh nhỏ); bản chuẩn hoá
nằm gọn trong dải **0,161–0,233**, và HTTP còn là kênh **yếu nhất**.

**Chốt 3 có bằng chứng số.** Hiệu `n_events_chuan_neo − n_events_chuan_truot` trên risk set:

| Nhóm ô | n | Hiệu trung bình |
|---|---:|---:|
| kb1 | 85 | +0,091 |
| **kb2** | **861** | **+0,191** |
| kb3 | 20 | +0,128 |
| ngày âm | 269.809 | +0,009 |

Bản neo giữ được tín hiệu mà bản trượt đánh mất, và **kb2 — kịch bản làm bẩn baseline nặng nhất — chính là
nơi hiệu lớn nhất**, gấp **21×** so với ngày âm. Cổng R2 xác nhận từ phía khác: `ewma_neo_14` đạt 28,40%
còn `ewma_truot_14` chỉ 19,79%.

### 7.4 — Ranh giới: cấm template khớp kịch bản trong nhánh chính

*"Đăng nhập máy cấp trên → cắm USB → gửi email hàng loạt"* chính là mô tả **kịch bản 3** trong
`answers/scenarios.txt`.

> **Thiết kế đặc trưng theo hình dạng kịch bản đã biết là đọc đáp án ở tầng trừu tượng cao hơn** — đúng lỗi
> mà R1 sinh ra để chặn, chỉ khác là ở tầng tổ hợp thay vì tầng chuỗi ký tự.

Nhóm 5 chỉ nhận đại lượng **không biết gì về kịch bản**. Tổ hợp theo kiến thức threat đi vào **nhánh riêng** — §8.

---

## §8 — Nhóm 6: nhánh threat-informed **thăm dò** (~5 cột, báo cáo tách)

> ⚠️ **Không thể gọi nhánh này là "không nhiễm".** Nhóm thực hiện **đã đọc `scenarios.txt`** và biết kb1–kb3;
> viết `THREAT-FEATURES.md` "trước khi chạy" không xoá được kiến thức đó. Cách gọi trung thực:
> **nhánh thăm dò theo tri thức an ninh (exploratory)**, **không phải** kết quả xác nhận (confirmatory).
> Kết quả chính thức của đề tài **chỉ là nhóm 1–5**.

Trong SOC thật, chuỗi *"ngoài giờ → USB → khối lượng file"* là **tri thức threat hợp lệ**, không phải gian
lận. Cấm tuyệt đối sẽ tự bó hẹp giá trị vận hành của đề tài. Giải pháp: **hai nhánh**.

| Nhánh | Đặc trưng | Báo cáo |
|---|---|---|
| **Chính (xác nhận)** | nhóm 1–5, tổng quát, **không dùng chuỗi/URL/kịch bản CERT** | con số chính thức — **test `@385` vs 13,17%** |
| **Threat-informed** | tổ hợp rút từ **MITRE ATT&CK / kinh nghiệm SOC** | **bảng riêng**, không trộn |

**Điều kiện bắt buộc để nhánh 2 có giá trị:**

1. Danh sách tổ hợp phải **viết ra và đóng băng** trong `docs/THREAT-FEATURES.md` **trước khi** chạy lần đầu.
2. Mỗi tổ hợp phải trích dẫn **kỹ thuật MITRE** tương ứng, không phải kịch bản CERT.
3. Không tổ hợp nào được rút ra từ `answers/` hay từ việc quan sát nhãn.
4. Báo cáo **luôn tách hai bảng** — không có con số "gộp".

---

## §8b — Độ trễ: đặc trưng nào biết được lúc nào

Peer baseline cùng ngày nghĩa là **cuối ngày hệ thống mới thấy hoạt động của đồng nghiệp rồi mới chấm**.
Hợp lệ nếu use case là **triage cuối ngày**; **không** hợp lệ nếu tuyên bố "cảnh báo ngay lúc USB vừa cắm".

| Nhóm đặc trưng | Biết được khi nào |
|---|---|
| 1 — đếm của ngày · 3 — baseline cá nhân | cuối ngày, hoặc cập nhật dần trong ngày |
| **4 — peer cùng ngày** | **cuối ngày**, sau khi có dữ liệu đồng nghiệp |
| 2 — first-seen · 5 — EWMA/slope (chỉ dùng `< t`) | **đầu ngày** |
| 5 — đồng hiện trong ngày | gần thời gian thực nếu có luồng sự kiện |

→ **Phát biểu chuẩn khi báo cáo:** *kết quả chính là **UEBA chấm theo lô cuối ngày (batch, transductive)***,
không phải phát hiện thời gian thực.

---

## §8c — Giả định contamination khi huấn luyện (chốt trước bước 6)

Các bộ phát hiện khác nhau ở **giả định về tập huấn luyện**: one-class giả định train gần như sạch;
unsupervised chỉ giả định bất thường là thiểu số.

Development có **581** ngày dương trên **144.416** ô = **0,4023%** contamination. Đủ thấp để huấn luyện
unsupervised trên toàn dev — **nhưng không được gọi đó là "clean normal training"**. kb2 kéo dài nên biểu
diễn có thể dần học tấn công thành bình thường.

> ⚠️ **Đính chính ở P7.** Đoạn trên từng ghi *"581 ngày dương trên 162.010 ô = 0,3586%"* — mẫu số của
> burn-in **60**, không được cập nhật khi vòng 6 nâng mốc lên 90. `check_doc.py` không bắt được vì nó chỉ
> kiểm một chuỗi **có mặt** trong tệp, mà `162.010` vẫn xuất hiện hợp lệ ở §11b (nhánh onset-only). Đây là
> giới hạn đã biết của công cụ: nó canh *giá trị*, không canh *vị trí*. Sau mỗi lần đổi mẫu số phải `grep`
> tay các giá trị cũ và đọc từng ngữ cảnh.

Ba biến thể bắt buộc chạy ở bước 6, **không được chọn cái tốt nhất theo locked test**:

| # | Biến thể | Vai trò |
|---|---|---|
| 1 | fit trên **toàn dev, không nhãn** | **chính** — sát vận hành nhất |
| 2 | fit sau khi loại top anomaly theo vòng lặp | sensitivity |
| 3 | fit trên **đoạn sớm nhất của risk set**, `tenure ∈ [90, 150)` | **chỉ ablation** — xem đính chính bên dưới |

> 🔴 **Biến thể ③ đã phải định nghĩa lại ở P7, và đây là hệ quả bị bỏ sót của vòng 6.**
> Bản gốc ghi *"fit trên vùng neo tenure 1–60"*. Sau khi vòng 6 nâng `burn_in_danh_gia` lên **90**, risk set
> **bắt đầu từ tenure 90** — nên `tenure < 60` chọn ra **0 dòng** và biến thể ③ trở thành **bất khả thi**.
> Không cổng nào bắt được: nó chạy trơn tru cho tới khi `LedoitWolf` ném *"Found array with 0 sample(s)"*.
> Tôi bỏ sót nó **hai lần** — khi sửa chính §8c này ở đầu P7, và khi cài `_loc_contamination`.
>
> Định nghĩa mới giữ nguyên **ý định** (*"fit trên đoạn sớm nhất của lịch sử chấm điểm được"*) và vẫn là
> định nghĩa **cấu trúc**, không nhìn nhãn:
> `tenure ∈ [burn_in_danh_gia, burn_in_danh_gia + so_ngay_neo)` = **[90, 150)** = **34.669** dòng (**24,0%** dev).
>
> ⚠️ Nhưng nó **không còn sạch tuyệt đối** như vùng neo cũ: trong đó có **126** ngày dương (ngày dương sớm
> nhất ở tenure **111**). Con số 126 là **hệ quả được báo cáo**, không phải căn cứ được chọn (R3). Khi báo
> cáo phải gọi đúng tên: ablation *"fit trên đoạn sớm"*, **không** phải *"fit trên dữ liệu sạch"*.
>
> `_loc_contamination` giờ `assert` mặt nạ có ≥ 1.000 dòng — để lớp lỗi này không thể im lặng lần nữa.

---

## §9 — Danh sách cấm tuyệt đối

| # | Cấm gì | Vì |
|---|---|---|
| **1** | Đặc trưng **phân giải tới danh tính** một tên miền / tên tệp / token cụ thể | R1 |
| **2** | `days_until_termination` và **mọi tín hiệu hiện diện LDAP** (lớp A) | 70/70 insider nghỉ việc, 70/70 tấn công kết thúc trong 30 ngày trước ngày cuối |
| **3** | **Cờ `dang_khoi_dong`** và mọi đại lượng của tuổi lịch sử (`tenure`, `so_ngay_da_lam`) | §4 — tương đương nhãn `y = 0` ở hai dải đầu |
| **4** | `psychometric` (Big Five) trong mô hình chính | đo được **8,6%** ≈ tỉ lệ nền. Giữ **chỉ** cho ablation |
| **5** | Gộp đặc trưng theo **toàn bộ 500 ngày** | baseline nhóm đồng cấp rơi xuống **4,3%**, thấp hơn ngẫu nhiên |

---

## §10 — Chống rò rỉ thời gian

| Nhóm | Dùng dữ liệu ngày nào |
|---|---|
| 1 — đếm | chính ngày `t` ✅ |
| 2 — first-seen | `< t` ✅ |
| 3 — lệch cá nhân | `[t−60, t−1]` ngày làm việc (trượt) **hoặc** tenure 1–60 (neo) ✅ |
| 4 — lệch nhóm đồng cấp | **người khác**, cùng ngày `t`, **trừ chính mình** ✅ *(nêu rõ giả định)* |
| 5 — đồng hiện | `≤ t` cho đếm, `< t` cho xu hướng ✅ |

### ⚠️ Bẫy `shift` sau grouped rolling — đã gặp thật

```python
# SAI: shift chay tren toan Series -> gia tri cuoi cua user A tran sang o dau cua user B
q = s.rolling(60).quantile(.75).shift(1)

# DUNG: shift TRONG tung user
q = s.rolling(60).quantile(.75).droplevel(0).groupby(level=0).shift(1)
```

Lỗi này đã có trong bản `probe_feature_design.py` đầu tiên và làm sai **995 ô** (≈1 mỗi ranh giới user). Nó
**không** đổi kết luận về IQR = 0, nhưng đúng loại lỗi phá vỡ mọi bảo đảm chống rò rỉ nếu lọt vào feature
builder. Đã sửa và tái đo.

### Ánh xạ `role` phải as-of

Trên r4.2 là **no-op**: **0/1.000** user đổi `role`/`team`/`department`/`functional_unit`/`supervisor` qua
**18** tháng LDAP. Vẫn phải cài **as-of join** (dùng bản LDAP gần nhất không vượt quá `t`) vì: số dòng LDAP
mỗi tháng dao động **845–1.000** — đó **chính là** tín hiệu vào/nghỉ việc; sang r5.2 hoặc dữ liệu thật role
có thể đổi; và lấy snapshot mới nhất là dùng **thông tin tương lai**. → Kèm `assert` no-op trên r4.2.

### Phép kiểm bắt buộc

Xáo trộn toàn bộ dữ liệu sau `t` **không được làm đổi** một giá trị đặc trưng nào của ngày `t` (trừ nhóm 4).

---

## §11 — Cold-start là use case riêng

Loại burn-in làm benchmark sạch, nhưng thu hẹp câu hỏi. Triển khai thật vẫn cần đường dự phòng:

| Giai đoạn | Baseline dùng được | Báo cáo |
|---|---|---|
| Tenure 0–60 ngày làm việc | **chỉ** `role` / dân số (nhóm 4) — chưa có baseline cá nhân | **bảng riêng**, không gộp |
| Tenure > 60 | thêm nhóm 2, 3, 5 | con số chính thức, mốc theo tập đang đo |

Trên CERT không đo được recall cold-start (0 ngày dương trong vùng đó), nên chỉ báo cáo **FP/ngày** của
nhánh cold-start — tức nó tốn bao nhiêu công analyst mà không bắt được gì. Đây là số liệu thật sự có ích
cho vận hành.

---

## §11b — Nhánh **onset-only**: đặc tả đăng ký trước, chạy ở P10

> **🔒 ĐÓNG BĂNG 2026-08-05, TRƯỚC KHI CHẠY.** Mọi con số dưới đây sinh từ
> `features/feature_summary.json` → `nhanh_onset`, do `features/feature_summary.py` tính. Chúng là hàm của
> **panel + split + mốc 60** — không hàm nào cần tới điểm của một mô hình. Đó là điều kiện để một bản đăng
> ký trước có nghĩa: nếu mẫu số còn chọn được **sau** khi nhìn kết quả thì nó không đăng ký gì cả.

### Vì sao nhánh này tồn tại

Mốc đánh giá **90** không phải một hằng số tự nhiên — nó là **hệ quả** của `so_ngay_neo 60 + max_ngay_xu_hướng 30`
(§13.4.10). Ràng buộc đó do **chính 10 cột xu hướng** đặt ra. Bỏ 10 cột ấy đi thì ràng buộc biến mất và mốc
lùi được về **60**.

Điều đó đáng thử vì §13.4.8 đo được một sự thật khó chịu: **cả 10 cột `ewma_*`/`slope_*` bắt được 0/42 ngày
khởi phát**. Chúng là thứ ép ta trả giá 90 ngày, và chúng là thứ **không** trả lời câu hỏi vận hành quan
trọng nhất. Nhánh này hỏi thẳng: *bỏ chúng đi, đổi lấy 29.444 ô đánh giá sớm hơn, thì có bắt được ngày khởi
phát tốt hơn không?*

### Đặc tả đóng băng

| Điều | Chốt |
|---|---|
| Mốc đánh giá | `burn_in_danh_gia = 60` (nhánh chính giữ **90**) |
| `so_ngay_neo` | **60**, không đổi — vùng neo là tenure 1–60, y như nhánh chính |
| Cột bị bỏ | **10** cột: `ewma_{truot,neo}_{7,14,30}` · `slope_{truot,neo}_{7,30}` → store còn **99** cột |
| Bất biến lịch sử | sau khi bỏ, `max_ngay_xu_huong = 0` nên `60 >= 60 + 0` vẫn đúng — **không** được nới bất biến, phải làm nó thoả |
| Tiền xử lý | **fit lại từ đầu** trên dev **của nhánh này**; cấm dùng `features/tien_xu_ly.json` của nhánh chính |
| Mẫu số | bảng dưới — **không** dùng 241.331 / 144.416 / 96.915 ở bất kỳ đâu trong nhánh này |
| Metric chính | `precision@k'` **khởi phát** và **TTFA** theo kịch bản; `precision@k` chỉ là số phụ |
| Báo cáo | **bảng riêng**, cạnh nhánh chính. **Cấm** gộp điểm, cấm ensemble chéo hai nhánh |
| Chạy khi nào | **P10**, cùng đợt ablation. Không chạy sớm hơn |

### Mẫu số của nhánh này

| | Toàn bộ | Development | Locked test |
|---|---:|---:|---:|
| Ô đánh giá | **270.775** | **162.010** | **108.765** |
| Chênh so với nhánh chính | **+29.444** | **+17.594** | **+11.850** |
| `k` (ngày dương) | **966** | **581** | **385** |
| Nền | **0,3568%** | **0,3586%** | **0,3540%** |
| Trần rò rỉ persona | **8,59%** | **7,76%** | **10,23%** |
| `k'` khởi phát | **70** | **42** | **28** |
| Nền khởi phát | **0,0259%** | **0,0259%** | **0,0257%** |

⚠️ **`k` không đổi ở cả ba tập** — 29.444 ô thêm vào là **âm hoàn toàn**. Nhánh này vì thế **không** dễ hơn:
nó có cùng số ngày dương trên một mẫu số lớn hơn, nên nền **thấp hơn** và trần persona cũng **thấp hơn**
(8,59% so với 10,56%). So `precision@k` giữa hai nhánh là **so hai thước khác nhau** — đó là lý do dòng
"cấm gộp điểm" ở trên là bắt buộc chứ không phải cẩn thận thừa.

### Kết luận nào được rút ra, và kết luận nào không

Khai báo trước để khỏi diễn giải theo kết quả:

| Nếu | Kết luận được phép |
|---|---|
| `p@k'` khởi phát **cao hơn** nhánh chính | ✅ *"Các cột xu hướng đắt hơn giá trị của chúng cho bài toán định vị ngày khởi phát"* — một kết quả về **thiết kế đặc trưng** |
| `p@k'` khởi phát **thấp hơn hoặc bằng** | ✅ *"10 cột xu hướng đóng góp gián tiếp dù tự chúng bắt 0/42"* — đóng câu hỏi lại |
| `precision@k` thường **cao hơn** | ❌ **không kết luận gì** — mẫu số và trần khác nhau |

**Không** dùng nhánh này để chọn nhánh chính. Nhánh chính **đã** chốt ở mốc 90 vì lý do cấu trúc; kết quả
onset-only là **bằng chứng cho một ablation**, không phải một cuộc thi giữa hai bản.

---

## §12 — Hợp đồng tiền xử lý (bắt buộc chốt trước bước 6)

IF ít nhạy với thang đo, nhưng **LOF, One-Class SVM và VAE rất nhạy**. Không chốt trước thì so sánh 4 thuật
toán sẽ phản ánh khác biệt **tiền xử lý** nhiều hơn khác biệt **thuật toán**.

> **Đã cài ở P6:** `ueba/preprocess.py`, tham số đóng băng ở `features/tien_xu_ly.json`,
> bất biến khoá bằng `tests/test_p6_tien_xu_ly.py`. **Năm bước, đúng thứ tự này** —
> ⓪ loại metadata → ① loại cột chết → ② `log1p` → ③ điền trung tính → ④ `RobustScaler` + winsorize → ⑤ loại dư thừa.
> Thứ tự không tuỳ ý: cột hằng số phải biến mất **trước** khi scaler chạm vào nó.

| Bước | Quy tắc |
|---|---|
| **Fit ở đâu** | mọi `transform` (scaler, phân vị, log) **chỉ fit trên development**; áp lên test bằng tham số đã đóng băng. `TienXuLy.fit` **`assert` fail** nếu đưa tập khác dev vào |
| **⓪ Metadata** | loại **6** cột metadata theo *provenance* (§13.4.3), trước mọi phép đo |
| **① Cột chết** | loại cột **hằng số** và cột độ phủ < 0,1% **trước khi** scale — còn **1** cột sau bước ⓪ |
| **② Đuôi nặng** | `log1p` cho mọi đếm và `email_bytes` — **31** cột. ⚠️ **Gồm cả `ngay_ke_tu_lan_cuoi_*`**: chúng LÀ đếm (số ngày) và đuôi rất nặng (trung vị 1–2, max **312**) |
| **③ Giá trị thiếu** | **MỘT loại duy nhất**: `khong_co_su_kien` — giờ giấc **và** khoảng cách đều điền **trung vị dev**. Loại "chưa đủ lịch sử" đã bị **loại trừ bằng bất biến cấu trúc**, không phải bằng cờ (§13.4.10) |
| **④ Thang đo chung** | **cùng một** `RobustScaler` fit trên dev, **rồi winsorize về `[−10, 10]`**. ⚠️ RobustScaler **không cắt outlier** — §5.1 đã winsorize `rz` về đúng biên này vì cùng một lý do |
| **④ Cờ nhị phân** | giữ nguyên 0/1, **không** scale — không trộn thang với `email_bytes` |
| **④ Đặc trưng thứ hạng** | đã nằm trong `[0,1]`, không scale lại — **35** cột không scale |
| **⑤ Tương quan** | Spearman ≥ 0,95 → giữ một, chọn trên **development**, ghi `cap_bi_loai` — **15** cột bị loại |

**Kết quả: 109 cột → 6 metadata → 1 chết → 15 dư thừa → 87 cột + 1 cờ = 88 cột vào mô hình.**

Chi tiết: **31** cột `log1p` · **35** cột không scale (thứ hạng `[0,1]` + cờ nhị phân) · **15** cột bị loại
vì dư thừa. Bước ⓪ **mới ở v7** — loại 6 cột **metadata** theo *provenance* (4 `scale_zero_*`,
`nhom_qua_nho`, `trong_so_shrinkage`): chúng mô tả **cấu trúc tổ chức và trạng thái phép tính**, không mô tả
hành vi user-ngày, và thông tin kích thước role **đã** được dùng bên trong shrinkage của `pz_*` rồi. Bằng
chứng hỗ trợ (không dùng nhãn): η² theo user **0,83–0,92** và số giá trị phân biệt mỗi user chỉ **1,10–1,12**
— tức gần như hằng số theo user. Thêm lại **cả cụm** trong một ablation ở P10.

⚠️ **Thứ tự ưu tiên khi loại dư thừa phải khai báo trước và không được dùng nhãn** (§2 R2). Bốn tiêu chí,
theo thứ tự: (1) **nhóm nhỏ hơn thắng** — g1 gần dữ liệu thô nhất, dễ giải thích nhất; (2) bản **`_truot`
thắng bản `_neo`** — ngược trực giác, nhưng §5.2 đã cảnh báo neo sạch là *sự thật ta biết nhờ nhãn*, nên khi
hai bản gần trùng thì bản dùng được ngoài đời phải sống sót; (3) độ phủ cao hơn; (4) tên ngắn hơn → alphabet,
chỉ để kết quả tất định.

Hai bẫy đã mắc và đã sửa trong lúc cài, đều đáng ghi lại vì cùng một dạng *"quy tắc đúng, thực thi sai"*:

- **Duyệt theo cặp thay vì theo ưu tiên.** Sắp cặp theo `|r|` rồi bỏ bên thua khiến một cột **vừa được giữ**
  ở cặp này lại **bị bỏ** ở cặp sau — đo được: cả `n_device_connect` lẫn `n_device_disconnect` cùng biến
  mất, kênh device sạch bóng khỏi ma trận. Bản đúng duyệt cột theo thứ tự ưu tiên và chỉ bỏ cột nào trùng
  với một cột **đã giữ**. (Cũng **không** dùng bao đóng liên thông: chuỗi `n_http ~ n_email ~ email_bytes`
  sẽ nuốt cả kênh email dù `n_http` và `email_bytes` không hề gần nhau.)
- **Đoán "gốc hay dẫn xuất" theo tiền tố tên.** `n_kenh_hoat_dong` không có tiền tố nào nên trông như cột
  gốc, và nó thắng **cả hai** cột device của nhóm 1 nhờ độ phủ 100%. Phải xét theo **nhóm** trong manifest.

---

## §13 — Metric và kế hoạch kiểm chứng

### 13.1 — Bốn tầng metric, không chỉ mức ngày

Chấm theo từng ngày **ưu ái kb2** (56 ngày) và trừng phạt kb3 (2 ngày). Phải báo cáo cả bốn:

| Tầng | Chỉ số | Trả lời câu gì |
|---|---|---|
| **Ngày** | `precision@k` của **chính tập đang đo**, FP/ngày | chỉ số chính — dev `@581` vs **9,33%**; **test `@385` vs 13,17%**. Không dùng `@966`/**10,56%** cho hai tập này |
| **Sự cố** | **incident recall** — mỗi insider có bị bắt **ít nhất một lần** không | *"có phát hiện được vụ này không"* — câu analyst thực sự hỏi |
| **Thời gian** | **time-to-first-alert** từ ngày độc hại đầu tiên | phát hiện sớm hay sau khi đã mất dữ liệu |
| **Tải vận hành** | alert/user/tuần · FP/ngày ở ngưỡng | đề bài yêu cầu "FP thấp nhất có thể" |

Thêm **macro recall theo kịch bản** — ba kb trọng số ngang nhau, để kb2 (89,1% ô dương) không nuốt hết.

### 13.2 — `feature_audit.ipynb` sinh `feature_summary.json`

| Chỉ số | Phát hiện |
|---|---|
| Độ phủ (% ô khác 0) | đặc trưng chết |
| % ô `IQR = 0` cá nhân **và** peer | lặp lại §5/§6 ở tầng đặc trưng |
| Tương quan Spearman | dư thừa |
| **`precision@581` hai hướng, chỉ trên development, ngưỡng 9,33%** | **cổng R2** |
| Số ô đồng hạng ở biên top-k | hiện vật phá hoà |
| Phân vị cực trị sau winsorize | rò rỉ qua giá trị vô cùng |

### 13.3 — Tiêu chí "xong" của bước 5

1. ✅ Feature store khớp **464.687** dòng; risk set lọc ra đúng **241.331** ô.
2. ✅ Không đặc trưng nào vi phạm R1 hay §9 — manifest là allowlist, `assert` fail chứ không cảnh báo.
3. ✅ Mọi đặc trưng qua **R2 hai hướng trên development**; **19** cột bị gắn cờ có mục audit ở §2, trả lời câu
   1–3 của **5 câu hỏi**; câu 4–5 phải đợi locked test (P9) và r5.2 (P11).
4. ✅ Phép kiểm rò rỉ thời gian §10 chạy sạch — **cắt và xáo**, hai mốc thời gian, nhóm 4 miễn trừ có chứng
   minh (`tests/test_p6_tuong_lai.py`); as-of join `assert` trùng ánh xạ tĩnh; **không còn lỗi `shift`**.
   ⚠️ Ba lỗi rò rỉ thật bị phép kiểm này bắt — xem §14 vòng 5.
5. ✅ Hợp đồng tiền xử lý §12 đã cài (`ueba/preprocess.py`) và có test.
6. ✅ **Cổng lối tắt metadata** chạy trên **ma trận cuối cùng** (`tests/test_p6_loi_tat.py`): **0** vị tắt tái
   dựng dải `tenure`; **4/232** mục còn lại là tập trung theo `role`, đã đóng băng thành danh sách để một mục
   mới xuất hiện sẽ làm pytest đỏ. Có **chứng dương** (cột giả bằng 0 trên một lát cắt tenure phải bị bắt) —
   thiếu nó thì một cổng luôn trả về rỗng cũng cho mầu xanh.
7. ✅ `check_doc.py` trả về 0 — **815** giá trị.
8. ✅ **113** pytest xanh; `feature_audit.ipynb` chạy đầu-cuối **22** ô, **0** lỗi.

---

## §13.4 — Kết quả đo trên store đã dựng (P1–P5)

> Nguồn: `features/audit_store.py` → `features/store_summary.json`. Đây là những phép đo **chỉ làm được
> sau khi có store** — §13.2 liệt kê chúng như đầu ra của P6, nhưng phần lớn đã đo được ngay từ bây giờ.
> ⚠️ Không phép đo nào ở đây dùng để **quyết định** giữ/bỏ: độ phủ, tương quan, NaN đều không cần nhãn;
> riêng bảng first-seen có nhãn nên là **mô tả trên risk set**, cùng loại với bảng bằng chứng R1 ở §2.
> Mọi quyết định giữ/bỏ vẫn phải qua cổng R2 trên development.

### 13.4.1 — Kiểm kê 109 cột thật

| Nhóm | Cột | Các họ |
|---|---:|---|
| g1 | **24** | 11 đếm gốc · 6 `n_file_*` · 7 cột giờ giấc/PC/tỉ lệ |
| g2 | **13** | 3 "toàn đời" + 2 cờ · 3 `*_vang_60` · 3 `ngay_ke_tu_lan_cuoi_*` · 2 giờ giấc |
| g3 | **37** | 🅐: `rz_truot` **4** · `rz_neo` **4** · `troi_dat` **4** · `scale_zero` **4** — 🅑: `chua_tung_thay` **7** · `lech_mode` **7** · `phan_vi` **7** |
| g4 | **19** | `pz` **11** · `khac_mode_peer` **6** · `nhom_qua_nho` · `trong_so_shrinkage` |
| g5 | **16** | `ewma_truot` **3** · `ewma_neo` **3** · `slope_truot` **2** · `slope_neo` **2** · 6 cột còn lại |

Hướng bất thường đã khai báo trước: **65** cột hướng *cao*, **37** cột *hai phía*, **1** cột *thấp*,
**6** cột không có hướng (cờ phụ trợ như `scale_zero_*`, `nhom_qua_nho`).

**Chế độ 🅐/🅑 khi dựng thật:** 🅐 gồm **4** đặc trưng — `email_bytes` · `n_attachments` · `n_domain` ·
`n_email_external`; 🅑 gồm đúng **7** kênh thoái hoá, và đó cũng chính là 7 kênh gộp thành `n_events` của
nhóm 5 (§7.2). §5.1 xếp `n_attachments` (IQR = 0 ở 26,5% ô) là "🅐/🅑 theo từng ô"; bản dựng chọn 🅐 cho cả
cột và để cờ `scale_zero_n_attachments` xử lý những ô suy biến — một cột một chế độ, không trộn hai công
thức trong cùng một cột.

### 13.4.2 — Cổng R2 nổ ở đâu: càng xa dữ liệu thô càng nổ

| Nhóm | Cột | Bị gắn cờ | Tỉ lệ |
|---|---:|---:|---:|
| g1 — đếm thô | 24 | **0** | 0,0% |
| g2 — first-seen | 13 | **0** | 0,0% |
| g3 — lệch cá nhân | 37 | **9** | 24,3% |
| g4 — lệch đồng cấp | 19 | **0** | 0,0% |
| g5 — đồng hiện | 16 | **10** | 62,5% |

Đây là một kết quả có ý nghĩa riêng, không chỉ là tổng của §2. **Không một cột đếm thô hay first-seen nào
vượt trần persona dev 9,33%** — tức bản thân "hôm nay làm bao nhiêu việc" và "hôm nay có gì mới" không đủ
để chỉ ra insider. Tín hiệu chỉ xuất hiện khi so **với một baseline**, và mạnh nhất ở nhóm 5 nơi baseline
được gộp qua 7 kênh **và** kéo dài qua thời gian. Ngược lại nhóm 4 **im lặng hoàn toàn** (0/19) — so với đồng
nghiệp yếu hơn hẳn so với chính mình, khớp với eta² tới 0,999 ở §6.2.

### 13.4.3 — Đặc trưng chết: **4** cột, và cả 4 đều là **cờ suy biến chưa bao giờ suy biến**

Độ phủ = tỉ lệ ô khác 0 trên risk set 241.331 ô. Bốn cột dưới ngưỡng 0,1%:

| Cột | Nhóm | Độ phủ |
|---|:--:|---:|
| `scale_zero_email_bytes` | g3 | **0,0000%** |
| `scale_zero_n_domain` | g3 | 0,0178% |
| `scale_zero_n_email_external` | g3 | 0,0311% |
| `chua_tung_thay_n_logon_logoff` | g3 | 0,0899% |

Ba cột đầu **không phải lỗi** — chúng là hệ quả trực tiếp và đúng đắn của §5.1: `email_bytes`, `n_domain`,
`n_email_external` có IQR = 0 ở **0,0% · 0,0% · 0,1%** số ô, nên cờ "IQR bằng 0" gần như không bao giờ bật.
`scale_zero_email_bytes` là **cột hằng số duy nhất** trong toàn store. → **Bốn cột này phải bị loại ở §12
trước khi vào bước 6**: một cột hằng số làm `RobustScaler` chia cho 0 và làm ma trận hiệp phương sai của VAE
suy biến.

Độ phủ trung vị theo nhóm: g1 **51,1%** · g2 **9,8%** · g3 **54,6%** · g4 **99,9%** · g5 **100,0%**.
Nhóm 2 thưa là **đúng thiết kế** — first-seen phải hiếm mới có nghĩa; nhóm 4 và 5 phủ gần như toàn bộ vì
chúng là thứ hạng/phân vị, luôn có giá trị.

### 13.4.4 — Leave-one-out đáng giá đúng **1/(2n)**, không hơn

Cổng kiểm P4 hỏi *"LOO có thật sự khác non-LOO không"*. Đo được: khác ở **97,23%** ô với
`n_device_connect` và **98,61%** với `n_http`. Nhưng khác **bao nhiêu** thì giảm rất nhanh theo kích thước
nhóm:

| Số đồng nghiệp | Ô | Trung bình \|p_LOO − p_non\| |
|---|---:|---:|
| **1–4** | 14.505 | **0,1627** |
| 5–9 | 18.607 | 0,0741 |
| 10–49 | 137.793 | 0,0203 |
| ≥50 | 156.475 | **0,0033** |

⚠️ **Bốn con số này giống hệt nhau ở mọi kênh** — `n_http`, `n_device_connect`, `email_bytes` cho cùng một
bảng tới chữ số thứ 6. Không phải trùng hợp, mà chứng minh được:

```
Σ|r − n| = n² − Σr = n² − n(n+1)/2 = n(n−1)/2      (Σ thứ hạng trung bình luôn = n(n+1)/2,
                                                    bất kể có bao nhiêu ô hoà)
chia cho n(n−1) rồi lấy trung bình n ô  ->  trung bình |p_LOO − p_non| = 1/(2n)
```

Đo lại trên dữ liệu thật: lệch tối đa so với `1/(2n)` là **8,2e-17** — sai số máy. Ba hệ quả:

1. LOO **bắt buộc** ở nhóm nhỏ và **gần như vô nghĩa** ở nhóm lớn — đúng như §6.1 dự đoán, giờ có công thức
   thay vì trực giác.
2. Vì độ lệch không phụ thuộc giá trị kênh, **không cần đo lại LOO cho từng đặc trưng** ở các phase sau.
3. **3,91%** số ô `(user, ngày)` nằm trong nhóm `role` nhỏ hơn `min_peer_size` — đó chính là phần dân số mà
   shrinkage §6.3 phải gánh, và cũng là phần duy nhất mà lựa chọn `min_peer_size` ∈ {2, 5, 10} còn đổi được
   kết quả.

### 13.4.5 — Ba họ first-seen: chúng **thật sự** khác nhau, nhưng một họ vô dụng

Mô tả trên risk set, nền **0,4003%**:

| Họ | Cột | Ô | % ô | Precision | Lift |
|---|---|---:|---:|---:|---:|
| toàn đời | `n_domain_moi` | 23.577 | 9,77% | **1,01%** | **2,5×** |
| toàn đời | `n_pc_moi` | 7.192 | 2,98% | 0,67% | 1,7× |
| toàn đời | `n_nguoi_nhan_moi` | 161.456 | **66,90%** | 0,38% | **1,0×** |
| cửa sổ 60 | `n_domain_vang_60` | 46.936 | 19,45% | 0,41% | 1,0× |
| cửa sổ 60 | `n_pc_vang_60` | 4.619 | 1,91% | 0,56% | 1,4× |
| cửa sổ 60 | `n_nguoi_nhan_vang_60` | 66.265 | 27,46% | 0,37% | **0,9×** |
| giờ giấc | `som_hon_p05_60ngay` | 12.308 | 5,10% | 0,76% | 1,9× |
| giờ giấc | `muon_hon_p95_60ngay` | 10.603 | 4,39% | 0,70% | 1,7× |

**Hai điều rút ra:**

1. ✅ **Quyết định tách "toàn đời" và "cửa sổ 60" ở §4 là đúng.** Hai tập ô hầu như không chồng lên nhau:
   chỉ **6.731** ô vừa có domain mới vừa có domain vắng ≥60 ngày, **Jaccard 0,106**. Nếu chỉ giữ một họ thì
   mất gần hết họ kia. Khoảng cách tới lần gặp gần nhất cũng cho thấy đây là hai chế độ khác nhau: trung vị
   **2** ngày, p95 **6** ngày, nhưng đuôi tới **186** ngày (NaN 0,18% — ngày không gặp mục nào đã từng thấy).
2. ⚠️ **Họ "người nhận" gần như vô dụng.** `n_nguoi_nhan_moi` nổ trên **66,90%** số ô và lift **1,0×** — bằng
   đúng tỉ lệ nền, còn `n_nguoi_nhan_vang_60` thì **0,9×**, tức *dưới* nền. Gửi mail cho một địa chỉ chưa từng gửi là chuyện hằng ngày, nên cột này chỉ là tạp âm.
   Hai cột này là ứng viên số một cho ablation ở bước 8;
   **chưa bỏ ngay** vì bỏ theo nhãn vẫn là quyết định dựa trên nhãn (§2 R2) và phải làm có kiểm chứng, không
   làm bằng tay ở đây.

### 13.4.6 — Dư thừa: **17** cặp Spearman ≥ 0,95 trên **108** cột đo được

§12 chốt *"Spearman > 0,95 → giữ một"* nhưng chưa có số. Giờ có:

| Cặp | \|r\| |
|---|---:|
| `n_pc_moi` — `co_pc_moi` | **0,9999** |
| `n_domain_moi` — `co_domain_moi` | 0,9993 |
| `n_device_connect` — `n_device_disconnect` | **0,9982** |
| `pz_n_device_connect` — `pz_n_device_disconnect` | 0,9971 |
| `khac_mode_peer_n_device_connect` — `khac_mode_peer_n_device_disconnect` | 0,9821 |
| `n_logon_logon` — `do_dai_ngay` | 0,9801 |
| `n_file` — `n_file_doc` | 0,9790 |
| `slope_truot_7` — `slope_neo_7` | 0,9744 |
| `phan_vi_n_device_connect` — `phan_vi_n_device_disconnect` | 0,9737 |
| `n_device_connect` — `n_kenh_hoat_dong` | 0,9707 |
| `n_device_disconnect` — `n_kenh_hoat_dong` | 0,9685 |
| `rz_truot_email_bytes` — `rz_neo_email_bytes` | 0,9685 |
| `lech_mode_n_device_connect` — `lech_mode_n_device_disconnect` | 0,9679 |
| `n_email` — `email_bytes` | 0,9669 |
| `n_email` — `n_http` | 0,9585 |
| `slope_truot_30` — `slope_neo_30` | **0,9580** |
| `chua_tung_thay_n_device_connect` — `chua_tung_thay_n_device_disconnect` | 0,9503 |

⚠️ Hai cặp **mới xuất hiện ở v7** (`slope_truot_30`↔`slope_neo_30`, `chua_tung_thay_n_device_*`) —
đúng như dự đoán khi mở lại hợp đồng: đổi risk set và đổi cách điền giá trị thiếu thì **tương quan đổi
theo**, nên danh sách dư thừa không thể chốt trước khi chốt hai thứ kia.

**Bốn nhóm nguyên nhân, ba nhóm là bệnh của dữ liệu chứ không phải của thiết kế:**

1. **Cờ nhị phân trùng với đếm sinh ra nó** (2 cặp) — `co_pc_moi` chỉ là `n_pc_moi > 0`. Lỗi thiết kế thật,
   nên bỏ cờ.
2. ⚠️ **`connect` ≡ `disconnect` ở tầng gốc** (r = 0,9983) rồi **lan sang cả 4 nhóm phái sinh** — `pz_`,
   `khac_mode_peer_`, `phan_vi_`, `lech_mode_`. **Một** khiếm khuyết của simulator (mọi thiết bị cắm vào đều
   được rút ra trong ngày) tự nhân lên thành **5** cặp dư thừa. Đây cũng là lý do `lech_mode_n_device_connect`
   và `lech_mode_n_device_disconnect` xuất hiện cạnh nhau ở bảng R2 §2 với con số gần như trùng khít
   (19,52% và 18,89%): **chúng không phải hai bằng chứng độc lập, mà là một bằng chứng đếm hai lần.**
3. **Một kênh bị một loại chi phối** — `n_file` ≈ `n_file_doc` (doc **285.897** thao tác, gấp hơn ba lần
   loại kế tiếp là pdf **87.953** — §3),
   `n_email` ≈ `email_bytes`, và `n_email` ≈ `n_http` (0,9585). Cặp cuối đáng chú ý: trong CERT, khối lượng
   mail và khối lượng web của một người **tỉ lệ với nhau** — thêm một dấu hiệu của hành vi nền tất định.
4. **Hai baseline hội tụ ở cửa sổ ngắn** — `slope_truot_7` ≈ `slope_neo_7` (0,9721) và
   `rz_truot_email_bytes` ≈ `rz_neo_email_bytes` (0,9709). ⚠️ **Đây là ranh giới hiệu lực của §5.2:** neo chỉ
   khác trượt khi cửa sổ đủ dài để trượt bị làm bẩn. Ở span 7 ngày hai bản gần như trùng nhau, nên **cặp
   `_truot`/`_neo` ở span ngắn không đáng giữ cả hai** — trong khi ở span 14/30 thì đáng (§7.3: `ewma_neo_14`
   28,40% vs `ewma_truot_14` 19,79%).

→ **Việc phải làm ở P6/P7:** áp quy tắc §12 một cách có ghi chép — mỗi cặp bị loại phải ghi *giữ cái nào và
vì sao*, chọn trên development.

### 13.4.7 — Thiếu lịch sử: **36** ngày dương có ít nhất một cột NaN, và cả 36 đều ở g1/g2

| Nhóm | NaN trung bình | Cột NaN nhiều nhất | Ô dương bị mất |
|---|---:|---|---:|
| g1 | 0,01% | `gio_logon_dau` **0,05%** | **2** |
| g2 | 0,18% | `ngay_ke_tu_lan_cuoi_nguoi_nhan` **2,13%** | **36** |
| g3 | **0,00%** | — | **0** |
| g4 | **0,00%** | — | **0** |
| g5 | **0,00%** | — | **0** |

1. **g3 và g4 không có một ô NaN nào trên risk set** — burn-in 60 ngày đảm bảo mọi ô trong risk set đều đủ
   lịch sử cho cửa sổ trượt, và nhóm 4 chấm cùng ngày nên không cần lịch sử. Đây là xác nhận trực tiếp rằng
   `min_periods` được đặt đúng.
2. **g5 giờ có 0,00% NaN** — đó là hệ quả trực tiếp của việc nâng mốc đánh giá lên 90 (§13.4.10). Ở
   mốc 60, `slope_truot_30` thiếu **10,87%** số ô và giá trị điền vào tái dựng lại chính dải tenure đó.
3. ⚠️ **36 ngày dương thiếu ít nhất một giá trị**, tất cả ở hai nhóm không có baseline: `gio_logon_dau` NaN
   khi hôm đó **không có logon nào**, `ngay_ke_tu_lan_cuoi_nguoi_nhan` NaN khi hôm đó **không gửi mail cho ai
   đã từng gửi**. Cả hai đều là *"sự kiện không xảy ra"*, không phải *"chưa đủ lịch sử"* — nên §12 phải phân
   biệt hai loại thiếu: điền 0 ở đây là **sai nghĩa** (0 giờ ≠ không đăng nhập). Đã cài ở §12: hai cờ riêng
   `thieu_lich_su` và `khong_co_su_kien`.

> ⚠️ **36 chứ không phải 2 + 36 = 38.** Bản v5 đầu tiên của mục này cộng tay hai dòng của bảng và ra 38 —
> sai, vì **cả 2 ô của g1 đều nằm trong 36 ô của g2** (chồng lấn = **2**). `n_o_duong_mat` của từng nhóm
> **không bao giờ được cộng với nhau**; hợp giờ do `audit_store.py` tính và `check_doc.py` canh. Đây đúng là
> loại lỗi mà nguyên tắc "không số nào gõ tay" sinh ra để chặn, và nó lọt được vì con số cộng tay *trông*
> như số đo.

### 13.4.8 — ★ Cột mạnh nhất **không bắt được ngày nào khởi phát**

Đây là kết quả quan trọng nhất của P6, và nó **lật cách đọc bảng R2 ở §2**.

`precision@k` không phân biệt *"bắt đúng ngày đầu"* với *"bắt ngày thứ 40"*. Nên đo thêm một chỉ số dùng
đúng cùng bảng xếp hạng nhưng đổi nhãn: **`y' = 1 chỉ ở ngày dương ĐẦU TIÊN của mỗi insider**, rồi lấy
`precision@k'` với `k'` = số insider. Trên development: `k'` = **42**, tỉ lệ nền **0,0291%**.

| Cột | Nhóm | `p@581` | `p@k'` khởi phát | Bắt được |
|---|:--:|---:|---:|:--:|
| `n_events_chuan_neo` | g5 | 13,94% | **35,71%** | 15/42 |
| `n_cap_kenh_cung_bat_thuong` | g5 | 19,47% | **34,17%** | 14/42 |
| `n_events_chuan_truot` | g5 | 10,67% | **30,95%** | 13/42 |
| `phan_vi_n_http` | g3 | 38,73% | 13,88% | 6/42 |
| `chua_tung_thay_n_http` | g3 | 35,02% | 9,90% | 4/42 |
| `chua_tung_thay_n_device_connect` | g3 | 14,41% | 5,31% | 2/42 |
| `chua_tung_thay_n_device_disconnect` | g3 | 14,40% | 5,25% | 2/42 |
| `lech_mode_n_device_connect` | g3 | 20,09% | 4,76% | 2/42 |
| `lech_mode_n_device_disconnect` | g3 | 19,46% | 4,76% | 2/42 |
| `phan_vi_n_device_disconnect` | g3 | 9,88% | 2,36% | 1/42 |
| `phan_vi_n_device_connect` | g3 | 9,67% | 2,36% | 1/42 |
| ~~`khac_mode_peer_n_http`~~ | g4 | 9,20% | — | *hết bị gắn cờ ở v7* |
| **`lech_mode_n_http`** | g3 | **46,55%** | **0,00%** | **0/42** |
| `ewma_neo_14` | g5 | 33,56% | 0,00% | 0/42 |
| `ewma_neo_7` | g5 | 27,54% | 0,00% | 0/42 |
| `ewma_neo_30` | g5 | 33,39% | 0,00% | 0/42 |
| `ewma_truot_14` | g5 | 27,02% | 0,00% | 0/42 |
| `ewma_truot_30` | g5 | 33,73% | 0,00% | 0/42 |
| `ewma_truot_7` | g5 | 19,79% | 0,00% | 0/42 |
| `slope_neo_30` | g5 | 12,74% | 0,00% | 0/42 |

**Bốn điều rút ra:**

1. ⚠️ **Hai thứ hạng gần như ngược nhau.** `lech_mode_n_http` đứng **đầu** bảng R2 với 46,55% nhưng bắt được
   **0/42** ngày khởi phát. Ngược lại `n_events_chuan_truot` chỉ 10,67% ở bảng R2 lại bắt **13/42**. Nếu chỉ
   nhìn `precision@k`, ta sẽ chọn đúng những cột **báo động muộn nhất**.
2. ⚠️ **Cả 7 cột xu hướng đều bằng 0,00%.** `ewma_*` và `slope_*` — không cột nào bắt được **một** ngày khởi
   phát nào. Đây là bằng chứng trực tiếp cho §2 điều 3: trung bình mũ của những ngày trước **chỉ cao được sau
   khi cuộc tấn công đã chạy một thời gian**. Chúng phát hiện *tấn công đang diễn ra*, không phải *ngày nó
   bắt đầu* — và giả thuyết đó giờ có số, không còn là suy luận.
3. **Ba cột đứng đầu về khởi phát đều là cột CÙNG NGÀY của nhóm 5.** `n_events_chuan_*` và
   `n_cap_kenh_cung_bat_thuong` không nhìn về quá khứ để lấy xu hướng — chúng hỏi *"hôm nay có bao nhiêu kênh
   cùng lạ"*. Đó là câu hỏi trả lời được ngay ngày đầu tiên. → **Ý tưởng đồng hiện đa kênh (§7) đúng, nhưng
   giá trị của nó nằm ở phần cùng ngày chứ không ở phần xu hướng.**
4. **Nhóm 4 không còn cột nào bị gắn cờ** — xem §13.4.2.

**Hai hệ quả bắt buộc:**

- **Bước 8 (ensemble):** không được chọn trọng số chỉ theo `precision@k`. Một ensemble tối ưu theo `@581` sẽ
  dồn trọng số vào nhóm EWMA và **mù hoàn toàn với ngày khởi phát**. Phải có ràng buộc hoặc mục tiêu kép.
- **Bước 9:** `time_to_first_alert` **và** `precision@k'` khởi phát phải nằm trong bảng chính, không phải phụ
  lục. Một con số `precision@385` đẹp mà TTFA trung vị 40 ngày là kết quả **xấu**, và bảng trên cho thấy khả
  năng đó là có thật chứ không phải rủi ro lý thuyết.

⚠️ **Giới hạn của chính phép đo này:** `k' = 42` nên mỗi ngày bắt được đổi precision **2,4 điểm** — đừng đọc
chênh lệch nhỏ. Ba cột đầu (13–15/42) khác biệt rõ so với nhóm 0/42, còn thứ tự trong nội bộ mỗi cụm thì
không đáng tin.

### 13.4.9 — ⚠️ **57/103** cột không được báo cáo bằng một con số duy nhất

Hai chỉ số cuối của §13.2 chỉ đo được sau khi có store, và một trong hai làm lung lay cách đọc bảng R2.

#### Đồng hạng ở biên top-k

Với đặc trưng rời rạc, hàng nghìn ô có thể **cùng điểm** ở đúng biên `top-k`, và thứ tự giữa chúng là **tuỳ
tiện**. `metrics.precision_at_k` vì thế trả về `[bi quan · kỳ vọng · lạc quan]`. Đo trên development
(`k = 581`): **57/103** cột có biên độ ≥ 0,1 điểm — tức **hơn một nửa** số cột.

| Cột | Ô hoà | Biên độ (điểm) |
|---|---:|---:|
| `chua_tung_thay_n_logon_logoff` | 144.283 | **77,11** |
| `n_kenh_hoat_dong` | 20.859 | **66,61** |
| `khac_mode_peer_n_http` | 4.154 | **65,75** |
| `chua_tung_thay_n_logon_logon` | 144.155 | **55,08** |

Nguyên nhân rõ ràng: với cột **nhị phân độ phủ thấp**, biên `top-581` rơi **hẳn vào trong khối 0**, nên
precision có thể là bất cứ giá trị nào trong một dải rất rộng.

⚠️ **Hệ quả trực tiếp cho bảng R2 ở §2** — năm cột bị gắn cờ có khoảng rộng đến mức con số điểm không dùng
được:

| Cột | Bi quan | Kỳ vọng | Lạc quan | Ô hoà |
|---|---:|---:|---:|---:|
| `chua_tung_thay_n_http` | 34,94% | 35,02% | **63,68%** | 144.002 |
| `chua_tung_thay_n_device_connect` | 14,29% | 14,41% | **49,40%** | 144.039 |
| `chua_tung_thay_n_device_disconnect` | 14,29% | 14,40% | 48,71% | 144.035 |
| `n_cap_kenh_cung_bat_thuong` | 14,97% | 19,47% | 32,87% | 1.353 |
| `lech_mode_n_device_connect` | 16,70% | 20,09% | 24,44% | 674 |
| `lech_mode_n_device_disconnect` | 16,18% | 19,46% | 23,92% | 683 |
| `phan_vi_n_device_connect` | 9,47% | 9,67% | 11,02% | 209 |
| `phan_vi_n_device_disconnect` | 9,64% | 9,88% | 11,19% | 208 |

> ⚠️ **Dự đoán này đã thành sự thật ở v7.** Bản v6 viết: *"`khac_mode_peer_n_http` bi quan là 0,00% —
> dưới ngưỡng 7,76%; khi báo cáo ở bước 9 thì cột này gần như chắc chắn biến mất khỏi danh sách."*
> Ngưỡng lên **9,33%** và nó rơi xuống **9,20%** — **nhóm 4 giờ có 0/19 cột bị gắn cờ**. Một kết luận đảo
> chiều khi ngưỡng nhích 1,6 điểm thì đáng lẽ không nên được đọc như một phát hiện ngay từ đầu, và khoảng
> `[bi quan · kỳ vọng · lạc quan]` đã nói trước điều đó.

Ngược lại, các cột **liên tục** hầu như không hoà: `ewma_*`, `slope_*` chỉ có **1** ô hoà, ba con số trùng
khít. Nói cách khác **độ tin cậy của con số R2 phụ thuộc vào việc cột đó liên tục hay nhị phân**, không phụ
thuộc vào việc nó mạnh hay yếu.

#### Cực trị sau winsorize — không có vấn đề

`rz_*` bị winsorize về `[−10, 10]`. Nếu nhiều ô nằm **đúng ở biên** thì phép winsorize đang che mất thông
tin. Đo được: cột chạm biên nhiều nhất là `rz_truot_n_attachments` với **0,0211%** — tức **2 phần vạn**.
Phân vị 99,9 của `|rz|` chỉ khoảng 6,4–6,8, còn xa biên 10.

→ **Biên `[−10, 10]` được chọn đúng**, và quan trọng hơn: nó xác nhận việc tách hai chế độ ở §5.1 đã chặn
được đúng thứ cần chặn. Nếu 7 kênh hằng số vẫn nằm trong chế độ 🅐 thì tỉ lệ chạm biên sẽ rất lớn, vì
`(x − median)/(0 + ε)` bắn thẳng ra ngoài biên.

### 13.4.10 — ★ Lớp lỗi mới: **giá trị điền vào tái dựng lại dải tenure**

Đây là phát hiện làm hợp đồng đo lường phải mở lại, và nó **không** được tìm ra bằng đọc kỹ — nó lộ ra khi
hỏi một câu cụ thể: *"bỏ cờ đi rồi thì dải tenure có còn tái dựng được không?"*

#### Chuỗi ba bước

1. **Một cờ bị cấm.** `preprocess` sinh cờ `thieu_lich_su` khi một cột không đủ lịch sử. Đo được nó bằng
   **đúng** `(60 ≤ tenure ≤ 89)` — **0 ô lệch**, và `P(y=1) = 0` trên **17.594** ô. Đó không phải "proxy
   của tenure", đó là cờ `dang_khoi_dong` mà §9 điều 3 cấm **đích danh**, chỉ đổi tên.
2. **Bỏ cờ vẫn chưa đủ.** Giá trị điền vào ở lại và tự nó là dấu vân tay:

   | Luật | Precision | Recall |
   |---|---:|---:|
   | `slope_truot_30 == 0` | **98,78%** | **100,00%** |
   | `slope_neo_30 == 0` | 89,61% | 100,00% |
   | `ewma_truot_7 == 0` | **100,00%** | 3,34% |

   Isolation Forest cắt theo ngưỡng chính xác — nó tìm ra ở nhát cắt đầu.
3. **Điền trung vị cũng không cứu được.** Với cột **liên tục**, mọi hằng số điền đều gần như duy nhất:
   trung vị `ewma_truot_7` = 3,509746 xuất hiện tự nhiên **0 lần**; trung vị `slope_truot_30` = −0,000074
   xuất hiện **4 lần**. Điền trung vị chỉ **dời** dấu vân tay sang một hằng số khác.

#### Nguyên nhân gốc và cách sửa

Gốc rễ không phải cờ, không phải cách điền: **mốc đánh giá (60) ngắn hơn cửa sổ đặc trưng dài nhất
(60 + 30 = 90)**. Mọi thứ còn lại là triệu chứng.

```
burn_in_danh_gia  >=  so_ngay_neo  +  max_ngay_xu_huong
       90         >=      60       +         30
```

Bất biến này giờ được `assert` trong `panel.risk_set()`. Kết quả: g5 có **0,00%** NaN, và cờ
`thieu_lich_su` **không còn tồn tại để mà cấm** — nó được thay bằng một `assert` trong `preprocess.fit`.
Đó là lựa chọn có chủ ý: **một cờ làm vấn đề biến mất khỏi tầm mắt trong khi dữ liệu vẫn nguyên**.

⚠️ **Lý do chọn 90 là lý do cấu trúc, không phải "mất 0 ngày dương".** Con số "mất 0" là **hệ quả được báo
cáo**, không phải **căn cứ được chọn** — chọn mốc theo số ngày dương mất đi là quyết định dựa trên nhãn, R3
cấm. Nếu con số là "mất 18 ngày dương" thì lý do cấu trúc vẫn đúng và ta vẫn phải chọn 90.

#### Vì sao cả hai cổng tự động đều mù

| Cơ chế | Vì sao không bắt được |
|---|---|
| Manifest allowlist | cờ được **sinh trong `preprocess`**, không phải cột store → đi vòng qua allowlist |
| Cổng R2 | chỉ gắn cờ precision **cao**; cờ này có `P(y=1) = 0` — **nhãn âm hoàn hảo** |
| §9 (quy tắc văn bản) | ✅ bắt được — nhưng nó là chữ, không phải phép đo |

→ Đã cài **cổng lối tắt metadata** (`leakage.quet_loi_tat_metadata`), ba lớp: ① tái dựng metadata cấm —
**không dùng nhãn, không có ngưỡng độ phủ**; ② mức nghiêm trọng — dùng nhãn, **chỉ trên dev**, chỉ để xếp
ưu tiên; ③ quét **ma trận cuối cùng**, không phải feature store.

⚠️ Bản đầu của cổng này **hỏng** và tôi phải sửa: nó chỉ đòi "tập hỗ trợ lấp kín khoảng tenure", nên một vị
tắt phủ 99,8% số dòng cũng lấp kín một cách tầm thường và bị gắn cờ. Phải đòi **hai** điều cùng lúc — lấp
kín khoảng **và** khoảng đó là **lát cắt hẹp**. Đối chứng dương (`(90 ≤ tenure ≤ 119)` giả) đi qua; ma trận
thật còn **4/232** mục cần điều tra, đều là tập trung theo `role`.

#### Hệ quả hình học — và vì sao `999` là sai lầm của tôi

§12 cũ điền `ngay_ke_tu_lan_cuoi_*` bằng hằng số **999** ("rất lâu rồi"). Đúng về **nghĩa**, hỏng về **hình
học**: `RobustScaler` dùng median/IQR nhưng **không cắt outlier**, nên `(999 − 2)/1 ≈ 997`.

| | 999 + không winsorize | bỏ 999 | **+ log1p + winsorize** |
|---|---:|---:|---:|
| Nhóm chi phối phương sai | g2 **96,82%** | g2 66,76% | g5 43,0% · g3 35,5% |
| PC1 | 57,6% | 57,0% | **19,2%** |
| PC1–5 | 98,7% | — | **57,1%** |
| Effective dimension | **2,38** | 2,88 | **10,83** |
| max \|giá trị\| | 997 | 312 | **10,00** |

Với LOF · OC-SVM · VAE thì "88 cột" ở cột đầu tiên **thực chất chỉ là 3 cột**. Bỏ sentinel **chưa đủ** —
`ngay_ke_tu_lan_cuoi_pc` có giá trị thật tới **312** ngày. Phải thêm hai bước, và **cả hai đều là áp lại quy
tắc §12/§5.1 đã có** chứ không phải luật mới: `log1p` cho cột đếm-ngày, và winsorize `[−10, 10]` như `rz`.

#### ⚠️ Một guardrail phải phát biểu lại

Cách kiểm *"top-k có tập trung vào ô thiếu gấp nhiều lần độ phủ không"* **không đủ**. Sau khi sửa, tập trung
vẫn **17,7×** — nhưng **bỏ hẳn cờ và cả 6 cột không-sự-kiện ra khỏi điểm thì con số không đổi một chút nào**
(15,15% → 15,15%). Tập trung đó **không do cách mã hoá**, mà vì những ngày đó bất thường thật: tỉ lệ dương
**0,811%** so với nền **0,402%**.

> **Phép kiểm đúng:** bỏ các cột mã hoá missing ra khỏi điểm rồi xem tập trung có còn không. Còn thì đó là
> **dữ liệu**; hết thì đó là **cách mã hoá**. So tỉ lệ với độ phủ không phân biệt được hai trường hợp.


---

## §13.5 — ★ Phản hồi ngược từ P7: **nhóm 1 gây hại, nhóm 4 trung tính**

Bước 5 đóng lại với 109 cột và không biết cột nào **đáng giá**. P7 chấm điểm bằng mô hình thật và dội
ngược lại một kết quả mà không cổng nào của bước 5 nhìn thấy được. Chi tiết ở
[`MODEL-PLAN.md`](MODEL-PLAN.md) §5.2; ở đây ghi hệ quả **cho thiết kế đặc trưng**.

Ablation trên `copula`, contamination ①, **đăng ký hướng đọc trước khi chạy**:

| Nhánh | Cột | `p@581` | onset | tập trung theo role |
|---|---:|---:|---:|---:|
| g3+g5 | 42 | **24,96%** | **21,43%** | **1,25×** |
| **+ nhóm 1** | 62 | **18,93%** ↓ | **9,52%** ↓ | **4,98×** ↑ |
| **+ nhóm 4** | 57 | 24,78% ≈ | 21,43% = | 1,28× ≈ |

**Nhóm 1 (24 cột đếm tuyệt đối) làm mô hình tệ đi ở cả ba chỉ số.** Nhóm 4 (19 cột đồng cấp) **trung tính**.

**Vì sao hợp lý — và vì sao §2 không thể phát hiện:** g1 là `n_http`, `n_email`, `n_file`… tức **mức hoạt
động tuyệt đối**. Một người dùng web nhiều thì *luôn* dùng web nhiều, nên các cột đó mã hoá thẳng
*"người này là ai"* — đúng dạng rò rỉ persona **75,7%** mà cả hợp đồng đo lường sinh ra để chặn. Nhưng
**cổng R2 là đơn biến**: từng cột g1 một mình không đủ mạnh để bị gắn cờ (**0/24**), persona chỉ lộ ra
trong **tổ hợp**. Không cổng nào ở bước 5 đo được tổ hợp.

⚠️ **Và §13.6 cho thấy R2 còn mù thêm một chiều nữa**: nó không biết **mô hình nào** sẽ đọc dữ liệu.

⚠️ **Đây KHÔNG phải lý do bỏ nhóm 1 khỏi feature store.** Manifest ghi *đã dựng gì*; việc nhóm nào vào mô
hình là quyết định của tầng mô hình, và nó mới chỉ đo trên **một** mô hình. Đưa vào ablation **P10'**:
*g1 có hại với mọi mô hình, hay chỉ với mô hình dựa trên phụ thuộc?*

> **Bài học cho thiết kế đặc trưng, tổng quát hơn con số:** một nhóm đặc trưng có thể **sạch theo mọi cổng
> đơn biến** mà vẫn **có hại theo tổ hợp**. Cách duy nhất phát hiện là **bỏ nhóm đó ra rồi đo lại** ở tầng
> mô hình. Nên "xong bước 5" không bao giờ có nghĩa là "thiết kế đặc trưng đã đúng" — chỉ có nghĩa là
> "đã dựng xong và chưa cổng nào bắt được lỗi".

---

## §13.6 — ★★ Phản hồi ngược từ P8: **cùng 42 cột, hai mô hình, hai mức rò rỉ persona**

§13.5 kết luận *"một nhóm đặc trưng có thể sạch theo mọi cổng đơn biến mà vẫn có hại theo tổ hợp"*. GĐ3 của bước 7 dội ngược một kết quả **mạnh hơn thế**, và nó lật một giả định ngầm của cả §2.

Ba mô hình dưới đây chạy trên **đúng cùng một tập đặc trưng** — nhánh `ca_nhan` = g3 + g5, **42 cột** sau tiền xử lý — cùng `k`, cùng 5 fold user-OOF, cùng ô:

| Mô hình *(cùng 42 cột g3+g5)* | `p@1.230` | onset | tập trung `role` | top-5 user |
|---|---:|---:|---:|---:|
| `copula` Gauss | 24,72% | 9/42 | **1,19×** | 9,43% |
| `VAE` 5 hạt giống | 27,72% | 5/42 | **5,55×** | 14,80% |
| `copula` + `VAE` (F1) | 24,88% | 9/42 | **4,88×** | 12,36% |

**Cùng đặc trưng. Tập trung `role` chênh nhau 4,7×.**

### Vì sao điều này quan trọng hơn §13.5

§13.5 tìm ra một **nhóm cột** có hại (g1: lift `role` 1,25× → 4,98×). Hệ quả tự nhiên là *"bỏ nhóm đó ra khỏi mô hình"* — một hành động ở tầng **đặc trưng**. §13.6 thì khác: **không cột nào thay đổi**. Nhánh g3+g5 đã là nhánh sạch nhất, đã qua R1, đã qua R2, đã bỏ 6 cột metadata. Vậy mà `VAE` vẫn dồn **230** cảnh báo vào một `role` duy nhất (**ITAdmin**) trong khi `copula` trên **chính những cột đó** thì không.

> ★★ **Rò rỉ persona không phải thuộc tính của tập đặc trưng. Nó là thuộc tính của cặp (đặc trưng × mô hình).**
>
> Cùng 42 cột: `copula` đọc chúng như **phụ thuộc giữa các kênh** và ra lift 1,19×; `VAE` nén chúng qua một không gian ẩn và ra 5,55×. Không cổng nào ở tầng đặc trưng — R1, R2, §13.4, cổng lối tắt — có thể phát hiện điều này, vì **không cổng nào trong số đó biết mô hình nào sẽ đọc dữ liệu**.

### Hệ quả cho ba quy tắc §2

| Quy tắc | Còn đúng không | Phải sửa gì |
|---|---|---|
| **R1** *(độ phân giải, allowlist)* | ✅ **còn nguyên** — nó chặn ở tầng *dữ liệu vào*, độc lập mô hình | không |
| **R2** *(cổng điều tra đơn biến)* | ⚠️ **đúng nhưng yếu hơn ta tưởng** — §13.5 đã cho thấy nó mù với tổ hợp; §13.6 cho thấy nó còn mù với **mô hình** | thêm cảnh báo: R2 xanh **không** hứa gì về bất kỳ mô hình cụ thể nào |
| **R3** *(locked test mở một lần)* | ✅ còn nguyên | không |

⚠️ **Và đây là lý do `tập trung cảnh báo theo user/role` phải là guardrail BẮT BUỘC, không phải chỉ số phụ.** `CLAUDE.md` điều 8 đã yêu cầu điều đó từ bước 5 vì lý do lý thuyết. GĐ3 là lần đầu nó **bắt được một thứ thật** — và thứ nó bắt được không phải một đặc trưng xấu mà là một **mô hình** xấu trên đặc trưng tốt.

### Điều này KHÔNG nói gì

⚠️ **Không** nói `VAE` là mô hình tồi: `p@k` của nó **27,72%** là **cao nhất** trong ba. Nó nói `VAE` mua precision **bằng cách** thu hẹp về một nhóm người — một cách đổi chác mà hợp đồng đo lường đã đăng ký trước là **không chấp nhận** (trần lift 2,00).

⚠️ **Không** nói tín hiệu là giả. Phản chứng ① trên chính điểm OOF: **78,44%** tín hiệu **không** giải thích được bằng persona. Cả hai điều cùng đúng — có tín hiệu thật, **và** có tập trung persona vượt trần.

⚠️ **Không** phải căn cứ để bỏ g3/g5 hay đổi manifest. Manifest ghi *đã dựng gì*; đây là phát hiện ở tầng **mô hình**, và hệ quả của nó đã được đăng ký trước: bỏ nhánh `copula + vae + X` ở GĐ5. Xem [`ENSEMBLE-PLAN.md`](ENSEMBLE-PLAN.md) §6.10.

#### Cập nhật 2026-08-11 — bằng chứng thứ ba, và nó **không nhìn nhãn**

P8 GĐ4 cho **48 cấu hình** đi qua một cổng ổn định **hoàn toàn không dùng nhãn**, và đo
`top5_ty_le` của từng cấu hình. Kết quả tách theo **cách biến đổi điểm**:

| `bien_doi_diem` | trung vị `top5` | qua ngưỡng ≤ 0,25 |
|---|---:|---:|
| **`khoi_phat`** | **0,1418** | **24/24** |
| `tho` | 0,3400 | 6/24 |

> ★★ §13.6 nói rò rỉ persona là thuộc tính của cặp **(đặc trưng × mô hình)**. Con số này
> thêm một chiều thứ ba: **cách biến đổi điểm**. `diem_khoi_phat` chuẩn hoá mỗi user so với
> trung vị trượt của **chính họ**, nên một người vốn luôn cao thôi không còn chiếm bảng —
> **phân tán cảnh báo là hệ quả CẤU TẠO của phép biến đổi**, không phải may mắn.
>
> ⇒ Câu hỏi đầy đủ không phải *"tập đặc trưng này có rò rỉ persona không"* mà là
> *"**(đặc trưng, mô hình, biến đổi điểm)** này có rò rỉ persona không"*. Ba vế, và bước 5
> chỉ nắm được vế đầu.

⚠️ Phép đo này **không nhìn nhãn** nên nó **không** nói `khoi_phat` phát hiện tốt hơn.
Chi tiết: [`MODEL-PLAN.md`](MODEL-PLAN.md) §6.12 · [`ENSEMBLE-PLAN.md`](ENSEMBLE-PLAN.md) §6.12.

> **Bài học cho thiết kế đặc trưng, tổng quát hơn con số:** §13.5 nói *"xong bước 5" không có nghĩa "thiết kế đặc trưng đã đúng"*. §13.6 nói thêm: nó **cũng không thể** đúng một cách độc lập — một tập đặc trưng chỉ sạch **đối với một mô hình cụ thể**, và câu hỏi *"đặc trưng này có rò rỉ không"* thiếu một vế cho tới khi nêu rõ **mô hình nào đọc nó**.

---

## §14 — Nhật ký sửa đổi

### Vòng 1 (v1 → v2) — 9 điểm

| # | Sửa gì | Mức |
|---|---|---|
| 1 | Loại burn-in khỏi risk set, bỏ cờ, mốc **6,25% → 8,59%** | 🔴 |
| 2 | *"111 ⇒ nằm sâu vùng >120"* sai — **18** ngày dương ở dải 111–119 | 🔴 |
| 3 | Nhóm 3: **hai chế độ**, robust z chỉ cho 3/11 đặc trưng | 🔴 |
| 4 | Peer baseline **leave-one-out** + `min_peer_size` + shrinkage | 🟠 |
| 5 | R2 đổi tên "cổng điều tra", **hai hướng** | 🟠 |
| 6 | Ánh xạ `role` **as-of join** | 🟡 |
| 7 | Thống nhất phát biểu **R1** giữa các tài liệu | 🟡 |
| 8 | First-seen thêm **bản cửa sổ** | 🟡 |
| 9 | Thêm **nhóm 5**, từ chối template khớp kịch bản | 🟡 |

### Vòng 2 (v2 → v3) — 10 điểm

| # | Sửa gì | Mức |
|---|---|---|
| 1 | ⚠️ **R2 không được dùng locked test, kể cả để BỎ đặc trưng** — v2 lập luận sai rằng "bỏ chỉ làm kết quả tệ đi" | 🔴 |
| 2 | **Peer baseline cũng có `IQR = 0` ở 90–98,7%** — v2 sửa cho baseline cá nhân nhưng quên peer | 🔴 |
| 3 | **Cửa sổ trượt bị kb2 làm bẩn** (13,9/60 ngày, 65,2% ngày dương nhiễm ≥10) → thêm **baseline neo** vào vùng burn-in | 🔴 |
| 4 | **Shrinkage** định nghĩa đầy đủ: trộn **phân phối thực nghiệm** rồi lấy phân vị, không trộn median/IQR rời | 🟠 |
| 5 | **`n_events` 86,8% là HTTP** → phải chuẩn hoá từng kênh trước khi gộp; chốt `>` chứ không `≥` | 🟠 |
| 6 | **Hợp đồng tiền xử lý** (§12) — LOF/OC-SVM/VAE nhạy thang đo, không chốt thì so sánh 4 thuật toán vô nghĩa | 🟠 |
| 7 | **Metric mức sự cố** (§13.1): incident recall · time-to-first-alert · alert burden · macro recall | 🟠 |
| 8 | **Cold-start là use case riêng** (§11) — phạm vi đã thu hẹp thành "warm-start UEBA", phải nói rõ | 🟡 |
| 9 | **First-seen cửa sổ thật**: `n_*_vang_60` và `ngay_ke_tu_lan_cuoi_*` | 🟡 |
| 10 | ⚠️ **Lỗi `shift` sau grouped rolling** làm **995** ô tràn qua ranh giới user — đã sửa và tái đo | 🟡 |

Thêm **nhóm 6 — nhánh threat-informed** đăng ký trước, báo cáo tách (§8): giữ được tính công bằng của
benchmark mà không tự bó hẹp giá trị vận hành.

### Vòng 3 (v3 → v4) — 4 điểm, **không do người phản biện mà do chính phép đo ở P5 phát hiện**

| # | Sửa gì | Mức |
|---|---|---|
| 1 | 🔴 **`phan_vi` phải là thứ hạng giữa** (§5.1b). Bản `(W ≤ x).mean()` cho kênh hằng số **kịch trần 1,00 mỗi ngày** — `phan_vi_n_http` bằng 1,00 ở **99,2%** ô, `n_events_chuan` trên 6,5/7 ở **66,4%** ô. Người càng nhàm chán càng bị chấm điểm cao. Nhóm 4 vốn đã dùng `rank(method="average")` — nhóm 3 và 5 lệch quy ước mà không ai để ý | 🔴 |
| 2 | 🔴 **Kết luận "3/7 là báo động giả của phép xếp hạng" ở v3 là SAI** (§2). Nó dựa trên precision luật `x ≠ 0` — vô nghĩa với cột liên tục vì luật đó nổ trên 161.799/162.010 ô. Phép tách mới (giới hạn vào chính insider) cho `phan_vi_n_http` lift **9,60×**: tín hiệu thật | 🔴 |
| 3 | 🟠 **Xu hướng của nhóm 5 có đủ hai baseline** (§7.2 chốt 3). v3 chốt điều này bằng lời nhưng bảng cột chỉ liệt kê một bản → 8 cột thành **16**. Đo được: hiệu `neo − trượt` trên kb2 gấp **21×** so với ngày âm | 🟠 |
| 4 | 🟡 **Một bản duy nhất của cửa sổ cá nhân** (`ueba/features/_chung.py`). Nhóm 3 và nhóm 5 dùng chung `cua_so_ca_nhan`; nếu tách hai bản, sửa quy ước ở một nơi sẽ làm hai nhóm trôi khỏi nhau trong im lặng | 🟡 |

Hai điểm 🔴 đầu đều là **lỗi im lặng**: mã chạy trơn tru, sinh ra số hợp lệ, và chỉ lộ ra khi cổng kiểm của
P5 hỏi một câu cụ thể (*"`n_events_chuan` có bị HTTP chi phối không?"*). Đây đúng là lý do kế hoạch chia
việc thành từng phase kèm cổng kiểm thay vì dựng cả 109 cột rồi mới đo.

### Vòng 4 (v4 → v5) — 5 điểm, từ phép kiểm kê **toàn bộ store** sau khi P1–P5 xong

Ba vòng đầu phản biện **thiết kế**; vòng này đo **thứ đã dựng** và đối chiếu ngược lại thiết kế (§13.4).

| # | Sửa gì | Mức |
|---|---|---|
| 1 | 🟠 **`connect` ≡ `disconnect` (r = 0,9983) nhân lên thành 5 cặp dư thừa** qua `pz_`, `khac_mode_peer_`, `phan_vi_`, `lech_mode_`. Hệ quả trực tiếp: hai dòng `lech_mode_n_device_*` trong bảng R2 §2 **không phải hai bằng chứng độc lập**. Tổng cộng **15** cặp Spearman ≥ 0,95 phải xử lý theo §12 (§13.4.6) | 🟠 |
| 2 | 🟠 **4 cột chết, 1 trong đó hằng số tuyệt đối** (`scale_zero_email_bytes`). Cột hằng số làm `RobustScaler` chia cho 0 và làm hiệp phương sai của VAE suy biến → §12 thêm bước loại cột chết **trước** khi scale (§13.4.3) | 🟠 |
| 3 | 🟡 **`n_nguoi_nhan_moi` nổ trên 67,47% ô với lift 0,9× — dưới tỉ lệ nền.** Họ first-seen "người nhận" là tạp âm; ứng viên số một cho ablation bước 8. Ngược lại hai họ domain/PC **không chồng lên nhau** (Jaccard 0,102), xác nhận quyết định tách họ ở §4 (§13.4.5) | 🟡 |
| 4 | 🟡 **NaN ở giờ giấc và khoảng cách mang nghĩa "sự kiện không xảy ra"**, không phải "thiếu lịch sử" — 38 ngày dương dính. Điền 0 là sai nghĩa (0 giờ ≠ không đăng nhập) → §12 thêm cờ `khong_co_su_kien` (§13.4.7) | 🟡 |
| 5 | 🟡 **Số cột thật lệch thiết kế**: nhóm 3 là **37** (không phải ~29), nhóm 4 là **19** (không phải ~26); nhóm 5 bị R2 gắn cờ **10/16** chứ không phải 9/16 như v4 viết. Bảng §0 giờ đếm từ store, không ước lượng | 🟡 |

Điểm mới về **phương pháp**: `1/(2n)` (§13.4.4) là kết quả duy nhất trong tài liệu này **chứng minh được
bằng đại số rồi mới kiểm bằng dữ liệu** — và nó đóng lại một câu hỏi vĩnh viễn (không cần đo LOO lại cho bất
kỳ đặc trưng nào nữa). Đáng để tìm thêm những chỗ tương tự thay vì đo đi đo lại.

### Vòng 5 (v5 → v6) — 6 điểm, **do phép kiểm rò rỉ thời gian bắt được khi P6 lần đầu chạy nó thật**

Ba vòng đầu phản biện thiết kế; vòng 4 kiểm kê store; vòng này là vòng **duy nhất mà một phép kiểm tự động
tìm ra lỗi**, chứ không phải người đọc lại tài liệu.

| # | Sửa gì | Mức |
|---|---|---|
| 1 | 🔴 **Phép kiểm rò rỉ thời gian chưa từng chạy, và nếu chạy sẽ báo xanh giả.** `leakage.kiem_khong_dung_tuong_lai` viết từ P0 nhưng không được gọi ở đâu; `build(luoi)` của g2–g5 lại bỏ qua `luoi` rồi tự đọc `panel_full.parquet` qua `lru_cache`, nên xáo dữ liệu truyền vào **không đổi một giá trị nào**. Sửa: mọi builder lấy dữ liệu **từ tham số** (`_chung.ngay_lam_viec_tu`), g1/g2 cho **tiêm nguồn sự kiện thô**. Bất biến bắt buộc: sau refactor 5 nhóm dựng lại **y hệt** từng ô | 🔴 |
| 2 | 🔴 **`rz_neo_*` / `troi_dat_*` dùng dữ liệu tương lai ở 52.643 hàng burn-in.** `_baseline_neo` tính median/IQR trên `tenure < 60` rồi áp cho **chính các hàng đó** — hàng ở tenure 5 có baseline gồm tenure 6…59. Nhóm 5 đã che từ đầu, nhóm 3 quên. Ngoài risk set nên không đổi số báo cáo, nhưng **mâu thuẫn với chính khai báo `dung_du_lieu_tuong_lai = khong`** trong manifest | 🔴 |
| 3 | 🔴 **`eps` của chế độ 🅐 là rò rỉ kép**, và đây là lỗi **do phép kiểm ở điểm 1 tìm ra chứ không phải người**. `g3._eps` tính phân vị 1% của IQR khác 0 **ngay trong `build()`, trên toàn bộ dữ liệu**: (a) rò rỉ thời gian — xáo ngày sau mốc cắt làm đổi `rz_truot_email_bytes` ở **19.490** ô trước mốc; (b) **rò rỉ locked test** — fit trên cả 40% user của test, đúng điều §12 cấm. Ba đặc trưng còn lại không lộ ra vì eps của chúng rơi đúng vào 1,0 / 1,0 / 0,25 — **lỗ hổng y hệt, chỉ là không nhìn thấy**. Sửa: đóng băng eps vào `feature_design.json`, fit **chỉ trên dev** | 🔴 |
| 4 | 🟠 **`precision@k` và `precision@k'` khởi phát xếp hạng gần như ngược nhau** (§13.4.8). Cột mạnh nhất theo R2 (`lech_mode_n_http`, 40,28%) bắt **0/42** ngày khởi phát; cả 7 cột `ewma_*`/`slope_*` cũng **0/42**. Ba cột đứng đầu về khởi phát đều là cột **cùng ngày** của nhóm 5. Hệ quả: ensemble ở bước 8 **không được** tối ưu chỉ theo `precision@k` | 🟠 |
| 5 | 🟠 **§7.1 tự mâu thuẫn**: "mỗi kênh một đơn vị" ≠ "mỗi nguồn một đơn vị" — device chiếm 2/7 trọng số dù là một kênh (§7.1b). Giữ bản 7 kênh (bất biến liên nhóm đáng giá hơn 0,75 điểm) nhưng ghi rõ và đưa bản 5 nguồn vào ablation | 🟠 |
| 6 | 🟡 **"38 ngày dương thiếu giá trị" là số cộng tay và sai** — đúng là **36**, vì cả 2 ô của g1 nằm trong 36 ô của g2. `n_o_duong_mat` từng nhóm không bao giờ được cộng. Hợp giờ do `audit_store.py` tính và `check_doc.py` canh (§13.4.7) | 🟡 |

**Điều đáng ghi nhớ nhất của vòng này:** cả ba lỗi 🔴 đều **đã tồn tại từ P0–P3** và đã đi qua 75 bài test,
hai vòng rà tài liệu, và bốn vòng phản biện mà không ai thấy. Thứ tìm ra chúng không phải là đọc kỹ hơn, mà
là **một phép kiểm hỏi đúng câu hỏi** — *"đổi tương lai có làm đổi quá khứ không?"* — chạy trên **mọi** cột
thay vì cột mà ta nghi ngờ. Lỗi `eps` đặc biệt đáng chú ý: nó chỉ lộ ra ở **một trong bốn** đặc trưng dùng
chung công thức, nên bất kỳ phép kiểm chọn mẫu nào cũng có 75% khả năng bỏ sót.

### Vòng 6 (v6 → v7) — 5 điểm, **mở lại hợp đồng đo lường có kiểm soát**

Vòng này khác mọi vòng trước: nó **đổi định nghĩa tập đánh giá**, không phải chỉnh một phép biến đổi.

| # | Sửa gì | Mức |
|---|---|---|
| 1 | 🔴 **Burn-in đánh giá 60 → 90, và `burn_in` tách thành bốn tham số.** Một hằng số đang làm **hai việc**: bộ lọc đánh giá ở `panel.risk_set` **và** vùng neo ở g3/g5 — chúng bằng nhau ở 60 vì §5.2 *thừa hưởng* con số chứ không tự chọn, nên đổi một cái là vô tình đổi cái kia. Giờ: `burn_in_danh_gia = 90` · `so_ngay_neo = 60` · `cua_so_truot = 60` · `max_ngay_xu_huong = 30`, kèm bất biến `assert`. Tên `burn_in` **bị xoá hẳn** | 🔴 |
| 2 | 🔴 **Giá trị điền tái dựng lại dải tenure** (§13.4.10) — `slope_truot_30 == 0` cho precision **98,78%**, recall **100%** của dải `60–89`. Bỏ cờ `thieu_lich_su` là **chưa đủ**; điền trung vị cũng **không cứu được** | 🔴 |
| 3 | 🔴 **Artefact `tien_xu_ly.json` hỏng im lặng** — thiếu trường `cot_song` nên `doc()` không báo lỗi (dataclass lấy default `[]`) rồi vỡ ở `ap_dung` với `KeyError`. Test round-trip cũ chạy xanh vì nó ghi/đọc một object **vừa fit** vào thư mục tạm, **không bao giờ chạm artefact production**. Đã thêm test đọc đúng tệp thật | 🔴 |
| 4 | 🟠 **`999` phá hình học ma trận** — ba cột khoảng cách chiếm **96,82%** tổng phương sai, effective dimension **2,38**. Sửa: điền trung vị + `log1p` cho cột đếm-ngày + winsorize `[−10, 10]` sau scale → **10,83** | 🟠 |
| 5 | 🟠 **Sáu cột metadata rời khỏi ma trận mô hình** theo *provenance*: 4 `scale_zero_*`, `nhom_qua_nho`, `trong_so_shrinkage`. Chúng mô tả cấu trúc tổ chức / trạng thái phép tính, và kích thước role **đã** được dùng bên trong shrinkage rồi. **109 → 88** cột | 🟠 |

**Hai điều đáng ghi nhớ của vòng này.**

Thứ nhất, **ba lỗi 🔴 đều là lỗi của phép kiểm chứ không phải của đặc trưng**: một phép kiểm chưa từng chạy
(vòng 5), một phép kiểm không chạm artefact thật, và một cổng mù với hướng âm. Đặc trưng thì phần lớn đúng.

Thứ hai, **khoảng `[bi quan · kỳ vọng · lạc quan]` đã dự đoán đúng một kết luận sẽ đổ.** v6 viết
`khac_mode_peer_n_http` có khoảng `[0,00% · 8,40% · 65,75%]` nên "gần như chắc chắn biến mất". Ngưỡng lên
9,33%, nó rơi xuống 9,20%, và **nhóm 4 giờ 0/19**. Một đại lượng mà kết luận đảo chiều khi ngưỡng nhích 1,6
điểm thì khoảng của nó phải được đọc **trước**, không phải sau.

---

## §15 — Phụ lục tái lập

| Tệp | Vai trò | Trạng thái |
|---|---|---|
| `dataset_selection/probe_feature_design.py` | sinh `feature_design.json` (thiết kế) | ✅ |
| `features/build_features.py` | dựng feature store, `--group gN` hoặc `--all` | ✅ |
| `features/audit_r2.py` | cổng điều tra R2 → `audit_r2.json` (§2) | ✅ |
| `features/audit_store.py` | kiểm kê store đã dựng → `store_summary.json` (§13.4) | ✅ |
| `ueba/preprocess.py` | hợp đồng §12 → `tien_xu_ly.json` (tham số fit trên dev) | ✅ |
| `features/feature_summary.py` | gộp cả bốn JSON + đồng hạng + cực trị → `feature_summary.json` | ✅ |
| `features/feature_audit.ipynb` | §13.2 — trình bày, **không tính lại gì**; chạy đầu-cuối 0 ô lỗi | ✅ |
| `tests/test_p0..p6_*.py` | cổng kiểm từng phase — **113** test | ✅ |
| `tests/test_p6_loi_tat.py` | cổng **lối tắt metadata** chạy trên ma trận cuối (§13.4.10) — chứng dương + chứng âm | ✅ |
| `features/feature_summary.py` → `nhanh_onset` | mẫu số **đóng băng trước** của nhánh onset-only (§11b) | ✅ |
| `docs/THREAT-FEATURES.md` | danh sách tổ hợp threat-informed, **đóng băng trước khi chạy** | ⬜ |
| `dataset_selection/check_doc.py` | đối chiếu số trong `.md` với JSON | ✅ |

```bash
cd E:\VIN_SOC\Tasks\phase2-ueba
python dataset_selection/probe_feature_design.py   # -> feature_design.json
python features/build_features.py --all            # -> features/store/g1..g5.parquet
python features/audit_r2.py                        # -> features/audit_r2.json
python features/audit_store.py                     # -> features/store_summary.json
python -c "from ueba.preprocess import chuan_bi; chuan_bi()"   # -> features/tien_xu_ly.json
python features/feature_summary.py                 # -> features/feature_summary.json
jupyter nbconvert --to notebook --execute --inplace features/feature_audit.ipynb
pytest tests/ -q                                   # -> 113 passed
python dataset_selection/check_doc.py              # -> 0 van de
```

Môi trường: conda env `tf-gpu` · pandas 2.1.0 · pyarrow.

> ⚠️ **Một hỏng chưa giải thích được — ghi lại thay vì bỏ qua.** Trong **6** lượt chạy `pytest tests/ -q`, có
> **1** lượt báo **3 failed** (`test_scaler_khong_fit_tren_test`, `test_artefact_production_...`,
> `test_hinh_hoc_khong_bi_mot_nhom_chi_phoi` — cả ba đều phụ thuộc fixture `s = TienXuLy.fit(dev, ...)`);
> **5** lượt còn lại **113 passed**. Chạy riêng tệp đó: xanh. Đã thử tái lập bằng đúng điều kiện nghi ngờ —
> **hai tiến trình pytest chạy song song** — cả hai đều **113 passed**, tức **không tái lập được**.
> Trong `preprocess` không có nguồn ngẫu nhiên nào và không plugin pytest nào xáo thứ tự, nên giả thuyết hiện
> tại là tranh chấp tài nguyên chứ không phải lỗi logic — **nhưng đó là giả thuyết, chưa phải kết luận.**
> Trước P9 phải chạy lại bộ test **có `-x` và giữ traceback đầy đủ** để bắt được thông điệp assert thật nếu
> nó tái xuất hiện. Không được báo cáo bộ test là "ổn định" cho tới lúc đó.

> **Lưu ý an toàn:** readme của CERT ghi *"Most of the domain names are randomly generated, so some may
> point to malicious websites"* → **không mở bất kỳ URL nào lấy từ dataset**.

### Vòng 7 (v7 → v7.1) — 2 điểm, **do tầng MÔ HÌNH dội ngược, không do đọc lại tài liệu**

Vòng này không sửa một cột nào. Nó sửa một **giả định** nằm dưới cả §2 mà chưa ai viết ra thành câu.

| # | Sửa gì | Mức |
|---|---|---|
| 1 | 🔴 **"Tập đặc trưng này có rò rỉ persona không" là câu hỏi THIẾU MỘT VẾ.** Trên **đúng cùng 42 cột** g3+g5, `copula` cho tập trung `role` **1,19×** còn `VAE` cho **5,55×** — chênh **4,7×** mà không cột nào đổi. Rò rỉ persona là thuộc tính của **cặp (đặc trưng × mô hình)**, không phải của tập đặc trưng. Mọi cổng ở bước 5 — R1, R2, §13.4, cổng lối tắt — đều **không thể** phát hiện, vì không cổng nào biết mô hình nào sẽ đọc dữ liệu. → **§13.6 mới** | 🔴 |
| 2 | 🟠 **`tập trung cảnh báo theo user/role` phải là guardrail BẮT BUỘC, không phải chỉ số phụ.** `CLAUDE.md` điều 8 yêu cầu điều đó từ bước 5 vì lý do lý thuyết; GĐ3 là lần đầu nó **bắt được một thứ thật**. Và thứ nó bắt không phải một đặc trưng xấu mà là một **mô hình** xấu trên đặc trưng tốt — đúng trường hợp mà mọi cổng còn lại đều mù | 🟠 |

**Điều đáng ghi nhớ nhất của vòng này:** ba vòng trước lần lượt được tìm ra bởi *người phản biện* (1–3),
*phép kiểm kê* (4), và *một phép kiểm tự động hỏi đúng câu hỏi* (5). Vòng này được tìm ra bởi **tầng ở dưới
dội ngược lên** — bước 7 đo một thứ mà bước 5 không có khái niệm để đo. Cùng khuôn mẫu với §13.5, nhưng
mạnh hơn: §13.5 còn có thể sửa ở tầng đặc trưng *(bỏ nhóm 1)*, §13.6 thì **không có gì để sửa ở tầng đặc
trưng cả** — hành động đúng nằm ở tầng mô hình, và nó đã được đăng ký trước khi thấy số.

⚠️ **Và cả hai điểm đều KHÔNG phải căn cứ để đổi manifest hay bỏ nhóm nào.** Manifest ghi *đã dựng gì*.
Xem §13.6 mục *"Điều này KHÔNG nói gì"*.
