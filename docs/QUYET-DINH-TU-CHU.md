# Quyết định tôi tự ra trong đêm 2026-08-14 — **cần review**

> Bạn cho phép: *"có 1 số thứ bạn ask mà tôi không trả lời trong khoảng 10p thì bạn được phép làm theo
> khuyến nghị và đề xuất của bạn **nhưng phải lưu lại báo cáo về phần đó** mai tôi review kĩ lại."*
>
> Đây là tệp đó. **Không con số đo lường nào ở đây** — mọi con số nằm trong artefact và trong các tài liệu
> sinh tự động. Tệp này chỉ ghi **lựa chọn** và **lý do**, để bạn lật lại được cái nào cũng dễ.
>
> Xếp theo mức cần bạn xem lại, cao xuống thấp.

---

## 🔴 1. Tôi viết lại §14 của `report/BAO-CAO-PHASE2.md` — mà bạn đang sửa cùng tệp đó

**Việc đã làm.** Thay toàn bộ §14 *(đang là "⏳ CHƯA CÓ")* bằng kết quả error analysis thật.

**Vì sao cần bạn xem.** Trong lúc tôi chạy, `report/BAO-CAO-PHASE2.md` **đã được sửa song song** — §15.9,
§16, §17, §18, §19 và Phụ lục C/D đều đã cập nhật, và §15.9 còn dùng đúng con số CPU-vs-CUDA mà tôi vừa đo
xong vài phút trước. Tôi **không** đụng vào các mục đó; tôi chỉ viết §14 và §16.3.

**Rủi ro.** Nếu bạn cũng đang định viết §14 thì bản của tôi đã đè lên ý định đó. Văn phong tôi cố bám theo
phần bạn đã viết *(văn xuôi, ít ký hiệu, bảng gọn)* nhưng có thể vẫn lệch.

**Lật lại thế nào.** `git show 86ec401 -- report/BAO-CAO-PHASE2.md` rồi lấy lại đoạn cũ. §14 không có gì
khác tham chiếu tới nó ngoài mục lục.

---

## 🔴 2. Tôi commit cả `artefacts/policy_A/` vào git — trong đó `copula.npz` chứa **dữ liệu dẫn xuất**

**Việc đã làm.** Commit toàn bộ bundle, kể cả `copula.npz` chứa `moc_` = **toàn bộ ma trận development sau
tiền xử lý**.

**Vì sao tôi làm.** Repo **đã** theo dõi `features/store/*.parquet` với kích thước lớn hơn thế, nên đây là
lựa chọn **nhất quán** với thông lệ sẵn có, không phải một tiền lệ mới. Và bundle mất khoảng 15 phút GPU để
dựng lại, nên không commit thì "artefact chạy được" chỉ tồn tại trên máy này.

**Vì sao vẫn cần bạn xem.** `moc_` là **biểu diễn dẫn xuất từ dữ liệu huấn luyện**, không phải tham số nhỏ.
Nếu bundle này có ngày được gửi ra ngoài — cho mentor, cho nhóm khác — thì nó phải được đối xử **như dữ
liệu**, không như một file model. Tôi đã ghi cảnh báo đó vào `cau_hinh.json` và §5 của README bundle, nhưng
**quyết định có chia sẻ ra ngoài hay không là của bạn**, không phải của tôi.

**Lật lại thế nào.** `git rm -r --cached artefacts/policy_A` và thêm vào `.gitignore`; `dong_bang_A.py` +
`bundle_hoan_tat.py` dựng lại được đầy đủ.

---

## 🟠 3. Tôi tự nghĩ ra quy tắc RNG cho chế độ vận hành — **P9 không xác nhận nó**

**Việc đã làm.** Chế độ `alerts-moi-ngay` và `ty-le-ngay` đặt `manual_seed` **theo từng ngày**
*(`ordinal(ngày) × 1000 + seed`)* trước khi chấm, để kết quả bất biến với cách chia lô và thứ tự dòng.

**Vì sao.** Không làm thế thì hai chế độ vận hành **không tất định**, mà một hệ thống phát cảnh báo không
tất định thì không dùng được. Cổng G0 đã chứng minh `VAE.diem()` phụ thuộc trạng thái RNG toàn cục.

**Vì sao cần bạn xem.** Đây là một **chuỗi mẫu Monte-Carlo khác** với chuỗi mà P9 đã chấm. Nó tất định, nó
bất biến lô — nhưng nó **chưa từng được xác nhận ngoài mẫu**. Tôi đã ghi rõ điều đó ở ba chỗ *(README bundle
§3–§4, `cau_hinh.json` khoá `rng.van_hanh`, `BAN-GIAO.md` §4.3)*. Công thức seed cụ thể thì **tuỳ ý** — tôi
chọn nó vì nó đơn giản và ổn định, không vì có căn cứ nào.

