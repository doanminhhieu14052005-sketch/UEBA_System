# PROBLEM-DEFINITION — Định nghĩa bài toán + metric (bước 4)

> **Đây là hợp đồng đo lường.** Chốt 2026-07-31, **không đổi về sau**. Mọi con số báo cáo từ bước 6 trở đi
> phải tuân theo tài liệu này. Nếu cần đổi, phải ghi vào decision log kèm lý do và **đo lại từ đầu**.
>
> Số liệu sinh từ `dataset_selection/probe_problem_def.py` → `problem_def.json`, đối chiếu bằng `check_doc.py`.

---

## §0 — Hợp đồng một trang

| | Chốt |
|---|---|
| **Đơn vị đánh giá** | `(user, ngày)` |
| **Nhãn** | `y_event` — ngày có ≥1 sự kiện độc hại |
| **Risk set** | **241.331** ô · **979** user · **411** ngày lịch · trung bình **587** user/ngày |
| **Chia dev/test** | theo **USER**, 60/40, phân tầng theo kịch bản — **đóng băng trong `split_users.csv`** |
| **Chỉ số chính** | `precision@k` với `k` = số ngày dương của tập đang đo, báo cáo dạng **khoảng [bi quan, lạc quan]** |
| **Mốc phải vượt** | **trần rò rỉ persona của chính tập đó** — không phải tỉ lệ nền |
| **Ba lớp** | A (bài toán chính) · B (use case vận hành) · C (ablation nghỉ việc) |
| **Bốn tầng metric** | ngày · sự cố · thời gian · tải vận hành |
| ❌ **Không báo cáo** | ROC-AUC làm chỉ số chính |

### Mốc của từng tập — **khác nhau, phải dùng đúng**

| Lớp A | Ô | `k` | Tỉ lệ nền | **Trần persona = mốc phải vượt** |
|---|---:|---:|---:|---:|
| Toàn bộ | 241.331 | 966 | 0,4003% | **10,56%** |
| **development** | 144.416 | 581 | 0,4023% | **9,33%** |
| **locked test** ★ | 96.915 | 385 | 0,3973% | **13,17%** |

> ⚠️ Trần của test (**13,17%**) **cao hơn** của dev (**9,33%**) vì 28 insider của test có ít ngày làm việc
> hơn nhưng cùng mật độ tấn công. **Một mô hình đạt 9% trên test là chưa vượt mốc**, dù nó vượt 10,56% của
> toàn bộ. Luôn so với trần **của chính tập đang báo cáo**.

---

## §1 — Đơn vị đánh giá và nhãn

**Đơn vị: `(user, ngày)`.** Không phải mức user.

Lý do đã đo: rò rỉ persona **75,7%** — một bộ phân loại chỉ dùng ngày **trước** cửa sổ tấn công vẫn đạt
precision@70 = 75,7% ở mức user ([`Weaknesses.md`](Weaknesses.md) §7). Chấm ở mức user là **đo chân dung do
simulator gán**, không đo phát hiện. Recall mức thực thể vẫn báo cáo, nhưng là **chỉ số phụ** (§5).

**Nhãn: `y_event`** — ngày có ≥1 sự kiện độc hại thật, không phải `y_window`. **926/1.892** ngày trong cửa
sổ `[start, end]` (**48,9%**) không có sự kiện độc hại nào; dùng `y_window` là nạp 48,9% nhiễu nhãn
([`Weaknesses.md`](Weaknesses.md) §2).

---

## §2 — Risk set

| Tên | Số dòng | Vai trò |
|---|---:|---|
| Feature store | **464.687** | lưới đầy đủ gồm cuối tuần/lễ — chỉ để tính cửa sổ trượt |
| Ngày làm việc | 330.452 | trung gian, **không** dùng báo cáo |
| **Risk set** ★ | **241.331** | **mọi** precision@k, lift, FP/ngày |

Risk set = ngày làm việc **có tenure ≥ 60 ngày làm việc**. Loại 60 ngày đầu vì trong **59.677** ô đó có
**0** ngày dương → một cờ "đang khởi động" tương đương nhãn `y = 0`
([`FEATURE-PLAN.md`](FEATURE-PLAN.md) §4).

`966 / 464.687 = 0,208%` — con số này **không** phải tỉ lệ nền và không được xuất hiện ở đâu.

> **Phạm vi đã thu hẹp:** hệ thống trả lời *"phát hiện được gì khi đã quen user ≥60 ngày làm việc"*.
> Cold-start là use case riêng, báo cáo tách ([`FEATURE-PLAN.md`](FEATURE-PLAN.md) §11).

