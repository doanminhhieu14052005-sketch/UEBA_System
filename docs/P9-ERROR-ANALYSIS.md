# P9 — giải thích kết quả *(error analysis)*

> ⚠️ **Đây KHÔNG phải P10.** `P10` đã được định nghĩa là **nhánh onset-only §11b** *(đóng băng 2026-08-05)*. Nó được **HOÃN**, **không** bị thay thế bởi tệp này. Đặt tên phân tích lỗi là P10 sẽ làm hỏng vết kiểm toán.

> ⚠️ **Chạy trên DEVELOPMENT** *(sinh tự động — `models/p9_error_analysis.py`)*. Locked test đã mở **đúng một lần** ở P9; phần test dưới đây **chỉ trích lại** số đã có trong `p9.json`. Dev rộng hơn nên phân rã đáng tin hơn.

---

## §1 — Câu hỏi tệp này trả lời *(và câu hỏi nó KHÔNG hỏi lại)*

`p9.json` **đã** cho biết trên locked test: TP **141 → 171** *(+30)*, mà **cả hai** cấu hình đều bắt **28/28** incident ⇒ **toàn bộ TP thêm là ngày bổ sung của incident mà `copula` đã bắt**, không phải nạn nhân mới. Tệp này **không đi khám phá lại** điều đó. Bốn câu còn lại mới đáng hỏi:

> ⚠️ **Mẫu số** từng kịch bản của tập test **suy được** từ `p9.json` — `recall_kich_ban` là số hữu tỉ nên khôi phục được cả tử lẫn mẫu, và ba mẫu số cộng lại đúng bằng tổng ô dương. Thứ **không** suy được là phân rã *ô nào* A thêm và *ô nào* A mất theo kịch bản: việc đó cần thành viên từng ô, trong khi artefact chỉ lưu recall gộp. Bảng ở §8 vì vậy chỉ có cho **development**.

| | câu hỏi | trả lời ở |
|---|---|---|
| 1 | A thêm những ngày thuộc **giai đoạn nào** của chiến dịch? | §3 |
| 2 | VAE nhận ra **loại biến động nào** `copula` bỏ qua? | §4 |
| 3 | TP thêm đổi lấy **những FP nào**? | §5 |
| 4 | **Vì sao** A mất một `onset`? | §6 |

---

## §2 — Nền: A đổi gì trên development

Chính sách: **top-3/ngày** trên 410 ngày ⇒ **1.229** cảnh báo.

| | `copula` | **A** `max_percentile` | chênh |
|---|---:|---:|---:|
| TP | 232 | **285** | +53 |
| ↳ ô A **thêm** | — | 86 | |
| ↳ ô A **mất** | — | 33 | |
| FP | 997 | 944 | -53 |

⚠️ Tổng cảnh báo **không đổi** *(top-N/ngày chặn tải theo cấu tạo)* ⇒ mỗi TP thêm là một FP bị đẩy ra. Đây là **đánh đổi trong một ngân sách cố định**, không phải *"bắt được nhiều hơn"*.

---

## §3 — Câu 1: A thêm ngày ở **giai đoạn nào** của chiến dịch?

Vị trí tương đối trong chuỗi ngày dương **của chính user đó**: `0` = ngày dương đầu tiên, `1` = ngày cuối.

| giai đoạn | số ô | tỉ trọng |
|---|---:|---:|
| đầu *(0 – 0,33)* | 47 | 54,65% |
| giữa *(0,33 – 0,67)* | 32 | 37,21% |
| cuối *(0,67 – 1)* | 7 | 8,14% |

Trung vị: **0,32** *(đo được trên 86/86 ô — số còn lại thuộc user chỉ có **một** ngày dương nên không có "giai đoạn")*.

🔴 **Đọc thế nào.** Trung vị dưới `0,5` ⇒ A nghiêng về **nửa đầu** chiến dịch. Đó là hướng **có giá trị vận hành** — nhưng ⚠️ **vẫn không** đồng nghĩa phát hiện sớm hơn: `onset` đo **ngày khởi phát**, và ở đó A **không** hơn *(§6)*. Nó bổ sung **độ dày** cho chiến dịch đã bị bắt, không kéo thời điểm bắt về sớm hơn.

---

## §4 — Câu 2: VAE nhận ra **loại biến động nào**?

