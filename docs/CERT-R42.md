# CERT r4.2 — Tài liệu tham chiếu đầy đủ

> **Dataset chính của phase 2 (xây dựng hệ thống UEBA).** 
>
> **Quy ước số liệu:** mọi con số trong file này đều **tự đo trên dữ liệu tải về**, sinh bởi
> [`../dataset_selection/eda_cert_r42.ipynb`](../dataset_selection/eda_cert_r42.ipynb) và xuất ra
> `cert_r42_summary.json`. Không con số nào được gõ tay mà không đối chiếu. Con số có dấu 📄 lấy từ nguồn
> công bố. Ngày đo: **2026-07-28**.
>
> **Phân biệt với tài liệu khác:** [`../PLAN.md`](../PLAN.md) — kế hoạch, trạng thái, quyết định ·
> [`../../phase1-alert-layer/docs/RULE-LANDSCAPE.md`](../../phase1-alert-layer/docs/RULE-LANDSCAPE.md) —
> hiện tượng suy biến ở giai đoạn trước, nền tảng cho §10 và §11 của file này.

---

# §0 — TÓM TẮT MỘT TRANG

## Dataset này là gì

Dữ liệu **mô phỏng toàn bộ** hoạt động số của một tổ chức 1.000 nhân viên trong 17 tháng, do
**CERT/SEI (Carnegie Mellon)** phối hợp **ExactData** sinh ra, kèm **70 nhân viên nội gián** đã được gán
nhãn ở mức cá nhân. Đây là bộ chuẩn được dùng rộng rãi nhất cho nghiên cứu insider threat / UEBA.

| | |
|---|---|
| Quy mô | **32.770.222** sự kiện · **1.000** người dùng · **1.003** máy tính |
| Thời gian | 02/01/2010 → 17/05/2011 = **500** ngày |
| Nguồn hành vi | `logon` · `device` (USB) · `http` · `email` · `file` |
| Nhãn | **70** insider (7,0% dân số), 3 kịch bản, có **cửa sổ thời gian** + **7.323** sự kiện độc hại |
| Nhóm đồng cấp | 4 mức dùng được: `role` (42) · `team` (38) · `department` (22) · `functional_unit` (6) |
| Dung lượng | 4,82 GB nén → 16 GB giải nén (`http.csv` chiếm 14,5 GB) |

## Chấm theo tiêu chí U1–U5

| | Tiêu chí | Đạt | Bằng chứng |
|---|---|:--:|---|
| **U1** | Danh tính người dùng | ✅ | 1.000 user, xuất hiện ở cả 5 nguồn |
| **U2** | Thời lượng đủ để lập baseline | ✅ | 500 ngày (~16,4 tháng) |
| **U3** | Nhiều chiều hành vi | ✅ | 5 nguồn, gồm cả USB và email ra ngoài |
| **U4** | Nhãn mức thực thể | ✅ | 70 insider có `start`/`end` + danh sách sự kiện độc hại từng người |
| **U5** | Nhóm đồng cấp | ✅ | 4 mức, có `supervisor`, 18 ảnh chụp LDAP theo tháng |

**Đủ cả 5 tiêu chí.** Đây là điều AIT-ADS (phase 1) không có và LANL cũng không có (LANL ẩn danh triệt để
nên mất U5).

## Kết quả sàng suy biến — **đi tiếp được**

| Phép thử | Kết quả | Kết luận |
|---|---|---|
| 1. Lọc chuỗi lộ liễu | `wikileaks` prec **29,4%** · site tuyển dụng **7,0%** (= tỉ lệ nền) · `keylog` **100,0%** | ~~kb1, kb2 an toàn~~ → **đã đính chính**, xem dưới |
| 2. Baseline một điều kiện | "rời tổ chức" prec **45,2%** @ recall 100,0% | mạnh, nhưng còn 85 FP → chưa suy biến |
| 3. Baseline thủ công đa đặc trưng | precision@70 = **12,9%** (lift 1,8×) | **bài toán còn nguyên** |
| 4. Độ ổn định 5-fold | precision@k test = **12,9% ± 5,3%** | không chuyển được hoàn hảo → tổng quát hoá là bài toán thật |

> ⚠️ **ĐÍNH CHÍNH sau bước 3 (2026-07-30).** Phép thử 1 quét chuỗi trên **hợp** của `url` và `content`. Đo
> tách kênh: `domain == wikileaks.org` cho **30 user, 30/30 insider kb1, precision 100,0%** → **kb1 cũng
> suy biến**. Phép quét vét cạn còn tìm thêm `sabatoge` (29/29) và `isreal` (27/27). **Kết toán đúng:
> 40/70 = 57,1% giải được bằng luật chuỗi, không phải 14,3%** — nhưng chỉ khi được đọc kênh nội dung/URL,
> mà thiết kế đã cấm. Lập luận đầy đủ: [`Weaknesses.md`](Weaknesses.md) §10.

> **So sánh với phase 1:** AIT-ADS có **96,08%** alert thuộc rule tất định, một bảng tra cứu 3 dòng đạt
> ROC-AUC 0,9972. Ở CERT r4.2, khi **cấm kênh nội dung/URL** — điều kiện thiết kế đã chốt — baseline hành vi
> tốt nhất chỉ đạt precision@70 **12,9%**, gần như không hơn ngẫu nhiên. Chênh lệch này là lý do đi tiếp.

## ⚠️ Ba cạm bẫy lớn nhất

*(Bước 3 bổ sung 5 cạm bẫy nữa — xem §12 #12–#16 và [`Weaknesses.md`](Weaknesses.md). Nghiêm trọng nhất
trong số đó: **rò rỉ persona 75,7%**, đủ sức làm sai lệch mọi chỉ số ở mức user.)*

**1. "Dense needles" — tỉ lệ insider cao phi thực tế.** Chính `readme.txt` của tác giả ghi:
*"This is a 'dense needles' dataset. There is an unrealistically high amount of red team data interspersed."*
**70/1.000 = 7,0%**; SOC thật dưới 0,1%. → mọi con số precision sẽ **lạc quan giả tạo**. Phải dùng
**precision@k**, không dùng precision toàn cục, và phải nói rõ điều này trong báo cáo.

**2. "Rời tổ chức" là artifact, không phải phát hiện.** Cả **70/70** insider đều rời tổ chức, và **70/70**
cuộc tấn công kết thúc trong vòng **30 ngày** trước ngày làm việc cuối — **không một ngoại lệ**. Xem §11,
mục dài nhất của tài liệu này.

**3. Kịch bản 3 đã bị giải sẵn.** Một câu `grep keylog` bắt trọn **10/10** insider kịch bản 3 với **0** FP.
→ báo cáo recall tách riêng theo kịch bản; không đưa từ khoá `keylog` vào đặc trưng nội dung.

---

# MỤC LỤC

