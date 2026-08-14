# ENSEMBLE-PLAN — Tầng gộp + risk score (bước 7, P8)

> **Trạng thái:** ✅ **ĐÃ CHẠY HẾT** — P8a · P8c · P8d · **GĐ3** · **GĐ4** · **GĐ5** *(2026-08-11)*.
> 🔴 **Kết luận của bước 7 là một KẾT QUẢ ÂM, và nó được đóng theo đúng quy tắc đã đăng ký trước**:
> `copula + X1` trượt **5/7** guardrail, `p@k` **−14,07** điểm với CI95 **[−19,107 … −8,156]** nằm
> **trọn dưới 0** ⇒ `neu_khong_vuot` ⇒ **giữ `copula` đơn + top-N/ngày, sang P9**. Xem §6.13.
>
> ⚠️ *"Chạy hết thí nghiệm đã đăng ký"* **≠** *"đạt mục tiêu"*. Mục tiêu *"kết hợp nhiều thuật toán
> để phát hiện cao nhất"* **KHÔNG đạt** — và đó là một kết quả có giá trị vì nó **có kiểm định**,
> không phải một chỗ bỏ dở.
>
> ⚠️ *"Đã chạy hết thí nghiệm đã đăng ký"* **≠** *"bước 7 xong"*. Bản trước của dòng này gộp hai thứ đó
> làm một và dán nhãn ✅ — sai. Bản sau lại nói *"`--phep tham_do` không tồn tại"* sau khi nó đã được viết
> — cũng sai, theo chiều ngược lại. Trạng thái phải phân biệt **ba** mức: chưa viết · đã viết chưa chạy ·
> đã chạy.
>
> **Năm kết luận đã có:**
> ① ensemble **đạt** quy tắc đăng ký nhưng **không** chứng minh được là hơn `copula` đơn — CI của chênh
> lệch `[−1,31 … +2,39]` chứa 0 ·
> ② tầng risk score **giảm FP thật**: **+3,01** điểm precision ở cùng ngân sách, đổi lấy **4** ngày khởi phát ·
> ③ cơ chế phát cảnh báo nên là **top-N mỗi ngày** — cùng lift với ngưỡng nhưng tải bị chặn theo cấu tạo,
> còn **cooldown xoá TP tỉ lệ ~5:1** ·
> ④ 🆕 **ensemble TỔNG QUÁT** — khoảng cách in-sample ↔ OOF chỉ **+0,98** điểm; kịch bản xấu nhất đã không
> xảy ra, và tín hiệu là thật (**78,44%** không giải thích được bằng persona, cảnh báo dồn **11,3×** về
> 14 ngày trước tấn công) ·
> ⑤ 🔴 🆕 **nhưng nó TRƯỢT 2/7 guardrail về TẬP TRUNG cảnh báo**, và nguồn là `VAE`: lift `role`
> **4,88** so với **1,19** của `copula` đơn. **Gộp `VAE` vào không làm tăng phát hiện — nó kéo persona
> `role` vào.** ⇒ §1.1 dòng 1 ⇒ **nhánh `copula + vae + X` chết**.
> **Đọc trước:** [`MODEL-PLAN.md`](MODEL-PLAN.md) §3.1 *(vì sao không được báo `precision@k`
> một mình)* · §6.5 *(vì sao `precision@581` không phải ngưỡng triển khai)* · §6.8 *(vì sao
> phải gộp ĐIỂM chứ không gộp METRIC)*.
> Số liệu sinh từ `models/ket_qua/ensemble.json` qua `models/ensemble.py`.

---

## §0 — Bảng một trang

**Đây là chỗ đề bài mentor được trả lời trực tiếp:** *"kết hợp nhiều thuật toán sao cho tỉ lệ phát hiện
cao nhất đồng thời FP thấp nhất"*. Bước 6 chốt **một** mô hình đơn (`copula`); bước 7 làm hai việc bước 6
chưa động tới — **kết hợp thuật toán** và **giảm FP**.

| | |
|---|---|
| Thành phần | **`copula` + `vae` (ensemble 5 seed, gộp ĐIỂM)** — đóng băng, không chọn lại |
| Nhánh · ma trận | `ca_nhan` (g3+g5) · nghiêm ngặt |
| Gộp | **F1 — trung bình phân vị**, đăng ký trước |
| Hai đầu ra | `S_tuc_thoi` (bắt ngày khởi phát) · `S_tich_luy` (bắt chiến dịch dài) |
| Ngân sách | **hai khái niệm khác nhau** — xem §2, đây là chỗ dễ sai nhất |
| Ngân sách R3 | P8 tiêu **vòng 2/3**; locked test vẫn đóng |

⚠️ **Ba điều tài liệu này KHÔNG tuyên bố:** hệ thống chưa chứng minh được là cảnh báo **sớm** (nó là
xếp ưu tiên **cuối ngày**) · persona **chưa** bị loại trừ hoàn toàn · **chưa** biết gì về khả năng tổng
quát ngoài CERT.

---

## §1 — Đăng ký trước, và vì sao nó không phải nghi thức

`models/ket_qua/dang_ky_p8.json` + `dang_ky_lich_su.jsonl` — nhật ký **chỉ nối thêm**, mỗi dòng mang
`hash_truoc` tạo thành **chuỗi băm**. Sửa một dòng cũ sẽ làm **đứt chuỗi** và bị phát hiện.

> **Vì sao cần chuỗi băm chứ không chỉ một tệp JSON:** thấy kết quả rồi vẫn sửa JSON và băm lại được.
> Chuỗi băm làm việc đó để lại dấu vết.
>
> ⚠️ **Hạn chế phải nói rõ:** dự án **chưa phải git repo**, nên chuỗi băm là biện pháp *thay thế* chứ
> không mạnh bằng commit. Và chính việc thiếu git là lý do biến động 20,06% ở `MODEL-PLAN` §7 mục 21
> không truy lại được trạng thái mã. **Đề xuất `git init` trước P9.**

**Cấu hình chính là XÁC NHẬN.** Mọi thứ khác — F2 · F3 · R1 · R2 · R4 · `W = 14` · cooldown ·
greedy 8 mô hình · ngân sách 2/10/20 — là **sensitivity** và **không được thay** cấu hình chính sau khi
thấy nhãn.

★ **Và điều đó vừa có giá phải trả thật.** Lượt chạy đầu cho thấy **F2 (max phân vị)** hơn F1 ở **cả hai**
chỉ số chính. Nếu chọn theo bảng thì đổi sang F2 ngay. Đăng ký trước **cấm** điều đó, và cấm đúng: F2 chỉ
được nhìn *sau khi* F1 đã chốt, nên chọn nó bây giờ là chọn theo nhãn trên cùng 42 insider
(`MODEL-PLAN` §6.9). **F2 trở thành giả thuyết đăng ký trước cho P10', không phải kết quả P8.**

---

## §2 — ★ Hai khái niệm ngân sách, và nhầm chúng là lỗi đã xảy ra

| | Dùng ở đâu | Định nghĩa |
|---|---|---|
| **Ngân sách xếp hạng offline** | bảng **mô hình chính** | `k` toàn cục theo user-day: **0,8515%** số ô |
| **Năng lực xử lý hằng ngày** | bảng **vận hành** | **trần cứng** `B` cảnh báo trong **TỪNG ngày lịch** |

> 🔴 **Bản kế hoạch trước của chính tài liệu này gọi ngân sách toàn kỳ là "chính sách vận hành 5
> alert/ngày". Sai — và bằng chứng đã có sẵn:** `MODEL-PLAN` §6.5 đo được top-581 cho trung bình **1,42**
> alert/ngày nhưng **P99 = 11**, **max = 19**, và **162/410** ngày **không có** cảnh báo nào. Tổng đúng
> mà SOC có năng lực 5 alert/ngày vẫn quá tải.

**Và `B` là mức TOÀN TỔ CHỨC.** Development chỉ có ~58% dân số, nên áp thẳng `B = 5` lên dev là **cấp phát
dư** năng lực. `MODEL-PLAN` §6.5 đã cảnh báo (*"trên dev là ≈3"*) mà lượt cài đặt đầu vẫn để lọt. Mọi trần
và mọi mục tiêu độ trôi đều phải quy về **đúng phạm vi đang đo**:

```
ty_le(B)        = CFG.k_ngan_sach(B, "toan_bo") / CFG.n_o("toan_bo")     # 0,8515% o muc B = 5
k(pham_vi)      = ty_le(B) × so_o_cua_pham_vi
tran_ngay       = round( ty_le(B) × so_o / so_ngay )                     # ~3 tren dev
do_troi         = alert/ngay thuc te ÷ muc tieu CUA CHINH PHAM VI
```

⚠️ `CFG.k_ngan_sach` **đã** chuẩn hoá theo user-day — tỉ lệ trên một ô là **hằng số** qua cả ba tập
(0,3406 · 0,3407 · 0,3405 % ở `B = 2`). Việc còn thiếu chỉ là **suy sang từng horizon**, không phải định
nghĩa lại ngân sách.

---

## §3 — P8a: backtest **FIT → CALIB → TEST**

`MODEL-PLAN` §6.5 là đường cong **offline** — nó xếp hạng **toàn bộ 410 ngày** rồi lấy top-`k`, tức ngưỡng
được xác định **sau khi đã thấy điểm của cả tương lai**. §3 này không làm vậy.

```
|<--- FIT --->|<-- CALIB 60 -->|<-- TEST 40 -->|   roi truot, TEST KHONG chong lan
   hoc tien xu ly    chon nguong        dong bang tat ca,
   + copula + 5 VAE  dat B alert/ngay   chi do
```

**Ba vùng, ba vai trò — và vùng giữa là chỗ bản trước sai:**
- **FIT** — ⚠️ validation early-stopping của VAE phải nằm **trong FIT** (`VAE.fit` tách 10% **theo user**
  từ chính `X` được truyền). **CALIB không bao giờ được dùng để chọn epoch.**
- **CALIB (60 ngày)** — chấm vùng **chưa từng fit**. Điểm trên chính tập vừa fit **lạc quan có hệ thống**
  (Mahalanobis trên dữ liệu đã ước lượng hiệp phương sai từ nó), nên ngưỡng lấy ở đó sẽ lệch khi áp ra
  tương lai. **CALIB không dùng nhãn.** *(60 chứ không phải 40 để cơ chế phân vị trượt 60 ngày có đủ dữ
  liệu ngay từ ngày TEST đầu — nếu không sẽ phải vay 20 ngày từ FIT.)*
- **TEST (40 ngày)** — đóng băng tất cả, chỉ đo.

**Mốc chọn theo LỊCH, không theo nhãn.** `cuon_nghiem_ngat` bỏ mốc có `n_duong < 30` — đúng cho
**precision** (§7 mục 9: `precision@5` nhảy bậc 20 điểm) nhưng **sai** cho **tải vận hành**: alert/ngày,
P95, max, độ trôi **không cần nhãn nào**. Ở đây mọi horizon đều được báo; chỉ precision/onset mang cờ
`du_mau`.

**Bốn cơ chế, cùng ngân sách:** A ngưỡng giá trị đóng băng từ CALIB · B phân vị trượt 60 ngày đã qua ·
**C top-N mỗi ngày** *(ngân sách ổn định theo định nghĩa — là mốc phải thắng)* · D = A + cooldown 7 ngày.

⚠️ **Cooldown không tự động là "giảm FP"** — nó xoá cả cảnh báo lặp **đúng**. Phải báo tại **cùng ngân
sách** *(suất bị xoá phải được lấp lại)*, cộng số **case** duy nhất · incident recall · TP lặp bị xoá ·
FP lặp bị xoá · TTFA có chậm không.

### 🔴 Cam kết refit — chỗ dễ code sai nhất

> Mỗi horizon và **mỗi OOF fold** phải **refit từ đầu** `TienXuLy` + `copula` + **cả 5 seed VAE**.
> Cache `diem/*.npy` fit trên **toàn dev**; cắt nó ra cho từng horizon nghĩa là mô hình **đã nhìn tương
> lai** — và sidecar hash tốt đến mấy cũng không cứu được một quy trình đã sai từ gốc.

Cưỡng chế bằng **chữ ký hàm**: `tao_bo_cham(dev_fit) -> cham(dev_ap)` chỉ nhận được lát cắt FIT, nên việc
dùng cache toàn dev là **không thể**, không phải "không nên".

**Chi phí** *(VAE ~150 s/seed)*: backtest 4 horizon × 5 seed = **20 fit ≈ 50 phút** · OOF 5 fold × 5 seed
`n_lap = 1` = **25 fit ≈ 60 phút**. `n_lap = 5` sẽ là ~5 giờ ⇒ **đăng ký `n_lap = 1`**; độ nhạy theo cách
chia fold **đã đo** với copula (`23,72% [22,72–24,61]`, dải **1,89** điểm).