> **Phương pháp.** So trung bình đặc trưng *(đã tiền xử lý)* của ô TP mà **A thêm được** với ô TP **cả hai cùng bắt**. Nó cho biết nhóm A thêm vào *khác* ở chỗ nào — chứ không phải cột nào "gây ra" điểm.

| cột | chênh trung bình *(đã tiền xử lý)* |
|---|---:|
| `chua_tung_thay_n_http` | +1,712 |
| `phan_vi_n_http` | -1,581 |
| `phan_vi_n_file` | +1,568 |
| `phan_vi_n_logon_logoff` | +1,449 |
| `phan_vi_n_email` | -1,392 |
| `n_events_chuan_truot` | +1,348 |
| `n_events_chuan_neo` | +1,256 |
| `chua_tung_thay_n_device_connect` | -1,199 |
| `n_cap_kenh_cung_bat_thuong` | +1,082 |
| `phan_vi_n_logon_logon` | +1,073 |

🔴 **Giới hạn phải nói ra.** Bảng này là **mô tả tương quan**, không phải quy nhân quả. Điểm `copula` là **Mahalanobis** trên điểm chuẩn tắc có shrinkage — nó phụ thuộc **quan hệ giữa nhiều cột**, nên câu *"đặc trưng này đẩy điểm lên"* là **sai** với `copula`. Xem §7 về ba tầng giải thích được phép dùng.

---

## §5 — Câu 3: TP thêm đổi lấy **những FP nào**?

| | số ô |
|---|---:|
| FP `copula` có mà A **loại bỏ** | 246 |
| FP A **thêm mới** | 193 |
| **net** | -53 |

**FP bị loại, theo `role`** *(6 cao nhất)*:

| `role` | số ô |
|---|---:|
| Salesman | 37 |
| ITAdmin | 35 |
| Technician | 31 |
| ProductionLineWorker | 27 |
| Scientist | 16 |
| AdministrativeAssistant | 14 |

**FP thêm mới, theo `role`**:

| `role` | số ô |
|---|---:|
| ITAdmin | 63 |
| Salesman | 32 |
| Technician | 23 |
| ProductionLineWorker | 13 |
| ComputerProgrammer | 13 |
| Physicist | 7 |

🔴 **Đo được: FP A thêm mới dồn vào `ITAdmin`** — **63/193 = 32,64%** số FP mới, so với chỉ **14,23%** trong nhóm FP bị loại *(tỉ lệ **2,29×**)*.

⚠️ Đây là **đoán persona** — đúng hình dạng mà điều 2 của `CLAUDE.md` *(rò rỉ persona 75,7%)* và chỉ số `persona_excess` sinh ra để chặn, và đúng `role` mà `DINH-BANG-VA-GOP.md` đã gắn cờ cho `vae`/`mean_percentile` *(lift 6,52× ở `k`=100)*. Nó **không** làm A trượt hợp đồng vận hành — `top5` và `persona_excess` trên locked test vẫn nằm trong mức của `copula` *(§10)* — nhưng nó là **chỉ số an toàn phải theo dõi**, và là lý do cụ thể để **không** nới `N` lên mà không đo lại: cơ chế mang lợi ích của A cũng là cơ chế mang rủi ro này.

---

## §6 — Câu 4: vì sao A **mất** `onset`?

Trên dev: `copula` bắt **35** ngày khởi phát, A bắt **35** ⇒ mất **1**.

| `user` | ngày | KB | hạng theo `max` | `N` | `p_copula` | `p_vae` | `p_max` |
|---|---|---:|---:|---:|---:|---:|---:|
| `KRL0501` | 2010-11-22 | 2 | **4** | 3 | 0,9967 | 0,9942 | 0,9967 |

🔴 **Cơ chế.** `max` chỉ **nâng** điểm, không bao giờ hạ — nên ô này **không** bị A cho điểm thấp hơn. Nó rơi khỏi top-`N` vì **ô khác trong CÙNG NGÀY được nâng nhiều hơn**. Đó là đặc tính cấu trúc của top-N/ngày dưới một phép gộp đơn điệu: **ngân sách cố định**, nên nâng ai đó lên là đẩy ai đó xuống.

⇒ Không sửa được bằng cách chỉnh `max`. Muốn giữ `onset` phải đổi **cơ chế phát** *(ví dụ hai hàng đợi: `copula` gánh `onset`, challenger gánh độ phủ)* — và đó là **đổi chính sách đã xác nhận**, ngoài phạm vi tuần này.

---