---

## §3 — Chia development / locked test

### Chia theo **USER**, không theo thời gian

Chia theo thời gian **không bảo vệ được**: cùng một user có ngày đầu ở dev và ngày sau ở test, chân dung y
hệt nhau, nên rò rỉ persona 75,7% chuyển thẳng sang test.

```
dev  = 60% user   144.416 o | k = 581 | 42 insider
test = 40% user   96.915 o | k = 385 | 28 insider
```

Phân tầng theo kịch bản để cả hai bên đủ ba loại:

| | Người lành | kb1 | kb2 | kb3 |
|---|---:|---:|---:|---:|
| dev | 558 | 18 | 18 | 6 |
| test | 372 | 12 | 12 | 4 |

### Đóng băng thành file, không dựa vào seed

Split ghi ra **`dataset_selection/split_users.csv`** (sinh một lần với seed `20260731`, sau đó **chỉ đọc
lại**). Seed không ổn định giữa các phiên bản numpy/pandas — file thì ổn định.

### Quy tắc dùng (R2/R3 của [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §2)

| Việc | Được dùng tập nào |
|---|---|
| Chọn/loại đặc trưng · chỉnh ngưỡng · `min_peer_size` · `m₀` · biên winsorize · siêu tham số · fit scaler | **chỉ development** |
| Cấm theo **R1** (độ phân giải — không cần nhãn) | lúc nào cũng được |
| **Locked test** | mở **đúng một lần**, ở cuối bước 7 |

### ⚠️ Split theo user **không thay thế** kiểm tra theo thời gian

Split theo user chỉ trả lời *"mô hình có dùng được cho một user chưa từng thấy khi tinh chỉnh không"*.
Nó **không** tự kiểm tra *"mọi đặc trưng có thật sự chỉ dùng quá khứ không"*. Hai tầng, không thay nhau:

| Tầng | Cơ chế | Trả lời |
|---|---|---|
| **Ngoài** | group split theo **user** 60/40 | tổng quát hoá sang người chưa thấy |
| **Trong development** | **backtest rolling-origin theo thời gian** | pipeline có nhân quả không |
| Mọi đặc trưng | chỉ dùng dữ liệu ≤ ngày `t` | [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §10 |

### ⚠️ Đánh giá này là **batch-transductive**, không phải inductive thuần

Đặc trưng nhóm 4 (nhóm đồng cấp) tính trung vị từ **mọi** user cùng `role` trong cùng ngày, **kể cả user
thuộc test**. Đây là **thống kê không nhãn** nên không phải rò rỉ nhãn, và hợp lệ về vận hành nếu SOC chấm
theo lô cuối ngày với telemetry toàn công ty. Nhưng về nghiên cứu thì phải gọi đúng tên:

> **Kết quả chính là UEBA chấm theo lô cuối ngày (end-of-day, transductive)**, không phải hoàn toàn inductive.

**Sensitivity test bắt buộc:** chạy thêm một bản tính peer baseline **chỉ từ user thuộc development**, so với
bản dùng toàn tổ chức. Nếu chênh lệch lớn thì phương pháp phụ thuộc mạnh vào việc quan sát được dân số test
trong cùng ngày — điều đó phải nêu rõ khi báo cáo.

---

## §4 — Ba lớp đánh giá

Cả **70/70** insider đều nghỉ việc và **70/70** cuộc tấn công kết thúc trong 30 ngày trước ngày làm việc
cuối — artifact thiết kế, không phải phát hiện ([`../PLAN.md`](../PLAN.md) §8).

| Lớp | Dân số | Tín hiệu nghỉ việc | Vai trò |
|---|---|---|---|
| **A** | toàn bộ risk set | ❌ cấm hoàn toàn | **Bài toán chính** — mọi con số chính thức |
| **B** | người rời tổ chức, **HR báo trước `L` ngày** | ✅ dùng làm **bộ lọc**, không phải đặc trưng | **Use case vận hành có điều kiện** — xem cảnh báo bên dưới |
| **C** | toàn bộ risk set | ⚠️ cho phép `days_until_termination ≤ 14` làm **đặc trưng** | **Ablation** — đo xem tín hiệu nghỉ việc che mất bao nhiêu đóng góp hành vi |

### Số liệu từng lớp

| | Ô | `k` | Tỉ lệ nền | Trần persona |
|---|---:|---:|---:|---:|
| **A** toàn bộ | 241.331 | 966 | 0,4003% | 10,56% |
| **A** dev | 144.416 | 581 | 0,4023% | 9,33% |
| **A** test | 96.915 | 385 | 0,3973% | 13,17% |
| **B** toàn bộ | 18.210 | 966 | **5,3048%** | 10,56% |
| **B** dev | 12.016 | 581 | 4,8352% | 9,33% |
| **B** test | 6.194 | 385 | **6,2157%** | 13,17% |

**Lớp C dùng đúng risk set của lớp A** — khác nhau ở **quyền dùng đặc trưng**, không ở dân số.

### ⚠️ Lớp B là một **giả định**, không phải mô phỏng vận hành hoàn chỉnh

`ldap.parquet` chỉ có hai trường: `month` và `user_id`. **Không có trường nào ghi thời điểm HR nhận đơn nghỉ
việc.** "Người rời tổ chức" chỉ suy được từ việc *biến mất khỏi snapshot tháng sau* — nghĩa là **tại ngày `t`
đó là thông tin tương lai**. Lọc bằng "người này về sau sẽ nghỉ" là một **oracle filter**.

Cách xử lý: **tham số hoá bằng `L` = số ngày HR báo trước**, chỉ chấm các ô có `ngày_làm_việc_cuối − t ≤ L`.
Giả định trở nên hiển ngôn và có thể đo độ nhạy:

| `L` (ngày) | Ô | `k` | Tỉ lệ nền | Lift so với A | % ngày dương giữ được |
|---:|---:|---:|---:|---:|---:|
| 14 | 1.456 | 126 | 8,6538% | 21,6× | 13,0% |
| 30 | 2.974 | 369 | 12,4075% | 31,0× | 38,2% |
| **60** ★ | **5.578** | **966** | **17,3180%** | **43,3×** | **100,0%** |
| 90 | 8.049 | 966 | 12,0015% | 30,0× | 100,0% |
| ∞ *(oracle)* | 18.210 | 966 | 5,3048% | 13,3× | 100,0% |

**`L = 60` là điểm tốt nhất** — giữ **100,0%** ngày dương với tỉ lệ nền cao nhất (**17,3180%**), vì khoảng
cách xa nhất từ một ngày dương tới ngày làm việc cuối là **59** ngày (kb1 12–27 · kb2 0–59 · kb3 0–4).
Đáng chú ý: bản **oracle** (`L = ∞`) lại **kém hơn** `L = 60` về tỉ lệ nền, vì nó kéo theo cả những ngày rất
sớm của người sắp nghỉ. Bản oracle phủ **134** người rời tổ chức còn trong risk set.

> **Phát biểu chuẩn khi báo cáo:** lớp B là *"kịch bản ưu tiên điều tra **giả định có HR feed báo trước
> `L = 60` ngày**"*, **không** phải kết quả UEBA thuần hành vi. **Lớp A mới là kết quả chính đáng tin.**

Một điều vẫn đúng: lớp B có `k` bằng lớp A ở `L ≥ 60` vì **cả 70/70 insider đều nghỉ việc** — bộ lọc không
mất một ngày dương nào, chỉ cắt mẫu số.

---

## §5 — Bốn tầng metric

Chấm theo từng ngày **ưu ái kb2** (cửa sổ 56 ngày, chiếm 89,1% ô dương) và **trừng phạt kb3** (2 ngày).
Bốn tầng dưới đây phải báo cáo **cùng nhau**, không được chọn tầng có lợi.

| Tầng | Chỉ số | Trả lời câu gì |
|---|---|---|
| **1. Ngày** ★ | `precision@k` dạng khoảng · recall mức ngày | chỉ số **chính**, so với trần persona của chính tập đó |
| **2. Sự cố** | **incident recall** — mỗi insider có bị bắt **ít nhất một lần** không | *"có phát hiện được vụ này không"* — câu analyst thật sự hỏi |
| **3. Thời gian** | **time-to-first-alert** — số ngày từ ngày độc hại đầu tiên đến cảnh báo đầu tiên | phát hiện sớm hay sau khi dữ liệu đã ra khỏi cửa |
| **4. Tải vận hành** | cảnh báo/ngày · FP/ngày · cảnh báo/user/tuần | đề bài yêu cầu *"FP thấp nhất có thể"* |

### 5.1 — Công thức, chốt cứng

```
IncidentRecall = (so insider co >= 1 canh bao dung) / (tong so insider cua tap)
                 test: mau so = 28    dev: mau so = 42

TTFA(u)        = (ngay canh bao dung dau tien cua u) - (ngay doc hai dau tien cua u)
                 don vi: NGAY LAM VIEC. TTFA = 0 la bat ngay hom dau.
                 Insider khong bao gio bi bat -> KHONG tinh vao trung vi TTFA,
                 bao cao rieng la "khong phat hien: x/28".

MacroRecall    = ( recall(kb1) + recall(kb2) + recall(kb3) ) / 3
```

### 5.2 — Ba tình huống biên, chốt trước

| Tình huống | Quyết định |
|---|---|
| Bắt kb2 ở ngày thứ 10/28 ngày độc hại | **Tính là phát hiện** (incident recall = 1), nhưng `TTFA = 9`. Thêm chỉ số phụ **"phát hiện trong 3 ngày đầu"** để phân biệt sớm/muộn |
| Cảnh báo **sau khi** user đã nghỉ việc | **Không thể xảy ra** — lưới `panel_full` kết thúc ở ngày hoạt động cuối của mỗi user, nên không tồn tại ô nào sau đó |
| kb3 chỉ có 2 ngày, bắt được ngày thứ 2 | **Tính là phát hiện**, `TTFA = 1`. Vì kb3 chỉ có 2 cơ hội, luôn báo cáo **TTFA tách theo kịch bản**, không gộp |

### 5.3 — ⚠️ 385 ngày dương **không độc lập** — phải bootstrap theo user

| | Ngày dương | Insider | Trung vị ngày/insider | Max | Theo kịch bản |
|---|---:|---:|---:|---:|---|
| dev | 581 | **42** | 4 | 35 | kb1 49 · kb2 **520** · kb3 12 |
| test | 385 | **28** | 4 | 32 | kb1 36 · kb2 **341** · kb3 8 |

kb2 chiếm **341/385 = 84,6%** ngày dương của test, phần lớn là các chuỗi ngày liên tiếp của cùng một người.
**Cỡ mẫu độc lập thực tế là 28 insider, không phải 385 ngày.**

> **Quy tắc:** khoảng tin cậy 95% tính bằng **bootstrap lấy lại mẫu theo USER** (hoặc theo sự cố),
> **tuyệt đối không** bootstrap từng ô `(user, ngày)` — làm thế sẽ cho khoảng tin cậy hẹp giả tạo.

### 5.4 — Bảng bắt buộc trong mọi báo cáo kết quả

1. `precision@k` dạng **[bi quan, kỳ vọng, lạc quan]** (§6)
2. **Khoảng tin cậy 95%** bootstrap theo user
3. Recall **kb1 / kb2 / kb3** kèm **mẫu số thô**
4. **Incident recall** dạng `x/28` (test) hoặc `x/42` (dev)
5. **TTFA** tách theo kịch bản: trung vị + số không phát hiện
6. **FP/1.000 user/ngày** ở các mức ngân sách (§7)

**Không** dùng ROC-AUC làm chỉ số chính. Bài học phase 1: baseline ROC-AUC **0,9972** khi đo bằng thước vận
hành thật chỉ giảm 30,7% khối lượng và **xoá sạch 2 pha tấn công**.

---

## §6 — Quy tắc phá hoà

Khi nhiều ô có **cùng điểm** ở biên top-k, thứ tự giữa chúng là tuỳ tiện — và biên độ không nhỏ. Đo thật:

| Đặc trưng | Ô đồng hạng ở biên | precision@966 |
|---|---:|---|
| `n_device_connect` | **5.178** | **[1,14% – 1,55%]** — biên độ **0,41** điểm |
| `n_http` | **1.280** | [0,00% – 0,00%] |

### Quy tắc chốt

```
Voi diem so s va nguong tai hang k:
    tren  = { o : s > nguong }
    bang  = { o : s = nguong }        <- nhom hoa
    con   = k - |tren|                 <- so suat con lai chia cho nhom hoa

    LAC QUAN  = ( |duong trong tren| + min(con, |duong trong bang|) ) / k
    BI QUAN   = ( |duong trong tren| + max(0, con - |am trong bang|) ) / k
```

Và **giá trị kỳ vọng** khi phá hoà ngẫu nhiên — đây mới là hiệu năng vận hành trung bình:

```
    KY VONG = ( |duong trong tren| + con * |duong trong bang| / |bang| ) / k
```

- **Luôn báo cáo cả ba:** `[bi quan, **kỳ vọng**, lạc quan]`.
- **Bi quan là cận dưới**, dùng khi cần phát biểu thận trọng; **kỳ vọng** là con số vận hành trung bình.
  Không được chỉ báo một mình kỳ vọng khi biên độ ≥ 0,1 điểm.
- Một con số đơn lẻ chỉ được dùng khi khoảng có biên độ **< 0,1 điểm**.
- **Cấm** phá hoà bằng `random_state`, thứ tự dòng, hay tên user — mọi cách đó đều cho một con số trông
  chính xác nhưng không tái lập được về mặt ý nghĩa.

---

## §7 — Ngân sách analyst và FP/ngày

Risk set có **411** ngày lịch, trung bình **587** user được chấm mỗi ngày. Quy đổi:

### ⚠️ Phải chuẩn hoá theo dân số, không bê nguyên `k`

Dev có **352,2** user/ngày, test chỉ **235,8**. Bê nguyên `k = 4.110` (10 cảnh báo/ngày toàn tổ chức) vào
test sẽ thành **40,5** cảnh báo/1.000 user/ngày thay vì 17,0 — **phóng đại 2,5×**.

**Đơn vị dùng chung: cảnh báo / 1.000 user hoạt động / ngày.**

| Cảnh báo/ngày (toàn bộ) | Mật độ | `k` toàn bộ | `k` dev | `k` test |
|---:|---:|---:|---:|---:|
| **2** | 3,4 | 822 | 492 | 330 |
| **5** | 8,5 | 2.055 | 1.230 | 825 |
| **10** | 17,0 | 4.110 | 2.459 | 1.651 |
| **20** | 34,1 | 8.220 | 4.919 | 3.301 |

`k = 966` (mặc định, = số ngày dương) tương đương **2,35** cảnh báo/ngày, tức **4,0** cảnh báo/1.000
user/ngày — rất nhẹ so với SOC thật.

**Cách báo cáo:**

1. **Chỉ số chính:** `precision@k` với `k` = số ngày dương của tập đang đo — quy ước chuẩn, so trực tiếp
   được với trần persona.
2. **Kèm đường cong** precision / recall / FP-ngày ở **2 · 5 · 10 · 20** cảnh báo/ngày, để mentor chọn điểm
   vận hành thay vì ta tự đặt.

> ⚠️ Nhắc lại giới hạn của dataset: CERT là **"dense needles"** — 70/1.000 = **7,0%** insider so với
> **<0,1%** ở SOC thật. Mọi con số FP/ngày ở đây **lạc quan hơn thực tế**.

---

## §8 — Mốc phải vượt

| Mốc | Giá trị | Nghĩa |
|---|---:|---|
| Ngẫu nhiên (tỉ lệ nền) | **0,4003%** | đoán bừa |
| **Trần rò rỉ persona** ★ | **10,56%** (toàn bộ) · **9,33%** dev · **13,17%** test | một "nhà tiên tri" chỉ **đúng cả 70 insider** nhưng **không biết ngày nào** |
| Mục tiêu | **> trần của chính tập đang đo** | phần vượt lên mới là **phát hiện thật** |

Ở **mức user** có hai mốc khác, cao hơn nhiều: "rời tổ chức" **45,2%** và **rò rỉ persona 75,7%**. Đó là lý
do mức user chỉ được dùng làm chỉ số phụ.

---

## §9 — Những gì KHÔNG được làm

| # | Cấm | Vì |
|---|---|---|
| 1 | Đổi bất kỳ định nghĩa nào trong tài liệu này **sau khi đã nhìn kết quả** | chọn thước sau khi nhìn số là hình thức tối ưu theo test tệ nhất |
| 2 | Mở **locked test** quá một lần | mỗi lần mở là một lần rò rỉ |
| 3 | Báo cáo `precision@k` **một số duy nhất** khi biên độ phá hoà ≥ 0,1 điểm | §6 |
| 4 | Trộn kết quả nhánh **threat-informed** vào bảng chính | [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §8 |
| 5 | Gộp **cold-start** vào con số chính | [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §11 |
| 6 | Báo cáo **ROC-AUC** làm chỉ số chính | bài học phase 1 |
| 7 | So kết quả test với trần **10,56%** thay vì **13,17%** của chính tập test | §0 |

---

## §10 — Phụ lục tái lập

| Tệp | Vai trò |
|---|---|
| `dataset_selection/probe_problem_def.py` | sinh mọi số trong tài liệu này |
| `dataset_selection/problem_def.json` | nguồn số liệu, `check_doc.py` đối chiếu |
| **`dataset_selection/split_users.csv`** | ★ **split đã đóng băng** — không sinh lại, chỉ đọc |

```bash
cd E:\VIN_SOC\Tasks\phase2-ueba\dataset_selection
python probe_problem_def.py     # doc lai split_users.csv da co
python check_doc.py             # -> 0 van de
```

Môi trường: conda env `tf-gpu` · pandas 2.1.0 · numpy 1.26.4.
