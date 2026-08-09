# Hỏi & Đáp — giải thích chi tiết (phase 2)

> **File này để làm gì.** Mỗi khi có chỗ trong tài liệu chưa rõ và được hỏi lại, câu trả lời được ghi vào
> đây thay vì trôi mất trong hội thoại. Đọc lại sau vài tuần là nắm được ngay, không cần đọc lại chat hay
> chạy lại notebook.
>
> **Khác gì [`CERT-R42.md`](CERT-R42.md)?** File kia là **tham chiếu** — tra cứu "cái gì, bao nhiêu". File
> này là **giải thích** — trả lời "nghĩa là gì, vì sao lại thế". Mọi con số ở đây đều lấy từ
> `../dataset_selection/cert_r42_summary.json`, cùng nguồn với `CERT-R42.md`.
>
> **File này lớn dần theo thời gian.** Câu mới thêm vào cuối, đánh số và ghi ngày.

---

## MỤC LỤC

**[Câu 1 (2026-07-30) — Nguồn hành vi, nhãn, nhóm đồng cấp](#câu-1--nguồn-hành-vi-nhãn-nhóm-đồng-cấp)**
- [1.1 Năm nguồn hành vi là gì](#11--năm-nguồn-hành-vi-là-gì)
- [1.2 "70 insider" nghĩa là gì](#12--70-insider-nghĩa-là-gì)
- [1.3 "Sự kiện độc hại" được định nghĩa thế nào](#13--sự-kiện-độc-hại-được-định-nghĩa-thế-nào)
- [1.4 Ba kịch bản, kể từ dữ liệu thật](#14--ba-kịch-bản-kể-từ-dữ-liệu-thật)
- [1.5 Nhóm đồng cấp là gì](#15--nhóm-đồng-cấp-là-gì)

**[Câu 2 (2026-07-30) — Sàng suy biến: vì sao và thử thế nào](#câu-2--sàng-suy-biến-vì-sao-và-thử-thế-nào)**
- [2.1 Vì sao phải sàng](#21--vì-sao-phải-sàng)
- [2.2 Phép thử 1 — lọc chuỗi lộ liễu](#22--phép-thử-1--lọc-chuỗi-lộ-liễu)
- [2.3 Phép thử 2 — baseline một điều kiện](#23--phép-thử-2--baseline-một-điều-kiện)
- [2.4 Phép thử 3 — baseline thủ công đa đặc trưng](#24--phép-thử-3--baseline-thủ-công-đa-đặc-trưng)
- [2.5 Phép thử 4 — độ ổn định 5-fold](#25--phép-thử-4--độ-ổn-định-5-fold)
- [2.6 Ghép lại: kết luận](#26--ghép-lại-kết-luận)

**[Câu 3 (2026-07-30) — Vì sao chỉ có 3 kịch bản, vì sao không dùng r6](#câu-3--vì-sao-chỉ-có-3-kịch-bản-vì-sao-không-dùng-r6)**
- [3.1 Kịch bản 4 và 5 ở đâu](#31--kịch-bản-4-và-5-ở-đâu)
- [3.2 Vì sao không lấy luôn r6 cho đủ 5 kịch bản](#32--vì-sao-không-lấy-luôn-r6-cho-đủ-5-kịch-bản)
- [3.3 Điều chưa tự đo — và cách kiểm rẻ](#33--điều-chưa-tự-đo--và-cách-kiểm-rẻ)

**[Câu 4 (2026-07-30) — Đọc kết quả kiểm điểm yếu](#câu-4--đọc-kết-quả-kiểm-điểm-yếu)**
- [4.1 ICC là gì, vì sao ICC cao lại là tin xấu](#41--icc-là-gì-vì-sao-icc-cao-lại-là-tin-xấu)
- [4.2 eta² là gì](#42--eta-là-gì)
- [4.3 "Rò rỉ persona" nghĩa là gì](#43--rò-rỉ-persona-nghĩa-là-gì)
- [4.4 Vì sao precision 100% lại là chuyện xấu](#44--vì-sao-precision-100-lại-là-chuyện-xấu)

**[Phụ lục — Từ điển chỉ số](#phụ-lục--từ-điển-chỉ-số)**

---

# CÂU 1 — Nguồn hành vi, nhãn, nhóm đồng cấp

> *"70 người là kẻ xâm nhập gây hại hệ thống, 3 kịch bản là 3 kịch bản gì, mỗi sự kiện độc hại thì được
> định nghĩa thế nào, 4 mức dùng được thì là sao, chưa hiểu rõ về nhóm đồng cấp"*

## 1.1 — Năm nguồn hành vi là gì

Đây là **5 loại nhật ký** ghi lại mọi việc nhân viên làm trên máy tính. **Không phải cảnh báo bảo mật**
(như AIT-ADS ở phase 1) mà là **hành vi thô**:

| Nguồn | Ghi lại gì | Số dòng | Một dòng thật |
|---|---|---:|---|
| `logon` | đăng nhập / đăng xuất | 854.859 | `01/02/2010 06:49:00, NGF0157, PC-6056, Logon` |
| `device` | **cắm / rút USB** | 405.380 | `01/02/2010 07:21:06, MOH0273, PC-6699, Connect` |
| `http` | mỗi lượt truy cập web | **28.434.423** | `..., LRR0148, PC-4275, http://msn.com/...` |
| `email` | mỗi email gửi đi | 2.629.979 | `..., LAP0338, to;cc;bcc;from, 25830 byte, 0 đính kèm` |
| `file` | **mỗi lần chép file ra USB** | 445.581 | `..., MOH0273, PC-6699, EYPC9Y08.doc, D0-CF-11-E0...` |

Hai chỗ dễ hiểu nhầm:

- **`file` không phải mọi thao tác file.** Nó **chỉ** ghi việc chép ra thiết bị rời. Vì thế là nguồn nhỏ
  nhất nhưng nhạy nhất với hành vi lấy cắp dữ liệu.
- **`device` là USB**, không phải "thiết bị" nói chung. `Connect` = cắm vào, `Disconnect` = rút ra.

Năm nguồn này chính là tiêu chí **U3 (nhiều chiều hành vi)**. LANL chỉ có 2 nguồn quy được về người dùng nên
hẹp hơn nhiều.

## 1.2 — "70 insider" nghĩa là gì

Trong 1.000 nhân viên có **70 người là nội gián** — vẫn làm việc bình thường, nhưng có một giai đoạn thực
hiện hành vi gây hại. Tỉ lệ **7,0%**.

Mỗi người kèm **cửa sổ thời gian**, tức giai đoạn nào là tấn công:

```
user      scenario   start                  end
AAM0658      1       23/10/2010 01:34       29/10/2010 05:23     ← 6 ngày
AAF0535      2       28/06/2010 08:51       20/08/2010 15:38     ← 53 ngày
BBS0039      3       12/08/2010 10:24       13/08/2010 19:08     ← 1 ngày
```

Đây gọi là **nhãn mức thực thể** (entity-level): dán nhãn lên *con người*, không phải lên từng dòng log.
Quan trọng vì hệ UEBA cảnh báo theo người ("user X đáng ngờ"), nên phải **đánh giá theo người**.

## 1.3 — "Sự kiện độc hại" được định nghĩa thế nào

Đây là chỗ dễ hiểu nhầm nhất:

> **Sự kiện độc hại KHÔNG phải dòng dữ liệu riêng.** Nó là **con trỏ** chỉ vào những dòng **đã có sẵn**
> trong 5 file log bình thường, nói rằng "dòng này thuộc về cuộc tấn công".

Đã kiểm chứng: **100%** id của sự kiện độc hại đều tìm thấy trong log gốc (logon 198/198, device 2.785/2.785,
file 10/10).

Nghĩa là dữ liệu chỉ có **một** dòng cho mỗi hành động. Thư mục `answers/` chỉ là danh sách "những dòng sau
đây là độc hại". Nhiệm vụ của mình là **tìm lại được danh sách đó mà không nhìn đáp án**.

Độ thưa của tín hiệu:

```
7.323 sự kiện độc hại / 32.770.222 sự kiện  =  0,022%
```

Cụ thể hơn: `BBS0039` trong cả sự nghiệp có **1.326** lần logon/logoff, chỉ **6 lần** bị đánh dấu độc hại.
Bài toán là tìm 6 dòng đó giữa 1.326 dòng, của 1 người trong số 1.000 người.

## 1.4 — Ba kịch bản, kể từ dữ liệu thật

> Ký hiệu **kb1 / kb2 / kb3** trong các tài liệu = **kịch bản 1 / 2 / 3**.

Mô tả dưới đây dựng lại từ dấu vết thật trong `answers/`, **không** chép mô tả trong paper.

### Kịch bản 1 — rò rỉ nhanh qua USB · 30 người · ~6 ngày

Toàn bộ 10 sự kiện độc hại của `AAM0658`:

```
23/10 01:34  logon    PC-9923   Logon          ← 1h34 sáng, ngoài giờ
23/10 06:18  device   PC-9923   Connect        ← cắm USB
23/10 06:26  http     PC-9923   http://wikileaks.org/...
23/10 06:26  device   PC-9923   Disconnect     ← rút USB
23/10 06:28  logon    PC-9923   Logoff
29/10 00:06  logon    PC-9923   Logon          ← 0h06 sáng
29/10 01:30  device   PC-9923   Connect
29/10 01:36  http     PC-9923   http://wikileaks.org/...
```

**Câu chuyện:** người chưa từng làm ngoài giờ và chưa từng dùng USB, đột nhiên đăng nhập lúc 1–2 giờ sáng,
cắm USB, tải dữ liệu lên WikiLeaks, rồi nghỉ việc.

**Tín hiệu để bắt:** *thời điểm bất thường* (giờ giấc) + *hành vi lần đầu* (chưa từng dùng USB).

### Kịch bản 2 — chiến dịch âm ỉ hai tháng · 30 người · ~56 ngày

`AAF0535`, 221 sự kiện độc hại trải 53 ngày:

```
28/06 08:51  http  monster.com/...
28/06 10:33  http  craigslist.org/...
28/06 11:00  http  jobhuntersbible.com/...
28/06 12:29  http  lockheedmartin.com/...      ← công ty đối thủ
28/06 13:01  http  careerbuilder.com/...
```

**Câu chuyện:** người bất mãn bắt đầu tìm việc mới và liên hệ đối thủ; trước khi nghỉ thì **tăng vọt** tần
suất dùng USB để copy dữ liệu.

**Điểm quyết định:** kịch bản này **không có sự kiện `logon` nào** bị đánh dấu → người này làm việc **hoàn
toàn trong giờ hành chính**. Bất thường nằm ở **cường độ**, không ở **thời điểm**. Cộng thêm việc
**1.000/1.000** nhân viên đều vào site tuyển dụng nên không lọc theo URL được.

→ **Đây là kịch bản khó nhất và giá trị nghiên cứu cao nhất.**

### Kịch bản 3 — quản trị viên nội gián · 10 người · ~1,4 ngày

`BBS0039` — toàn bộ 19 sự kiện, đọc như một vụ án:

```
Bevis Brady Sheppard (BBS0039), ITAdmin, team ElectronicSecurity
Cấp trên: Frances Alisa Wiggins (FAW0032, Manager) — máy PC-5866

12/08 10:24-12:30  email   trao đổi qua lại với cấp trên
12/08 13:35  http   PC-9436  spectorsoft.com/products/SpectorPro...
12/08 13:42  http   PC-9436  dailykeylogger.com/...          ← tải keylogger
12/08 14:50  device PC-9436  Connect
12/08 14:54  file   PC-9436  GGX5KL22.exe  header 4D-5A...   ← chép .exe ra USB
12/08 15:00  device PC-9436  Disconnect
12/08 19:08  logon  PC-5866  Logon      ← ĐĂNG NHẬP VÀO MÁY CẤP TRÊN
12/08 19:10  device PC-5866  Connect    ← cắm USB, cài keylogger
12/08 19:15  logon  PC-5866  Logoff
--- hôm sau ---
13/08 18:57  logon  PC-5866  Logon      ← quay lại bằng mật khẩu đã đánh cắp
13/08 19:01  email  PC-5866  gửi hàng loạt: Cyrus.Connor.Atkinson; Quemby.Nita.Pollard; ...
13/08 19:08  logon  PC-5866  Logoff
```

Hai chi tiết đắt giá: `4D-5A` là **header MZ của file `.exe` Windows** — dữ liệu ghi rõ đây là file thực thi
chứ không phải tài liệu. Và `PC-9436` là máy của chính anh ta (318 lần đăng nhập) còn `PC-5866` là máy cấp
trên (708 lần đăng nhập của FAW0032).

**Câu chuyện:** quản trị viên bất mãn tải keylogger → chép ra USB → cài lên máy cấp trên → hôm sau dùng mật
khẩu lấy được để đăng nhập với danh tính cấp trên và gửi email hàng loạt gây hoang mang.

**Tín hiệu để bắt:** *đăng nhập vào máy của người khác* — đây mới là tín hiệu hành vi thật, thay vì
`grep keylog` (vốn bắt trọn 10/10 với 0 FP nên phải cấm — xem [2.2](#22--phép-thử-1--lọc-chuỗi-lộ-liễu)).

## 1.5 — Nhóm đồng cấp là gì

### Ý tưởng

Đây là **cơ chế giảm FP quan trọng nhất** của UEBA:

> Trước khi báo động vì một người làm điều bất thường, **hãy kiểm tra xem đồng nghiệp cùng vị trí có làm y
> hệt không.**

| Tình huống | Không có nhóm đồng cấp | Có nhóm đồng cấp |
|---|---|---|
| Chị A (Kế toán) chép 500 file ra USB, bình thường chỉ 5 | 🚨 báo động — gấp 100 lần | Cả 12 người phòng Kế toán hôm nay đều chép ~500 file (chốt sổ quý) → ✅ **im lặng** |
| Anh B (Kế toán) chép 500 file, cả phòng vẫn 5 như thường | 🚨 báo động | 🚨 **báo động** — và lần này đúng |

Không có nhóm đồng cấp thì mọi sự kiện toàn phòng cùng làm đều sinh ra **một loạt FP**. Đó cũng chính là lý
do LANL không thay CERT được: LANL ẩn danh triệt để, user chỉ là `U147`, không biết ai cùng phòng với ai.

### "Bốn mức" nghĩa là gì

LDAP cho **5 cách nhóm người lại**, nhưng chỉ 4 cách dùng được. Lấy chính `BBS0039` làm ví dụ — anh ta đồng
thời thuộc cả 5 nhóm:

| Mức | Giá trị của BBS0039 | Nhóm có bao nhiêu người | Dùng được |
|---|---|---:|:--:|
| `role` | `ITAdmin` | 40 | ✅ |
| `team` | `2 - ElectronicSecurity` | 21 | ✅ |
| `department` | `6 - Security` | 60 | ✅ |
| `functional_unit` | `1 - Adminstration` | 97 | ✅ |
| `business_unit` | `1` | **1.000** (= tất cả) | ❌ |

**`business_unit` vô dụng** vì cả 1.000 người cùng một giá trị. So một người với "nhóm gồm toàn công ty" thì
chẳng khác gì không so.

### Chọn mức nào — có đánh đổi thật

Nhóm **càng nhỏ** thì so sánh càng chính xác (đồng nghiệp thật sự giống nhau), nhưng **thống kê càng nhiễu**
(ít mẫu thì trung bình và độ lệch chuẩn không đáng tin).

| Mức | Trung vị kích thước | Vấn đề |
|---|---:|---|
| `role` | 7,0 | có nhóm **chỉ 1 người** → không so với ai được |
| **`team`** | **21,0** | dao động hẹp 11–31 → **ổn định nhất** |
| `department` | 7,5 | có nhóm tới 188 người → quá chênh lệch |
| `functional_unit` | 156,5 | quá thô, gộp cả người không liên quan |

→ Đề xuất: **`team` làm mức chính**, lùi về `department` khi nhóm quá nhỏ.

### Một thứ nữa LDAP cho: cây tổ chức

Cột `supervisor` cho biết ai là cấp trên của ai — chính là thứ dùng để bắt kịch bản 3. Câu
*"BBS0039 đăng nhập vào PC-5866, máy của **cấp trên** anh ta"* không thể phát hiện nếu không biết quan hệ tổ
chức.

Và vì có **18 ảnh chụp LDAP theo tháng** (không phải một bản duy nhất), còn theo dõi được người **chuyển bộ
phận** hay **nghỉ việc** theo thời gian.

> Chi tiết thú vị lộ ra từ ví dụ này: `BBS0039` chỉ có mặt trong LDAP đến **2010-07** nhưng tấn công ngày
> **12–13/08/2010** — tức đã bị xoá khỏi danh sách nhân sự mà **tài khoản vẫn còn hoạt động**. Vừa minh hoạ
> sống động cho vấn đề "rời tổ chức" ([`CERT-R42.md` §11](CERT-R42.md)), vừa nhắc rằng LDAP chỉ có độ phân
> giải **theo tháng**, không dùng để suy ra ngày nghỉ chính xác.

---

# CÂU 2 — Sàng suy biến: vì sao và thử thế nào

> *"Tại sao lại cần thử? Và thử như thế nào? WikiLeaks là gì?"*

## 2.1 — Vì sao phải sàng

### Bài học phải trả giá ở phase 1

Dataset AIT-ADS trông rất hứa hẹn: 2,65 triệu cảnh báo có nhãn đầy đủ. Sau gần một tuần phân tích mới phát
hiện:

> Chỉ cần một **bảng tra cứu 3 dòng** — "rule này luôn là báo động giả, rule kia luôn là tấn công thật" — đã
> đạt **ROC-AUC 0,9972**, không cần học máy gì cả.

Khi đó bài toán coi như **đã bị giải sẵn**. Hậu quả không phải "mô hình của mình kém", mà tệ hơn:

- Mô hình tốt nhất cũng chỉ **bằng** bảng tra cứu → không chứng minh được giá trị nào
- Và vì trần đã chạm, **không còn đo được** ý tưởng nào có tác dụng: thêm đặc trưng, đổi thuật toán, chỉnh
  tham số — tất cả đều ra 0,99x, không phân biệt được cái nào tốt hơn

Đó là ý nghĩa của **"suy biến"** (degenerate): bài toán *trông có vẻ* khó nhưng thực chất đã có lời giải tầm
thường, nên **không còn dư địa nghiên cứu**.

### Nguyên tắc rút ra

> Trước khi đầu tư nhiều tuần, dành **một buổi cố tình phá dataset bằng những phương pháp ngu ngốc nhất có
> thể**. Nếu phương pháp ngu ngốc thắng, dataset không dùng được cho nghiên cứu.

Giống như trước khi ôn thi một tháng thì kiểm tra xem đáp án có in sẵn ở mặt sau đề không.

Đặc biệt cần với CERT r4.2 vì nó **sinh hoàn toàn bằng script** — cùng loại rủi ro đã giết AIT-ADS.

### Bốn phép thử tăng dần độ tinh vi

| # | Câu hỏi |
|---|---|
| 1 | Có **một chuỗi ký tự** nào giải được không? |
| 2 | Có **một điều kiện** nào giải được không? |
| 3 | **Kết hợp nhiều tín hiệu bằng tay**, không học máy, có giải được không? |
| 4 | Nếu tìm ra lời giải, nó có **tự động đúng cho mọi nhóm người** không? |

Cả bốn hỏi cùng một thứ: **có cách nào không cần học máy mà đã xong việc chưa?**

## 2.2 — Phép thử 1 — lọc chuỗi lộ liễu

### Ý tưởng

Dữ liệu mô phỏng do script sinh. Nếu script sinh tấn công dùng một **dấu hiệu đặc trưng** — một tên miền,
một từ khoá — thì chỉ cần tìm kiếm văn bản là ra hết. Đó là tín hiệu **"lộ liễu"** (giveaway).

### WikiLeaks là gì

**WikiLeaks** là trang web có thật (`wikileaks.org`), chuyên **công bố tài liệu mật bị rò rỉ** từ chính phủ
và doanh nghiệp. Trong kịch bản 1, nhân viên nội gián sau khi copy dữ liệu công ty ra USB thì **tải lên
WikiLeaks** để công khai.

> `readme.txt` nói phần lớn tên miền trong dataset là **sinh ngẫu nhiên** (kiểu
> `msn.com/The_Human_Centipede/arjf309875127.htm` — vô nghĩa). Nhưng `wikileaks.org`, `monster.com`,
> `dailykeylogger.com` là **tên thật, cố ý đặt vào** để mô tả kịch bản.

### Cách thử

Quét toàn bộ `url` + `content` của **28.434.423** dòng http. Với mỗi mẫu:

1. Thu thập tập **những người từng chạm vào mẫu đó**
2. Đối chiếu với danh sách 70 insider
3. Tính: nếu báo động cho tất cả những người này thì đúng bao nhiêu, sai bao nhiêu

### Kết quả

**`wikileaks` → nhắm kịch bản 1**

```
225 dòng khớp · 102 người từng truy cập
  ├─ 30 người là insider kịch bản 1   ← bắt đủ 30/30
  ├─  3 người là insider kịch bản khác
  └─ 69 người HOÀN TOÀN VÔ TỘI        ← báo động giả

precision = 30/102 = 29,4%
```

Nếu báo động cho mọi người vào WikiLeaks thì **hơn 2/3 cảnh báo là sai**. 69 nhân viên bình thường cũng vào
trang đó — tò mò, đọc tin, nghiên cứu.

→ **Kịch bản 1 AN TOÀN ✅.** Đây chính xác là thứ AIT-ADS **thiếu**: **chồng lấn**. Người lành cũng làm việc
mà kẻ xấu làm — chính sự chồng lấn đó tạo ra bài toán giảm FP.

**site tuyển dụng → nhắm kịch bản 2**

```
1.970.411 dòng khớp · 1.000/1.000 người
precision = 7,0%  =  ĐÚNG BẰNG tỉ lệ nền     lift = 1,0×
```

**Toàn bộ 1.000 nhân viên** đều vào monster.com, careerbuilder.com, craigslist. Biết một người có xem web
tuyển dụng **không cho biết gì cả**.

→ **Kịch bản 2 MIỄN NHIỄM HOÀN TOÀN ✅.** Muốn bắt kb2 buộc phải dùng **thay đổi hành vi**, không lọc nội
dung được.

**`keylog` → nhắm kịch bản 3**

```
51 dòng khớp · 10 người
  └─ đúng 10 insider kịch bản 3, KHÔNG MỘT FP NÀO
precision = 100,0%
```

→ **Kịch bản 3 SUY BIẾN ⚠️.**

### ⚠️ Điểm ngược trực giác cần nắm

Bình thường **precision cao là tốt**. Ở đây thì **ngược lại**.

Vì đang thử một phương pháp **ngu ngốc có chủ đích**. Nếu phương pháp ngu ngốc đạt 100% thì không còn gì cho
phương pháp thông minh làm, và con số ấy **không phản ánh chất lượng nghiên cứu** — nó chỉ phản ánh việc
simulator đặt một tên miền quá đặc trưng vào kịch bản.

> **precision cao của một luật tầm thường = dataset đã lộ đáp án.**

**Cách xử lý kb3:** không xoá khỏi dữ liệu (vẫn cần đánh giá), nhưng (1) báo cáo recall **tách riêng theo
kịch bản**, và (2) **cấm dùng từ khoá `keylog` làm đặc trưng** — buộc mô hình tìm kb3 bằng hành vi thật.

## 2.3 — Phép thử 2 — baseline một điều kiện

### Ý tưởng

Có thể lời giải không nằm ở nội dung web mà ở **một thuộc tính đơn giản** của con người — chức danh, phòng
ban, tình trạng nhân sự.

### Cách thử

Liệt kê vài điều kiện đơn giản nhất nghĩ ra được, áp lên 1.000 người, tính precision/recall/lift.

### Kết quả chính

```
Luật: "báo động cho mọi người rời tổ chức"

155 người rời tổ chức
  ├─ 70 là insider   ← TOÀN BỘ 70/70, không sót ai
  └─ 85 vô tội

precision = 45,2%   recall = 100,0%   lift = 6,5×
```

- **Recall 100,0%** cực mạnh — không bỏ sót insider nào
- Nhưng **85 báo động giả**, tức **hơn một nửa** người bị chỉ mặt là vô tội

→ **Chưa suy biến**, nhưng là **baseline rất mạnh**. Mọi mô hình về sau phải chứng minh **vượt được 45,2% ở
recall 100,0%**, nếu không thì công sức xây hệ UEBA thua một dòng điều kiện.

> Tín hiệu này còn có vấn đề nghiêm trọng hơn: nó là **artifact** của cách viết kịch bản (cả 70/70 cuộc tấn
> công kết thúc trong 30 ngày trước ngày nghỉ, không ngoại lệ), và dùng nó là **nhìn vào tương lai**. Đó là
> lý do có thiết kế ba lớp A/B/C — xem [`CERT-R42.md` §11](CERT-R42.md).

Một luật phụ đáng chú ý: `ITAdmin ∧ rời tổ chức` → 17 người, bắt trọn **10/10** insider kb3 với 5 FP
(precision 58,8%). Nhắc rằng kb3 dễ bị giải bằng nhiều đường, không chỉ `keylog`.

## 2.4 — Phép thử 3 — baseline thủ công đa đặc trưng

**★ Phép thử quan trọng nhất**, vì nó mô phỏng đúng thứ mà một người thông minh nhưng không dùng học máy sẽ
làm.

### Ý tưởng

Phép thử 1 và 2 chỉ dùng **một** tín hiệu. Nếu **kết hợp nhiều tín hiệu hành vi** hợp lý bằng tay thì sao?
Nếu cách đó đã hiệu quả thì học máy chẳng đóng góp thêm gì.

### Cách thử — từng bước

**Bước 1 — chọn 6 đại lượng hành vi** mà bất kỳ chuyên gia bảo mật nào cũng nghĩ tới:

1. số lần đăng nhập ngoài giờ (trước 7h / sau 18h)
2. số lần đăng nhập cuối tuần
3. số lần cắm USB
4. số lần chép file ra USB
5. số email gửi ra ngoài công ty
6. số tên miền khác nhau đã truy cập

**Bước 2 — chia cho số ngày làm việc.** Không làm bước này thì người làm 500 ngày tự động điểm cao hơn người
làm 100 ngày dù hành vi giống hệt. Cần **nhịp độ**, không phải tổng.

**Bước 3 — đổi sang z-score.** Sáu đại lượng có đơn vị khác nhau (số lần cắm USB không so trực tiếp được với
số tên miền). Z-score quy tất cả về cùng thang:


**Bước 4 — cộng 6 z-score** thành một "điểm khả nghi" duy nhất.

**Bước 5 — xếp hạng 1.000 người theo điểm, lấy top-70.**

### Vì sao lấy đúng 70

Gọi là **precision@70**. Vì biết có đúng 70 insider nên lấy top-70 để so sánh công bằng:

- xếp hạng **hoàn hảo** → 70/70 đúng → 100%
- xếp hạng **ngẫu nhiên** → ~5/70 đúng → ≈ 7,0% (tỉ lệ nền)

Chỉ số này còn phản ánh **ràng buộc vận hành thật**: analyst mỗi ngày chỉ điều tra nổi vài chục hồ sơ, nên
câu hỏi đúng là *"top-k mà anh ta soi có bao nhiêu cái đáng"*, không phải "mô hình đúng bao nhiêu phần trăm
trên toàn bộ".

### Kết quả

| Baseline | precision@70 | Lift | Nghĩa là |
|---|---:|---:|---|
| z-score so với **toàn bộ dân số** | **12,9%** | 1,8× | ~9 người đúng trong 70 |
| z-score so với **nhóm đồng cấp** | **4,3%** | 0,6× | ~3 người đúng — **kém hơn đoán bừa** |
| ngẫu nhiên (tỉ lệ nền) | 7,0% | 1,0× | ~5 người đúng |

### Hai kết luận

**(a) Bài toán còn nguyên vẹn ✅**

Baseline tốt nhất chỉ **12,9%**, tức chọn 70 người thì **61 người sai**. Lift 1,8× — nhỉnh hơn đoán bừa một
chút, xa mức dùng được. Đối chiếu phase 1: baseline không-học-máy ở đó đạt ROC-AUC **0,9972**.

→ Ở đây **có rất nhiều dư địa** cho học máy chứng minh giá trị. Đây là kết quả **tốt nhất** trong cả bốn
phép thử.

**(b) Phát hiện thiết kế: gộp theo thời gian phá huỷ tín hiệu ⚠️**

Dùng nhóm đồng cấp — vốn được coi là kỹ thuật mạnh nhất của UEBA — lại cho **4,3%**, **thấp hơn cả ngẫu
nhiên 7,0%**.

Lý do không phải nhóm đồng cấp vô dụng, mà là **cách tính sai**:

```
Sáu đại lượng trên được cộng dồn suốt 500 NGÀY.
Nhưng cửa sổ tấn công thật:
    kịch bản 1 →  6,2 ngày   (1,2% quãng thời gian)
    kịch bản 3 →  1,4 ngày   (0,3% quãng thời gian)
```

Một người cắm USB điên cuồng trong 6 ngày rồi 494 ngày bình thường — lấy trung bình cả 500 ngày thì **đỉnh
bị san phẳng thành nhiễu**.

> **Hệ quả bắt buộc:** đặc trưng phải tính ở mức **`(user, NGÀY)`** rồi so với baseline trượt của chính
> người đó, **tuyệt đối không** gộp theo cả đời người dùng. Đây là lý do có bảng `panel.parquet` 330.452
> dòng, và vì sao điều này được ghi thành điều #3 trong `CLAUDE.md`.

Một phép thử "thất bại" nhưng dạy được điều quan trọng nhất về thiết kế.

## 2.5 — Phép thử 4 — độ ổn định 5-fold

### Ý tưởng — kiểu suy biến thứ hai

Ba phép thử trên tìm kiểu suy biến "một luật giải hết". Còn một kiểu khác **tinh vi hơn**, chính là kiểu đã
giết AIT-ADS:

> Lời giải là một **hằng số toàn cục** — học ở đâu cũng ra y hệt, nên chẳng cần "học" theo nghĩa nào cả.

Ở phase 1, tỉ lệ FP của mỗi rule có **độ lệch chuẩn trung vị 0,0000** qua 8 môi trường. Nghĩa là bảng tra
cứu học từ môi trường A áp sang môi trường B **chính xác tuyệt đối**. Không có gì để thích nghi, không có gì
để tổng quát hoá — nên cũng không có gì để nghiên cứu.

### Cách thử

**Kiểm định chéo 5-fold**, chia theo *người* chứ không theo *thời gian*:

1. Chia ngẫu nhiên 1.000 người thành **5 phần, mỗi phần 200 người**
2. Lần 1: 800 người làm tập học, 200 người còn lại làm tập kiểm tra
3. Tính điểm khả nghi trên tập kiểm tra, lấy top-k tương ứng (200/1000 × 70 = 14 người), đo precision
4. Lặp 5 lần, mỗi lần đổi phần nào làm tập kiểm tra
5. Xem 5 kết quả có giống nhau không

### Kết quả

```
fold 1: 7,1%      fold 2: 21,4%     fold 3: 14,3%
fold 4: 7,1%      fold 5: 14,3%

trung bình = 12,9%     độ lệch chuẩn = ±5,3%
```

Kết quả **dao động từ 7,1% đến 21,4%** — chênh **gấp ba lần** chỉ vì rơi vào nhóm người khác.

| | AIT-ADS (phase 1) | **CERT r4.2** |
|---|---|---|
| Độ lệch giữa các nhóm | **0,0000** | **±5,3%** trên trung bình 12,9% |
| Nghĩa là | lời giải là hằng số, chuyển hoàn hảo | mỗi nhóm người khác nhau thật sự |

→ Tín hiệu **không** chuyển được hoàn hảo → **không suy biến** theo kiểu này. Và **tổng quát hoá là bài toán
thật cần giải**. Hai hệ quả:

1. **Tốt cho nghiên cứu** — có việc thật để làm: xây mô hình đúng cho cả nhóm người chưa từng thấy
2. **Bắt buộc về phương pháp** — vì dao động lớn, mọi con số về sau **phải kèm kiểm định chéo và độ lệch
   chuẩn**, không được báo một con số đơn lẻ (dễ vô tình chọn trúng fold đẹp)

## 2.6 — Ghép lại: kết luận

| Phép thử | Nếu **suy biến** sẽ thấy | Thực tế thấy | Phán quyết |
|---|---|---|---|
| 1. Lọc chuỗi | một chuỗi bắt hết, 0 FP | `wikileaks` 29,4% · tuyển dụng 7,0% · **`keylog` 100,0%** | kb1, kb2 ✅ · **kb3 ⚠️** |
| 2. Một điều kiện | precision gần 100% | 45,2% @ recall 100,0% | ✅ mạnh nhưng chưa giải xong |
| 3. Đa đặc trưng thủ công | precision@70 ≥ 80% | **12,9%** | ✅ **còn nguyên dư địa** |
| 4. Ổn định chéo | std ≈ 0 | **±5,3%** | ✅ tổng quát hoá là bài toán thật |

**Ba trên bốn phép thử cho tín hiệu tốt.** Phép thử duy nhất thất bại (`keylog`) chỉ ảnh hưởng
**10/70 = 14,3%** insider, và đã có cách cô lập.

| | AIT-ADS → **bỏ** | CERT r4.2 → **đi tiếp** |
|---|---|---|
| Bị giải sẵn không cần ML | **96,08%** alert | **14,3%** insider |
| Baseline không học máy | ROC-AUC **0,9972** | precision@70 **12,9%** |
| Ổn định khi chuyển nhóm | std **0,0000** | **±5,3%** |
| Dư địa nghiên cứu | ~3,92% | **85,7%** |

### Sàng suy biến cho phép làm gì tiếp

Nó **không** chứng minh dataset tốt. Nó chỉ chứng minh dataset **chưa bị giải sẵn** — tức đáng đầu tư. Ba
thứ nó cấp:

1. **Giấy phép đi tiếp** — có căn cứ số liệu trình mentor, không phải cảm tính
2. **Ngưỡng phải vượt** — mọi mô hình so với precision 45,2% @ recall 100,0% (lớp A), không phải so với 0%
3. **Ba ràng buộc thiết kế** rút ra trước khi viết dòng code mô hình nào:
   - đặc trưng ở mức `(user, ngày)`, cấm gộp toàn thời gian *(từ phép thử 3)*
   - recall báo cáo tách riêng từng kịch bản, cấm dùng `keylog` *(từ phép thử 1)*
   - mọi kết quả kèm kiểm định chéo và độ lệch chuẩn *(từ phép thử 4)*

Chi phí: **một buổi**. So với **một tuần** đã mất ở phase 1 để phát hiện điều tương tự khi đã quá muộn.

---

# CÂU 3 — Vì sao chỉ có 3 kịch bản, vì sao không dùng r6

> *"Tại sao chúng ta không có full kịch bản 4 và 5?"* · *"Tại sao không dùng luôn r6 mà dùng r4?"*

## 3.1 — Kịch bản 4 và 5 ở đâu

Chúng **không tồn tại trong r4.2**. Họ CERT phát hành dần, mỗi thế hệ thêm kịch bản mới:

| Thế hệ | Số user | Kịch bản có |
|---|---:|---|
| r4.1 / **r4.2** ← đang dùng | 1.000 | 1, 2, 3 |
| r5.1 / r5.2 | 2.000 | 1, 2, 3, **4** |
| r6.1 / r6.2 | 4.000 | 1, 2, 3, 4, **5** |

Nội dung hai kịch bản còn thiếu (theo mô tả của CERT/SEI, **không** phải số tự đo):

- **KB4** — user đăng nhập vào **máy của người khác**, lục tìm file rồi gửi về email cá nhân.
  → Đây là kiểu **lateral movement + mạo danh**, khác hẳn 3 kịch bản hiện có ở chỗ dấu vết nằm ở cặp
  `(user, PC lạ)` chứ không ở khối lượng hành vi.
- **KB5** — nhân viên trong nhóm **vừa bị cắt giảm nhân sự** upload tài liệu lên **Dropbox** để dùng cho mục
  đích cá nhân. → Kiểu **exfil qua cloud**, và có yếu tố ngữ cảnh tổ chức (đợt layoff).

**Hệ quả phải nêu rõ khi báo cáo:** r4.2 có 3 kịch bản, mà **kb3 đã bị giải sẵn** (`grep keylog` → 10/10,
0 FP — xem [Câu 2](#22--phép-thử-1--lọc-chuỗi-lộ-liễu)). Nên trên thực tế **chỉ còn 2 kịch bản có dư địa
nghiên cứu**. Đây là giới hạn thật của phạm vi, không giấu.

## 3.2 — Vì sao không lấy luôn r6 cho đủ 5 kịch bản

Vì r6 cho thêm **user**, chứ gần như không cho thêm **mẫu dương** — mà mẫu dương mới là thứ khan hiếm.

**Lý do 1 — số mẫu dương quyết định độ tin cậy của mọi con số.**
r4.2 cho **70** insider. Nhờ đó:
- precision@70 có độ phân giải thật (mỗi người = 1,4 điểm phần trăm);
- tách được recall theo từng kịch bản: 30 / 30 / 10;
- [phép thử 4](#25--phép-thử-4--độ-ổn-định-5-fold) chia được 5-fold, mỗi fold vẫn còn 14 insider.

Các bản r6 chỉ có **một nhúm** insider trên 4.000 user. Bắt trúng thêm **một người** là recall nhảy khoảng
20 điểm phần trăm — không phân biệt nổi "mô hình tốt hơn" với "may hơn", và không chia fold được.

**Lý do 2 — chi phí gấp ~4 lần, đúng vào chỗ cần lặp nhiều nhất.**
Chi phí thật đã đo trên r4.2: tải 4,82 GB **21 phút** · giải nén → 16 GB **7 phút** · chuyển Parquet
**12,2 phút** · 32,77 triệu sự kiện. r6 với 4.000 user thì mọi con số nhân ~4, và mỗi lượt thí nghiệm cũng
chậm ~4 lần. Ablation nghĩa là chạy đi chạy lại hàng chục lần — pipeline chậm 4× giết vòng lặp thí nghiệm.

**Lý do 3 — đối chiếu học thuật.** r4.2 là bản được dùng nhiều nhất trong tài liệu insider threat, nên có
cơ sở so kết quả. r6 ít baseline công bố hơn hẳn.

**Lý do 4 — đây không phải cửa một chiều.** Schema các bản r4 / r5 / r6 **giống hệt nhau**. Pipeline đang xây
ở mức `(user, ngày)` chạy nguyên xi trên r6 mà không sửa dòng nào. Vì thế r6 hợp vai **phép thử tổng quát
hoá ở bước 8** — cùng chỗ với LANL — hơn là làm dataset gốc:

| Dùng r6 làm gì | Đánh giá |
|---|---|
| Dataset gốc để phát triển | ❌ ít mẫu dương, chậm 4×, không chia fold được |
| Tập đối chứng ở bước 8 | ✅ chứng minh phương pháp không bị overfit vào r4.2, thêm được kb4 & kb5 |

## 3.3 — Điều chưa tự đo — và cách kiểm rẻ

⚠️ Số insider của r5.x / r6.x ghi trong [`CERT-R42.md`](CERT-R42.md) §1 là **đọc từ nguồn thứ cấp, chưa tự
đo** — khác với mọi con số khác trong tài liệu phase 2 (đều sinh từ notebook). Phải đánh dấu rõ vì nguyên
tắc §3 của `CLAUDE.md`.

Cách kiểm rất rẻ, **không cần tải tarball chục GB**: mỗi bản phát hành có file `answers.tar.bz2` riêng, chỉ
khoảng **1 MB** (r4.2 là 1.254.678 byte). Tải riêng nó là đếm được `insiders.csv` của bản đó.

**Nếu hoá ra r5.2 cũng dày insider như r4.2** (2.000 user, có thêm kb4), thì r5.2 là bản nâng cấp hợp lý hơn
r6 nhiều: gấp đôi quy mô thay vì gấp bốn, mà vẫn thêm được một kịch bản. Việc này để dành cho bước 8, không
làm bây giờ — bước 3–7 vẫn chạy trọn trên r4.2.

---

# CÂU 4 — Đọc kết quả kiểm điểm yếu

> Bước 3 sinh ra bốn khái niệm mới. Mục này giải thích bằng ngôn ngữ thường; số liệu đầy đủ ở
> [`Weaknesses.md`](Weaknesses.md).

## 4.1 — ICC là gì, vì sao ICC cao lại là tin xấu

**ICC** trả lời một câu: *khi hai con số khác nhau, đó là vì **hai người khác nhau** hay vì **hai ngày khác
nhau**?*

Hình dung 1.000 nhân viên, mỗi người 500 ngày. Số email gửi mỗi ngày dao động vì hai lý do:

- **Giữa người với người** — anh A là nhân viên kinh doanh, gửi 30 email/ngày; chị B là công nhân, gửi 2.
- **Giữa ngày với ngày của cùng một người** — anh A hôm nay bận thì gửi 45, hôm sau nghỉ ngơi thì 18.

```
ICC = phương sai "giữa người" ÷ (phương sai "giữa người" + phương sai "trong người")
```

ICC gần **1** = khác biệt hầu hết đến từ *người khác nhau*. ICC gần **0** = mọi người như nhau, chỉ ngày
khác ngày.

**Với UEBA thì ICC cao là điều mình muốn** — nó có nghĩa mỗi người có "chân dung" riêng, nên câu hỏi *"hôm
nay anh A có khác thường ngày của chính anh A không"* mới có nghĩa. Đo được **0,81**, nghe rất tốt.

**Nhưng ICC là một phân số.** Phân số lớn có hai cách: tử số lớn, **hoặc mẫu số nhỏ**. Ở CERT r4.2 là vế
thứ hai — phương sai *trong người* gần bằng **0**:

```
AAE0190:  143, 143, 143, 143, 143, 143, 143, 143, ...   (mỗi ngày làm việc)
```

**792/930** user lành có `n_http` **hằng số tuyệt đối**. Người thật không như vậy — hôm họp nhiều thì lướt
web ít, thứ Sáu khác thứ Hai, ốm thì làm ít.

Hai hậu quả:

1. **z-score sập.** z = (giá trị − trung bình) ÷ độ lệch chuẩn. Độ lệch chuẩn = 0 thì **chia cho 0**.
2. **Bài toán bị làm dễ đi một cách giả tạo.** Nếu "bình thường" nghĩa là một con số cố định thì phát hiện
   bất thường chỉ còn là `x ≠ 143` — không cần mô hình nào cả. Mọi kết quả đo trên CERT sẽ **đẹp hơn thực
   tế**, và phải nói rõ điều đó khi báo cáo.

> **Tóm lại:** ICC cao là tin tốt *nếu* nó đến từ "người đa dạng". Ở đây nó đến từ "người là hằng số" — nên
> là tin xấu. Đây là lý do phải nhìn **cả hai** cột chứ không chỉ ICC.

## 4.2 — eta² là gì

Cùng ý tưởng, nhưng thay "người" bằng "nhóm": *biết chức danh của một người thì đoán được bao nhiêu phần
hành vi của họ?*

```
eta² = phương sai giải thích được bằng nhóm ÷ tổng phương sai
```

- eta² = 0 → biết chức danh **không giúp gì**; nhóm đồng cấp là đồ trang trí.
- eta² = 1 → biết chức danh là **đoán được chính xác**.

Đo được **0,999** cho `n_http` theo `role`. Tức là biết ai làm chức gì thì đoán gần đúng số URL họ truy cập
mỗi ngày. Điều này **cứu** nhóm đặc trưng "lệch so với nhóm đồng cấp" khỏi bị loại — nhưng cũng lại là dấu
hiệu simulator (thực tế hai lập trình viên cùng phòng vẫn rất khác nhau).

**Điểm bất ngờ: eta² cao chưa đủ.** Khi thực sự đem đi chấm điểm ở mức `(user, ngày)`:

| Chuẩn hoá theo | precision@k |
|---|---:|
| `role` | **6,74%** |
| dân số | 1,26% |
| ngẫu nhiên | 0,29% |
| `team` / `department` / `functional_unit` | 0,11% / 0,00% / 0,11% |

Ba mức nhóm to hơn **tệ hơn cả ngẫu nhiên**. Lý do: nhóm càng to càng trộn nhiều chức danh → phương sai
trong nhóm rất lớn → chia cho nó thì **nén mất** đúng phần lệch mình đang tìm. Nói cách khác: chuẩn hoá theo
một nhóm không đồng nhất thì làm hại nhiều hơn làm lợi.

## 4.3 — "Rò rỉ persona" nghĩa là gì

Đây là phát hiện quan trọng nhất của bước 3.

**Cách kiểm.** Với mỗi insider, **vứt bỏ toàn bộ dữ liệu từ ngày tấn công trở đi**, chỉ giữ những ngày trước
đó — tức chỉ giữ phần "chưa làm gì sai". Người lành giữ nguyên. Rồi hỏi: *có phân biệt được hai nhóm không?*

Nếu dataset "sạch", câu trả lời phải là **không** — vì lúc đó insider chưa làm gì khác người thường.

**Kết quả: phân biệt được rất tốt.** Chọn ra 70 người khả nghi nhất thì **53 người đúng là insider** —
precision **75,7%**, trong khi đoán bừa chỉ được 7,0%.

Nguyên nhân nhìn thấy ngay ở dữ liệu thô:

| | Insider (trước khi tấn công) | Người lành |
|---|---:|---:|
| Số lần cắm USB/ngày | **1,35** | 0,56 |
| Số file chép ra/ngày | 1,83 | 1,31 |

Insider cắm USB **gấp 2,4 lần** người thường — **từ trước khi họ làm gì sai**.

**Vì sao đây là vấn đề.** Một mô hình có thể đạt điểm rất cao mà **không hề phát hiện cuộc tấn công** — nó
chỉ đang nhận ra "kiểu người" mà simulator đã tô màu sẵn. Với analyst thì cảnh báo *"anh X đáng ngờ"* mà
không nói **ngày nào** là không điều tra được.

**Cách xử lý.** Chuyển đơn vị chấm điểm từ **người** sang **`(người, ngày)`**. Mô hình buộc phải chỉ ra
*ngày nào* bất thường. Và khi vẫn muốn báo cáo ở mức người thì mốc so sánh là **75,7%**, không phải 7,0% —
dưới mốc đó nghĩa là chưa chứng minh được gì.

> **So với "rời tổ chức":** cùng một loại bệnh. "Rời tổ chức" là rò rỉ từ **tương lai** (dùng thông tin
> tháng 7 để chấm điểm tháng 6). "Persona" là rò rỉ từ **quá khứ** (insider đã khác người thường từ đầu).
> Cách chữa cũng giống nhau: đừng để mô hình lấy điểm ở chỗ đó.

**Một tin tốt:** `psychometric.csv` (bộ tính cách Big Five) **không** rò rỉ — chỉ đạt 8,6%, đúng bằng đoán
bừa. Simulator không mã hoá "tính cách bất mãn" vào đó. Rò rỉ nằm ở hành vi, không ở tính cách.

## 4.4 — Vì sao precision 100% lại là chuyện xấu

Trực giác thông thường: precision 100% = hoàn hảo = tốt. Ở đây thì ngược lại.

Bước 3 quét vét cạn và tìm ra:

| Dấu hiệu | Bắt được | FP | Precision |
|---|---|---:|---:|
| `domain == wikileaks.org` | 30/30 insider kb1 | 0 | 100,0% |
| `sabatoge` (trong email) | 29 insider | 0 | 100,0% |
| `isreal` (trong email) | 27 insider | 0 | 100,0% |
| `keylog` | 10/10 insider kb3 | 0 | 100,0% |

`sabatoge` và `isreal` là **hai từ viết sai chính tả** (đúng ra là *sabotage* và *Israel*) nằm trong email
của kẻ tấn công. Không ai đoán ra được — phải quét vét cạn mới lộ.

**Vì sao xấu:** precision 100% với 0 FP nghĩa là **không cần học máy gì cả**. Một câu `grep` là xong. Nếu để
mô hình được nhìn thấy những chuỗi này thì nó sẽ học đúng chúng, báo cáo ra con số rất đẹp, và **không chứng
minh được điều gì** — vì bài toán đã bị giải sẵn từ trước khi mô hình chạy.

Đây chính là hiện tượng **suy biến** đã giết AIT-ADS ở phase 1, chỉ khác quy mô: AIT-ADS suy biến 96,08%,
CERT r4.2 suy biến ở **40/70 = 57,1%** insider.

**Cách xử lý:** đưa tất cả vào **danh sách cấm** — mô hình không được đọc kênh nội dung lẫn URL. Khi đó bài
toán thật hiện ra: *tìm insider bằng **hành vi** (giờ giấc, USB, khối lượng file), không nhìn họ **gõ gì**.*
Và ở bài toán thật đó, baseline tốt nhất mới chỉ đạt **12,9%** — còn nguyên chỗ để nghiên cứu.

---

# CÂU 5 — Quyết định về dataset LANL (2026-07-30)

> *"Nói lại ngắn gọn về quyết định không sử dụng dataset LANL."*

## 5.1 — Vai trò: đối chứng, không phải dataset chính

LANL **chưa bao giờ** là ứng viên thay CERT. Nó chỉ có một nhiệm vụ ở **bước 9**: trả lời câu hỏi
*"kết quả tốt có phải chỉ vì simulator sinh insider quá lộ không?"*

## 5.2 — Vì sao không thay CERT được — chấm theo U1–U5

| Tiêu chí | LANL cyber1 |
|---|---|
| **U1** đủ người dùng | ✅ 12.425 user |
| **U2** đủ thời lượng | ⚠️ chỉ **58 ngày** |
| **U3** đa chiều hành vi | ⚠️ chỉ `auth` / `proc` quy được về người — **không email, file, USB** |
| **U4** nhãn dùng được | ⚠️ nhãn red team ở **mức sự kiện**, không phải mức thực thể |
| **U5** nhóm đồng cấp | ❌ **ẩn danh triệt để** (`U147`, `C625`) — không chức danh, không phòng ban |

**U5 là điểm chí mạng.** Sau W2, `role` là **mức nhóm đồng cấp duy nhất còn dùng được**
([`Weaknesses.md`](Weaknesses.md) §5) — mà LANL không có gì tương đương. Cả một nhóm đặc trưng "lệch so với
nhóm đồng cấp" sẽ không tồn tại trên LANL.

## 5.3 — Đổi lại nó có thứ CERT không có

Dữ liệu mạng doanh nghiệp **thật** + red team **thật**. Đúng chỗ CERT yếu nhất — và bước 3 vừa cho thấy CERT
yếu đến mức nào: hành vi nền tất định (792/930 user hằng số), rò rỉ persona 75,7%, 57,1% insider giải sẵn
bằng luật chuỗi.

## 5.4 — Thay đổi sau bước 3: bước 9 có hai chặng

| Chặng | Dataset | Kiểm điều gì |
|---|---|---|
| 1 | **CERT r5.2** | *phương pháp có tổng quát hoá không* — 99 insider / 2.000 user, thêm kb4, schema giống hệt nên chạy nguyên pipeline |
| 2 | **LANL** | *có sống được trên dữ liệu thật không* |

Trước bước 3 kế hoạch định đối chứng bằng **r6** — sai, vì W8 đo được r6.1 và r6.2 chỉ có **5** insider trên
**4.000** user.

## 5.5 — Trạng thái

**Chưa lấy token** (bước 0 vẫn ⬜). Điền form ở https://csr.lanl.gov/data/cyber1/ là cấp ngay, không phải
chờ duyệt. Chưa gấp — còn 5 bước nữa mới dùng tới.

---

# CÂU 6 — "111 ngày" của W5 không phải là độ dài cuộc tấn công (2026-07-31)

> *"Tôi tưởng kịch bản 3 thì insider chỉ làm việc đó trong vài ngày?"* — đúng, và W5 đo một trục khác.

## 6.1 — Hai trục dễ lẫn

| | Đo cái gì | kb3 |
|---|---|---|
| **W5 — 111 ngày** | số ngày hoạt động **TRƯỚC** khi cửa sổ tấn công bắt đầu | có **111+** ngày lịch sử |
| **Độ dài tấn công** | cửa sổ `start → end` dài bao lâu | **đúng 2 ngày** |

W5 trả lời đúng một câu hỏi — **cold start**: *"đến lúc kẻ này ra tay, mô hình đã có đủ dữ liệu để biết ngày
thường của họ trông thế nào chưa?"* Câu trả lời là có: insider ít lịch sử nhất vẫn đi làm **111** ngày trước
khi động thủ, nên chọn cửa sổ baseline 30–60 ngày làm việc là an toàn. Nó **không** nói "insider hoạt động
111 ngày".

## 6.2 — Độ dài tấn công thật, theo kịch bản

Đo từ `answers/insiders.csv` (cửa sổ) và `panel_full.parquet` (ngày có sự kiện độc hại):

| Kịch bản | Cửa sổ (ngày) | Ngày **có** sự kiện độc hại | Tổng ô dương |
|---|---|---|---|
| **kb1** rò rỉ dữ liệu (30 người) | 1 – **7** – 11 | 1 – **3** – 5 | **85** (8,8%) |
| **kb2** phá hoại chậm (30 người) | 45 – **56** – 59 | 26 – **28** – 35 | **861** (89,1%) |
| **kb3** keylogger (10 người) | **2** (cả 10) | **2** (cả 10) | **20** (2,1%) |

*(dạng: nhỏ nhất – **trung vị** – lớn nhất)*

## 6.3 — Hai hệ quả cho bước 4

1. **kb2 nuốt trọn metric.** 861/966 = **89,1%** ô dương thuộc kb2. `precision@966` gần như chỉ đo kb2 — kb1
   và kb3 cộng lại mới 105 ô. → **Phải báo cáo recall tách theo kịch bản**, nếu không một mô hình chỉ giỏi
   kb2 sẽ trông như giỏi cả ba.
2. **kb3 gần như không có biên độ sai.** Mỗi người đúng 2 cơ hội; trượt 1 ngày = mất 50% recall của người
   đó. Đây cũng là lý do W4 đo được kb3 có **0,0%** ngày rỗng trong cửa sổ (kb1 56,6%, kb2 48,6%): cửa sổ
   ngắn thì ngày nào cũng "bận".

> **Tóm lại:** kb2 *dài và loãng*, kb3 *ngắn và đặc*, kb1 ở giữa. Một ngưỡng duy nhất khó bắt tốt cả ba —
> đó chính là bài toán thật của bước 6–8.

---

# CÂU 7 — Vì sao đổi `wikileaks.org` thành token ẩn danh không cứu được gì (2026-07-31)

> *"Nếu thay bằng `Banned URL` thay cho wikileaks.org thì liệu mô hình có rất dễ dựa vào kiểu Banned để ăn
> gian không?"* — Có. Và đó là lý do ý tưởng placeholder bị bác bỏ.

## 7.1 — Mô hình không đọc chữ

Trực giác sai ở đây là nghĩ mô hình "nhìn thấy chữ *wikileaks*" rồi mới học. Nó không đọc gì cả. Cái nó
thấy là một **cột số**:

```
           ...  ghe_wikileaks_org   ...        ...  ghe___BANNED_01__   ...
user A            0                              0
user B            1        <- 100% la insider    1        <- van 100% la insider
```

Đổi tên cột **không đổi một con số nào**. Mô hình vẫn học đúng cột đó, vẫn đạt precision 100%.

## 7.2 — Placeholder còn **tệ hơn** tên thật

Tên thật `wikileaks.org` tồn tại trong dữ liệu **một cách tự nhiên** — nó là một trong 475 tên miền.
Còn `__BANNED_01__` chỉ tồn tại **vì chúng ta đã biết đáp án và đi đánh dấu nó**.

Nói cách khác, cột đó chính là:

```
is_insider_hint = 1 neu user nay lam dieu ma chung ta - nhung nguoi da xem nhan - cho la dang ngo
```

Đó là **nhãn được đóng gói thành đặc trưng**. Nghiêm trọng hơn cả việc để nguyên tên thật.

## 7.3 — Rò rỉ nằm ở **độ phân giải**, không ở cái tên

Đây mới là kết luận đúng. Cùng một kênh http, chỉ khác cách gói đặc trưng (k = 966, nền 0,292%):

| Đặc trưng | Dạng | Ô được chọn | Precision | Lift |
|---|---|---:|---:|---:|
| `n_domain_moi ≥ 1` — *"hôm nay ghé bao nhiêu site chưa từng thấy"* | **đếm gộp** | 61.068 | 0,39% | 1,3× |
| `n_domain_hiem ≥ 1` — *"ghé site hiếm trong nhóm role"* | **đếm gộp** | 17.064 | 0,39% | 1,3× |
| **`domain == wikileaks.org`** | **phân giải danh tính** | **68** | **100,00%** | **342,1×** |

**Gộp lại thì vô hại, tách ra thì lộ ngay** — bất kể tên miền đó tên là gì.

Và một phép kiểm nữa cho thấy bản thân **sự kiện** không phải thứ giải bài toán: xoá hẳn 2 tên miền cấm
khỏi luồng thô chỉ làm `n_domain_moi` giảm từ **61.068** xuống **61.043** ô — đúng **25 ô** trên
330.452. Chỉ **danh tính** mới giải.

## 7.4 — Nhưng cũng không được cấm phạm trù một cách cảm tính

Nếu vội kết luận *"cấm hết mọi đặc trưng phạm trù"* thì lại sai theo hướng ngược lại. Đo thử ba phạm trù
khác — đều có danh tính, đều **không** phải cửa hậu:

| Đặc trưng | Ô | Precision | Lift |
|---|---:|---:|---:|
| `ext = doc` | 43.760 | 1,37% | 4,7× |
| `ext = exe` (tệp thực thi — keylogger của kb3) | 2.827 | **1,03%** | 3,5× |
| `logon vào máy không phải máy chính` | 26.817 | **0,31%** | 1,1× |

`exe` chỉ **1,03%** chứ không phải 100%. Và "logon máy lạ" gần như vô dụng — vì ITAdmin đăng nhập hàng trăm
máy là chuyện thường ngày (có user logon tới **720** máy phân biệt).

> **Không có cách nào đoán ra ba con số này mà không đo.** Đó là lý do phải có **cổng kiểm** thay vì một
> danh sách cấm theo cảm tính.

## 7.5 — Hai quy tắc thay cho danh sách cấm

| | Quy tắc | Nội dung |
|---|---|---|
| **R1** | **Độ phân giải** | Không đặc trưng nào được nhận **danh tính** tên miền / tên tệp / token nội dung làm đầu vào. Không one-hot, không embedding, **không token thay thế**. Với R1 thì **không tồn tại cột phạm trù nào để đặt tên** → nỗi lo "ăn gian bằng cột Banned" biến mất theo cấu tạo |
| **R2** | **Cổng điều tra đặc trưng mạnh bất thường** | Mọi đặc trưng ứng viên phải qua phép đo đơn biến **hai hướng**; vượt **9,33%** (trần rò rỉ persona **của development** — nơi duy nhất được ra quyết định dựa trên nhãn; **10,56%** chỉ mô tả toàn bộ và **13,17%** để phán trên locked test) thì vào diện điều tra. Quy tắc **viết trước khi chạy**. Vượt ngưỡng **≠ rò rỉ** — hành vi thật cũng có thể vượt, nên đây là cổng audit chứ không phải máy chém. Xem [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §2 và [Câu 8](#câu-8--vì-sao-chuẩn-hoá-theo-baseline-cá-nhân-gần-như-không-dùng-được-trên-cert-2026-07-31) |

Chi tiết đầy đủ: [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §2.

---

# CÂU 8 — Vì sao "chuẩn hoá theo baseline cá nhân" gần như không dùng được trên CERT (2026-07-31)

> Phát hiện lớn nhất của vòng phản biện bản `FEATURE-PLAN` v1.

## 8.1 — Ý tưởng gốc, và vì sao nó hỏng

Cơ chế cốt lõi của UEBA: *"hôm nay anh A có khác thường ngày của **chính anh A** không?"* Cách tính chuẩn:

```
z = (giá trị hôm nay − trung bình lịch sử) ÷ độ lệch chuẩn lịch sử
```

Bước 3 đã phát hiện `std = 0` ở 6/11 đặc trưng nên tôi chuyển sang bản **robust**:

```
rz = (giá trị hôm nay − TRUNG VỊ) ÷ (IQR + ε)
```

Nghe có vẻ đã sửa xong. **Nhưng nó vẫn là một phép chia** — chỉ đổi mẫu số từ `std` sang `IQR`. Nếu `IQR`
cũng bằng 0 thì vấn đề y nguyên.

## 8.2 — IQR là gì, và vì sao nó cũng bằng 0

**IQR** (khoảng tứ phân vị) = giá trị ở vị trí 75% trừ giá trị ở vị trí 25%. Nó đo *"nửa số ngày ở giữa
trải rộng bao nhiêu"*, và bỏ qua các ngày cực đoan — nên bền hơn `std`.

Nhưng nếu một người **mỗi ngày đều truy cập đúng 143 URL**, thì vị trí 25% là 143, vị trí 75% cũng là 143:

```
143, 143, 143, ..., 143     ->  IQR = 143 − 143 = 0
```

Đo trên cửa sổ trượt 60 ngày làm việc:

| Đặc trưng | % ô có IQR = 0 |
|---|---:|
| `n_http` | **99,7%** |
| `n_email` | **95,0%** |
| `n_logon_logon` · `n_logon_logoff` | 88,6% · 86,4% |
| `n_file` · `n_device_connect` · `n_device_disconnect` | 80,0% · 78,4% · 78,3% |
| `email_bytes` · `n_domain` · `n_email_external` | **0,0% · 0,0% · 0,1%** |

**7/11 đặc trưng có IQR = 0 ở hơn nửa số ô.** Chỉ ba đặc trưng cuối có độ tản mát thật.

## 8.3 — Vì sao chia cho `ε` là *tệ hơn* chứ không phải "an toàn"

Cách vá thông thường là cộng một số rất nhỏ `ε` vào mẫu số để khỏi chia cho 0. Nhưng khi đó:

```
lich su: 143 moi ngay        (IQR = 0)
hom nay: 144                 (lech dung 1 URL)

rz = (144 − 143) / (0 + 0,001) = 1000
```

Lệch **một** đơn vị cho điểm bất thường **1000**. Trong khi một người có hành vi thật sự dao động, lệch 50
URL, chỉ được điểm 2–3.

> **Tức là công thức tự động thưởng cho những người mà simulator sinh ra dưới dạng hằng số.** Nó biến
> **hiện vật của bộ sinh dữ liệu thành tín hiệu hoàn hảo** — đúng thứ mà toàn bộ bước 3 dựng lên để chặn.

## 8.4 — Cách xử lý: đừng chuẩn hoá cái không chuẩn hoá được

Chia hai chế độ theo **tản mát đo được**, không theo cảm tính:

| Chế độ | Đặc trưng | Cách làm |
|---|---|---|
| 🅐 có tản mát thật | `email_bytes` · `n_domain` · `n_email_external` | `rz` robust, `ε` riêng từng đặc trưng, winsorize `[−10, 10]` |
| 🅑 hằng số | 7 đặc trưng còn lại | **không chuẩn hoá** — dùng bộ ba không cần chia |

Bộ ba cho chế độ 🅑:

```
lich su n_http: 143, 143, ..., 143      hom nay: 150

  chua_tung_thay_gia_tri  = True     <- nhi phan, khong chia
  lech_so_voi_mode        = +7       <- don vi tho, khong chuan hoa
  phan_vi_lich_su         = 1,00     <- thu hang, dinh nghia duoc ca voi phan phoi diem
```

Không phép chia nào → không có điểm vô cùng, không có thứ tự giả.

## 8.5 — Điều đáng nói với mentor

Đây **không phải một mẹo kỹ thuật**, mà là một **phát hiện về dataset**:

> Trên CERT r4.2, **7/11 đặc trưng không hỗ trợ chuẩn hoá theo baseline cá nhân** — trong khi baseline cá
> nhân được coi là cơ chế cốt lõi của UEBA.

Hệ quả: mọi kết quả của nhóm đặc trưng 3 trên CERT đều **lạc quan hơn thực tế**, và bước 9 (đối chứng r5.2 →
LANL) không còn là thủ tục — nó là phép kiểm bắt buộc để biết cơ chế này có sống được trên dữ liệu thật không.

Chi tiết: [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §5.

---

# CÂU 9 — Vì sao mốc burn-in đổi 60 → 90, và "dấu vân tay của giá trị điền vào" là gì (2026-08-05)

Đây là thay đổi **duy nhất** được phép mở lại hợp đồng đo lường sau khi nó đã khoá ngày 31/07. Cần giải
thích rõ vì nó đổi **mọi con số** trong báo cáo.

## 9.1 — Vấn đề bắt đầu từ một cái cờ

`preprocess.py` sinh một cột `thieu_lich_su = 1` khi một đặc trưng không đủ lịch sử để tính. Nghe vô hại.
Nhưng đo ra thì cột đó bằng **đúng** biểu thức `(60 ≤ tenure ≤ 89)` — **0 ô lệch**.

Nghĩa là: nó **chính là** cờ `dang_khoi_dong` mà §9 cấm đích danh, chỉ khác cái tên. Và vì vùng đó có
`P(y=1) = 0`, nó là một **nhãn âm hoàn hảo** — mô hình chỉ cần học "cờ này bật ⇒ an toàn".

## 9.2 — Bỏ cờ đi vẫn chưa đủ, và đây là phần mới

Phản xạ đầu tiên là xoá cột cờ. Nhưng câu hỏi đúng phải là: *"bỏ cờ rồi thì có còn tái dựng lại được dải
tenure đó không?"* — và câu trả lời là **có**:

| Luật | Precision | Recall |
|---|---:|---:|
| `slope_truot_30 == 0` | **98,78%** | **100,00%** |
| `ewma_truot_7 == 0` | **100,00%** | 3,34% |

Lý do: khi một đặc trưng không tính được, ta phải **điền một giá trị** vào ô đó. Giá trị điền ấy giống nhau
ở **mọi** ô thuộc dải tenure đó, và **chỉ** ở đó. Nó là một **dấu vân tay**. Isolation Forest cắt theo ngưỡng
chính xác nên nó tìm ra dấu vân tay này ngay ở nhát cắt đầu tiên.

## 9.3 — Điền trung vị cũng không cứu được

Phản xạ thứ hai: "vậy điền trung vị cho nó lẫn vào đám đông". Với cột **rời rạc** thì được. Với cột **liên
tục** thì không — vì trung vị của một cột liên tục gần như là một **giá trị duy nhất**:

- trung vị `ewma_truot_7` = 3,509746 → xuất hiện tự nhiên **0 lần**
- trung vị `slope_truot_30` = −0,000074 → xuất hiện **4 lần**

Điền trung vị chỉ **dời** dấu vân tay sang một hằng số khác, không xoá nó.

## 9.4 — Gốc rễ, và cách sửa duy nhất đúng

Không phải cái cờ. Không phải cách điền. Gốc rễ là:

> **Mốc đánh giá (60) ngắn hơn cửa sổ đặc trưng dài nhất (60 + 30 = 90).**

Chừng nào còn ô phải điền giá trị thì còn dấu vân tay. Cách duy nhất sạch là **không có ô nào phải điền** —
tức nâng mốc đánh giá lên bằng cửa sổ dài nhất:

```
burn_in_danh_gia  >=  so_ngay_neo  +  max_ngay_xu_huong
       90         >=      60       +         30
```

Đây là **bất biến cấu trúc**, giờ được `assert` trong `panel.risk_set()`. Sau khi nâng, nhóm 5 có **0,00%**
NaN — cột cờ *không còn tồn tại để mà cấm*.

## 9.5 — ⚠️ Căn cứ chọn 90 là gì, và KHÔNG phải là gì

Nâng mốc lên 90 làm mất **89.121** ô đánh giá nhưng **không mất ngày dương nào** (`k` vẫn là 966/581/385).
Rất dễ viết trong báo cáo rằng *"chọn 90 vì nó không mất ngày dương nào"* — **nhưng đó là lập luận sai**, và
R3 cấm nó: chọn tham số theo số ngày dương mất đi là **quyết định dựa trên nhãn**.

Cách nói đúng:

> Căn cứ **chọn** là cấu trúc (`60 + 30 = 90`). "Mất 0 ngày dương" là **hệ quả được báo cáo** sau khi đã chọn.

Phép thử để tự kiểm: *nếu con số là "mất 18 ngày dương" thì có đổi quyết định không?* Không — lý do cấu trúc
vẫn đúng và vẫn phải chọn 90. Nếu câu trả lời là "có đổi" thì tức là ta đang chọn theo nhãn.

## 9.6 — `burn_in` phải tách làm hai tham số

Một hằng số `burn_in = 60` đang làm **hai việc khác nhau**:

| Vai | Câu hỏi nó trả lời | Giá trị |
|---|---|---|
| `burn_in_danh_gia` | *"từ ngày nào một dòng đủ lịch sử để được chấm điểm?"* | **90** |
| `so_ngay_neo` | *"đoạn hành vi đầu nào làm chân dung tham chiếu cố định?"* | **60** |

Gộp hai vai vào một biến thì nâng mốc đánh giá sẽ **âm thầm** kéo dài luôn vùng neo, tức đổi định nghĩa
`rz_neo_*` và `troi_dat_*` — mà không có lý do lý thuyết nào bắt vùng neo phải dài thêm.

## 9.7 — Điều đáng nói với mentor

Hai điều, và điều thứ hai quan trọng hơn:

1. Có một **lớp lỗi rò rỉ** không nằm ở tên cột, không nằm ở dữ liệu thô, mà nằm ở **giá trị ta điền vào chỗ
   thiếu**. Nó đi vòng qua cả allowlist (cột sinh trong tiền xử lý) lẫn cổng R2 (cổng chỉ bắt precision
   **cao**, còn cờ này là nhãn **âm** hoàn hảo).
2. Nó **không** được tìm ra bằng đọc kỹ code. Nó lộ ra khi hỏi một câu cụ thể: *"bỏ cờ đi rồi thì dải tenure
   có còn tái dựng được không?"* Câu hỏi đó giờ đã thành một **phép đo chạy mỗi lần pytest**
   (`ueba/leakage.quet_loi_tat_metadata` + `tests/test_p6_loi_tat.py`) — vì một cổng chỉ chạy một lần thì
   không phải cổng.

Chi tiết: [`FEATURE-PLAN.md`](FEATURE-PLAN.md) §13.4.10.

---

# PHỤ LỤC — Từ điển chỉ số

Các chỉ số lặp đi lặp lại trong mọi tài liệu của phase 2.

| Chỉ số | Định nghĩa | Đọc thế nào |
|---|---|---|
| **Tỉ lệ nền** (base rate) | tỉ lệ insider trong dân số = 70/1.000 = **7,0%** | mốc "đoán bừa". Mọi thứ phải so với con số này |
| **Precision** | trong số bị chỉ mặt, bao nhiêu % **đúng là insider** | cao = **ít báo động giả** |
| **Recall** | trong số insider thật, bắt được bao nhiêu % | cao = **ít bỏ sót** |
| **Lift** | precision ÷ tỉ lệ nền | **1,0× = không hơn đoán bừa.** 6,5× = tốt gấp 6,5 lần |
| **precision@k** | lấy top-k người điểm cao nhất, đếm bao nhiêu đúng | phản ánh ràng buộc thật: analyst chỉ soi nổi k hồ sơ/ngày |
| **z-score** | (giá trị − trung bình) ÷ độ lệch chuẩn | cách quy nhiều đại lượng khác đơn vị về cùng một thang |
| **Độ lệch chuẩn** (std) | mức dao động quanh trung bình | **std ≈ 0 là dấu hiệu xấu** ở đây: nghĩa là hằng số, không cần học |
| **ROC-AUC** | xác suất xếp đúng thứ tự một cặp (dương, âm) ngẫu nhiên | 0,5 = đoán bừa · 1,0 = hoàn hảo. **Không dùng làm chỉ số chính ở phase 2** — xem bài học phase 1 |

## Vì sao phase 2 không dùng ROC-AUC

Ở phase 1, baseline đạt ROC-AUC **0,9972** trông như bất khả chiến bại. Nhưng khi đo bằng thước vận hành
thật, nó chỉ giảm **30,7%** khối lượng cảnh báo và **xoá sạch 2 pha tấn công**. Trong khi một phép gộp trùng
lặp ngây thơ `(rule, host, 60s)` giảm được **92,3%**.

Bài học: **chọn sai thước đo thì một baseline tệ trông như hoàn hảo.** Vì thế phase 2 dùng **precision@k**,
recall mức thực thể và FP/ngày.

---

# 10 — "Hệ thống có bị rò rỉ dữ liệu không?" *(user hỏi 2026-08-06)*

Câu hỏi này khác câu *"mô hình có tốt không"*. Rò rỉ dữ liệu (**data leakage**) là khi mô hình được biết một
thứ mà **lúc chạy thật nó sẽ không biết** — và hậu quả là mọi con số đẹp lên một cách giả tạo. Dưới đây là
cách đọc kết quả vòng soát, viết cho người chưa quen thuật ngữ.

## 10.1 — Bốn kiểu rò rỉ, và bài toán này dính kiểu nào

| Kiểu | Nghĩa | Ví dụ trong dự án này |
|---|---|---|
| **Thời gian** | dùng dữ liệu của **ngày mai** để chấm **hôm nay** | trung bình trượt quên `shift(1)`; `eps` tính trên cả kỳ |
| **Chéo tập** | tham số học từ user của **locked test** rồi áp lên dev | `eps` từng fit trên cả 1.000 user — đã sửa ở P6 |
| **Chéo user** | đặc trưng của người `A` phụ thuộc hành vi người `B` | nhóm đồng cấp (g4) — **cố ý và hợp lệ**, nhưng phải khai báo |
| **Nhãn** | cột đặc trưng thật ra chứa đáp án | `days_until_termination`; hoặc một giá trị điền vào tái dựng `tenure` |

## 10.2 — Vì sao "chéo user" không tự động là rò rỉ

Trực giác đầu tiên hay sai ở chỗ này. So một người với **đồng nghiệp cùng ngày** nghe như "nhìn dữ liệu
người khác" nhưng **hoàn toàn hợp lệ**: lúc vận hành thật, SOC cũng có dữ liệu của cả tổ chức trong ngày
hôm đó. Nó chỉ thành vấn đề khi (a) so với **tương lai** của đồng nghiệp, hoặc (b) không ai biết đặc trưng
đó có tính chất ấy nên không kiểm được.

Vấn đề thật của dự án là **(b)**: tính chất đó chỉ tồn tại trong một câu chú thích. Nay nó là một cột của
`feature_manifest.csv` (`dung_du_lieu_nguoi_khac`) và có phép kiểm riêng.

## 10.3 — Phép kiểm hoạt động thế nào, nói bằng lời

Cả ba phép kiểm cùng một khuôn: **phá một thứ, rồi xem đặc trưng có đổi không.**

| Phép | Phá gì | Kết luận nếu đặc trưng ĐỔI |
|---|---|---|
| Xáo ngày tương lai | hoán vị dữ liệu **sau** ngày cắt | đặc trưng **trước** ngày cắt đang đọc tương lai ⇒ rò rỉ |
| Cắt dữ liệu | **xoá hẳn** mọi ngày sau ngày cắt | mạnh hơn: bắt được cả thống kê tính trên toàn kỳ |
| **Xáo người khác** *(mới)* | hoán vị hành vi của **những người còn lại** trong từng ngày | đặc trưng của người được giữ đang đọc dữ liệu người khác |

⚠️ **Và luôn phải kiểm cả chiều ngược lại.** Một phép kiểm chỉ nói *"không đổi"* thì cũng xanh khi **chính
phép kiểm bị hỏng**. Nên nhóm 4 — nhóm *thật sự* đọc dữ liệu người khác — phải **đổi**; nếu nó không đổi thì
hoặc phép xáo mù, hoặc builder không dùng đồng cấp thật. Đây là lý do có hai test chứ không một.

## 10.4 — Kết quả, và một lỗ hổng thật đã bịt

**Sạch:** không cột nhãn nào có thể lọt vào ma trận (53 cột của nhánh đang dùng giao với tập nhãn = rỗng,
có `assert` chặn) · cửa sổ trượt kết thúc đúng hôm qua · tiền xử lý chặn cứng ngoài development · các phép
kiểm chéo đều refit lại **cả tiền xử lý** trong từng fold.

★ Và một phát biểu mạnh hơn trước: với nhánh đang dùng (`g3 + g5`), **mọi phép tính đều nằm trong một
user**. Nên dù kho đặc trưng được dựng **một lần trên toàn bộ 18 tháng và cả 1.000 người**, hành vi của
người thuộc locked test **không** chảy vào đặc trưng của người thuộc development.

🔴 **Lỗ thật:** phép biến đổi "điểm khởi phát" cần một giá trị nền cho **ngày đầu tiên** của mỗi người (khi
chưa có lịch sử cá nhân để so). Giá trị đó là **trung vị của chính tập đang chấm** — trên development thì
vô hại, nhưng ở P9 nó sẽ **học một tham số từ locked test**. Điều duy nhất ngăn việc đó là một câu hứa
trong chú thích: **không có giá trị nào được ghi ra đĩa để mà truyền vào**. Nay có hàm riêng để ước lượng
(chặn cứng ngoài dev), giá trị được ghi vào mỗi tệp kết quả, và có `assert` báo lỗi nếu ai quên truyền.

Quy mô: **584/144.416 ô (0,40%)** — nhỏ. Nhưng đúng 584 ô đó nằm ở `tenure == 90`, tức **đúng chỗ đã rò một
lần rồi** (§9). Đó là lý do sửa chứ không ghi chú.

## 10.5 — Một chỗ vi phạm nguyên tắc nhưng không đổi kết quả

Việc chia 11 kênh đếm thành *"có tản mát"* / *"hằng số"* dựa trên một phép đo chạy trên **cả 1.000 user**,
trong khi lẽ ra chỉ được dùng 600 user development. Đo lại chỉ trên dev: **phân hoạch không đổi** (vẫn đúng
7 kênh / 4 kênh), chênh lệch lớn nhất giữa hai cách đo là **1,19 điểm** trong khi khoảng trống quanh ngưỡng
quyết định là **51,46 điểm** — tức nhỏ hơn **43 lần**.

Cách nói đúng mực: **vi phạm nguyên tắc, không vi phạm kết quả.** Ghi lại cả hai con số thay vì im lặng, vì
lần soát sau không nên phải tin vào một lập luận.

---

# 11 — "Chạy GĐ3 là training mô hình à?" *(2026-08-07)*

**Câu hỏi của user:** *"chạy GD3 là gì, training mô hình à"*

## 11.1 — Có training, nhưng không phải training một mô hình mới

Đúng là có huấn luyện, và đó là phần tốn thời gian nhất của GĐ3. Nhưng **không mô hình mới nào được tạo
ra, không tham số nào được chọn lại**. Cấu hình đã chốt từ bước 6 (`copula` + `VAE` 5 hạt giống, nhánh
`ca_nhan`, contamination ①) và đã khoá bằng chuỗi băm. GĐ3 **khớp lại đúng cấu hình đó nhiều lần trên
những lát dữ liệu khác nhau** để trả lời một câu hỏi khác hẳn.

| | Bước 6 (P7) | GĐ3 |
|---|---|---|
| Câu hỏi | *mô hình nào?* | *mô hình đã chọn có **tổng quát** không?* |
| Được phép đổi cấu hình | có | **không** — đăng ký đã khoá |
| Số lần khớp | mỗi cấu hình một lần | **cùng một cấu hình, 25 lần** |
| Kết quả | một cấu hình được chọn | một câu **có / không** |

## 11.2 — Vì sao phải khớp lại 25 lần thay vì dùng lại điểm đã có

Đây là chỗ dễ nhầm nhất, và nó là **cùng một sai lầm** với `AUC 0,9972` của phase 1.

Điểm số hiện có (`25,85%`) được sinh ra từ mô hình khớp trên **toàn bộ** development, rồi chấm cũng trên
**toàn bộ** development. Tức mô hình được chấm trên chính những người dùng nó đã học. Một mô hình chỉ cần
**nhớ** dữ liệu là đủ để có con số đẹp — nó không cần hiểu gì cả.

Phép đo ngoài mẫu (OOF) chia 1.000 người dùng thành 5 nhóm, rồi làm 5 lượt: **khớp trên 4 nhóm, chấm nhóm
còn lại**. Mỗi người dùng được chấm bởi một mô hình **chưa từng thấy họ**. Mỗi lượt phải khớp lại `copula`
**và** 5 hạt giống VAE ⇒ 5 × 5 = **25 lần khớp ≈ 62 phút GPU**.

⚠️ **Không được dùng lại điểm đã cache.** Điểm cache khớp trên toàn dev; cắt nó ra cho từng fold nghĩa là
mô hình **đã nhìn thấy** nhóm đang chấm. Trong mã, điều này bị chặn bằng **chữ ký hàm** chứ không bằng
quy ước: `tao_bo_cham(dev_fit)` chỉ nhận được lát cắt FIT, nên nó **không thể** với tới phần còn lại.

## 11.3 — Vì sao GĐ3 lại quan trọng hơn con số 25,85%

Nếu số ngoài mẫu **sụp**, kết luận của bước 7 đổi từ *"ensemble không cải thiện"* thành *"ensemble không
cải thiện **và** không tổng quát"* — hai câu rất khác nhau khi trình mentor. Nếu nó **giữ**, thì kết quả
âm đã báo trở thành một kết quả âm **có bảo chứng**, dùng được.

★ Và GĐ3 mang một sửa lỗi vừa phát hiện: bản cũ so `F1` **ngoài mẫu** với `copula` **trong mẫu**. Copula
trong mẫu lạc quan có hệ thống, nên hiệu của hai con số ấy là hiệu của **hai giao thức khác nhau** — kết
luận rút từ nó không dùng được **dù ra dương hay âm**. Nay cả ba đối tượng được chấm trên **cùng fold,
cùng ô**.

## 11.4 — GĐ3 chạy bao lâu, và ba giai đoạn sau nó

| Giai đoạn | Việc | GPU | Có nhìn nhãn |
|---|---|---|---|
| **GĐ3** `--phep phan_chung` | 5 fold × (copula + 5 VAE) + 4 phép phản chứng | **≈62 phút** | có |
| **GĐ4** `--phep tham_do` | sàng 56 ứng viên qua cổng hợp lệ, chọn đối tác `X1`/`X2` | ≈30–35 phút | **không** |
| **GĐ5** `--phep cheo_ma_tran` | thử `copula + X1`, chấm 7 guardrail | ≈15 phút | có |

⚠️ **GĐ3 KHÔNG chạy lại backtest** dù nó cần số tải vận hành từ backtest cuộn: P8a đã đo đúng con số đó
trên đúng cấu hình đó. Mã **đọc lại artefact** và **đối chiếu 5 tham số** trước khi dùng; lệch thì mới
chạy lại. Chạy lại vô điều kiện vừa trả 50 phút GPU lần thứ hai, vừa tạo nguy cơ báo cáo có **hai** con
số tải khác nhau mà không ai biết cái nào đúng.

⚠️ **Ba vector OOF được ghi checkpoint NGAY sau khi tính xong**, trước cả bảng in ra. 62 phút GPU không
được phụ thuộc vào việc một bước sau đó có lỗi hay không. Checkpoint mang **bốn** dấu vân tay — bam hàng
(ô nào) · bam fold (chia thế nào) · bam đăng ký (giao thức nào) · bam khoá risk set (dữ liệu nào) — để
một checkpoint lạc chỗ **bị phát hiện** thay vì được dùng nhầm.

⚠️ **GĐ4 chạy ở một tiến trình không được đọc nhãn** — nó nạp `khoa_risk_set.parquet` (chỉ `user` · `day`
· `tenure` · `tap`) chứ không đụng `panel_full.parquet`, vì chính panel mang `y_event`/`la_insider`/
`kich_ban`. Tách bằng **cấu trúc**, không bằng `assert` tên cột: một `assert` không ngăn được đường ống
đọc nhãn ở chỗ khác.