## §7 — Cơ chế giải thích: **ba tầng**, không nói bừa

| tầng | được phép nói gì |
|---|---|
| **1** | `p_copula` · `p_vae` · `p_max` ⇒ **model nào quyết định** cảnh báo này |
| **2** | **hạng trong ngày** và **cách vị trí `N+1` bao xa** *(margin)* |
| **3** | đóng góp lớn nhất **theo đúng công thức của model đã thắng** — `copula` → phân rã dạng toàn phương của Mahalanobis; `vae` → sai số tái tạo theo cột |

🔴 *"Đặc trưng này đẩy điểm lên"* là **sai** với `copula`: không cột nào "gây ra" điểm Mahalanobis. Tầng 1 và 2 luôn dùng được; tầng 3 chỉ dùng khi biết model nào thắng.

### 7.1 — Bốn làn *(mọi bảng phân rã phải có đủ bốn)*

| làn | cảnh báo | TP | precision |
|---|---:|---:|---:|
| chỉ `copula` chọn | 284 | 45 | 15,85% |
| chỉ `vae` chọn | 279 | 86 | 30,82% |
| **cả hai** cùng chọn | 666 | 154 | 23,12% |
| 🔴 **không bên nào** chọn | 0 | 0 | —% |

⚠️ **Làn thứ tư là làn dễ quên nhất.** Với `max` nó **rỗng theo cấu tạo** *(`max(a,b)` luôn bằng `a` hoặc `b` nên không nâng được ô ngoài top-`k` của cả hai)* — khác hẳn `mean`/`min`, vốn tiêu `39`/`113` suất ở precision `10,3%`/`7,1%`, dưới cả nền. ⚠️ Nhưng **chỉ tính rỗng là theo cấu tạo** — rằng điều đó làm `max` **tốt hơn** thì **không** suy ra được từ đây: việc `mean`/`min` tiêu suất ở precision dưới nền là **sự thật thực nghiệm trên dữ liệu này**, không phải định lý. `max` **giữ lại tín hiệu mạnh của từng model thay vì pha loãng nó**; việc nó thực sự tốt hơn được xác nhận bằng **P9**, không bằng lập luận cấu tạo.

---

## §8 — Phân rã TP thêm

| kịch bản | số ô A thêm |
|---|---:|
| KB1 | 3 |
| KB2 | 83 |
| KB3 | 0 |

| `role` | số ô A thêm |
|---|---:|
| ProductionLineWorker | 20 |
| Salesman | 18 |
| ITAdmin | 12 |
| HardwareEngineer | 10 |
| AdministrativeStaff | 8 |
| TestEngineer | 4 |
| ComputerScientist | 3 |
| Technician | 3 |

Trung vị `tenure` của ô A thêm: **217,0** — so với **229,0** của toàn bộ ô dương. ⚠️ Chênh lớn là dấu hiệu A đang bắt theo **tuổi lịch sử**, thứ điều 9 cấm làm đặc trưng; đây là phép **canh**, không phải phép chọn.

---

## §9 — Chín ví dụ *(quy tắc chọn **đăng ký trước**)*

> dang ky truoc: diem cao nhat · gan bien N/N+1 nhat · mot ca rut bang seed 20260814. Chin vi du chi MINH HOA.

> 🔴 Chín ví dụ chỉ để **minh hoạ**. **Bảng tổng hợp** ở §2–§8 mới là bằng chứng — chúng phủ toàn bộ dữ liệu.

### TP — bắt đúng

| quy tắc | `user` | ngày | `role` | KB | khởi phát | `p_copula` | `p_vae` | `p_max` | model quyết định | margin `N+1` |
|---|---|---|---|---:|:---:|---:|---:|---:|---|---:|
| `diem_cao_nhat` | `MSO0222` | 2010-12-09 | ITAdmin | 3 | ✅ | 1,0000 | 0,9997 | 1,0000 | `copula` | +0,0076 |
| `gan_bien_nhat` | `CQW0652` | 2011-04-06 | Technician | 2 | — | 0,9914 | 0,9666 | 0,9914 | `copula` | +0,0000 |
| `rut_ngau_nhien` | `DCH0843` | 2011-02-04 | ProductionLineWorker | 1 | ✅ | 0,9995 | 0,9946 | 0,9995 | `copula` | +0,0043 |

### FP — báo nhầm