⚠️ **Và GĐ3 KHÔNG chạy lại backtest.** Tải vận hành của §6 phải đến từ backtest **cuộn**, nhưng P8a đã đo
đúng con số đó trên đúng cấu hình đó rồi. `chay_phan_chung` **đọc lại artefact** và **đối chiếu năm tham
số** (`B` · `f0` · `n_calib` · `n_test` · `cooldown_ngay`) trước khi dùng; lệch thì mới chạy lại và ghi
`ly_do_chay_lai` vào kết quả. Chạy lại vô điều kiện vừa trả **50 phút GPU** lần thứ hai, vừa tạo nguy cơ
báo cáo có **hai** con số tải khác nhau mà không ai biết cái nào đúng.

---

## §4 — P8b + P8c: thành phần và cách gộp

**Nhánh xác nhận đóng băng, không chọn lại.** Bằng chứng đã có từ P7: copula onset tốt nhất (**9/42**) và
incident **42/42**; VAE thắng `p@k` (**32,22% ± 4,33**); trên **ngày dương** hai bên chỉ tương quan
**0,3010**, Jaccard **0,328**, hợp bắt **279** so với 146 của copula.

**Nhánh thăm dò** — greedy, **bảng riêng**, hai cổng nối tiếp.

> 🔴 **CHƯA CHẠY, VÀ CHƯA VIẾT XONG — đính chính 2026-08-06.** Mục này mô tả nhánh thăm dò như việc **đã
> làm**. Sai: `--phep tham_do` **không tồn tại** trong CLI (`TAT_CA = {"backtest", "chinh", "rui_ro"}`), và
> hàm greedy `chon_thanh_phan` **chưa được viết**. Chỉ có `cong_hop_le_on_dinh` — đã viết, **đã có test
> đơn vị xanh**, nhưng **không chỗ nào gọi**.
>
> **Hệ quả phải nói rõ:** mọi câu dạng *"8 mô hình không còn tín hiệu bổ sung"* hiện **chưa có căn cứ**.
> Chưa ai đo độ bổ sung của bất kỳ mô hình nào ngoài cặp `copula` ↔ `vae`.
>
> ⚠️ Và cả một nhánh thí nghiệm biến mất trong khi **174 test vẫn xanh** — vì có test **đơn vị** mà không
> có test **đường ống**. Xem `MODEL-PLAN` §7 mục 29.

**Cổng ① — HỢP LỆ & ỔN ĐỊNH, không nhãn.** ⚠️ Tên cũ là *"cổng năng lực"* và tên đó **sai**: một mô hình
sinh điểm bằng **hash cố định của `(user, ngày)`** sẽ tái lập hoàn hảo, không suy biến, Spearman probe = 1,
Jaccard = 1, không dồn top-5, ổn định qua seed — **qua sạch mọi tiêu chí** mà vẫn là nhiễu. Nó chỉ loại
những thứ **hỏng về kỹ thuật**.

> 🔴 **Hai lỗi lý thuyết đã suýt lọt vào cổng này, cả hai đều được sửa bằng cùng một cách — TẬP PROBE CHUNG:**
> **(i)** so Spearman giữa hai vector điểm từ **hai mẫu bootstrap khác nhau** — các phần tử **không cùng
> đối tượng** nên con số đó vô nghĩa. **(ii)** Jaccard top-`k` **user-day** giữa hai **nửa thời gian** — một
> ngày ở nửa đầu **không thể** xuất hiện ở nửa sau nên Jaccard ≈ 0 với **mọi** mô hình và cổng sẽ **loại
> sạch**. Đúng: fit hai lần → **cả hai chấm CÙNG một tập probe**.

**Cổng ② — ĐỘ BỔ SUNG**, chỉ xét mô hình đã qua ①: greedy từ `copula`, thêm mô hình có max-Spearman với
tập hiện tại nhỏ nhất; dừng khi > 0,95 hoặc đủ 4.

⚠️ Hạn chế phải ghi: không có nhãn thì **không phân biệt được** *"khác vì bổ sung tín hiệu"* với *"khác vì
là nhiễu"*. Cổng ① thu hẹp chứ **không xoá** khoảng trống đó — đó là lý do nhánh này **thăm dò**.

**Gộp:** F1 chính, F2/F3 sensitivity. ⚠️ Gọi ba phép gộp là *"không giám sát"* chỉ đúng ở tầng **công
thức**; việc **chọn giữa chúng** bằng `p@k`/onset là **dùng nhãn**, và chọn trên toàn bộ 42 insider rồi
chạy OOF trên **cùng** 42 insider thì OOF mất tính độc lập ở tầng meta. Phát biểu đúng:

> *"Gộp **không học trọng số có giám sát**. Phép gộp được **đăng ký trước**, không chọn theo nhãn dev."*

---

## §5 — P8d: hai điểm đầu ra, và hàng đợi dưới trần ngày

| | Bắt cái gì |
|---|---|
| **`S_tuc_thoi`** = F1 | ngày khởi phát · kb1/kb3 ngắn · bùng phát tức thời |
| **`S_tich_luy`** = `Σ γⁱ·max(0, p−q)`, `W=7`, `γ=0,8` | chuỗi bất thường yếu · kb2 · rủi ro kéo dài |

**Vì sao hai chứ không một:** hai mục tiêu mâu thuẫn **về cấu tạo** — onset cần phản ứng **ngay ngày đầu**,
cộng dồn cần **lịch sử**. Ép một điểm gánh cả hai thì nó sẽ hỏng onset một cách âm thầm.

**Hai đối tượng nghiên cứu tách bạch, mỗi cái một bảng:** *mô hình chính* = `S_tuc_thoi` (ngân sách
offline) · *chính sách vận hành* = hai hàng đợi dưới trần ngày. **Không** lấy kết quả cái này kết luận
thay cho cái kia.

**Quy tắc hàng đợi — trong TỪNG ngày lịch, đăng ký trước:**
1. Trần ngày `B`; chia `(B − B//2, B//2)`, ngày lẻ và ngày chẵn **đảo nhau**.
2. Dựng hàng **instant trước** *(nó mang cổng onset)*; persistent **bỏ qua** `(user, ngày)` đã có trong
   instant — **dedup ưu tiên instant**.
3. Một hàng cạn ứng viên → **suất dư chuyển sang hàng kia, trong cùng ngày**, không bù chéo ngày.
4. **Cooldown áp SAU khi hợp nhất**; suất bị xoá được **lấp lại** từ ứng viên kế tiếp — và **lấp đúng
   hàng đã bị xoá**. *(Bản đầu lấp lại chỉ từ hàng instant → tỉ lệ 50/50 lệch thành **121/79**: cooldown
   khi đó âm thầm đổi cả **chính sách** chứ không chỉ lọc trùng lặp.)*
5. Với cơ chế ngưỡng: báo **trước trần · sau trần · số cảnh báo bị trần cắt bỏ** — đó là số ca SOC **không
   kịp xử lý**, một chi phí thật.

### Pre-roll 14 ngày thay cho điền giá trị

| | |
|---|---|
| Vùng `tenure ∈ [76, 90)` của dev | **8.196** ô · **586** user có mặt |
| **Ngày dương CÓ NHÃN** trong vùng đó | **0** |
| Đặc trưng g3 · g5 | **0 ô thiếu · 0,00% NaN** |
| User không đủ 14 ngày *(mẫu số **600** user của split)* | **15** → **cold-start báo riêng** |

⚠️ **Gọi đúng tên: "0 ngày dương CÓ NHÃN", không phải "sạch"** — `answers/` đánh dấu **hành động độc hại
cụ thể**, không đánh dấu mọi hành vi chuẩn bị (`MODEL-PLAN` §6.2, nhãn không đầy đủ).
⚠️ **Ba mẫu số phải gọi rõ mỗi lần dùng:** **600** user trong split · **584** trong risk set dev ·
**586** có mặt ở pre-roll.

→ Không cần điền gì, nên **không có** giá trị nhân tạo nào để tái dựng `tenure` — xoá lớp lỗi §13.4.10 tại
gốc thay vì canh nó. Vẫn giữ `quet_loi_tat_metadata` mỗi lượt làm cổng dự phòng.

---

## §6 — Kết quả

> Mọi số ở đây sinh từ `models/ket_qua/ensemble.json` và được `check_doc.checks_ensemble()` canh —
> **không gõ tay**.

### 6.1 — Bảng chính

Ngân sách xếp hạng offline `k` = **1.230** ô *(= 5 alert/ngày toàn tổ chức, quy về dev)*.

| | `copula` | **ensemble F1** | ngưỡng đăng ký |
|---|---:|---:|---|
| `p@k` | **25,37%** | **25,85%** | ≥ 25,37% |
| onset *(precision@42)* | **9/42** | **8/42** | ≥ 8/42 ← **sát biên** |
| incident recall | **42/42** | **42/42** | ≥ 41/42 |
| macro recall | **68,82%** | **67,11%** | ≥ 65,0% |
| recall kb1 | **89,80%** | **91,84%** | giảm ≤ 10 điểm |
| recall kb2 | **50,00%** | **51,15%** | giảm ≤ 10 điểm |
| recall kb3 | **66,67%** | **58,33%** | ← giảm **8,33**, **sát biên** |
| top5 user chiếm | **8,54%** | **11,06%** | ≤ 12% ← **sát biên** |
| `lift_role` | **1,18×** | **1,22×** | ≤ 2,0× |

**Đạt toàn bộ 7 dòng guardrail.** Nhưng bảng này chỉ trả lời **phát biểu thứ nhất**, và phát biểu thứ hai
cho câu trả lời **ngược lại**:

### ★★ Paired bootstrap theo cụm user — CI của **CHÊNH LỆCH**, 1.000 lần

| | |
|---|---|
| chênh lệch quan sát | **+0,49** điểm |
| trung bình bootstrap | **+0,22** điểm |
| **CI95 của chênh lệch** | **`[−1,31 … +2,39]`** — **chứa 0** |
| tỉ lệ lần tái lấy mẫu ủng hộ ensemble | **53,0%** — gần như tung đồng xu |

| | (a) đạt quy tắc đăng ký | (b) có bằng chứng thống kê rằng ensemble **hơn** copula |
|---|---|---|
| | **CÓ** | ❌ **KHÔNG** |

> ★ **Kết luận trung thực của bảng chính: ensemble F1 ĐẠT quy tắc đã đăng ký, nhưng KHÔNG chứng minh được
> là hơn `copula` đơn ở ngân sách vận hành.** Hai phát biểu này khác nhau, và trộn chúng lại là cách một
> kết quả vô nghĩa được trình bày thành một cải tiến.

⚠️ **Ba trong bảy dòng nằm sát biên**, và `+0,49` điểm `p@k` chỉ tương đương **6 cảnh báo trên 1.230** —
nhỏ hơn cả bề rộng CI. Đổi lại ensemble **mất 1 ngày khởi phát** và **1 ngày kb3**.

⚠️ **Và đây chính là chỗ CI biên đánh lừa:** hai CI biên `[16,75–33,09]` và `[16,58–34,12]` rộng ~16 điểm,
trong khi CI của **chênh lệch** chỉ rộng **3,7** điểm. Nếu đọc CI biên thì kết luận *"không phân biệt được"*
đúng **vì lý do sai** — CI của chênh lệch hẹp hơn **bốn lần**, và nó vẫn chứa 0.

⚠️ **`p@k` guardrail rất giòn: `1/1.230 = 0,0813` điểm.** Ensemble có thể đạt/trượt vì vài ô. Và **không**
được suy phát biểu (b) từ việc hai CI **biên** chồng nhau — hai mô hình chấm trên **cùng** một tập nên sai
số tương quan mạnh; phải lấy CI của **chênh lệch** trên **cùng mẫu tái lấy**.

### 6.2 — ★ Lợi thế của ensemble nằm ở **đỉnh xếp hạng**, không ở ngân sách vận hành

`MODEL-PLAN` §6.8 đo tại `k = 581` (số ngày dương) cho chênh lệch **lớn**; tại `k = 1.230` — ngân sách vận
hành thật — chênh lệch còn **+0,49** điểm với **CI chứa 0**.

⇒ Ensemble giỏi ở **đỉnh bảng xếp hạng**, chỗ mà SOC thật **không hoạt động**. Đây đúng là lý do
`MODEL-PLAN` §6.5 tồn tại (*"`precision@581` không phải ngưỡng triển khai"*), và giờ nó có số.

⚠️ Đây là kết quả **bất lợi** cho hướng đi của bước 7, và nó được báo cáo **nguyên vẹn** — không đổi ngân
sách về `k = 581` để lấy con số đẹp hơn. Đổi ngân sách **sau khi** thấy nhãn chính là điều §1 cấm.

### 6.3 — ★★ Tầng risk score: **có giảm FP thật**, và đây là câu trả lời cho đề bài

Trần **3 cảnh báo/ngày** *(= 5/ngày toàn tổ chức, quy về dev)*. Đối chứng bắt buộc là **hàng tức thời một
mình, dưới cùng trần** — thiếu nó thì không tách được *chi phí của trần* khỏi *chi phí của hàng tích luỹ*.