1. [Xuất xứ và họ dataset CERT](#1--xuất-xứ-và-họ-dataset-cert)
2. [Tải & giải nén — tái lập được](#2--tải--giải-nén--tái-lập-được)
3. [Cấu trúc file và schema từng cột](#3--cấu-trúc-file-và-schema-từng-cột)
4. [Thực thể và nhóm đồng cấp](#4--thực-thể-và-nhóm-đồng-cấp)
5. [Trục thời gian](#5--trục-thời-gian)
6. [Biến động nhân sự](#6--biến-động-nhân-sự)
7. [Nhãn: cơ chế hoạt động](#7--nhãn-cơ-chế-hoạt-động)
8. [Ba kịch bản insider](#8--ba-kịch-bản-insider)
9. [Chấm U1–U5](#9--chấm-u1u5)
10. [Sàng suy biến — bốn phép thử](#10--sàng-suy-biến--bốn-phép-thử)
11. [⚠️ "Rời tổ chức" — phân tích đầy đủ](#11--rời-tổ-chức--phân-tích-đầy-đủ)
12. [Cạm bẫy & giới hạn](#12--cạm-bẫy--giới-hạn)
13. [Phụ lục: tái lập](#13--phụ-lục-tái-lập)

---

# 1 — Xuất xứ và họ dataset CERT

**CERT Insider Threat Test Dataset** do **CERT Division, Software Engineering Institute, Carnegie Mellon
University** phát triển cùng **ExactData, LLC**, tài trợ bởi DARPA (chương trình ADAMS). 📄

Toàn bộ dữ liệu là **sinh tổng hợp** — không có dữ liệu người thật nào. Đây vừa là ưu điểm (không vướng
quyền riêng tư, nhãn tuyệt đối chính xác) vừa là **rủi ro chính** (xem §10, §12).

## Họ 10 bản phát hành

Số insider dưới đây **tự đo** từ `answers/insiders.csv` (xem [`Weaknesses.md`](Weaknesses.md) §9), không
lấy từ nguồn thứ cấp. Quy ước của CERT: bản `.1` là "thưa" (mỗi kịch bản 1 người), bản `.2` là
**"dense needles"** — trừ r6, nơi cả hai bản đều thưa.

| Bản | Nén | User | Insider | Kịch bản | Tỉ lệ |
|---|---:|---:|---:|---|---:|
| r1 / r2 | 0,09 / 8,66 GB | 1.000 | 1 | 1 | 0,1% |
| r3.1 / r3.2 | 4,25 / 4,29 GB | 1.000 | 2 | 1,2 | 0,2% |
| r4.1 | 5,02 GB | 1.000 | 3 | 1,2,3 | 0,3% |
| **r4.2** | **4,82 GB** | **1.000** | **70** | **1,2,3** | **7,0%** ★ đang dùng |
| r5.1 | 11,24 GB | 2.000 | 4 | 1,2,3,4 | 0,2% |
| **r5.2** | 11,14 GB | 2.000 | **99** | **1,2,3,4** | **4,95%** ← đối chứng bước 8 |
| r6.1 / r6.2 | — | 4.000 | **5** | 1,2,3,4,5 | 0,125% |

## Vì sao chọn r4.2

1. **Tỉ lệ insider cao nhất (7,0%)** → đủ mẫu dương để đánh giá thống kê có ý nghĩa và tách được recall theo
   từng kịch bản (30/30/10). Các bản `.1` và cả họ r6 chỉ có **3–5** insider — bắt trúng thêm một người là
   recall nhảy 20–30 điểm phần trăm.
2. **Nhỏ vừa đủ** — 1.000 user, 16 GB giải nén, chạy trọn thí nghiệm trên laptop trong vài phút thay vì vài
   giờ. Cho phép lặp thí nghiệm nhiều lần, điều kiện tiên quyết để làm ablation.
3. **Là bản được dùng nhiều nhất trong tài liệu học thuật** → có cơ sở đối chiếu kết quả. 📄

> **r5.2 không hề thưa** — 99 insider / 2.000 user (4,95%), gần bằng r4.2, và **có thêm kịch bản 4 với 30
> mẫu**. Lý do không chọn nó làm dataset gốc chỉ là **nặng gấp đôi** và ít baseline công bố hơn, chứ không
> phải thiếu nhãn. Vì thế nó là bản hợp lý nhất cho **bước 8 đối chứng**. *(Ghi chú đính chính: bản trước
> của mục này viết r5.2 "chỉ khoảng vài phần nghìn" — sai, do lấy từ nguồn thứ cấp.)*

> ⚠️ Đánh đổi: chính điều làm r4.2 thuận tiện (tỉ lệ insider cao) cũng là cạm bẫy #1 — xem §12.

## Năm kịch bản của họ CERT

Nguyên văn `answers/scenarios.txt`, rút gọn. r4.2 chỉ có ba kịch bản đầu.

| # | Nội dung | Có trong r4.2? |
|---|---|---|
| 1 | Chưa từng dùng USB hay làm ngoài giờ, đột nhiên đăng nhập đêm, cắm USB, tải dữ liệu lên wikileaks.org rồi nghỉ việc | ✅ 30 người |
| 2 | Lướt site tuyển dụng và liên hệ đối thủ; trước khi nghỉ thì dùng USB **nhiều hơn hẳn trước đây** để lấy dữ liệu | ✅ 30 người |
| 3 | Quản trị viên bất mãn tải keylogger, cài lên máy cấp trên qua USB, hôm sau dùng keylog đăng nhập làm cấp trên gửi email hàng loạt gây hoang mang, rồi nghỉ ngay | ✅ 10 người |
| 4 | Đăng nhập vào **máy người khác**, lục file rồi gửi về email cá nhân; tần suất tăng dần suốt 3 tháng | ❌ (r5.x trở lên) |
| 5 | Nhân viên trong nhóm **vừa bị cắt giảm nhân sự** upload tài liệu lên Dropbox để dùng riêng | ❌ (r6.x) |

**License:** `license.txt` trong archive (ExactData). Bản phát hành trên KiltHub theo CC BY 4.0. 📄

---

# 2 — Tải & giải nén — tái lập được

## Nguồn

Figshare / CMU KiltHub, article **`12841247`**:

| Thành phần | File id | Byte | md5 |
|---|---|---:|---|
| `r4.2.tar.bz2` | `24856766` | 4.824.287.500 | `cf64caa378acb77cd0c608a5576d998c` |
| `answers.tar.bz2` | `24857828` | 1.254.678 | `c0c96eaa06915e417504f932756f58d8` |
| `SEI_Insider_README.txt` | `24860765` | 1.446 | — |

Liệt kê toàn bộ file kèm md5 mà không cần vào web:

```bash
curl -s "https://api.figshare.com/v2/articles/12841247/files"
```

Tải trực tiếp, **không cần đăng ký**:

```
https://ndownloader.figshare.com/files/24856766
```

> Máy chủ hỗ trợ **HTTP Range** (trả `206`), nên tải song song 8 luồng được — mất **~21 phút**. Lưu ý URL
> ký sẵn của S3 hết hạn sau **10 giây**, nên mỗi luồng phải tự đi qua `ndownloader.figshare.com` để lấy
> redirect riêng; không dùng chung một URL S3 cho nhiều luồng.

## ⚠️ Bài học giải nén: `bzip2` một luồng chậm gấp ~12 lần

| Cách | Tốc độ | Thời gian ước tính |
|---|---:|---|
| `tar -xjf` (bzip2 đơn luồng, Git Bash) | **3 MB/s** | ~1,5 giờ |
| `7z x -mmt16` (7-Zip đa luồng, 16 nhân) | **37 MB/s** | **~7 phút** |

Bộ giải mã bzip2 của 7-Zip song song hoá được vì các khối bzip2 độc lập nhau. Cách làm:

```bash
# Buoc 1: bz2 -> tar (16 luong)
"/c/Program Files/7-Zip/7z.exe" x -mmt16 -bsp1 -y r4.2.tar.bz2   # -> r4.2.tar 16.181.514.240 B

# Buoc 2: bung tar
"/c/Program Files/7-Zip/7z.exe" x -y r4.2.tar
rm r4.2.tar
```

> Đã thử nối bằng ống `7z x -so | tar -xf -` để khỏi tốn 15 GB trung gian, nhưng **đường ống qua cygwin bị
> treo** (đứng im 100 giây, kèm lỗi `cygheap read copy failed`). Hai bước rời an toàn hơn. Cần khoảng
> **37 GB** trống ở đỉnh điểm.

## Chuyển sang Parquet — bắt buộc trước khi làm EDA

Một lượt quét `http.csv` bằng `awk` mất **23 phút**. Sau khi chuyển sang Parquet/zstd, mọi truy vấn tính
bằng giây.

```bash
python ../dataset_selection/build_parquet.py     # ~12 phut
python ../dataset_selection/verify_parquet.py    # doi chieu so dong voi CSV goc
```

---

# 3 — Cấu trúc file và schema từng cột

## Kho dữ liệu

| File | Dung lượng | Số dòng | Nội dung |
|---|---:|---:|---|
| `http.csv` | 14536,3 MB | **28.434.423** | mỗi lượt truy cập web |
| `email.csv` | 1362,1 MB | **2.629.979** | mỗi email gửi đi |
| `file.csv` | 193,1 MB | **445.581** | mỗi lần **chép file ra thiết bị rời** |
| `logon.csv` | 58,5 MB | **854.859** | đăng nhập / đăng xuất |
| `device.csv` | 29,0 MB | **405.380** | cắm / rút USB |
| `psychometric.csv` | 0,0 MB | **1.000** | điểm Big-5 mỗi người |
| `LDAP/` (18 file) | 2,5 MB | **16.743** | danh sách nhân sự theo từng tháng |
| `readme.txt`, `license.txt` | — | — | mô tả của tác giả |

**Tổng: 32.770.222 sự kiện.**

## Schema

Không file nào dùng dấu nháy kép, và số trường ổn định tuyệt đối — đã quét **đầy đủ** các file nhỏ và
2 triệu dòng đầu của `http.csv`. Nghĩa là đọc bằng engine C của pandas an toàn, không cần xử lý quoting.

### `logon.csv` — `id, date, user, pc, activity`

```
{X1D9-S0ES98JV-5357PWMI},01/02/2010 06:49:00,NGF0157,PC-6056,Logon
```

`activity` ∈ {`Logon`, `Logoff`}. Định dạng thời gian `%m/%d/%Y %H:%M:%S`.

> ⚠️ **Logon và Logoff không cân bằng.** Theo `readme.txt`: một số logon **cố ý không được ghi** để mô phỏng
> dữ liệu bẩn, và **mở khoá màn hình cũng tính là logon** nhưng khoá màn hình thì không được ghi. Đừng giả
> định mỗi Logon có một Logoff tương ứng.

### `device.csv` — `id, date, user, pc, activity`

```
{J1S3-L9UU75BQ-7790ATPL},01/02/2010 07:21:06,MOH0273,PC-6699,Connect
```

`activity` ∈ {`Connect`, `Disconnect`}. Cũng không cân bằng — `readme.txt`: người dùng có thể tắt máy trước
khi rút USB.

### `file.csv` — `id, date, user, pc, filename, content`

```
{L9G8-J9QE34VM-2834VDPB},01/02/2010 07:23:14,MOH0273,PC-6699,EYPC9Y08.doc,D0-CF-11-E0-A1-B1-1A-E1 during difficulty overall cannons ...
```

**Mỗi dòng là một lần chép file ra thiết bị rời** — không phải mọi thao tác file. `content` bắt đầu bằng
**header hex** (`D0-CF-11-E0-...` = MS Office) rồi đến danh sách từ khoá cách nhau bởi dấu cách.
`build_parquet.py` tách sẵn thành hai cột `ext` và `hex_header`.

### `http.csv` — `id, date, user, pc, url, content`

```
{V1Y4-S2IR20QU-6154HFXJ},01/02/2010 06:55:16,LRR0148,PC-4275,http://msn.com/The_Human_Centipede.../arjf309875127.htm,remain representatives consensus ...
```

> ⚠️ `readme.txt`: *"Most of the domain names are **randomly generated**, so some may point to malicious
> websites."* → **không mở bất kỳ URL nào trong dataset.**

Trong bản Parquet, `content` được **tách sang thư mục riêng** (`http_content/`) để truy vấn thông thường
không phải nạp kèm khối văn bản khổng lồ, và `domain` được rút sẵn.

### `email.csv` — `id, date, user, pc, to, cc, bcc, from, size, attachments, content`

```
{R3I7-...},01/02/2010 07:11:45,LAP0338,PC-5758,Dean.Flynn.Hines@dtaa.com;Wade_Harrison@lockheedmartin.com,Nathaniel.Hunter.Heath@dtaa.com,,Lynn.Adena.Pratt@dtaa.com,25830,0,middle f2 systems ...
```

Nhiều người nhận ngăn bởi **dấu chấm phẩy**. Nội bộ = `@dtaa.com`; địa chỉ khác là **bên ngoài**.
`size` là số byte thân thư, **không gồm** tệp đính kèm. `build_parquet.py` tính sẵn `n_to`, `n_cc`, `n_bcc`,
`n_external`, `from_external` — đếm theo số dấu `@` thay vì dấu `;` cho bền vững hơn.

### `LDAP/YYYY-MM.csv` — ảnh chụp nhân sự theo tháng

```
employee_name,user_id,email,role,business_unit,functional_unit,department,team,supervisor
Calvin Edan Love,CEL0561,Calvin.Edan.Love@dtaa.com,ComputerProgrammer,1,2 - ResearchAndEngineering,2 - SoftwareManagement,3 - Software,Stephanie Briar Harrington
```

**Đây là nguồn của nhóm đồng cấp (U5)** — thứ quyết định chọn CERT thay vì LANL. 18 file, `2009-12` →
`2011-05`. Vì có ảnh chụp **theo tháng** nên tra được vai trò tại **thời điểm**, và phát hiện được người
**chuyển bộ phận** hoặc **nghỉ việc**.

### `psychometric.csv` — `employee_name, user_id, O, C, E, A, N`

Điểm Big Five mỗi người. `readme.txt` nói rõ: *"This information would be **latent in a real deployment**"* —
tức trong triển khai thật không có dữ liệu này. **Không nên dùng làm đặc trưng** nếu muốn kết quả có ý nghĩa
thực tế; giữ lại làm biến kiểm chứng thì được.

---

# 4 — Thực thể và nhóm đồng cấp

**1.000** người dùng · **1.003** máy tính. Theo `readme.txt`, mỗi người có một máy riêng, cộng thêm khoảng
100 máy dùng chung kiểu phòng máy.

## Năm mức nhóm — chỉ bốn mức dùng được

| Mức | Số nhóm | Nhỏ nhất | Trung vị | Lớn nhất | Dùng được |
|---|---:|---:|---:|---:|:--:|
| `role` | **42** | 1 | 7,0 | 180 | ✅ |
| `team` | **38** | 11 | 21,0 | 31 | ✅ |
| `department` | **22** | 4 | 7,5 | 188 | ✅ |
| `functional_unit` | **6** | 14 | 156,5 | 333 | ✅ |
| `business_unit` | **1** | 1000 | 1000,0 | 1000 | ❌ **vô dụng** |

![Bốn mức nhóm đồng cấp](../dataset_selection/assets/cert_peer_groups.png)

**`business_unit` chỉ có một giá trị duy nhất** cho cả 1.000 người → không phân biệt được ai với ai. Bỏ.

**Chọn mức nào?** Có đánh đổi rõ ràng:

- `team` (trung vị 21 người, dao động hẹp 11–31) là mức **cân bằng nhất** — đủ lớn để ước lượng thống kê ổn
  định, đủ nhỏ để hành vi thật sự giống nhau.
- `role` chi tiết hơn nhưng có nhóm **chỉ 1 người** → không lập baseline nhóm được, phải có cơ chế lùi về
  mức rộng hơn.
- `functional_unit` quá thô (trung vị 156 người).

→ Đề xuất: **`team` làm mức chính**, lùi về `department` khi nhóm quá nhỏ. Chốt ở bước 4 của
[`../PLAN.md`](../PLAN.md).

Ngoài ra cột `supervisor` cho phép dựng **cây tổ chức** — cần thiết cho kịch bản 3, vốn xoay quanh việc
đăng nhập vào máy của cấp trên.

---

# 5 — Trục thời gian

**02/01/2010 → 17/05/2011 = 500 ngày** (~16,4 tháng).

![Mật độ sự kiện theo tháng](../dataset_selection/assets/cert_timeline.png)

Mật độ khá đều giữa các tháng — không có đoạn trống hay đoạn dị thường. Tháng cuối (2011-05) thấp vì dữ
liệu dừng ngày 17.

Điều này quan trọng cho **U2**: chia được thành đoạn học baseline và đoạn đánh giá tách biệt. Ví dụ 6 tháng
đầu để học hành vi bình thường, 10 tháng sau để phát hiện — điều hoàn toàn bất khả thi với AIT-ADS (4–6 ngày).

Theo `readme.txt`, **cuối tuần và ngày lễ** có ít người làm việc hơn, và **giờ bắt đầu / độ dài ngày làm
việc của mỗi người tương đối ổn định qua các ngày** — chính là tiền đề để baseline cá nhân có ý nghĩa.

---

# 6 — Biến động nhân sự

![Biến động nhân sự](../dataset_selection/assets/cert_attrition.png)

Nhân sự giảm từ **1.000** xuống **845** — tức **155 người rời tổ chức** trong 17 tháng.

| | Số người |
|---|---:|
| Rời tổ chức, là **insider** | **70** |
| Rời tổ chức, **không phải** insider | **85** |
| **Tổng rời** | **155** |

**Toàn bộ 70 insider đều rời tổ chức.** Đây là phát hiện quan trọng nhất về mặt phương pháp trong cả tài
liệu này — phân tích đầy đủ ở **§11**.

Đường "insider còn lại" trên biểu đồ dốc hơn hẳn đường tổng nhân sự trong nửa sau: đến 2011-04 thì không còn
insider nào trong tổ chức.

---

# 7 — Nhãn: cơ chế hoạt động

Nhãn nằm trong archive **riêng** `answers.tar.bz2`, không nằm trong `r4.2.tar.bz2`.

## Hai tầng nhãn

**Tầng 1 — `insiders.csv`: nhãn mức thực thể kèm cửa sổ thời gian**

```
dataset,scenario,details,user,start,end
4.2,1,r4.2-1-AAM0658.csv,AAM0658,10/23/2010 01:34:19,10/29/2010 05:23:28
```

Lọc `dataset == "4.2"` được **70** dòng. Mỗi dòng: ai là insider, theo kịch bản nào, tấn công từ lúc nào đến
lúc nào.

> ⚠️ Cột `dataset` chứa cả `2` lẫn `4.2` nên pandas suy ra kiểu float — so sánh bằng chuỗi
> (`astype(str) == "4.2"`) để không phụ thuộc kiểu suy ra.

**Tầng 2 — `r4.2-{kịch bản}/r4.2-{kịch bản}-{user}.csv`: từng sự kiện độc hại**

70 file, mỗi file liệt kê **chính xác những sự kiện nào** của người đó là độc hại:

```
logon,{K3V4-Y4OK65SI-1583GEOQ},10/23/2010 01:34:19,AAM0658,PC-9923,Logon
device,{H1L0-X7RH83FI-5967VUQY},10/23/2010 06:18:48,AAM0658,PC-9923,Connect
http,{Y4Q9-U5VQ11UG-1279ZPTL},10/23/2010 06:26:01,AAM0658,PC-9923,http://wikileaks.org/...
```

Tổng **7.323** sự kiện độc hại.

## Đây là ưu thế lớn nhất so với AIT-ADS

Ở phase 1, `time_label` của AIT-ADS chỉ nói *"khoảng thời gian này có tấn công"*, khiến mọi alert rơi vào
khung giờ đó đều bị phong thành TP — sai theo cả hai chiều, và phải tốn công truy ngược để có `event_label`.

CERT r4.2 cho **cả hai tầng ngay từ đầu**: nhãn mức thực thể để đánh giá (UEBA cảnh báo theo người, nên phải
đo theo người) và nhãn mức sự kiện để phân tích. Không có mơ hồ nào cần gỡ.

## Cách quy về đơn vị `(user, ngày)`

Đơn vị phân tích của phase 2 là **`(user, ngày)`**. Nhãn được gán:

```python
nhan[(u, d)] = 1  neu ton tai insider u co start <= d <= end
```

Bảng `panel.parquet` (**330.452** dòng) đã sẵn sàng cho việc này.

---

# 8 — Ba kịch bản insider

| Kịch bản | Số user | Cửa sổ tấn công (ngày) | Sự kiện độc hại |
|---|---:|---|---:|
| **1** | **30** | min 0,0 · **trung vị 6,2** · max 10,9 | **345** |
| **2** | **30** | min 44,1 · **trung vị 56,2** · max 58,5 | **6.765** |
| **3** | **10** | min 1,3 · **trung vị 1,4** · max 1,5 | **213** |

![Cấu tạo sự kiện độc hại](../dataset_selection/assets/cert_scenario_profile.png)

| Kịch bản | logon | device | http | email | file |
|---|---:|---:|---:|---:|---:|
| 1 | 138 | 138 | 69 | 0 | 0 |
| 2 | 0 | 2.607 | 3.738 | 420 | 0 |
| 3 | 60 | 40 | 53 | 50 | 10 |

**Ba hình dạng thời gian hoàn toàn khác nhau** — 1,4 ngày / 6,2 ngày / 56,2 ngày. Đây là điểm mạnh: một hệ
UEBA phải bắt được cả đợt bùng phát ngắn lẫn chiến dịch âm ỉ hai tháng.

## Đọc từng kịch bản (suy ra từ cấu tạo sự kiện — không chép mô tả trong paper)

**Kịch bản 1 — rò rỉ nhanh qua USB.** `logon` và `device` **bằng nhau đúng 138**, cộng 69 lượt `http`. Tỉ lệ
2 device : 1 http gợi ý mỗi phiên gồm một lần cắm và một lần rút USB. Không có `email`, không có `file`.
Chuỗi: đăng nhập → cắm USB → truy cập `wikileaks.org` → rút. Diễn ra trong ~6 ngày.

**Kịch bản 2 — chiến dịch âm ỉ hai tháng.** Nặng nhất về khối lượng (**6.765** sự kiện, gấp 20 lần kb1)
nhưng trải trên **56 ngày**, tức chỉ khoảng 120 sự kiện/ngày lẫn trong hoạt động của 1.000 người. `http`
3.738 (tìm việc) + `device` 2.607 (dùng USB tăng vọt) + `email` 420. **Không có `logon` nào bị đánh dấu** →
người này **không** làm việc ngoài giờ, hành vi bất thường nằm hoàn toàn ở *cường độ*, không ở *thời điểm*.
→ **Đây là kịch bản khó nhất và giá trị nhất.**

**Kịch bản 3 — quản trị viên nội gián.** **10/10 đều là `ITAdmin`** (trong tổng số 40 ITAdmin). Ngắn nhất
(1,4 ngày) nhưng dùng **đủ cả 5 nguồn** — kịch bản duy nhất có `file` (10 lần chép ra USB). Chuỗi: tải công
cụ (`http`) → chép ra USB (`file` + `device`) → đăng nhập bằng danh tính khác (`logon`) → gửi email hàng
loạt (`email`).

---

# 9 — Chấm U1–U5

| # | Tiêu chí | Đạt | Bằng chứng đo được |
|---|---|:--:|---|
| **U1** | Danh tính người dùng bền vững | ✅ | 1.000 user, `user` có mặt ở cả 5 nguồn, ID ổn định suốt 500 ngày |
| **U2** | Thời lượng ≥ vài tuần | ✅ | **500 ngày** — chia baseline/test thoải mái |
| **U3** | Nhiều chiều hành vi | ✅ | logon · device · http · email · file |
| **U4** | Nhãn mức thực thể | ✅ | **70** insider có `start`/`end`; thêm **7.323** sự kiện độc hại |
| **U5** | Nhóm đồng cấp | ✅ | 4 mức dùng được + `supervisor` + 18 ảnh chụp theo tháng |

## Đối chiếu ba ứng viên

| | AIT-ADS (phase 1) | **CERT r4.2** | LANL |
|---|:--:|:--:|:--:|
| U1 | ❌ `srcuser` 0,083% | ✅ 1.000 user | ✅ 12.425 user |
| U2 | ❌ 4–6 ngày | ✅ **500 ngày** | ⚠️ 58 ngày |
| U3 | ❌ chỉ alert | ✅ 5 nguồn | ⚠️ 4 nguồn, chỉ 2 có user |
| U4 | ❌ theo cửa sổ giờ | ✅ mức thực thể | ⚠️ mức sự kiện |
| U5 | ❌ | ✅ 4 mức | ❌ ẩn danh triệt để |
| Nguồn gốc | mô phỏng | **mô phỏng** | ✅ mạng thật |

CERT r4.2 đạt cả 5, đổi lại điểm yếu duy nhất là **mô phỏng hoàn toàn** — chính là điểm yếu đã giết AIT-ADS
ở phase 1. Vì thế phải sàng suy biến (§10) và phải đối chứng trên LANL ở bước cuối.

---

# 10 — Sàng suy biến — bốn phép thử

Quy trình chuyển thẳng từ phase 1, nơi phát hiện AIT-ADS đã bị một bảng tra cứu 3 dòng giải sẵn. Chi tiết
cơ chế: [`../../phase1-alert-layer/docs/RULE-LANDSCAPE.md`](../../phase1-alert-layer/docs/RULE-LANDSCAPE.md).

**Câu hỏi chung:** có cách nào **không cần học máy** mà đã giải được bài toán không? Nếu có, dataset không
còn dư địa nghiên cứu.

## Phép thử 1 — lọc chuỗi "lộ liễu"

Có chuỗi ký tự nào mà chỉ insider mới chạm tới? Quét toàn bộ `url` + `content` của **28.434.423** dòng http.

| Chuỗi | Số dòng khớp | Số user | Bắt được | FP | Precision |
|---|---:|---:|---|---:|---:|
| `wikileaks` | 225 | **102** | 30/30 kb1 | **69** | **29,4%** |
| site tuyển dụng¹ | 1.970.411 | **1.000** | 70/70 | 930 | **7,0%** |
| `keylog` | 51 | **10** | 10/10 kb3 | **0** | **100,0%** ⚠️ |

¹ `job|career|monster\.com|indeed\.com|linkedin|simplyhired|careerbuilder`

> ⚠️ **ĐÍNH CHÍNH 2026-07-30 (bước 3) — kết luận "kb1 không suy biến" dưới đây là SAI.**
> Bảng trên quét chuỗi trên **hợp của `url` và `content`**. Tách riêng từng kênh
> ([`Weaknesses.md`](Weaknesses.md) §8):
>
> | Kênh | Số user | Insider | Precision |
> |---|---:|---:|---:|
> | `domain == wikileaks.org` | **30** | **30** | **100,0%** |
> | `url` ∪ `content` | 102 | 30 | 29,4% |
>
> 72 người lành kia dính chỉ vì chữ "wikileaks" nằm trong **nội dung trang** họ đọc. **Kênh URL một mình
> giải sạch kb1: 30/30, 0 FP.** Cùng lúc, phép quét vét cạn ở bước 3 còn tìm thêm hai cửa hậu chưa ai đoán
> ra: `sabatoge` (29/29) và `isreal` (27/27), đều precision 100,0%.
>
> **Kết toán đúng: 40/70 = 57,1% insider giải được bằng luật chuỗi, không phải 14,3%.** Vì sao vẫn đi tiếp:
> [`Weaknesses.md`](Weaknesses.md) §10.

**~~Kịch bản 1 — không suy biến ✅~~ (đã bị bác bỏ, xem đính chính trên).** 102 người *khớp chuỗi*
`wikileaks`, trong đó 30 là insider kb1 và 69 **hoàn toàn không phải insider**. Lập luận gốc — rằng đây là
**chồng lấn**, thứ AIT-ADS thiếu — vẫn đúng **cho kênh nội dung**, nhưng không đúng cho kênh URL.

**Kịch bản 2 — miễn nhiễm hoàn toàn ✅.** **1.000/1.000** người truy cập site tuyển dụng, gần 2 triệu dòng.
Precision đúng bằng tỉ lệ nền **7,0%**, lift 1,0× — **tín hiệu bằng không**. Bắt kb2 buộc phải dùng thay đổi
hành vi.

**Kịch bản 3 — suy biến 100% ⚠️.** Đúng 10 người, đúng 10 insider kb3, **0 FP**.

> **Ghi chú đo lường:** lượt quét `awk` sơ bộ trên CSV thô cho 1.973.458 dòng khớp mẫu "site tuyển dụng",
> cao hơn con số 1.970.411 ở đây. Chênh lệch do `awk` quét **cả dòng**, nên bắt trúng những dòng mà chuỗi
> ngẫu nhiên trong trường `id` tình cờ chứa `job`. Con số trong bảng chỉ quét `url` + `content` nên chính
> xác hơn. Hai mẫu còn lại (`wikileaks` 225, `keylog` 51) khớp tuyệt đối giữa hai cách đo.

## Phép thử 2 — baseline ngây thơ một điều kiện

| Luật | Chọn | TP | FP | Precision | Recall | Lift |
|---|---:|---:|---:|---:|---:|---:|
| **rời tổ chức** (LDAP) | **155** | 70 | 85 | **45,2%** | 100,0% | 6,5× |
| rời tổ chức (hoạt động >30 ngày) | **148** | 68 | 80 | **45,9%** | 97,1% | 6,6× |
| `ITAdmin` | **40** | 12 | 28 | **30,0%** | 17,1% | 4,3× |
| `ITAdmin` ∧ rời tổ chức | **17** | 12 | 5 | **70,6%** | 17,1% | 10,1× |
| `ITAdmin` ∧ rời tổ chức → chỉ kb3 | **17** | 10 | 5 | **58,8%** | 100,0% | 8,4× |

![Luật ngây thơ](../dataset_selection/assets/cert_degeneracy.png)

**"Rời tổ chức" là baseline mạnh nhất: precision 45,2% với recall 100,0%.** Nhưng vẫn còn 85 FP — hơn một
nửa số người bị đánh dấu là vô tội. Chưa suy biến, nhưng đây là **ngưỡng mọi mô hình phải vượt**. Xem §11.

## Phép thử 3 — baseline thủ công đa đặc trưng ★

Đây là phép thử quan trọng nhất. Cộng dồn z-score của sáu đại lượng thô — số lần đăng nhập ngoài giờ, đăng
nhập cuối tuần, cắm USB, chép file, email ra ngoài, số domain khác nhau — tất cả chuẩn hoá theo số ngày hoạt
động, **không học gì cả**, rồi lấy top-70.

| Baseline | precision@70 | Lift |
|---|---:|---:|
| z-score so với toàn bộ dân số | **12,9%** | 1,8× |
| z-score so với nhóm đồng cấp (`role`) | **4,3%** | 0,6× |
| ngẫu nhiên (= tỉ lệ nền) | **7,0%** | 1,0× |

**Kết quả: bài toán còn nguyên vẹn.** Baseline tốt nhất chỉ đạt **12,9%**, tức lift 1,8× — gần như không hơn
đoán bừa. So sánh với phase 1, nơi baseline không-học-máy đạt ROC-AUC 0,9972.

**Và một phát hiện thiết kế quan trọng:** biến thể theo nhóm đồng cấp đạt **4,3%**, tức **thấp hơn cả ngẫu
nhiên**. Lý do: các đại lượng trên được cộng dồn suốt **500 ngày**, trong khi cửa sổ tấn công của kb1 chỉ
**6,2 ngày** và kb3 chỉ **1,4 ngày**. Gộp theo cả đời người dùng **xoá sạch tín hiệu**.

> → **Hệ quả bắt buộc cho bước 4:** đặc trưng phải tính ở mức **`(user, ngày)`** rồi so với baseline trượt
> của chính người đó, **không** được gộp theo toàn bộ thời gian.

## Phép thử 4 — độ ổn định khi chuyển nhóm người dùng

Tương đương phép thử "môi trường ồn / môi trường yên" của phase 1: chia 1.000 người thành 5 phần, học trên
4 phần rồi áp sang phần còn lại.

precision@k trên tập test: **12,9% ± 5,3%** (5 fold).

Độ lệch chuẩn **5,3%** trên giá trị trung bình 12,9% là dao động rất lớn — tín hiệu **không** chuyển được
hoàn hảo giữa các nhóm người dùng. Trái ngược hẳn với phase 1, nơi tỉ lệ FP của mỗi rule có độ lệch chuẩn
trung vị **0,0000** qua 8 môi trường. Tổng quát hoá ở đây là bài toán thật.

## Kết luận sàng suy biến

| | AIT-ADS (phase 1) | **CERT r4.2** |
|---|---|---|
| Tỉ lệ bị giải sẵn không cần ML | **96,08%** alert | **14,3%** insider (chỉ kb3) |
| Baseline không học máy tốt nhất | ROC-AUC **0,9972** | precision@70 **12,9%** (lift 1,8×) |
| Độ ổn định khi chuyển nhóm | std trung vị **0,0000** (chuyển hoàn hảo) | **± 5,3%** (dao động lớn) |
| Còn dư địa nghiên cứu | ~3,92% | **85,7%** |

**→ ĐI TIẾP.** Kèm hai ràng buộc: (1) kịch bản 3 báo cáo tách riêng và không dùng từ khoá `keylog` làm đặc
trưng; (2) tuân thủ thiết kế ba lớp ở §11.

---

# 11 — ⚠️ "Rời tổ chức" — phân tích đầy đủ

Mục dài nhất của tài liệu, vì đây là quyết định thiết kế ảnh hưởng tới **mọi con số** sẽ báo cáo về sau.

## 11.1 — Con số

| Định nghĩa | Chọn | TP | FP | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Biến mất khỏi LDAP | **155** | 70/70 | 85 | **45,2%** | **100,0%** |
| Hoạt động cuối cách mốc cuối >30 ngày | **148** | 68/70 | 80 | **45,9%** | 97,1% |

Hai định nghĩa hoàn toàn độc lập (một từ hồ sơ nhân sự, một từ log đăng nhập) cho kết quả gần như trùng
khít → kết luận vững, không phải hiện vật của một cách đo.

Tỉ lệ nền là **7,0%**, nên **lift 6,5×** chỉ từ một điều kiện duy nhất, không cần học máy.

## 11.2 — Vì sao đạt 100%: nó bị nướng sẵn vào kịch bản

Đo khoảng cách từ lúc **kết thúc tấn công** đến **ngày làm việc cuối cùng** (lấy từ `logon.csv`, chính xác
từng giây):

| Kịch bản | Min | **Trung vị** | Max |
|---|---:|---:|---:|
| 1 | 12 | **19,0** | 23 |
| 2 | 0 | **1,0** | 14 |
| 3 | 0 | **0,0** | 2 |
| **Cả 70** | | **4,5** | **70/70 nằm trong 30 ngày** |

![Khoảng cách tấn công đến ngày nghỉ](../dataset_selection/assets/cert_leave_gap.png)

**Không một ngoại lệ nào.** Insider kịch bản 3 tấn công đúng ngày làm việc cuối (trung vị 0,0 ngày); kịch
bản 2 trung vị 1,0 ngày.

Trong dữ liệu thật **không có tín hiệu nào đạt 100% với 0 ngoại lệ**. Con số tròn trịa như vậy là **dấu hiệu
của artifact**, không phải phát hiện. Nó đến từ chính thiết kế: cả ba kịch bản CERT đều kết thúc bằng việc
nhân viên rời tổ chức.

## 11.3 — Ba lý do không dùng làm đặc trưng

**(a) Rò rỉ thời gian.** Ngày 15/6 mô hình chấm điểm người dùng X. Nếu có đặc trưng *"X sẽ nghỉ trong 30 ngày
tới"* thì mô hình **đang đọc tương lai**. Triển khai thật ngày 15/6 thì không ai biết điều đó. Đây cùng một
dạng rò rỉ với phát hiện `Src IP` chiếm 99,49% flow tấn công ở CIC-IDS2017, vốn đã buộc phải bỏ 7 cột định
danh.

**(b) Nhân quả bị đảo.** Trong CERT, người ta nghỉ **vì kịch bản viết vậy**. Trong thực tế: phần lớn insider
**không** nghỉ — họ ở lại để tiếp tục lấy dữ liệu — và phần lớn người nghỉ **không** phải insider. Học
"nghỉ ⇒ insider" là học quy luật của **simulator**, không phải quy luật của con người.

**(c) Nó nuốt hết công lao của mọi đặc trưng khác.** Một điều kiện cho lift 6,5×. Nếu cho mô hình dùng, mọi
trọng số sẽ dồn vào nó, và sẽ **không bao giờ biết được** USB, giờ đăng nhập hay nhóm đồng cấp có tác dụng
hay không. Đúng cái bẫy của phase 1: khi một đặc trưng đã chạm trần thì phần còn lại **không còn đo được**.

## 11.4 — Phản biện công bằng

Cấm tuyệt đối cũng không đúng. UEBA thật **có** dùng HR feed — *"nhân viên đã nộp đơn xin nghỉ"* là yếu tố
rủi ro hợp lệ và mọi sản phẩm thương mại đều có.

Vấn đề không nằm ở bản thân tín hiệu, mà ở chỗ **CERT cấp nó dưới dạng hoàn hảo và biết trước** — điều không
tồn tại trong thực tế. Trong tổ chức thật, thời gian báo trước thường là hai tuần, mà cửa sổ tấn công của
kịch bản 2 dài **56 ngày** — tức phần lớn hoạt động độc hại diễn ra **trước khi** HR biết bất cứ điều gì.

## 11.5 — Quyết định: thiết kế ba lớp

| Lớp | Tập đánh giá | Dùng tín hiệu nghỉ việc? | Vai trò |
|---|---|---|---|
| **A** | 1.000 user | ❌ **không** | **Bài toán chính.** Baseline phải vượt: precision 45,2% @ recall 100,0% |
| **B** | 155 người rời tổ chức | ✅ làm **điều kiện lọc**, không phải đặc trưng | **Use case vận hành.** HR báo ~9 người/tháng; tìm 70 kẻ thật trong đó. Tỉ lệ nền nhảy lên 45,2%. Đo bằng precision@k |
| **C** | 1.000 user | ⚠️ `days_until_termination ≤ 14` | **Ablation** mô phỏng HR feed có độ trễ thực tế. Báo cáo riêng, ghi rõ là biến thể lạc quan |

Cách này dùng artifact một cách **trung thực** thay vì che đi, và trả lời được cả hai phía nếu mentor hỏi:
lớp A chứng minh phương pháp đứng vững không cần mẹo; lớp B cho thấy giá trị vận hành thật; lớp C định lượng
phần đóng góp của HR feed.

---

# 12 — Cạm bẫy & giới hạn

**1. "Dense needles" — tỉ lệ insider cao phi thực tế.** `readme.txt`: *"There is an unrealistically high
amount of red team data interspersed."* 70/1.000 = **7,0%** so với dưới 0,1% ở SOC thật. → precision toàn
cục sẽ lạc quan giả tạo. Bắt buộc dùng **precision@k**, và nói rõ giới hạn này trong mọi báo cáo.

**2. "Rời tổ chức" là artifact.** Xem §11 đầy đủ.

**3. Kịch bản 3 đã bị giải sẵn.** `grep keylog` → 10/10, 0 FP. Báo cáo recall tách riêng theo kịch bản.

**4. Toàn bộ dữ liệu là sinh tổng hợp.** Hành vi "bình thường" do script sinh nên đều đặn hơn người thật
nhiều. Đây chính là cơ chế đã làm AIT-ADS suy biến. Sàng suy biến (§10) cho thấy CERT r4.2 **không** mắc ở
mức nghiêm trọng, nhưng kết quả vẫn cần được đối chứng trên **LANL** (dữ liệu mạng thật) ở bước cuối.

**5. `business_unit` chỉ có một giá trị** → vô dụng cho nhóm đồng cấp. Dùng `team` / `department` /
`role` / `functional_unit`.

**6. `readme.txt` mâu thuẫn với `insiders.csv`.** readme viết *"contains **two** instances of insider
threats"* nhưng `insiders.csv` có **3** kịch bản — chính readme cũng ghi *"An additional red team scenario
was added"*, tức phần mô tả chưa được cập nhật. **Tin `insiders.csv`.**

**7. Tên miền sinh ngẫu nhiên.** `readme.txt` cảnh báo một số có thể trỏ tới trang độc hại thật. **Không mở
URL nào trong dataset.**

**8. Logon/Logoff và Connect/Disconnect không cân bằng.** Cố ý — mô phỏng dữ liệu bẩn, cộng với việc mở khoá
màn hình cũng được ghi là logon. Đừng giả định ghép cặp được.

**9. `psychometric.csv` không tồn tại trong triển khai thật.** `readme.txt` nói rõ đây là biến ẩn. Dùng nó
làm đặc trưng sẽ cho kết quả không chuyển được sang thực tế.

**10. `id` không duy nhất toàn cục.** Mục Errata của `readme.txt`: id chỉ duy nhất **trong từng file**. Khi
gộp nhiều nguồn phải kèm tên nguồn.

**11. Gộp theo toàn bộ thời gian xoá sạch tín hiệu.** Đo được ở phép thử 3: baseline theo nhóm đồng cấp cộng
dồn cả 500 ngày đạt **4,3%**, thấp hơn cả ngẫu nhiên **7,0%**. Cửa sổ tấn công ngắn (kb1 6,2 ngày, kb3 1,4
ngày) bị pha loãng. **Bắt buộc làm việc ở mức `(user, ngày)`.**

---

Bốn cạm bẫy dưới đây phát hiện ở **bước 3**. Chi tiết đầy đủ: [`Weaknesses.md`](Weaknesses.md).

**12. ⚠️ Hành vi nền gần như tất định.** **792/930** user lành có **đúng một** giá trị `n_http` duy nhất
suốt mọi ngày làm việc (ví dụ `AAE0190` = 143 URL/ngày, không sai một lần). 6/11 đặc trưng có độ lệch chuẩn
trong-user bằng 0. Hai hệ quả: **z-score cá nhân chia cho 0**, và **mọi kết quả trên CERT lạc quan hơn thực
tế đáng kể** — người thật không phải hằng số. `Weaknesses.md` §4.

**13. ⚠️ Rò rỉ persona — nghiêm trọng nhất.** Chỉ dùng các ngày **trước khi** cửa sổ tấn công bắt đầu, một
bộ phân loại có giám sát vẫn đạt precision@70 = **75,7%** (AUC 0,901, lift 10,8× so với nền 7,0%). Insider
cắm USB **1,35** lần/ngày so với **0,56** của người lành — trước khi họ làm gì sai. → **mọi chỉ số ở mức
user phải so với mốc 75,7%, không phải 7,0%**; đơn vị đánh giá chính chuyển sang `(user, ngày)`.
Điểm sáng: `psychometric` **không** rò rỉ (8,6% ≈ nền). `Weaknesses.md` §7.

**14. Không ai nghỉ phép.** **100,0%** ngày vắng mặt là cuối tuần hoặc lễ; mục "khác" bằng **0** trong suốt
17 tháng. Trong triển khai thật, nhân viên đi nghỉ về là **nguồn FP lớn** — tình huống đó hoàn toàn vắng mặt
ở đây. `Weaknesses.md` §3.

**15. Danh sách cấm mở rộng — và cấm cả kênh URL.** Ngoài `keylog`, phép quét vét cạn tìm thêm:
`wikileaks.org` (30/30 user, **100,0%**), `www.refog.com` (7/7), và hai từ **viết sai chính tả** trong email
insider — `sabatoge` (29/29) và `isreal` (27/27), đều precision **100,0%**. Không đặc trưng nào của mô hình
được **phân giải tới danh tính** những giá trị này — cấm so khớp, cột riêng, embedding, token thay thế.
Thống kê **gộp không danh tính** (số tên miền mới, số tệp theo loại) thì được phép. `Weaknesses.md` §8,
`FEATURE-PLAN.md` §2.

**16. `team` / `department` / `functional_unit` làm hỏng tín hiệu.** Chuẩn hoá theo ba mức này cho
precision@k mức ngày **thấp hơn cả ngẫu nhiên** (0,11% / 0,00% / 0,11% so với 0,29%). Chỉ **`role`** dùng
được (**6,74%**). `Weaknesses.md` §5.

---

# 13 — Phụ lục: tái lập

## Chuỗi lệnh đầy đủ từ số 0

```bash
# 1. Tai (8 luong Range, ~21 phut) + kiem md5
curl -sL -o r4.2.tar.bz2   "https://ndownloader.figshare.com/files/24856766"
curl -sL -o answers.tar.bz2 "https://ndownloader.figshare.com/files/24857828"
md5sum r4.2.tar.bz2     # cf64caa378acb77cd0c608a5576d998c
md5sum answers.tar.bz2  # c0c96eaa06915e417504f932756f58d8

# 2. Giai nen (7-Zip da luong, ~7 phut; KHONG dung tar -xjf)
"/c/Program Files/7-Zip/7z.exe" x -mmt16 -bsp1 -y r4.2.tar.bz2
"/c/Program Files/7-Zip/7z.exe" x -y r4.2.tar && rm r4.2.tar
mkdir -p answers && tar -xjf answers.tar.bz2 -C answers

# 3. Chuyen Parquet (~12 phut) + kiem chung
python phase2-ueba/dataset_selection/build_parquet.py
python phase2-ueba/dataset_selection/verify_parquet.py

# 4. Sinh moi so lieu va hinh cua tai lieu nay
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=tf-gpu \
  phase2-ueba/dataset_selection/eda_cert_r42.ipynb
```

## Bố cục Parquet

| Đường dẫn | Nội dung |
|---|---|
| `logon/device/file/email/psychometric.parquet` | một file mỗi nguồn |
| `http/month=YYYY-MM/part.parquet` | id, ts, user, pc, url, **domain** — không kèm `content` |
| `http_content/month=YYYY-MM/part.parquet` | id, content — tách riêng để truy vấn thường khỏi nạp |
| `ldap.parquet` | 18 ảnh chụp gộp thành bảng dài, tra được vai trò **tại thời điểm** |
| `insiders.parquet` / `answer_events.parquet` | nhãn mức thực thể / mức sự kiện |
| `panel.parquet` | **330.452** dòng `(user, ngày)` — nền cho bước 4–7 |

## Tái lập từng con số

Mọi con số trong tài liệu này nằm trong `../dataset_selection/cert_r42_summary.json`, sinh bởi ô cuối cùng
của notebook. Đối chiếu tự động:

```bash
python phase2-ueba/dataset_selection/check_doc.py   # sinh chuoi mong doi TU JSON roi tim trong .md
```

## Nguồn tham chiếu

- Dataset: https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247 📄
- API liệt kê file + md5: `https://api.figshare.com/v2/articles/12841247/files`
- `readme.txt` của tác giả: `data/CERT-r4.2/r4.2/readme.txt`