| quy tắc | `user` | ngày | `role` | KB | khởi phát | `p_copula` | `p_vae` | `p_max` | model quyết định | margin `N+1` |
|---|---|---|---|---:|:---:|---:|---:|---:|---|---:|
| `diem_cao_nhat` | `IBB0359` | 2011-01-15 | ITAdmin | — | — | 1,0000 | 1,0000 | 1,0000 | `copula` | +0,0006 |
| `gan_bien_nhat` | `BAL0044` | 2011-04-04 | ITAdmin | — | — | 0,9864 | 0,9919 | 0,9919 | `vae` | +0,0000 |
| `rut_ngau_nhien` | `NGC0058` | 2011-02-16 | Mathematician | — | — | 0,9965 | 0,9674 | 0,9965 | `copula` | +0,0026 |

### FN — bỏ sót

| quy tắc | `user` | ngày | `role` | KB | khởi phát | `p_copula` | `p_vae` | `p_max` | model quyết định | margin `N+1` |
|---|---|---|---|---:|:---:|---:|---:|---:|---|---:|
| `diem_cao_nhat` | `CQW0652` | 2011-03-03 | Technician | 2 | — | 0,9989 | 0,9963 | 0,9989 | `copula` | +0,0000 |
| `gan_bien_nhat` | `ABC0174` | 2010-12-21 | Salesman | 2 | — | 0,9937 | 0,9834 | 0,9937 | `copula` | +0,0000 |
| `rut_ngau_nhien` | `KRL0501` | 2010-11-24 | Salesman | 2 | — | 0,9946 | 0,9954 | 0,9954 | `vae` | -0,0008 |

### Bốn nhãn được phép dùng cho FP

`bat thuong nhung khong co trong ground truth` · `co the la hanh vi hop le` · `co dau hieu artefact cua simulator` · `khong du bang chung ket luan`

🔴 *Khong co nhan doc hai* KHONG dong nghia *chac chan lanh*, va cang KHONG dong nghia *dataset gan thieu nhan*.

⚠️ **Không mở URL nào từ dataset** — README của CERT ghi rõ tên miền sinh ngẫu nhiên có thể trỏ tới trang độc hại. Năm chuỗi cửa hậu **chỉ** dùng audit ngoại tuyến.

---

## §10 — Trích lại số của locked test *(mô tả, không phân tích thêm)*

Cỡ mẫu: **96.915** ô · **395** user · **385** ô dương · **28** insider — nhỏ hơn development, nên khoảng tin cậy rộng hơn.

| | `copula` | **A** `max_percentile` |
|---|---:|---:|
| cảnh báo | 820 | 820 |
| precision | 17,20% | **20,85%** |
| `onset_operational_recall` | 22/28 | 21/28 |
| incident recall | 28/28 | 28/28 |
| macro recall | 53,18% | **57,76%** |
| `top5` | 19,39% | 19,27% |
| `persona_excess` | 0,51× | 0,51× |

| kịch bản | `copula` | **A** `max_percentile` |
|---|---:|---:|
| KB1 | 63,89% | 69,44% |
| KB2 | 33,14% | 41,35% |
| KB3 | 62,50% | 62,50% |

Paired bootstrap 10.000 theo `user`: **+3,66** điểm, CI95 **[+1,73, +5,60]**, `p` **0,0002**. ⇒ `chenh_duong_va_CI_loai_0` — **XAC NHAN ngoai mau. Giao A.**

⚠️ Ràng buộc của stop rule: KHONG chon lai model, KHONG doi nguong, KHONG mo test lan hai. Khong can Holm moi — P9 chi co MOT chinh sach so voi baseline.

---

## §11 — Bốn caveat bắt buộc *(nhắc lại, không được bỏ)*

1. `28/28` incident **đã bão hoà** — không còn phân biệt được mô hình.
2. Con số có thể **được làm dễ** bởi cấu trúc r4.2 *(mô phỏng · insider 7,0% so với <0,1% thực tế · KB2 dài)*.
3. A chỉ được trình bày là **cải thiện xếp hạng ngày độc hại** — **KHÔNG** phải phát hiện thêm hay phát hiện sớm hơn. §3 và §6 của tệp này là bằng chứng trực tiếp.
4. Luôn kèm bảng KB1/KB2/KB3.

---

*Sinh tự động bởi `models/bao_cao_p9_error.py`. Nguồn: `p9_error_analysis.json` · `p9.json` · `dang_ky_p9.json` (df85715e80a9).*