| tại **cùng** 1.229 cảnh báo | precision | onset **recall** | incident | macro | kb1 / kb2 / kb3 |
|---|---:|---:|---:|---:|---|
| ⭐ **chỉ hàng tức thời** *(đối chứng)* | 19,61% | **33/42** | **42/42** | 60,94% | 87,76 / 36,73 / 58,33 |
| **R3 gộp** *(cấu hình chính)* | **22,62%** | 29/42 | **42/42** | **62,08%** | 83,67 / 44,23 / 58,33 |
| R1 gộp | 20,26% | 28/42 | 41/42 | 57,14% | 73,47 / 39,62 / 58,33 |
| R2 gộp | 15,46% | 28/42 | 41/42 | 50,64% | 73,47 / 28,46 / 50,00 |
| R4 gộp | 19,61% | **33/42** | **42/42** | 60,94% | 87,76 / 36,73 / 58,33 |

★ **R3 mua được `+3,01` điểm precision ở CÙNG ngân sách — tức ~37 cảnh báo giả ít hơn trên 1.229.** Đó
đúng là vế *"FP thấp nhất"* của đề bài, và nó là kết quả **dương** đầu tiên của bước 7.

⚠️ **Giá phải trả nói rõ, không giấu:** onset recall **33 → 29** ngày *(mất 4)*, và `kb1` **87,76 → 83,67%**.
Đổi lại `kb2` **36,73 → 44,23%**. Đây là một **đánh đổi**, không phải một cải tiến thuần.

### 6.4 — Hàng tích luỹ làm đúng việc của nó, và **chỉ** việc đó

| R3, mỗi hàng ~614 cảnh báo | precision | onset recall | incident | **kb2** |
|---|---:|---:|---:|---:|
| hàng **tức thời** | **23,74%** | **28/42** | **41/42** | 20,00% |
| hàng **tích luỹ** | 21,50% | **1/42** | 23/42 | **24,23%** |

**Hàng tích luỹ bắt `kb2` tốt hơn hàng tức thời (24,23% vs 20,00%)** — đúng thứ nó được thiết kế để bắt,
vì kb2 kéo **45–59 ngày**. Nhưng nó bắt **1/42** ngày khởi phát và chỉ **23/42** insider.

⇒ Xác nhận bằng số cái §5 nói theo lý thuyết: **hai mục tiêu mâu thuẫn về cấu tạo**, và tách làm hai đầu ra
là đúng. Ép một điểm gánh cả hai thì phần onset sẽ hỏng âm thầm.

### 6.5 — ⚠️ R4 gần như **suy biến** về chính điểm tức thời

`R4 = max(E_t, γ·R_{t−1})` *(Codex đề xuất)* cho **mọi** chỉ số gộp **trùng khít** với đối chứng chỉ-tức-thời.
Đo lại chồng lấn danh sách cảnh báo:

| | chồng lấn với "chỉ tức thời" | Spearman(`S_tich_luy`, `S_tuc_thoi`) |
|---|---:|---:|
| **R3** | **63,5%** *(781/1.229)* | **0,6799** |
| **R4** | **91,0%** *(1.118/1.229)* | 0,7200 |

Vì `max()` bị **chi phối bởi phần vượt ngưỡng của chính hôm nay** ở vùng đỉnh, R4 gần như là một phép biến
đổi đơn điệu của điểm tức thời → nó **không phải tín hiệu thứ hai**. Bản tổng có suy giảm (R3) mới thực sự
mang thông tin khác. Đây là lý do R3 được đăng ký làm chính, và lần này lý do lý thuyết **khớp với số đo**.

⚠️ **Ghi lại vì nó không phải luôn đúng:** trong bốn biến thể, biến thể **được đăng ký trước lại là biến
thể tốt nhất**. Đó là may, không phải bằng chứng rằng cách chọn của ta tốt — R2 (`p 15,46%`, hàng tích luỹ
chỉ **7,17%**) cho thấy khoảng cách giữa các biến thể là rất lớn.

⚠️ **Hai chỉ số cùng tên "onset" ở lượt 1 — lỗi đặt tên của công cụ, đã sửa:** `--phep chinh` báo
**precision@42**, `--phep rui_ro` báo **recall**. Không so được với nhau. Nay là
`onset_recall_n` / `onset_recall_k`.

### 6.6 — ★★ P8a: backtest ngưỡng **online** — cơ chế đơn giản nhất thắng

4 horizon **rời nhau**, mỗi horizon refit đủ `TienXuLy` + copula + **5 seed VAE** trên vùng FIT của nó.

#### (i) 🔴 Độ trôi đi **XUỐNG**, không phải lên — và tệ dần

| cơ chế | `do_troi` qua 4 horizon *(mục tiêu = 1,00)* | max alert/ngày |
|---|---|---|
| **A** ngưỡng giá trị đóng băng | **0,98 → 1,09 → 0,71 → 0,39** | **16 · 11 · 9 · 6** |
| **B** phân vị trượt 60 ngày | 1,03 → 1,08 → 0,78 → 0,60 | 16 · 11 · 9 · 6 |
| **C** top-N mỗi ngày | **1,19 → 0,99 → 0,98 → 1,02** | **5 · 5 · 4 · 4** |
| **D** = A + cooldown 7 ngày | 0,78 → 0,63 → 0,51 → 0,35 | 15 · 7 · 7 · 6 |

⚠️ **Ngược với dự đoán của chính §3.** Kế hoạch viết *"nếu `do_troi` của A lớn (≫ 1) thì 5 alert/ngày là
không dùng được"*. Thực tế nó **nhỏ hơn 1 và ngày càng nhỏ**: đến horizon 4 hệ thống chỉ phát **39%** khối
lượng dự định. Đó không phải quá tải mà là **năng lực analyst bị bỏ phí** và bỏ sót phát hiện. Trôi xuống
cũng là trôi.

#### (ii) ★ Vấn đề thật là **BURST**, và top-N/ngày giải quyết nó theo cấu tạo

Mục tiêu ~**3** alert/ngày. Cơ chế ngưỡng vẫn tạo ra ngày **16 cảnh báo** — gấp **5×** mục tiêu, đúng hình
dạng mà `MODEL-PLAN` §6.5 đo được (max **19**) và là lý do §2 tách hai khái niệm ngân sách. **C không bao
giờ vượt 5**, và `do_troi` của nó phẳng.

#### (iii) ⚠️ Precision thô **không so được** giữa các horizon — phải dùng lift

| horizon | nền | so với dev | **A** | **C** |
|---|---:|---:|---|---|
| 2010-12-03 | 0,382% | 0,95× | 34,57% · lift **90,4×** | 33,33% · lift **87,2×** |
| 2011-01-12 | 0,666% | **1,66×** | 42,53% · lift **63,9×** | 39,58% · lift **59,4×** |
| 2011-02-21 | 0,581% | 1,44× | 40,54% · lift **69,8×** | 38,00% · lift **65,4×** |
| 2011-04-02 | 0,072% | 0,18× | `du_mau = false` | `du_mau = false` |
| *in-sample toàn dev @1.230* | 0,402% | 1,00× | *25,85% · lift **64,3×*** | |

**42,53% trông hơn hẳn 25,85% nhưng không phải vậy** — nền của horizon đó cao **1,66×**. Quy về **lift** thì
mọi horizon nằm trong **59–90×**, cùng bậc với in-sample **64,3×**. Đọc precision thô giữa các kỳ có nền
khác nhau là cách tự thấy mình tiến bộ mà không có gì tiến bộ.

#### (iv) 🔴 Cooldown **không giảm FP — nó xoá TP**, tỉ lệ ~5:1

| horizon | A | → D | mất TP | bỏ FP |
|---|---|---|---:|---:|
| 2010-12-03 | 28 TP / 53 FP | 13 TP / 50 FP | **−15** | −3 |
| 2011-01-12 | 37 TP / 50 FP | 17 TP / 45 FP | **−20** | −5 |
| 2011-02-21 | 30 TP / 44 FP | 14 TP / 42 FP | **−16** | −2 |

Precision sập **34,57 → 20,63%** · **42,53 → 27,42%** · **40,54 → 25,00%**. **Cơ chế:** insider tấn công
**nhiều ngày liên tiếp** (kb2 kéo **45–59 ngày**), nên cooldown 7 ngày/user xoá đúng những **TP lặp**.
FP thì phân tán trên nhiều user khác nhau nên gần như không bị chạm.

⇒ Xác nhận bằng số điều §3 mới chỉ cảnh báo định tính. Và mạnh hơn: ở dữ liệu này cooldown **không phải
"không tự động giảm FP"** mà là **có hại rõ rệt**.

#### (v) ★ Khuyến nghị vận hành: **top-N mỗi ngày**

| | lift | tải |
|---|---|---|
| A · B *(ngưỡng)* | 63,9 – 90,4× | ⚠️ **burst tới 16/ngày**, trôi xuống **0,39** |
| **C** *(top-N/ngày)* | 59,4 – 87,2× | ✅ **≤ 5/ngày**, `do_troi` **0,98 – 1,19** |
| D *(cooldown)* | — | ❌ xoá TP tỉ lệ 5:1 |

**Lift của C nằm trong sai số của A/B, nhưng tải thì bị chặn theo cấu tạo.** §3 đăng ký C là *"mốc phải
thắng"* — hoá ra **chính nó thắng**. Cơ chế đơn giản nhất, không tham số, không cần hiệu chỉnh lại theo
thời gian, là cơ chế nên dùng.

### 6.8 — ★★ Ensemble bỏ sót cả một **trục thiết kế** — giả thuyết cho kết quả âm

Ensemble ghép `copula` và `vae` — **cả hai** trên ma trận **`goc`** + nhánh **`ca_nhan`**. Nhưng
`MODEL-PLAN` **§3.4 đã đo từ P7a**: *"rank **đổi LOẠI tín hiệu**, không đổi chất lượng — 59 cột phương sai
cao ↔ **'đang bị tấn công'**; 29 cột phương sai thấp ↔ **'ngày khởi phát'**"*.

Số liệu khớp: trong **32** cấu hình *tất định · contamination ①*, cấu hình đã chốt xếp **hạng 5** về onset,
và **cả 4 cấu hình trên nó đều dùng `rank`** — xem bảng đầy đủ kèm lý do loại từng cái ở `MODEL-PLAN` §5.1.

> ⚠️ **Đây là GIẢ THUYẾT, không phải nguyên nhân đã chứng minh.** Cấm viết *"ensemble rỗng VÌ hai mô hình
> cùng một góc"*. Hai mô hình đó vẫn khác nhau đáng kể — Spearman **chỉ 0,3010** trên ngày dương. Có ít
> nhất **bốn** cách giải thích khác chưa loại trừ:
>
> 1. **F1 trung bình phân vị làm loãng đỉnh onset của copula** — copula mạnh onset, VAE yếu onset;
> 2. VAE mạnh `p@k` nhưng yếu onset ⇒ hai thế mạnh **triệt tiêu** nhau chứ không cộng;
> 3. ngân sách **`k = 1.230`** xoá lợi ích ở đầu bảng *(đã đo: chênh lệch lớn ở `k = 581`)*;
> 4. **42 insider** ⇒ `+0,49` điểm nằm hoàn toàn trong nhiễu.
>
> Cách viết đúng: *"Một hạn chế cấu trúc **có thể** giải thích kết quả âm là cả hai thành phần cùng dùng
> ma trận gốc; giả thuyết này sẽ được kiểm bằng ensemble chéo ma trận, **có ngưỡng dừng viết trước**."*

⚠️ **HAI THANG `k` — không được đọc lẫn.** Bảng xếp hạng onset ở `MODEL-PLAN` §5.1 dùng **`k = 581`**
*(số ngày dương — thang so sánh mô hình của P7a)*; mọi ngưỡng của vòng thăm dò tới dùng **`k = 1.230`**
*(ngân sách vận hành)*. Cùng cấu hình `copula` cho **24,96%** ở thang đầu và **25,37%** ở thang sau.

### 6.10 — GĐ3: kết quả **ngoài mẫu**, và một kết luận đổi

> ⚠️ Nền là `copula` **OOF** — cùng fold, cùng ô. Bảng in-sample chỉ dùng đo khoảng cách, **không** được chấm guardrail (§7 mục 15).

| user-OOF 5 fold, `k` = 1.230 | `p@k` | onset | incident | macro | top-5 user | lift `role` | guardrail |
|---|---|---|---|---|---|---|---|
| `copula` *(nền)* | **24,72%** | **9/42** | 42/42 | 68,31% | 9,43% | 1,19 | — *(là nền)* |
| `VAE` 5 hạt giống | **27,72%** | **5/42** | 42/42 | 68,58% | 14,80% | 5,55 | ❌ trượt **onset, top5, lift_role** |
| **`F1` = ensemble** | **24,88%** | **9/42** | 42/42 | 66,34% | 12,36% | 4,88 | ❌ trượt **top5, lift_role** |

**Ngưỡng tuyệt đối:** top-5 user ≤ **12,00%** · lift `role` ≤ **2,00** · onset ≥ **8/42** · incident ≥ **41/42** · macro ≥ **65,00%**.

#### Ba điều đo được