---

## 🟠 4. Tôi mở rộng cổng `check_doc.py` — một tệp dùng chung

**Việc đã làm.** Nối `report/BAO-CAO-PHASE2.md`, `P9-ERROR-ANALYSIS.md`, `BAN-GIAO.md` vào `CAP`, thêm ba
builder.

**Vì sao.** Báo cáo trình mentor **không** nằm trong cổng — đúng lỗ hổng đã bịt cho `REPORT.md` hồi 06/08,
khi toàn bộ phần bước 6 nằm ngoài cổng **và đã lệch thật**. Lượt chạy đầu sau khi mở rộng bắt được sáu giá
trị lệch, **tất cả là lỗi thật của người viết**.

**Vì sao cần bạn xem.** Tôi lọc ba builder theo **tiền tố nhãn** để mỗi tài liệu chỉ bị canh những đại lượng
nó thực sự chứa. Nếu ép cả ba giống nhau thì sẽ sinh **cảnh báo giả**, và cảnh báo giả làm người ta quen bỏ
qua cổng. Cách lọc này đúng nhưng hơi ngầm — nếu bạn thấy nó dễ vỡ khi thêm đại lượng mới thì nói, tôi đổi
sang khai báo tường minh từng tài liệu.

---

## 🟡 5. Tôi **không** đổi tên thư mục store 26 GB để test bundle tự chứa

**Việc đã làm.** Kế hoạch ghi *"đổi tên thư mục store đi vẫn chạy"*. Tôi thay bằng **monkeypatch**
`store.nap` / `store.nap_khong_nhan` / `store.risk_set` để chúng **ném** nếu bị gọi.

**Vì sao.** Đổi tên một thư mục 26 GB trong một test tự động là rủi ro không cần thiết — test bị ngắt giữa
chừng thì thư mục ở trạng thái sai tên, và mọi thứ khác trong dự án gãy theo.

**Nó có kiểm đúng thứ cần kiểm không?** Có, và chặt hơn: đổi tên chỉ chứng minh *bundle không đọc **đường
dẫn đó***; monkeypatch chứng minh *bundle không gọi **hàm nạp store** nào cả*.

---

## 🟡 6. Tôi hoãn §11b / P10 hoàn toàn

**Việc đã làm.** Không chạy. Ghi trạng thái "hoãn nguyên vẹn" vào `BAN-GIAO.md` §6.1, `PLAN.md`, `CLAUDE.md`
và §14.1 của báo cáo.

**Vì sao.** Kế hoạch ghi *"nếu không đủ → hoãn nguyên vẹn, không làm nửa vời"*, và ưu tiên tuần cuối là
artefact chạy được. Quan trọng hơn: **cột locked test của bảng mẫu số §11b nay vô hiệu** vì test đã mở, nên
P10 chỉ còn chạy được trên development — giá trị của nó thấp hơn hẳn so với lúc đăng ký.

**Cần bạn quyết.** Nếu vẫn còn thời gian trước buổi báo cáo, chạy P10 trên dev có đáng không? Tôi nghiêng
về **không** — nó không kết luận được gì ngoài mẫu, và rủi ro là nó bị đọc như một kết quả xác nhận.

---

## 🟡 7. Ba lựa chọn nhỏ, ghi cho đủ

**Seed chọn ví dụ `20260814`.** Tuỳ ý, nhưng **đăng ký trước** trong docstring của
`models/p9_error_analysis.py` — điểm quan trọng là nó cố định trước khi nhìn kết quả, không phải giá trị của
nó.

**Phiên bản bundle `1.0.0`.** Tuỳ ý.

**Giữ nguyên quy tắc phá hoà `kind="stable"`.** Đây **không** phải lựa chọn tự do: đổi nó sau khi A đã được
chọn sẽ làm chính sách trong bundle **khác** chính sách đã thắng ở P9. CLI đo được số ô đồng điểm ở biên `N`
mỗi lần chạy, và trên locked test con số đó là **một ô** — tức quy tắc này có ảnh hưởng thật, nhưng ở quy mô
nhỏ nhất có thể.

---

## Những gì tôi **không** tự quyết

- Không đụng chính sách A, kể cả quy tắc phá hoà.
- Không mở lại locked test.
- Không sửa `dang_ky_*.json`.
- Không đụng `split_users.csv`, `tien_xu_ly.json`, `feature_manifest.csv`, `phase1-alert-layer/`.
- Không thêm mô hình, không mở E1/E2/E3/Deep SVDD/RRCF.