**1. Ensemble TỔNG QUÁT — kịch bản xấu nhất đã không xảy ra.** Khoảng cách in-sample ↔ OOF chỉ **+0,65** điểm với `copula`, **+0,98** với `F1`, **+2,76** với `VAE` (25,85% → 24,88%). Không có sụp đổ. Câu hỏi trung tâm của GĐ3 được trả lời: con số cũ **không** phải sản phẩm của việc mô hình nhớ dữ liệu.

**2. Nhưng ensemble không mua được gì.** `F1` hơn `copula` đúng **+0,16** điểm `p@k` và onset **bằng nhau** (9/42 so với 9/42). Yếu hơn cả mức in-sample vốn đã có CI chứa 0. ⇒ **Kết quả âm nay được xác nhận ngoài mẫu.**

**3. 🔴 Và nó TRƯỢT 2/7 guardrail — cả hai đều về TẬP TRUNG cảnh báo.** `F1` dồn **12,36%** cảnh báo vào 5 user *(trần 12,00%)* và lift `role` **4.88** *(trần 2,00)* — trong khi `copula` ở **9,43%** và **1.19**. Nguồn nhìn rõ: `VAE` một mình còn tệ hơn (14,80% và 5.55), và mất **4/42** ngày khởi phát. **Gộp `VAE` vào không làm tăng phát hiện — nó kéo persona `role` vào.**

#### Phản chứng ① — tín hiệu là thật

Xáo ngày trong từng user, 200 lần: precision thật **24,88%** → xáo **5,36%**. ⇒ **78,44%** tín hiệu **không** giải thích được bằng persona. Đây là con số mạnh nhất của bước 7, và nay nó đứng trên điểm **ngoài mẫu**.

#### Phản chứng ② — cảnh báo dồn về **ngay trước** ngày tấn công

| Khoảng cách tới ngày tấn công | số ô | cảnh báo | tỉ lệ ô bị cảnh báo | insider tạo ra |
|---|---:|---:|---:|---:|
| **1-14** ngày | 408 | 44 | **10,78%** | 21/42 |
| **15-30** ngày | 467 | 5 | **1,07%** | 3/42 |
| **31-60** ngày | 790 | 9 | **1,14%** | 4/41 |
| **>60** ngày | 3.470 | 33 | **0,95%** | 13/35 |

Trong **14 ngày trước** khi tấn công bắt đầu, **10,78%** số ô bị cảnh báo — so với **0,95%** ở vùng xa hơn 60 ngày, tức **11,3×**. Và 21/42 insider có ít nhất một cảnh báo trong cửa sổ đó.

> ★ Đây là bằng chứng **thời gian**, độc lập với ①. ① nói tín hiệu không phải persona; ② nói nó **đúng lúc**. Một mô hình chỉ học *"người này đáng ngờ"* sẽ cảnh báo đều suốt 410 ngày, không dồn về cửa sổ 14 ngày.

⚠️ Nhưng nó **không** nói mô hình phát hiện *sớm*: ngày khởi phát vẫn chỉ **9/42**. Cảnh báo dồn về vùng gần tấn công **không** đồng nghĩa bắt được **ngày đầu tiên**.

#### Phản chứng ⑤ — tập trung cảnh báo, và vì sao nó làm `F1` trượt

| | |
|---|---:|
| user bị chạm | **215** / 584 (**36,82%**) |
| cảnh báo nhiều nhất về **một** user | **49** |
| 5 user nhiều nhất chiếm | 152/1,230 = **12,36%** *(trần 12,00%)* |
| `role` tập trung nhất | **ITAdmin** — 230 cảnh báo, lift **4,88** *(trần 2,00)* |

**230/1.230 cảnh báo rơi vào một `role` duy nhất.** Đây chính là dạng rò rỉ persona mà `Weaknesses.md` §7 đo được **75,7%** và §2/R2 sinh ra để chặn — nhưng R2 là cổng **đơn biến**, nên nó không thấy. Xem `FEATURE-PLAN.md` §13.6.

#### Tải vận hành *(chẩn đoán — không phải tải thật)*

Trên 410 ngày lịch: trung bình **3,0** cảnh báo/ngày, nhưng P99 = **12**, max = **18**, và **81** ngày không có cảnh báo nào.

> ⚠️ Đây là **ngưỡng offline** — xếp hạng cả 410 ngày rồi lấy top-k, tức chọn ngưỡng **sau khi** thấy điểm của tương lai. **Không phải tải triển khai được.** Tải thật lấy từ `backtest_van_hanh` (P8a, dùng lại — cùng cấu hình), và nó là lý do §6.5 chốt **top-N mỗi ngày**.

**Đường cong ngân sách** *(cùng điểm OOF)*:

| ngân sách | `k` | `p@k` | recall ngày |
|---|---:|---:|---:|
| 2 alert/ngày | 492 | **29,47%** | 24,96% |
| 5 alert/ngày | 1.230 | **24,88%** | 52,67% |
| 10 alert/ngày | 2.459 | **16,27%** | 68,85% |
| 20 alert/ngày | 4.919 | **9,58%** | 81,07% |
#### Bảng quyết định §1.1 rơi vào dòng nào

Đăng ký định nghĩa *"sụp"* = **trượt ≥ 1 trong 7 guardrail trên số OOF**. `copula` qua sạch cả năm ngưỡng tuyệt đối; `VAE` trượt 3; `F1` trượt 2.

> ⇒ **Dòng 1: *"copula ổn · VAE và F1 sụp ⇒ vấn đề ở VAE"*.** Hệ quả đã đăng ký trước: **bỏ nhánh `copula + vae + X`**. Nhánh ba mô hình của GĐ5 **chết** — không phải vì số xấu, mà vì một quy tắc viết ra **trước khi** thấy số.

⚠️ Dòng 3 *("F1 ≈ copula, không hơn"）* **cũng** mô tả đúng bức tranh `p@k`. Hai dòng không loại trừ nhau như bảng đã viết — đó là một khiếm khuyết của chính đăng ký, ghi nhận ở §7 mục 27. Dòng 1 là dòng **mang hệ quả** và điều kiện của nó được thoả **đúng nguyên văn**, nên nó được áp dụng.

★ **`copula + X1` vẫn là ứng viên chính** — nó đã được khoá ở §1.2 **trước** và **không phụ thuộc** kết quả này. Đó chính là lý do quy tắc đó tồn tại: nếu để GĐ3 chọn ứng viên chính thì ta vừa đưa label-dependence vào thiết kế.

---

### 6.12 — GĐ4: sàng đối tác **không nhãn**, và hạt giống phải đổi

> ⚠️ Toàn bộ mục này **không nhìn nhãn**: tiến trình nạp qua `nap_khong_nhan` (`khoa_risk_set.parquet` + feature store), và `tap_trung_khong_nhan` `assert` không có `y_event`/`la_insider`/`kich_ban`.

#### 🔴 Hạt giống đã đăng ký **trượt cổng ①**

Lượt chạy đầu dừng ngay ở ứng viên thứ nhất: `copula/goc/ca_nhan/tho/c1` — **cấu hình sản xuất chốt ở bước 6** — trượt tầng 4A. Không phải NaN, không phải suy biến, không phải bất định. Nó trượt đúng một mục: **tập trung cảnh báo**.

| | giá trị | ngưỡng | |
|---|---:|---:|---|
| `tai_lap` | True | — | ✅ |
| `co_nan` | False | — | ✅ |
| `ty_le_phan_biet` | 0,2738 | ≥ 0,01 | ✅ |
| **`top5_ty_le`** | **0,2800** | ≤ 0,25 | ❌ |

**Ngưỡng không sai hiệu chuẩn.** Đo `top5` của cả 48 ứng viên chạy được: trung vị **0,2055**, **30/48** qua. Hạt giống xếp thứ **34/48** từ thấp lên — nó ở nửa tệ hơn.

**Và có một mẫu hình hệ thống:**

| `bien_doi_diem` | trung vị `top5` | qua ngưỡng |
|---|---:|---:|
| **`khoi_phat`** | **0,1418** | **24/24** |
| `tho` | 0,3400 | 6/24 |

> ★ `diem_khoi_phat` **phân tán cảnh báo theo cấu tạo** — nó chuẩn hoá mỗi user so với trung vị trượt của **chính họ**, nên một người vốn luôn cao thôi không còn chiếm bảng. Đây là bằng chứng thứ ba về cùng một trục, ba giao thức độc lập: §6.10 *(có nhãn, OOF)* · `FEATURE-PLAN` §13.6 *(cặp đặc trưng × mô hình)* · và đây *(score transform, hoàn toàn không nhãn)*.

⚠️ Phép đo này **không nói gì về chất lượng phát hiện** — nó không nhìn nhãn.

⇒ `dang_ky_p8d.json` đổi hạt giống sang `copula/goc/ca_nhan/khoi_phat/c1` *(chỉ đổi một trục)*, băm **trước** khi chạy lại. ⚠️ **Đổi hạt giống KHÔNG xoá phát hiện**: cấu hình sản xuất không qua nổi cổng ổn định không-nhãn của chính dự án, và đó là một kết luận về **bước 6** phải báo mentor.

#### Kết quả cổng ①

| | số ứng viên |
|---|---:|
| ✅ **qua cổng** | **27**/56 |
| ✗ trượt 4A *(tập trung / suy biến)* | 18 |
| ✗ trượt 4B *(bootstrap)* | 3 |
| ⊘ **loại vì CẤU TRÚC** *(`lof`)* | 8 |

⚠️ **`lof` không loại vì điểm — nó loại vì thuật toán.** LOF transductive chỉ chấm được **chính tập đã fit**, trong khi cổng ① fit trên FIT rồi chấm PROBE, hai tập **rời nhau theo thiết kế**. Đăng ký p8b đếm 56 khi giả định cả 7 mô hình đều chạy được giao thức này — một **giả định sai chưa ai kiểm trước khi chạy**. Thực tế: **48** chạy được.

**Trong 27 ứng viên qua cổng:** `khoi_phat` 22 · `tho` 5  |  `rank` 16 · `goc` 11  |  `day_du` 14 · `ca_nhan` 13

#### Shortlist

| | `candidate_id` | họ | `ρ` bootstrap | Jaccard thời gian | `top5` |
|---|---|---|---:|---:|---:|
| **X1** *(chính)* | `hbos/rank/day_du/khoi_phat/c1` | `cdf` | 0,9859 | 0,7477 | 0,2042 |
| `X2` *(sensitivity)* | `knn/rank/day_du/khoi_phat/c1` | `khoang_cach` | 0,9499 | 0,6322 | 0,1021 |

`X2` thuộc **họ thuật toán khác** `X1` — đúng ràng buộc §1.6. Cả hai đều `khoi_phat`, đều `rank/day_du`.

⚠️ **Greedy chọn theo ĐỘ KHÁC BIỆT, không theo chất lượng.** `X1` chưa được chấm bằng bất kỳ chỉ số có nhãn nào — đó là việc của GĐ5.

#### 🔴 Vấn đề mở: cổng ① chưa tái lập được giữa hai tiến trình

Hai lượt chạy GĐ4 trên **cùng mã, cùng dữ liệu** khác nhau **đúng 2/56** — cả hai đều `iforest/goc/ca_nhan` (`tho` và `khoi_phat`), lượt đầu **DAT**, lượt sau **trượt 4B** (`ρ` = 0,8963 và 0,7878 so với ngưỡng 0,90).

Đo riêng cùng cấu hình đó **6 lần liên tiếp qua 2 tiến trình**: `ρ` = **0,998100997** ở cả 6, `md5` của cả hai vector điểm giống hệt. Con số đứng riêng **không khớp lượt chạy đầy đủ nào** — nên có thứ gì đó trong ngữ cảnh chạy đầy đủ làm đổi kết quả, và **tôi chưa xác định được là gì**.

> ⚠️ `tai_lap` của tầng 4A chỉ kiểm **trong cùng tiến trình** (`d1 == d2`). Nó xanh trong khi tái lập **giữa các tiến trình** hỏng. Cùng lớp với flake `test_p6_tuong_lai[g2]` đang **chặn P9**.

★ **Kết quả chọn KHÔNG bị ảnh hưởng:** `X1`/`X2` **giống hệt** ở cả hai lượt, và hai ứng viên bập bênh đều không được chọn. Nhưng cổng không tái lập được thì mọi con số của nó chỉ đúng *cho lượt chạy đó* — phải giải quyết trước P9.

---

### 6.13 — ★★ GĐ5: **đóng P8 với kết luận âm**, và một lỗ hổng cấu trúc của cổng không-nhãn

> Ứng viên chính đã khoá ở §1.2 **trước** mọi kết quả: `copula + X1`, với `X1 = hbos/rank/day_du/khoi_phat/c1` do GĐ4 chọn **không nhìn nhãn**. Chấm bằng **OOF 5 fold**, nền `copula_OOF` *(`dang_ky_p8c` mục 3)*.

| user-OOF 5 fold, `k` = 1.230 | `p@k` | onset | incident | macro | top-5 | lift `role` |
|---|---:|---:|---:|---:|---:|---:|
| `copula` *(nền)* | **24,72%** | 9/42 | 42/42 | 68,31% | 9,43% | 1,19 |
| `X1` một mình | **4,39%** | 3/42 | 27/42 | 38,10% | 16,91% | 1,24 |
| **`copula + X1`** | **10,65%** | 11/42 | 40/42 | 49,44% | 10,65% | 1,18 |

> 🔴 **TRƯỢT 5/7 guardrail**: `p@k` · `incident` · `macro` · `kb2` · `kb3`.
>
> Paired bootstrap trên **chênh lệch**: **-14,065** điểm, CI95 **[-19,107 … -8,156]** — **toàn bộ nằm dưới 0**. Đây không phải *"không có bằng chứng cải thiện"* như §6.1; đây là **bằng chứng mạnh về một sự suy giảm**.

⇒ Áp đúng điều đã đăng ký ở `neu_khong_vuot`: **giữ `copula` đơn + top-N/ngày, đóng P8 với kết luận âm, sang P9. Không mở thêm mô hình vô hạn.**

#### ★★ Vì sao điều này xảy ra — và nó là lỗi **cấu trúc**, không phải xui

`ENSEMBLE-PLAN` §7 **mục 1** *(viết từ 2026-08-06)* đã ghi chính xác nguy cơ này:

> *"Đo độ khác biệt mà không có cổng nào chặn mô hình yếu. Không cần giả thuyết: `hbos` có thật, `p@581` = **6,02%** — **dưới** trần persona 9,33% — onset **0,00%**, incident **10/42**."*

**Và GĐ4 chọn đúng `hbos`.** Cổng ① được thêm vào để sửa mục 1, nhưng nó chỉ chặn được mô hình **suy biến / bất ổn** — nó **không thể** chặn mô hình **yếu**, vì đo yếu cần **nhãn**, mà GĐ4 theo thiết kế không được nhìn nhãn.

> ★★ **Không thể sàng chất lượng khi không có nhãn.** Một phép tìm kiếm đa dạng không-nhãn sẽ vui vẻ chọn một mô hình yếu, vì *"khác `copula` nhất"* và *"tệ nhất"* thường là **cùng một hướng** — mô hình càng ít bắt được tín hiệu thật thì điểm của nó càng ít tương quan với `copula`.
>
> Bản sửa cho mục 1 *(thêm cổng ổn định)* **không giải quyết vấn đề mục 1 nêu ra**. Nó chỉ đổi *"chọn mô hình hỏng"* thành *"chọn mô hình yếu nhưng ổn định"*.

Bằng chứng trực tiếp: `X1` một mình đạt `p@k` **4,39%** — bằng khoảng **1/6** `copula`, và **dưới** cả nền 0,4003% nhân lift. Nó qua cổng ① với `ρ` bootstrap 0,9859 và Jaccard thời gian 0,7477: **rất ổn định, và ổn định ở chỗ sai**.

#### Bốn dòng ablation *(chẩn đoán — `eligible_for_promotion: false`)*

| `copula` + … | `p@k` | onset | lift `role` | phép thêm | Δ so với dòng trên |
|---|---:|---:|---:|---|---|
| goc/ca_nhan/tho | 24,72% | 9/42 | 1,19 | moc | — |
| → rank | 25,45% | 9/42 | 1,21 | doi ma tran | `p@k` +0,73 · onset +0 |
| → + day_du | 24,07% | 8/42 | 1,13 | doi nhanh dac trung | `p@k` -1,38 · onset -1 |
| → + khoi_phat | 23,82% | 10/42 | 1,17 | doi bien doi diem | `p@k` -0,24 · onset +2 |

Nhánh `day_du` **lấy đi 1,38** điểm; `khoi_phat` gần như trung tính về `p@k` nhưng **+2** ngày khởi phát.

🔴 ~~★ **Trục `rank` là thứ duy nhất mua được gì**: `+0,73` điểm, đúng chiều giả thuyết §6.8.~~ **Câu này đã bị bác — xem §7 mục 39.** `copula/rank` và `copula/goc` là **gần như cùng một mô hình** *(Spearman 0,9946–0,9991, trùng top-`k` 97,8% – 100,0%)*, vì copula Gauss **đã là** một phép đổi thứ hạng: `rank(rank(x)) = rank(x)`. `+0,73` ở `k`=1.230 ≈ **9 ô** — đúng quy mô nhiễu của **quy ước đồng hạng**, không phải một cải thiện mô hình. ⇒ Trục `rank` **không** mua được gì **cho `copula`**; nó chỉ có nghĩa với các mô hình dựa trên **khoảng cách** *(xem `co_ban.MaTranThuHang`)*.

⚠️ **Bốn dòng này KHÔNG được thăng cấp** — khoá `eligible_for_promotion: false` gắn cùng dòng với con số. Thiếu nó, bảng ablation lại thành một vòng tìm cấu hình bằng nhãn, đúng điều R3 cấm. Dòng `→ rank` **hấp dẫn nhưng không phải ứng viên**; muốn dùng thì phải **đăng ký lại và đo trên dữ liệu chưa chạm** — đó là việc của P10, không phải của P8.

#### Nhánh đã loại

`copula + vae + X1` **không được tính** — loại theo `dang_ky_p8c` mục 1, một quy tắc viết trước khi thấy số này. Artefact ghi lý do ở `nhanh_da_loai`.

---

### 6.9 — Việc còn nợ của bước 7

| Nợ | Trạng thái |
|---|---|
| `--phep tham_do` — cổng ① + greedy | ✅ **ĐÃ CHẠY 2026-08-11** — §6.12. 27/56 qua cổng; `X1 = hbos/rank/day_du/khoi_phat/c1` · `X2 = knn/rank/day_du/khoi_phat/c1`. 🔴 Hạt giống đã đăng ký **trượt cổng**, phải đổi (`dang_ky_p8d`) |
| `--phep phan_chung` — §6 phản chứng **trên điểm ensemble** | ✅ **ĐÃ CHẠY 2026-08-07** — kết quả ở §6.10; ensemble **tổng quát** nhưng **trượt 2/7 guardrail** về tập trung cảnh báo |
| `--phep cheo_ma_tran` — kiểm giả thuyết §6.8 | ✅ **ĐÃ CHẠY 2026-08-11** — §6.13. 🔴 `copula + X1` **trượt 5/7 guardrail**, `p@k` **−14,07** điểm, CI95 **[−19,107 … −8,156]** toàn bộ dưới 0 ⇒ **ĐÓNG P8 với kết luận âm** |
| Khối `tham_do` cũ trong `ensemble.json` | 🔴 **đã cách ly** → `tham_do_LOI_THOI_truoc_khi_sua_loi_3`; do bản code có lỗi §7 mục 12 sinh ra, **phải chạy lại** |
| `test_p6_tuong_lai[g2]` flake **1/3** ở chế độ chạy toàn bộ | ❌ chưa truy được — **chặn P9**. *(Dự án ĐÃ là git repo — commit `930a727`; câu "chưa phải git repo" ở bản trước là sai)* |
| 🔴 Cổng ① **chưa tái lập giữa hai tiến trình** — 2/56 ứng viên lật kết quả | ❌ chưa xác định nguyên nhân — §6.12. `tai_lap` của 4A chỉ kiểm **trong cùng tiến trình**. **Chặn P9** |

⚠️ **Ba phép đã viết nhưng CHƯA CHẠY lần nào.** Trạng thái *"đã viết"* ở đây nghĩa là mã tồn tại và
qua test đường ống trên dữ liệu giả — **không** nghĩa là có kết quả. Đúng loại nhầm lẫn mà §7 mục 12
và `MODEL-PLAN` §7 mục 29 đã ghi: *"test đơn vị xanh KHÔNG chứng minh hàm được gọi"*, và nay thêm một
vế nữa — **hàm chạy được KHÔNG chứng minh nó đã chạy**.

★ **Phép nợ quan trọng nhất là `phan_chung` — nay đã chạy.** Câu hỏi đặt ra là *"nếu user-OOF sụp thì
`25,85%` in-sample mất hết ý nghĩa"*. **Nó không sụp** (§6.10): khoảng cách in-sample ↔ OOF chỉ **+0,98**
điểm. Nhưng phép đo trả về một câu trả lời **khác** cho một câu hỏi không ai hỏi: ensemble **trượt 2/7
guardrail** về **tập trung cảnh báo**, và nguồn là `VAE`.

### 6.7 — ★★ Kết luận **CUỐI**: mục tiêu bước 7 **KHÔNG ĐẠT**, và đã đóng đúng quy tắc

> ✅ **Cập nhật 2026-08-11 — bước 7 ĐÓNG.** GĐ5 chạy xong và `copula + X1` trượt **5/7**
> guardrail với `p@k` **−14,07** điểm *(CI95 trọn dưới 0)*. Điều khoản `neu_khong_vuot` của
> đăng ký được kích hoạt: **giữ `copula` đơn + top-N/ngày, sang P9, không mở thêm mô hình**.
>
> Mọi con số dưới đây vẫn đúng; điều đổi là chữ *"tạm thời"* — nay không còn phép đo nào
> đang chờ để lật chúng. Xem **§6.13**.

> 🔴 **Nói thẳng trước khi vào bảng.** Mục tiêu bước 7 là *"kết hợp nhiều thuật toán → phát hiện cao nhất,
> FP thấp nhất"*. **Vế thứ nhất cho kết quả RỖNG** — ensemble không hơn một mô hình đơn ở mức thống kê.
> Vế thứ hai có tiến bộ nhưng nhỏ và kèm đánh đổi. **Đây chưa phải một bước đã xong.**
>
> Và các chỉ số tuyệt đối **chưa tốt**: `onset` **8/42** *(bắt đúng ngày đầu chưa tới 1/5)* · `recall kb2`
> **50,00%** *(bỏ sót nửa số ngày của kịch bản chiếm **89,1%** ô dương)* · `macro` **67,11%**.
> Điểm mạnh thật chỉ có **incident 42/42** và lift **64×** so với nền.
>
> ⚠️ **Cập nhật 2026-08-07:** nhánh **thăm dò** của §4 nay **đã được viết và nối** (`--phep tham_do`
> gọi `cong_hop_le_on_dinh` qua `cong_hop_le_ung_vien`), nhưng **chưa chạy lần nào**. Mọi con số của
> §6.7 vẫn là số **trước** khi thăm dò chạy, và ba dòng sát biên vẫn sát biên.
>
> 🔴 **Và bảy con số guardrail của `phan_chung` phải được đo LẠI:** bản cũ chấm `F1` **OOF** với nền là
> `copula` **in-sample** — hai giao thức khác nhau (§7 mục 15). Nền đúng là `copula_OOF` trên **cùng
> fold, cùng ô**.

### Những gì đã đo được

| Câu hỏi | Trả lời |
|---|---|
| Ensemble nhiều thuật toán có **hơn** một mô hình đơn không? | ❌ **Không chứng minh được** ở ngân sách vận hành — CI của chênh lệch `[−1,31 … +2,39]` chứa 0, 53,0% lần tái lấy mẫu ủng hộ *(≈ tung đồng xu)* |
| Ensemble có **đạt** quy tắc đăng ký không? | ✅ có, cả 7 dòng — nhưng **3 dòng sát biên** |
| Cộng dồn theo thời gian có **giảm FP** không? | ✅ **có** — `+3,01` điểm precision ở cùng ngân sách ≈ **37** cảnh báo giả ít hơn |
| Giá phải trả là gì? | **4/42** ngày khởi phát và `kb1` **−4,09** điểm, đổi lấy `kb2` **+7,50** điểm |
| Có nên tách hai đầu ra không? | ✅ **có** — hàng tích luỹ bắt `kb2` **tốt hơn** (24,23 vs 20,00%) nhưng chỉ **1/42** onset. Hai mục tiêu mâu thuẫn về cấu tạo, đúng như §5 dự đoán |
| Ngưỡng đóng băng từ quá khứ có dùng được không? | ⚠️ **trôi XUỐNG** — `do_troi` **0,98 → 1,09 → 0,71 → 0,39**, và vẫn **burst tới 16 cảnh báo/ngày** |
| Vậy phát cảnh báo bằng cơ chế nào? | ✅ **top-N mỗi ngày** — lift ngang ngưỡng (59–87× vs 64–90×) nhưng tải **≤ 5/ngày** và `do_troi` phẳng |
| Cooldown 7 ngày có giúp không? | ❌ **không, có hại** — xoá **15–20 TP** để bỏ **2–5 FP** mỗi horizon |

> ★ **Phát biểu cho mentor:** *"Kết hợp nhiều thuật toán **không** cải thiện được ở mức thống kê tại ngân
> sách vận hành. Thứ **thật sự** giảm FP là **tầng risk score cộng dồn theo thời gian** — 37 cảnh báo giả
> ít hơn trên 1.229, đổi lấy 4 ngày khởi phát. Đó là một đánh đổi cần quyết định, không phải một cải tiến
> thuần."*

⚠️ **Điều kết quả này KHÔNG nói:** nó **không** nói ensemble vô dụng — `MODEL-PLAN` §6.8 vẫn đúng rằng hai
mô hình bổ sung nhau (Spearman **0,3010** trên ngày dương). Nó nói **lợi ích đó không sống sót qua ràng
buộc ngân sách vận hành**. Hai câu khác nhau.

---

## §7 — Nhật ký đính chính của bước 7

| # | Tuyên bố ban đầu | Phép đo / phản biện cho thấy | Mức |
|---|---|---|---|
| 1 | *"chọn thành phần bằng mô hình có Spearman thấp nhất"* | **Đo độ khác biệt mà không có cổng nào chặn mô hình yếu.** Không cần giả thuyết: `hbos` có thật, `p@581` = **6,02%** — **dưới** trần persona 9,33% — onset **0,00%**, incident **10/42**. Và Spearman **toàn cục** chính là chỉ số §6.8 đã chứng minh gây hiểu nhầm | 🔴 |
| 2 | *"ngân sách toàn kỳ = chính sách vận hành 5 alert/ngày"* | Chỉ khống chế **trung bình**. §6.5 đã đo sẵn: trung bình 1,42 nhưng **P99 = 11**, **max = 19**. Tách hai khái niệm (§2) | 🔴 |
| 3 | *"cổng năng lực"* | Không đo năng lực. Hash cố định của `(user, ngày)` qua sạch mọi tiêu chí. Đổi tên thành **cổng hợp lệ & ổn định không nhãn** | 🔴 |
| 4 | *"ECOD trượt cổng ①"* — dẫn `lift_role` 15,22× và incident 31/42 | **Cả hai đều là số CÓ NHÃN.** Dùng bằng chứng có nhãn để biện minh cho cổng không nhãn là đúng kiểu nhiễm mà §6.9 sinh ra để chặn. Bằng chứng có nhãn **đủ** để giữ ECOD ngoài nhánh xác nhận; nó **không** được đưa ngược vào cổng | 🔴 |
| 5 | *"ba phép gộp đều không giám sát"* | Đúng ở tầng **công thức**, sai ở tầng **lựa chọn** — chọn giữa chúng bằng `p@k`/onset là dùng nhãn (§4) | 🟠 |
| 6 | Ngưỡng onset **18,43%** | **Không phải giá trị đạt được**: `k' = 42` nên onset chỉ nhận bội của **2,381** điểm. Viết bằng **số ca**: ≥ **8/42** | 🟠 |
| 7 | Wilson CI cho `p@k` | **Quá hẹp** — ô `(user, ngày)` không độc lập, và `S_tich_luy` **cố ý** tạo phụ thuộc thời gian. Wilson chỉ cho tỉ lệ nguyên mẫu nhỏ; `p@k` dùng **bootstrap theo cụm user** | 🟠 |
| 8 | `chia_le` mặc định `(3, 2)` | Hardcode nên `B = 2` **vẫn phát 5** cảnh báo/ngày — trần không hề có hiệu lực. Suy từ `B`. **Test bắt được** | 🔴 |
| 9 | `B = 5` áp thẳng lên dev | Dev chỉ ~58% dân số ⇒ **cấp phát dư**. Ba chỗ cùng gốc: top-N/ngày nhân nhầm số ngày horizon (**118** alert/ngày, `do_troi` 23,6), `do_troi` chia cho `B`, và trần. §6.5 đã cảnh báo mà vẫn để lọt | 🔴 |
| 10 | Cooldown chỉ lọc trùng lặp | Lấp lại chỉ từ hàng instant ⇒ tỉ lệ **121/79** thay vì 100/100 — cooldown âm thầm đổi **chính sách**. Lấp đúng hàng bị xoá | 🟠 |
| 11 | *"tái dùng điểm cache ở `ket_qua/diem/`"* | Cache fit trên **toàn dev**; cắt cho từng horizon = mô hình **đã nhìn tương lai**. Chặn bằng **chữ ký hàm** chứ không bằng quy ước | 🔴 |
| 12 | *"56 ứng viên logic"* | `_duong_ong` **không hề đọc `bien_doi_diem`** — `…/tho` và `…/khoi_phat` dùng chung một closure nên 56 ứng viên thật ra chỉ sinh **28** điểm phân biệt, và trục `khoi_phat` (chính thứ dùng để biện minh cho hướng nghiên cứu) **không được kiểm gì cả**. 174 test vẫn xanh suốt | 🔴 |
| 13 | Bản sửa mục 12 | **Tạo ra một mâu thuẫn mới:** mỗi biến thể thành một closure riêng tự fit lấy ⇒ **88** lần fit, trong khi đăng ký ghi *"`tho` và `khoi_phat` dùng chung một lần fit"* và `n_cau_hinh_fit = 44` được **tính từ** cam kết đó. Sửa bằng `NhomDuongOng` (chia sẻ `base` theo **hash nội dung** lát fit) | 🟠 |
| 14 | `assert n_fit_that == uv["n_cau_hinh_fit"]` — *"code cưỡng chế con số đăng ký"* | **Đếm nhầm đại lượng.** Nó đếm số **ứng viên** có `bien_doi_diem == "tho"` (= 44 theo cấu trúc danh sách), không đếm số **lần fit thật** (= 88). Nên nó xanh vĩnh viễn **kể cả khi thực tế lệch gấp đôi** — một phép kiểm cho cảm giác an toàn mà không đo gì. Thay bằng bộ đếm `n_fit_moi`/`n_dung_lai` của `NhomDuongOng` | 🔴 |
| 15 | `oof_ensemble` trả **một** vector `F1`, guardrail lấy `nen = in_sample["copula"]` | So `Metric(F1_OOF) − Metric(Copula_IN-SAMPLE)` là so **hai giao thức khác nhau**. Copula in-sample được fit trên chính những user đang chấm nên lạc quan **có hệ thống**; kết luận *"ensemble hơn copula"* — hay *"không hơn"* — rút từ phép so đó **không có giá trị**. Sửa: OOF trả **ba** vector cùng fold cùng ô, nền là `copula_OOF` | 🔴 |
| 16 | Bốn phép phản chứng ①②③⑤ chạy trên điểm **in-sample** | Chúng đo *"ensemble có học đúng thứ không"* trên bộ điểm mà mô hình **đã thấy khi fit** — một mô hình nhớ dữ liệu sẽ qua cả bốn mà không tổng quát chút nào. Chuyển sang điểm **OOF** | 🔴 |
| 17 | Tải vận hành lấy từ `tai_van_hanh_chi_tiet` trên toàn dev | Hàm đó xếp hạng **cả 410 ngày** rồi lấy top-k ⇒ ngưỡng được chọn **sau khi** đã thấy điểm của tương lai. Con số tải sinh ra từ đó là tải của một hệ thống **không tồn tại được** — đúng lỗi §6.5 đã mô tả cho đường cong offline. Chuyển sang `backtest_van_hanh` (cuộn); bản cũ giữ lại nhưng gắn nhãn **chẩn đoán** | 🟠 |
| 18 | *"ablation là chẩn đoán"* — cưỡng chế bằng cờ `ablation_chi_de_chan_doan = True` | **Cờ báo "tôi không làm sai" trong khi không tính dòng ablation nào.** Đăng ký §1.3 khoá **bốn** dòng; hàm không tính dòng nào. Một lá cờ không chặn được gì — nó chỉ làm người đọc tin rằng có một bảng đã được kiểm soát. Sửa: tính đủ bốn dòng, khoá `eligible_for_promotion: false` **cùng dòng với con số** | 🟠 |
| 19 | `assert not np.allclose(p1, p2) or True` | Mệnh đề `or True` làm cả dòng **không bao giờ thất bại được**. Đây là cái **thứ hai** cùng dạng trong dự án. Thay bằng phép kiểm thật (đổi điểm đầu vào ⇒ phân vị phải đổi; phân vị của quá khứ thì không) | 🔴 |
| 20 | Artefact ghi `hash_dang_ky` là đủ xuất xứ | Hai lần chạy cùng `hash_dang_ky` vẫn có thể đọc **hai** `khoa_risk_set.parquet` khác nhau. Thêm `hash_khoa_risk_set`. ⚠️ Khối `tham_do` cũ **không** được điền hash của tệp hiện tại — đó là xuất xứ **bịa ra**, không phải xuất xứ đo được; nó để `null` kèm ghi chú | 🟠 |
| 21 | Khối `tham_do` trong `ensemble.json` | Do **bản code có lỗi mục 12** sinh ra: 56 ứng viên nhưng 28 điểm, thiếu `n_history`/`hash_history`/`vung`, thiếu `greedy`. Đổi tên thành `tham_do_LOI_THOI_truoc_khi_sua_loi_3` để `--phep cheo_ma_tran` **từ chối chạy** thay vì chạy trên shortlist rác. Phải chạy lại ở GĐ4 | 🔴 |
| 22 | Bộ đếm `n_fit_moi`/`n_dung_lai` *(mục 14)* | **Vẫn không đo đúng đại lượng nó tuyên bố đo.** Chúng đếm **lát dữ liệu**, không đếm lời gọi `.fit()`: với `iforest` 5 hạt giống, một cache miss gọi `.fit()` **năm** lần nhưng bộ đếm chỉ lên **1** — đúng căn bệnh của cái `assert` mà nó sinh ra để thay thế. Và điều kiện trên **tổng** (`n_dung_lai ≥ n_fit_moi`) có thể đúng nhờ một nhóm tái sử dụng nhiều **bù** cho một nhóm không tái sử dụng gì. ⇒ **Bốn** bộ đếm tách hai tầng (lát dữ liệu / mô hình) + `kiem_chia_se()` **kiểm từng nhóm** | 🟠 |
| 23 | Dùng `hash_hang` làm **khoá cache** | `hash_hang` băm **`user\|day`** — đúng với vai trò *"lát này gồm những hàng nào"*, **sai** với vai trò khoá cache: hai bảng cùng `(user, day)` mà khác giá trị đặc trưng sẽ **trùng khoá**, và cache trả về một `base` đã khớp trên **dữ liệu khác**. Không exception, không NaN — chỉ là một mô hình sai được dùng như một mô hình đúng. ⇒ `hash_lat_du_lieu(df, cot)` băm cả **nội dung** lẫn **tên + thứ tự** cột | 🔴 |
| 24 | `chay_phan_chung` gọi lại `backtest_van_hanh` | P8a **đã đo** đúng con số tải đó trên đúng cấu hình đó (~50 phút GPU). Chạy lại vừa trả tiền hai lần, vừa tạo nguy cơ báo cáo có **hai** con số tải khác nhau mà không ai biết cái nào đúng — và bản gọi lại còn **bỏ sót `f0`/`n_calib`/`n_test`/`cooldown_ngay`** nên sẽ là một cấu hình khác. ⇒ Đọc lại artefact, **đối chiếu 5 tham số**, lệch mới chạy và ghi `ly_do_chay_lai` | 🟠 |
| 25 | Không có checkpoint sau OOF | 62 phút GPU sinh ra ba vector, rồi một `KeyError` ở bước in bảng sau đó là **mất sạch**. ⇒ Ghi `p8__oof_ensemble.npz` **ngay** sau OOF, kèm sidecar mang **bam hàng · bam fold · bam đăng ký · bam khoá risk set** — để một checkpoint lạc chỗ bị phát hiện thay vì được dùng nhầm | 🟡 |
| 26 | Tên khoá `tai_van_hanh_in_sample` | **Gọi nhầm chiều.** Điểm truyền vào là điểm **OOF**; cái in-sample ở đó không phải điểm mà là **cách chọn ngưỡng** (xếp hạng toàn cục 410 ngày rồi lấy top-k). Người đọc báo cáo sẽ tưởng đây là đối chứng in-sample của bảng trên. ⇒ `tai_van_hanh_OOF_toan_cuc_chan_doan` | 🟡 |
| 27 | Bảng quyết định §1.1 — bốn dòng | **Bốn dòng không loại trừ nhau.** Kết quả GĐ3 thoả **cả** dòng 1 *(`VAE` và `F1` cùng sụp ⇒ vấn đề ở `VAE`)* **lẫn** dòng 3 *(`F1` ≈ `copula`, không hơn)*. Đăng ký viết ra để tránh diễn giải tuỳ ý mà lại để hở đúng chỗ đó. ⇒ Áp dòng **mang hệ quả** và có điều kiện thoả nguyên văn (dòng 1), ghi rõ dòng 3 cũng đúng. Lần sau: bảng quyết định phải **vét cạn và loại trừ lẫn nhau**, hoặc có thứ tự ưu tiên viết sẵn | 🟠 |
| 28 | `kiem_chia_se` — chính phép kiểm viết ra để thay `assert` đếm nhầm *(mục 14)* | 🔴 **Nó huỷ một lượt chạy 35 phút GPU.** Nó `assert` tỉ lệ dùng lại `1:1`, tức giả định mỗi biến thể chạy cùng số lát fit — **sai**, vì cổng ① **thoát sớm**: biến thể trượt 4A chỉ fit 1 lát, biến thể kia đi hết 4B/4C nên fit 5. Nó nổ, và `_ghi()` nằm **sau** nó ⇒ toàn bộ điểm số bị vứt **dù không con số nào trong đó sai**. ⇒ Hai quy tắc: **ghi trước, kiểm sau**; và phép kiểm **báo cáo** chứ không ném, trừ khi thứ nó phát hiện làm kết quả vô nghĩa | 🔴 |
| 29 | Cổng ① giả định mọi mô hình đều chấm được tập ngoài fit | `lof` transductive chỉ chấm được **chính tập đã fit**; nó ném `AssertionError` và **làm sập lượt chạy ở ứng viên thứ ba** — 53 ứng viên sau đó không được đo. ⇒ Ghi thành dòng **trượt có lý do** (`⊘ LOẠI-CẤU-TRÚC`), vừa không mất lượt chạy vừa không âm thầm bỏ ứng viên khỏi bảng. ⚠️ Và `n_cau_hinh_logic = 56` của p8b là một **giả định chưa ai kiểm trước khi chạy** — thực tế **48** | 🟠 |
| 30 | `--phep tham_do` nạp theo `dk["nhanh"]` | Một nửa ứng viên dùng nhánh `day_du` (g1..g5) nhưng bảng chỉ nạp `["g3","g5"]` ⇒ `KeyError` **56 cột**. ⚠️ Nạp thêm nhóm **không** làm rò rỉ gì: `nap_khong_nhan` đọc `khoa_risk_set.parquet` + feature store, cả hai đều không mang nhãn — **phạm vi cột rộng hơn ≠ nhìn nhãn** | 🟠 |
| 31 | *"dự án chưa phải git repo"* *(§6.9 bản trước)* | **Sai.** Repo có sẵn, commit `930a727`, 245 tệp. Câu đó được viết từ suy đoán chứ không từ `git rev-parse`. Nó vô hại ở đây nhưng cùng khuôn với mọi mục khác của nhật ký này: **một tuyên bố không đo mà viết ra như đã đo** | 🟡 |
| 32 | `tai_lap` của tầng 4A — *"mô hình tái lập được"* | Nó kiểm `d1 == d2` **trong cùng một tiến trình**. Hai lượt GĐ4 cùng mã cùng dữ liệu khác nhau **2/56** trong khi `tai_lap` xanh cả hai lượt. ⇒ Tái lập **giữa các tiến trình** là một tính chất khác và **chưa có phép kiểm nào đo nó**. Chưa xác định nguyên nhân — **chặn P9** | 🔴 |
| 33 | Cổng ① — bản sửa cho §7 **mục 1** *("đo độ khác biệt mà không có cổng nào chặn mô hình yếu")* | 🔴 **Bản sửa không giải quyết vấn đề mục 1 nêu ra.** Cổng ① chặn được mô hình **suy biến / bất ổn**, nhưng đo **yếu** thì cần **nhãn** — mà GĐ4 theo thiết kế không được nhìn nhãn. Kết quả: greedy chọn đúng `hbos`, mô hình mà mục 1 đã dẫn ra làm ví dụ (`p@581` = 6,02%, dưới trần persona 9,33%). ⇒ **Không thể sàng chất lượng khi không có nhãn**; *"khác `copula` nhất"* và *"tệ nhất"* thường là **cùng một hướng**. Bản sửa chỉ đổi *"chọn mô hình hỏng"* thành *"chọn mô hình yếu nhưng ổn định"* — `X1` qua cổng với `ρ` 0,9859: **rất ổn định, và ổn định ở chỗ sai** | 🔴 |
| 34 | *"ensemble xếp hạng tốt hơn ở đầu bảng nên vẫn chọn được"* — **phản biện từ user**, dựa trên `+5,85` điểm ở `k`=581 | Kiểm bằng cách quét **9 mốc `k`** (`docs/DINH-BANG-VA-GOP.md` §1): chênh `F1 − copula` **đổi dấu 5 lần** và chỉ có bằng chứng ở **1/9** mốc; ở `k`=25 ensemble **thua 16,00 điểm**. `+5,85` là **một điểm trên một đường dao động**. ⚠️ **Nhưng phản biện chỉ sai ở đối tượng, không sai ở hướng**: `vae` **một mình** hơn `copula` với CI loại 0 ở **5/9** mốc và **không đổi dấu lần nào** — nó vẫn trượt **3/7** rào (`onset` 5/42 · `top5` 14,80% · `lift_role` 5,55×) | 🟡 |
| 35 | Phép gộp `F1` — tôi gọi nó là *"trung bình điều hoà"* và *"cổng AND"* ngày 2026-08-12 | 🔴 **Cả hai tên đều SAI.** `gop(...,"F1")` là `P.mean(axis=0)` — **trung bình CỘNG phân vị**. Nó không chặn kiểu AND mà **pha loãng tín hiệu đơn phương**. Tên hiển thị từ nay: **`mean_percentile`** *(`F1`)* · **`max_percentile`** *(`F2`)*; khoá artefact giữ nguyên để truy xuất. **Sự kiện đo được vẫn đúng nhưng phải đọc HAI CHIỀU:** ở `k`=1.230, `mean` giữ **51/93** ô dương riêng của `copula` và **40/130** riêng của `vae` — nó giết tín hiệu đơn phương của **cả hai phía**, net so với `copula` chỉ **+2** TP. Bản trước chỉ kể phía `vae` | 🔴 |
| 35b | Nhóm thứ tư của phân rã TP — **bản trước không có** | Một ô có thể **không** thuộc top-`k` của mô hình nào mà vẫn được ensemble nâng vào top-`k`. Đo được: `mean` tiêu **39** suất ở làn đó với precision **10,3%**; `min` tiêu **113** suất *(9,2% ngân sách)* ở **7,1%** — **dưới nền `copula` 24,72%**. `max` tiêu **0**. ⇒ Bảng chỉ đếm TP **không nhìn thấy chi phí này**; mọi bảng phân rã từ nay phải có **alert · FP · precision** từng làn | 🔴 |
| 35c | *"Đồng thuận là máy dò persona"* — tôi phát biểu như kết luận | Hạ xuống **giả thuyết**: *"trong cặp `copula`–`vae` hiện tại, mức đồng thuận cao **có liên hệ mạnh** với dồn cảnh báo vào `ITAdmin`"* *(`lift_role` 5,39 → 4,88 → 1,22 theo `min` → `mean` → `max`)*. Ba toán tử đổi **nhiều thứ cùng lúc** — mức đồng thuận, hình học điểm, thứ tự ở đuôi — nên chưa tách được nhân quả | 🟡 |
| 35d | Rào `lift_role ≤ 2,0` — **sai mẫu số** | Nó chia cho **tỉ trọng dân số**. Nhưng tấn công **thật sự** dồn vào vài role: `ITAdmin` có **attack lift 2,24×** và chứa **toàn bộ 6 insider kb3**; `AdministrativeStaff` **52,12×**. Thay bằng **`persona_excess` = alert share / attack share**: `copula` **1,08** · `max_percentile` **1,10** · `mean_percentile` **2,17** · `min_percentile` **2,40** · `vae` **2,48**. Kèm điều kiện hỗ trợ *(≥20 ô dương **và** ≥1,0% ô dev)* để role tí hon không lọt vào rào, và tách riêng đại lượng *"alert rơi vào role có 0 ô dương"* vì mẫu số bằng 0 thì `excess` **không xác định** | 🔴 |
| 36 | `lift_role` — đọc ở **một** `k` | 🔴 `vae` cho lift **6,52×** ở `k`=100 và **5,55×** ở `k`=1.230, nhưng ở `k`=581 cả ba mô hình **cùng** cho 1,19×. Rào tập trung đọc ở một `k` **không mô tả hết hành vi**, và `k` mà GĐ3 dùng lại rơi đúng vào chỗ nó không phân biệt được gì. Cùng họ với mục 34: **một con số ở một `k`** | 🔴 |
| 37 | `onset_n` — **hai định nghĩa cùng tên**, mắc khi viết `models/dinh_bang.py` | Guardrail đã đăng ký dùng `onset_n` = **precision@42** *(top-42 ô, đếm ô khởi phát → `copula` 9/42)*. Tệp mới tính **recall** *(trong 42 ngày khởi phát, bao nhiêu lọt top-`k` → 42/42)* và **đặt trùng tên**. Bảng guardrail sinh ra in **42/42 thay vì 9/42** và trông hoàn toàn hợp lý. `ensemble.py::chay_rui_ro` **đã ghi đúng cảnh báo này** ở cuối hàm từ trước — tôi vẫn mắc lại. Đã sửa: đổi tên thành `onset_recall_n`, báo cáo đọc từ `metric_dang_ky`, và một `assert` chặn hai đại lượng bằng nhau | 🟡 |
| 38 | 🔴 **Phát hiện mới — `vae`/`F1` dồn cảnh báo vào `ITAdmin`** | Ở `k`=100 và `k`=1.230, role tập trung nhất của `vae`/`F1` là **`ITAdmin`** (lift 6,52× / 5,55×), còn `copula` là **`ProductionLineWorker`** — một role đông người — với lift **≈1,05–1,19×** *(gần đúng tỉ trọng dân số, tức không dồn)*. Ghép với **điều 2** *(rò rỉ persona 75,7%)*: một mô hình có đầu bảng dồn vào `ITAdmin` đang làm **một phần việc đoán persona** — *"chức danh này trông đáng ngờ"*. Đây là hình dạng mà hợp đồng đo lường sinh ra để chặn, và là lý do lập luận *"ưu tiên đầu bảng"* **không cứu** được `vae` | 🔴 |
| 39 | 🔴 **Ablation `→ rank` `+0,73` điểm — đọc sai suốt từ GĐ5.** Cả kế hoạch lẫn `README` đều ghi *"trục `rank` là thứ duy nhất mua được gì"* | `copula/rank` và `copula/goc` **gần như cùng một mô hình**: Spearman **0,9946–0,9991** trên cả 4 tổ hợp nhánh × biến đổi, trùng top-`k` **97,8% – 100,0%**. Lý do là **cấu tạo**: copula Gauss = điểm chuẩn tắc `Φ⁻¹` của **thứ hạng biên** + Mahalanobis — nó **đã là** một phép đổi thứ hạng, nên bôi thêm `MaTranThuHang` là `rank(rank(x)) = rank(x)`. `+0,73` ở `k`=1.230 ≈ **9 ô**, đúng quy mô bất đồng do **quy ước đồng hạng**. ⇒ Con số đó đo một **quy ước phá hoà**, không đo một cải thiện mô hình. `cdf.py` đã ghi manh mối từ P7 *("chênh nhỏ còn lại là do quy ước hoá — `MaTranThuHang` dùng THỨ HẠNG GIỮA theo §5.1b")* và không ai nối hai chỗ lại | 🔴 |
| 40 | `CHINH["ma_tran"] = "nghiem_ngat"` — tham số **đăng ký mà không ai đọc** | Không dòng nào trong `models/` hay `ueba/` đọc `dk["ma_tran"]`; chỗ duy nhất đọc `ma_tran` là `uv["ma_tran"]` của không gian ứng viên GĐ4. Và `"nghiem_ngat"` **không phải giá trị của trục `goc\|rank`** — nó trông như bị chép từ `cuon_nghiem_ngat`. ⇒ Đăng ký tuyên bố một thứ vừa **không cưỡng chế được** vừa **không thuộc trục nó đặt tên**; cấu hình sản xuất chạy trên ma trận **gốc** vì không có gì bắt nó chạy khác. Cùng họ với `p8c` mục 4 (`p_at_k_toi_thieu` chưa từng được `_cham_7_guardrail` đọc) và §7 mục 18 | 🔴 |
| 41 | 🔴 🔴 **`+3,01` điểm của tầng risk score ĐỔI DẤU trên cấu hình thực sự giữ lại.** `chay_rui_ro` luôn chạy trên `s_tt` = **ensemble F1** — điểm số mà chính GĐ5 đã loại | Đo lại trên `copula` đơn *(`--nen-diem copula`)*, cùng ngân sách 1.229 cảnh báo: đối chứng chỉ-tức-thời **20,10%** · R3 lai **19,61%** ⇒ **−0,49 điểm**, **−5** onset recall *(36→31)*, **−1,0** điểm kb2. Trên ensemble cùng phép đó cho **+3,01** · −4 onset · **+7,5** kb2. ⇒ Kết luận đã ghi *"thứ thật sự giảm FP là tầng risk score"* **chỉ đúng cho một cấu hình không còn tồn tại**. Trên cấu hình giữ lại, tầng này thua ở **cả ba** trục. ★ Và `copula` đơn dưới top-N/ngày *(20,10% · onset 36/42)* **hơn** đối chứng của ensemble *(19,61% · 33/42)* ở cả hai | 🔴 |
| 42 | *"Dataset 7% insider"* — dùng làm lập luận về rủi ro của mô hình one-class | 🔴 **Trộn ba mức contamination.** Trên dev: ① thực thể **7,19%** *(42/584 user)* · ② **nhãn ngày 0,402%** *(581/144.416 ô)* — ***cái objective one-class thật sự nhìn*** · ③ ô thuộc insider **4,31%**, trong đó **3,91%** là ngày **chưa** tấn công. Nói "7%" để mô tả contamination của objective là **sai ~18×**. Và rủi ro thật của ③ **khác hướng**: hypersphere học **persona insider như bình thường** ⇒ **giảm phát hiện**, không phải tăng FP | 🟡 |

| 43 | 🔴 🔴 **Tín hiệu KHÔNG NHÃN đảo chiều dưới nhãn — và `vae_rank` bị loại.** `truc_rank.json` đo được `vae/rank` **giảm** dồn cảnh báo: `top5` **0,2691 → 0,1964**, từ **trượt** cổng thành **đạt**. Đó là căn cứ **duy nhất** để P8-v2 mở giả thuyết **B** = `max(copula, vae_rank)` | Đo có nhãn, OOF 5 fold, dưới top-N/ngày: `top5` của `vae_rank` là **18,63%** — **CAO HƠN** `vae_goc` **14,97%**. Ma trận thứ hạng làm nó **dồn NHIỀU hơn**, ngược hẳn phép sàng. Và toàn bộ chính sách B trượt **2/3** cổng của hợp đồng vận hành đã đăng ký: precision **17,41%** < nền **18,88%**, incident **41/42** < **42/42** *(biên đăng ký = 0)*. Paired bootstrap `vae_rank` đơn **−5,13** điểm, CI95 **[−7,16, −1,14]** **trọn dưới 0**. ⇒ Sàng không nhãn chạy trên lát probe GĐ4 *(`k`=275, chia fit/probe)*; đây là OOF-theo-user dưới top-N/ngày — **không suy được từ cái nọ sang cái kia**. Lần thứ **ba** dự án học lại đúng bài đó *(GĐ4 chọn `hbos` · `copula/rank` ≡ `copula/goc` · và lần này)*. ★ Luật thắng chốt **trước** khi B chạy là thứ ngăn kết quả bị đọc thành *"B gần bằng A, lấy B vì lý thuyết đẹp hơn"* — chênh chỉ **1,46** điểm và CI chứa 0 | 🔴 |
| 44 | Checkpoint OOF — *"đã có ở GĐ3 rồi"* | 🟡 `p8__oof_ensemble.npz` chỉ ghi **sau khi cả 5 fold xong**, tức bài học *"62 phút GPU không được phụ thuộc vào bước sau"* mới được áp ở **tầng gọi**, không ở trong `oof_ensemble`. `p8v2_B.py` bị dừng giữa fold 3/5 và **mất sạch 36 phút**. Đã sửa: `oof_ensemble(checkpoint=…)` ghi **sau từng fold**, resume phải khớp **vân tay** *(`n_fold` · `seed` · md5 phân bổ fold · md5 hàng)* nếu không thì **từ chối** chứ không dùng tạm *(§7 mục 21)*. Sau đó B bị teardown **4 lần nữa** và **không mất fold nào**. ⇒ Đời thứ tư của cùng một cơ chế an toàn: *"bài học đã ghi nhưng chỉ áp một tầng"* | 🟡 |

| 45 | ★ **Thu hẹp được §7 mục 32 — cổng ① không tái lập giữa hai tiến trình.** Một phép kiểm **miễn phí**: vector `copula` của lát **A** *(`p8__oof_ensemble.npz`)* và lát **B** *(`p8v2_B__oof.npz`)* được sinh ở **hai tiến trình khác nhau**, cách nhau nhiều giờ, cùng seed và cùng phân bổ fold | **Trùng khớp bit-chính-xác**: **0/144.416** ô lệch, Spearman **1,000000000**. ⇒ Đường ống `store → TienXuLy → copula → chia fold → hiệu chỉnh phân vị` **tái lập được giữa các tiến trình**. Nên chỗ hỏng của cổng ① **không nằm ở đường ống chung** — nó khu trú ở `NhomDuongOng` hoặc ở chính `iforest` *(đúng ứng viên đã lệch: `iforest/goc/ca_nhan`)*. Đây là lần đầu thứ chặn P9 này được **thu hẹp bằng số** thay vì bằng suy đoán. ⚠️ **Chưa** phải lời giải: nó thu hẹp phạm vi, không tìm ra nguyên nhân | 🟡 |

**Điều rút ra:** trong **45** mục thì **4 mục do chính bộ test hoặc chính phép đo bắt được** (8 · 9 · 10, và cổng probe chung), **17 mục do phản biện ngoài bắt được** (12–26, và **34** · **35** — cả hai bắt nguồn từ một câu hỏi của user về *"đầu bảng"*), **17 mục do chính phép đo hoặc lượt chạy bắt được** (27–33, 36–45), và **0 mục do đọc lại code một mình** — mục **39** và **40** đến từ việc user hỏi *"còn hướng ma trận rank thì sao"*, tức vẫn là **phản biện ngoài** châm ngòi rồi phép đo mới kết luận. Cùng khuôn mẫu với `FEATURE-PLAN` §14 và `MODEL-PLAN` §7: lỗi nguy hiểm ở đề tài này **không làm mã gãy**.
⚠️ Và **mười một** mục — 13 · 14 · 18 · 19 · 22 · 23 · 28 · 32 · **36** · **37** · **44** — là **lỗi của chính lớp phòng vệ**: một bản sửa đẻ ra mâu thuẫn mới, một `assert` đếm nhầm đại lượng, một lá cờ không cưỡng chế gì, một `or True`, bộ đếm sinh ra để thay cái `assert` đó lại mắc đúng bệnh của nó (mục 22), và **phép kiểm viết ra để thay bộ đếm đó thì huỷ mất một lượt chạy 35 phút** (mục 28). Ba đời liên tiếp của **cùng một cơ chế an toàn**, mỗi đời hỏng theo một kiểu mới. Cơ chế an toàn hỏng **nguy hiểm hơn** không có cơ chế, vì nó tạo niềm tin giả.


---

## §8 — Guardrail cưỡng chế bằng code

| Ràng buộc | Cưỡng chế ở đâu |
|---|---|
| **Đầu vào gộp phải là phân vị** | `hop_nhat.gop` `assert ∈ [0,1]` — chặn cộng thẳng Mahalanobis với NLL |
| **VAE luôn ≥ 5 seed, gộp ĐIỂM** | `hop_nhat.gop_seed` `assert n_seed >= 5` |
| **Cổng ① không nhìn nhãn** | `tap_trung_khong_nhan` `assert` không có `y_event`/`la_insider`/`kich_ban` |
| **Không dùng cache toàn dev cho backtest** | **chữ ký** `tao_bo_cham(dev_fit)` — hàm chỉ nhận lát cắt FIT |
| **Validation VAE ⊂ FIT** | chỉ truyền hàng FIT vào `VAE.fit`; `assert` tập là `dev` |
| **Phân vị tham chiếu quá khứ** | `thu_hang_giua(x, moc=…)` — `assert ∈ [0,1]` **không đủ** |
| **Trần ngày có hiệu lực** | `chia_le` suy từ `B`, `assert sum(chia_le) == B` |
| **Pre-roll không lọt vào đánh giá** | `cat_pre_roll` `assert` số ô đánh giá < số ô đầu vào |
| **Đăng ký không sửa im lặng** | chuỗi băm `dang_ky_lich_su.jsonl`, ghi `chuoi_bam_nguyen_ven` vào kết quả |
| **Provenance của cache** | sidecar `p8__toan_dev.json` mang `pham_vi`/`hang_md5`/`hash_dang_ky`; không khớp → tính lại |

---

## §9 — Phụ lục tái lập

| Tệp | Vai trò |
|---|---|
| `ueba/hop_nhat.py` | ★ gộp · cổng hợp lệ · hai điểm · hàng đợi theo ngày · risk layer |
| `ueba/phan_chung.py` → `cua_so_backtest` · `backtest_van_hanh` | FIT → CALIB → TEST, horizon rời nhau |
| `ueba/metrics.py` → `bootstrap_cap_theo_user` | CI của **chênh lệch** trên **cùng** mẫu tái lấy |
| `models/ensemble.py` | ★ CLI |
| `models/ket_qua/dang_ky_p8.json` · `dang_ky_lich_su.jsonl` | đăng ký + chuỗi băm |
| `models/ket_qua/diem/p8__toan_dev.json` | sidecar provenance cho điểm đã cache |
| `models/ket_qua/diem/p8__oof_ensemble.npz` + `.json` | ★ **checkpoint 3 vector OOF** ghi ngay sau GĐ3, kèm **bam hàng · bam fold · bam đăng ký · bam khoá risk set** — 62 phút GPU không được phụ thuộc vào việc bước sau có lỗi hay không |
| `tests/test_p8_hop_nhat.py` | bất biến tầng gộp — **mỗi test khoá một lỗi đã hoặc suýt xảy ra** |
| `ueba/hop_nhat.py` → `NhomDuongOng` | ★ **một lần fit** cho cả `tho` lẫn `khoi_phat`, chia sẻ theo **hash nội dung** lát fit; bộ đếm `n_fit_moi`/`n_dung_lai` để `assert` đối chiếu được với **thứ đã xảy ra** |
| `ueba/phan_chung.py` → `oof_ensemble` | trả **ba** vector `copula`/`vae`/`F1` trên **cùng fold, cùng ô** — nền của guardrail |
| `ueba/store.py` → `khoa_risk_set.parquet` | khoá risk set **không nhãn** (`user`·`day`·`tenure`·`tap`), dựng **một lần ở tiến trình riêng**; bam của nó vào mọi artefact |
| `models/ket_qua/dang_ky_p8b.json` | đăng ký GĐ4–GĐ5: 6 quyết định khoá bằng số, nối vào chuỗi băm |
| `models/bao_cao_gd45.py` → `docs/KET-QUA-GD4-GD5.md` | ★ **output + đánh giá GĐ4/GĐ5 để đọc và quyết định** — tệp `.md` được **sinh tự động** từ `ensemble.json` + ba tệp đăng ký, không con số nào gõ tay. Mạnh hơn `check_doc` *(canh SAU khi gõ)* vì ở đây **không có bước gõ nào để sai** |
| `models/dinh_bang.py` → `models/ket_qua/dinh_bang.json` | 🔴 **CHẨN ĐOÁN, KHÔNG đăng ký** — đường `p@k` theo `k` cho `copula`/`vae`/`copula+vae`, paired bootstrap theo user ở **9 mốc `k`**. Quét nhiều `k` là **phơi nhiễm so sánh bội**, nên artefact tự mang cờ `loai: chan_doan_KHONG_dang_ky`. `k` của hợp đồng **không đổi** |
| `models/bao_cao_dinh_bang.py` → `docs/DINH-BANG-VA-GOP.md` | ★ **sinh tự động** từ `dinh_bang.json` — trả lời *"đầu bảng ai tốt hơn"*, và **§2.1 phát hiện `vae`/`F1` dồn cảnh báo vào `ITAdmin`** trong khi `copula` dồn theo tỉ trọng dân số |
| `models/tang12_max.py` → `models/ket_qua/tang12_max.json` | 🔨 **P8-v2 Tầng 1.2** — `max_percentile` dưới **chính sách vận hành** *(top-N/ngày)*, kèm paired bootstrap **áp lại chính sách trong từng lượt tái lấy mẫu** *(`bootstrap_cap_theo_user` lấy top-`k` **toàn cục**, không dùng được ở đây)*, TTFA, quy TP thêm về insider, bốn làn |
| **`models/bao_cao_p8v2.py` → [`docs/P8-V2.md`](P8-V2.md)** | ★★ **Tập kết quả RIÊNG của P8-v2**, sinh tự động. Hồ sơ bước 7 **đã đóng** nằm ở tệp này và `KET-QUA-GD4-GD5.md`; **P8-V2.md chỉ chứa việc mở lại**. `dang_ky_p8e.json` **chưa ghi** ⇒ chưa ứng viên nào đủ tư cách thăng cấp |
| `tests/test_p8_duong_ong.py` | ★ **test đường ống**: điều phối → schema artefact → xuất xứ → hợp đồng nền OOF. Tồn tại vì test **đơn vị** không chứng minh được hàm **được gọi** |

```bash
conda activate tf-gpu
cd E:\VIN_SOC\Tasks\phase2-ueba

python models/ensemble.py --dang-ky           # hash cau hinh + moc ngay
python models/ensemble.py --phep chinh        # P8b+c  (~12 phut GPU lan dau, sau do dung cache)
python models/ensemble.py --phep rui_ro       # P8d
python models/ensemble.py --phep backtest     # P8a    (~50 phut GPU)

# --- GD3 -> GD5: CHUA CHAY LAN NAO, can duyet truoc ------------------
python models/ensemble.py --dung-khoa-risk-set   # MOT LAN, tien trinh RIENG (co cham nhan)
python models/ensemble.py --phep phan_chung      # GD3  (~62 phut GPU: 5 fold x (copula + 5 VAE))
python models/ensemble.py --phep tham_do         # GD4  (~30-35 phut GPU, KHONG doc nhan)
python models/ensemble.py --phep cheo_ma_tran    # GD5  (~15 phut GPU, CO nhan, exploratory)

pytest tests/ -q
python dataset_selection/check_doc.py
```

> **Lưu ý an toàn:** readme của CERT ghi *"Most of the domain names are randomly generated, so some may
> point to malicious websites"* → **không mở bất kỳ URL nào lấy từ dataset**.
