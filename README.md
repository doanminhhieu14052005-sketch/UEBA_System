# Phase 2 — Xây dựng hệ thống UEBA

> **🔨 ĐANG LÀM.** Mở 2026-07-30. Giai đoạn trước đã đóng:
> [`../phase1-alert-layer/`](../phase1-alert-layer/README.md)

**Đề bài:** *"Xây dựng hệ thống UEBA kết hợp nhiều thuật toán sao cho tỉ lệ phát hiện tấn công là cao nhất
đồng thời tỉ lệ cảnh báo giả FP là thấp nhất có thể."*

📐 **[docs/PROBLEM-DEFINITION.md](docs/PROBLEM-DEFINITION.md)** — ★ **hợp đồng đo lường (bước 4, đã khoá)**:
risk set · split dev/test đóng băng · ba lớp A/B/C · bốn tầng metric · quy tắc phá hoà · mốc phải vượt.
**Mọi con số báo cáo từ bước 6 phải tuân theo file này.**
📋 **[PLAN.md](PLAN.md)** — đọc trước tiên: đề bài, tiêu chí U1–U5, so sánh dataset, lộ trình 8 bước,
thiết kế, decision log.
📘 **[docs/CERT-R42.md](docs/CERT-R42.md)** — ★ **tham chiếu đầy đủ về dataset**: có gì, schema từng cột,
nhãn hoạt động ra sao, kết quả sàng suy biến, 11 cạm bẫy, mã tái lập. **Đọc §0 (tóm tắt một trang) trước.**
⚠️ **[docs/Weaknesses.md](docs/Weaknesses.md)** — ★ **tám phép kiểm điểm yếu**: rò rỉ persona, hành vi nền
tất định, nhóm đồng cấp mức nào dùng được, cửa hậu nội dung, **sáu thay đổi thiết kế bắt buộc**. Đọc §0
trước khi thiết kế bất cứ đặc trưng nào.
🔧 **[docs/FEATURE-PLAN.md](docs/FEATURE-PLAN.md)** — ★ **thiết kế đặc trưng (bước 5, v7 — ĐÃ XONG)**: 6 nhóm,
**109 cột** đã dựng → **88 cột** vào mô hình, **ba quy tắc R1/R2/R3**, burn-in đánh giá **90** ngày
(**risk set 241.331 ô, mốc 10,56%**), hợp đồng tiền xử lý §12 đã cài, metric mức sự cố, **§13.4 kiểm kê
store**. Đọc §0 + §2 trước khi viết dòng code nào; §14 là nhật ký **6 vòng** phản biện.
🤖 **[docs/MODEL-PLAN.md](docs/MODEL-PLAN.md)** — ★ **tầng mô hình (bước 6, P7 — ĐÃ XONG)**: **8 mô hình /
3 họ** chọn theo lý thuyết, từng thuật toán giải thích riêng, cổng mở rộng 3 trục, **chốt `copula`/`ca_nhan`**,
kế hoạch P8→P11, và **nhật ký 10 điểm đính chính**. Đọc §0 + §3.1 trước — §3.1 là lý do không được báo cáo
`precision@k` một mình.
🔗 **[docs/ENSEMBLE-PLAN.md](docs/ENSEMBLE-PLAN.md)** — ★ **tầng gộp + risk score (bước 7, P8 — ĐANG LÀM)**:
đăng ký đóng băng bằng **chuỗi băm**, **hai khái niệm ngân sách** (xếp hạng offline vs **trần theo ngày**),
backtest **FIT → CALIB → TEST** horizon rời nhau, cổng **hợp lệ & ổn định không nhãn**, hai đầu ra
tức thời / tích luỹ, và **§7 nhật ký 11 điểm đính chính**. Đọc **§2** trước — nhầm hai khái niệm ngân sách
là lỗi đã xảy ra thật.
💬 **[docs/Details.md](docs/Details.md)** — ★ **giải thích "nghĩa là gì, vì sao lại thế"**: nguồn hành vi,
ba kịch bản kể từ dữ liệu thật, nhóm đồng cấp, vì sao phải sàng suy biến và thử ra sao, **từ điển chỉ số**.
Chỗ nào trong tài liệu chưa rõ thì tra file này trước.

## Đang ở đâu

**✅ Bước 1–5 xong.** CERT r4.2 đã tải, chuyển Parquet, EDA, **sàng suy biến 4/4**, **kiểm điểm yếu 8/8**
(2026-07-30), **hợp đồng đo lường khoá** (2026-07-31), **feature store dựng xong** (2026-08-05, P0–P6).

| | |
|---|---|
| Dataset | **32.770.222** sự kiện · 1.000 user · 500 ngày · 5 nguồn hành vi |
| Nhãn mức user | **70** insider (7,0%), 3 kịch bản |
| Nhãn mức ngày ★ | **966** ngày dương · risk set **241.331** ô ngày làm việc (sau burn-in **90**) = **0,4003%** |
| Chấm U1–U5 | **đạt cả 5** |
| Baseline hành vi tốt nhất | precision@70 = **12,9%** (lift 1,8×) → **bài toán còn nguyên** |
| Ngưỡng phải vượt (mức user) | "rời tổ chức" **45,2%** · **rò rỉ persona 75,7%** ← mốc thật |
| Giải sẵn bằng luật chuỗi | **40/70 = 57,1%** (kb1 + kb3) — chỉ khi được đọc kênh nội dung/URL, mà thiết kế đã cấm |
| Trần rò rỉ persona (mức ngày) ★ | **10,56%** *mô tả* · **9,33%** *chọn trên dev* · **13,17%** *phán trên test* |
| Split dev/test | theo **user** 60/40 phân tầng theo kịch bản, đóng băng ở `split_users.csv` |
| Feature store ★ | **109 cột** (24 · 13 · 37 · 19 · 16) → tiền xử lý §12 → **88 cột** vào mô hình |
| Cổng kiểm | **113** pytest xanh · `check_doc.py` **815** giá trị, **0** vấn đề |

**Bước 4 đã khoá** ([`docs/PROBLEM-DEFINITION.md`](docs/PROBLEM-DEFINITION.md)) — split và metric không đổi.
*Ngoại lệ duy nhất:* mốc burn-in đánh giá đổi **60 → 90** ở vòng 6 vì lý do **cấu trúc**
(`so_ngay_neo 60 + max_ngay_xu_huong 30`), kéo theo risk set và ba mốc phải đo lại — `k` **không đổi** và
`split_users.csv` **vẫn đóng băng**. Lý do đầy đủ ở [`FEATURE-PLAN.md`](docs/FEATURE-PLAN.md) §13.4.10.

**Bước 5 xong ở bản v7** ([`docs/FEATURE-PLAN.md`](docs/FEATURE-PLAN.md), 2026-08-05) — 6 vòng phản biện độc
lập, **39 điểm sửa**, xem §14. Ba lỗi 🔴 nặng nhất của hai vòng cuối đều là **lỗi của phép kiểm chứ không
phải của đặc trưng**: một phép kiểm chưa từng chạy, một phép kiểm không chạm artefact thật, một cổng mù với
hướng âm.

**Bước 6 xong** ([`docs/MODEL-PLAN.md`](docs/MODEL-PLAN.md), 2026-08-05) — **8 mô hình / 3 họ** chọn theo lý
thuyết chứ không bê nguyên 4 thuật toán của phase 1. Chốt **`copula` Gauss · nhánh `ca_nhan` · contamination ①**:
`p@581` **24,96%** (2,7× mốc) · onset **21,43%** · incident **42/42** · tập trung **1,25×**.

> ⚠️ **Ba kết quả phải đọc trước khi tin bảng xếp hạng nào.**
> **①** Mô hình đứng đầu `precision@k` (**PCA, 33,91%** — gấp 3,6× mốc) bắt được **0/42** ngày khởi phát.
> Báo cáo `precision@k` một mình sẽ trình ra một mô hình không định vị được ngày tấn công nào.
> **②** **Nhóm 1 (24 cột đếm tuyệt đối) là nhóm gây hại, không phải nhóm 4.** Thêm g1 vào làm `p@k`
> **24,96 → 18,93%** và tập trung theo role **1,25 → 4,98×**; thêm g4 vào thì gần như **không đổi gì**.
> **③** **`TTFA = 0` không phải "cảnh báo sớm"** — đặc trưng gộp theo cả ngày nên điểm của ngày `D` đã dùng
> sự kiện độc hại của chính ngày `D`. Bài toán hiện tại là **xếp ưu tiên cuối ngày**.

**Sáu phép kiểm phản chứng đã chạy, cấu hình chốt không đổ** ([`MODEL-PLAN.md`](docs/MODEL-PLAN.md) §6):
xáo ngày trong user → baseline xáo giải thích được **19,2%**, còn **80,8%** thì không · cảnh báo trước tấn
công tập trung ở **1–14 ngày cuối** (6,373%, từ **15/42** insider), còn từ 15 ngày trở đi **bằng mức nền**
→ phù hợp với **tiền triệu** hơn là persona cố định · user-OOF 5 fold (refit cả tiền xử lý, **phân tầng
fold + hiệu chỉnh phân vị**) → **23,72%** `[22,72–24,61]`, incident **42/42** · rolling-origin → trung vị
**20,63%** · VAE qua **5 seed** → onset **4,29% ± 1,06**, thấp hơn copula **5×**.
Đường cong ngân sách **offline** cho điểm gãy ở **5 cảnh báo/ngày** mức toàn tổ chức (precision 25,37% ·
recall ngày 53,70%) — ⚠️ chưa phải ngưỡng online, xem `MODEL-PLAN.md` §6.5.

**Vòng soát rò rỉ dữ liệu (2026-08-06) — đọc lại code theo từng đường rò rỉ, trước khi mở P8.**

> ✅ **Sạch:** 53 cột store của nhánh `ca_nhan` giao với tập nhãn/metadata là **rỗng** · cửa sổ trượt của
> g3/g5 kết thúc đúng `t−1`, baseline neo che NaN ở burn-in · `TienXuLy.fit` chặn cứng ngoài dev ·
> OOF/rolling refit **cả tiền xử lý** + hiệu chỉnh phân vị theo train của từng fold · cả ba biến thể
> contamination không chạm `y_event`. Thêm **lớp kiểm thứ ba — rò rỉ chéo user**: g3/g5 khai
> `dung_du_lieu_nguoi_khac = không` và **đúng là không đổi** khi xáo hành vi người khác cùng ngày ⇒ với
> `ca_nhan`, **mọi phép tính là trong-một-user**, feature store dù dựng một lần trên toàn kỳ vẫn không đưa
> hành vi user locked test vào đặc trưng user dev.
>
> 🔴 **Một lỗ R3 thật, đã bịt:** `diem_khoi_phat` là transform **duy nhất không có artefact đóng băng** —
> ở P9 nó sẽ ước lượng trung vị **trên locked test**. Nay có `nen_dan_so_tu_dev()` + assert + ghi ra JSON.
>
> 🔴 **`check_doc` xanh 963/963 trong khi báo cáo mentor mang ba số sai** — `REPORT.md` chưa được nối với
> JSON nào của bước 6. Đã nối (**+27** giá trị), thêm cổng cho bảng VAE 5 seed (**+16**) và cho bản
> `iqr_zero` chỉ-dev (**+7**). **963 → 1.034 giá trị, 0 vấn đề · 154 pytest xanh.**
>
> ✅ **"Biến động không tái lập được" đã giải thích xong:** 19,45 / 20,36% là **hai cách dựng ma trận**
> (44 vs 43 cột), không phải một phép chạy hai lần; bản đang dùng tái lập **bit-chính-xác 7/7**. Hạ khỏi
> danh sách chặn P9. ★ Con số mới: **không refit tiền xử lý làm `p@k` phồng 7,60 điểm**.
>
> 🔴 **Nhưng flake `test_p6_tuong_lai[g2]` VẪN CÒN SỐNG** — đính chính chính mình cùng ngày. Tuyên bố
> *"4/4 sạch"* chỉ dựa trên **hai tệp test**; chạy **toàn bộ** thì đỏ **1/3 lần** (xanh 3/3 khi chạy
> riêng). `g2` không nằm trong cấu hình đã chốt nên kết quả không đổi, nhưng nó **vẫn chặn P9**.
>
> 🔴 **"Onset suy giảm theo thời gian" BỊ BÁC BỎ.** `precision_ngay_khoi_phat` tự suy nhãn trên **lát cắt**
> nên sinh nhãn khởi phát **giả** cho insider đã tấn công từ trước mốc — **4/26 · 2/17 · 5/10**, mốc cuối
> **một nửa là giả**. Nhãn toàn cục: **13,64 → 13,33 → 0,00%**, hai mốc đầu bằng nhau; CI95 chồng hoàn toàn;
> ba tập **lồng nhau**; 2/3 ca bắt được ở mốc 1 bị **cắt sang phần train**. ★ Phép kiểm phân tách: cùng 5
> ngày khởi phát muộn → **0/5 ở cả ba mô hình**. Câu đúng là câu khác — *"onset của insider khởi phát
> **muộn** kém hơn"* — và cần mẫu lớn hơn. Đã hạ khỏi ràng buộc chính của P8.

**Bước 7 (P8) — CHƯA XONG** ([`docs/ENSEMBLE-PLAN.md`](docs/ENSEMBLE-PLAN.md)) — đăng ký đã
khoá bằng **chuỗi băm**, `copula + vae` (5 seed, gộp **ĐIỂM**) · gộp **F1** · hai đầu ra
`S_tuc_thoi` / `S_tich_luy` · **trần cứng theo NGÀY** thay vì ngân sách toàn kỳ.

> 🔴 **Ensemble ĐẠT quy tắc đăng ký nhưng KHÔNG chứng minh được là hơn `copula` đơn.** `p@k`
> **25,37 → 25,85%** = **6 cảnh báo trên 1.230**; **paired bootstrap** trên **chênh lệch** cho CI95
> **`[−1,31 … +2,39]`** — **chứa 0**, và **53,0%** lần tái lấy mẫu ủng hộ *(≈ tung đồng xu)*. Ba dòng
> guardrail sát biên, đổi lại **mất 1 ngày khởi phát**.
> ⚠️ CI **biên** rộng ~16 điểm còn CI **chênh lệch** chỉ 3,7 — đọc CI biên sẽ ra kết luận đúng **vì lý do sai**.
>
> ★ **Lợi thế ensemble nằm ở đỉnh xếp hạng, không ở ngân sách vận hành** — tại `k = 581` chênh lệch lớn,
> tại `k = 1.230` (5 alert/ngày) gần như không còn. Đúng lý do `MODEL-PLAN` §6.5 tồn tại.
>
> ✅ **Thứ THẬT SỰ giảm FP là tầng risk score.** Ở **cùng** 1.229 cảnh báo dưới trần 3/ngày:
> chỉ-tức-thời **19,61%** → **R3 gộp 22,62%** = **+3,01 điểm ≈ 37 cảnh báo giả ít hơn**.
> Giá phải trả: onset recall **33 → 29**, `kb1` −4,09 điểm, đổi lấy `kb2` **+7,50**.
> Hàng tích luỹ bắt `kb2` **tốt hơn** hàng tức thời (24,23 vs 20,00%) nhưng chỉ **1/42** onset —
> xác nhận bằng số rằng **hai mục tiêu mâu thuẫn về cấu tạo**, tách hai đầu ra là đúng.
>
> ★ **Backtest ngưỡng online (4 horizon rời nhau, refit đủ 5 seed VAE mỗi lượt):** ngưỡng đóng băng
> **trôi XUỐNG** — `do_troi` **0,98 → 1,09 → 0,71 → 0,39** — và vẫn **burst tới 16 cảnh báo/ngày**.
> **top-N mỗi ngày** cho lift ngang bằng (59–87× vs 64–90×) nhưng tải **≤ 5/ngày**, `do_troi` phẳng
> **0,98–1,19** ⇒ **cơ chế nên dùng**. 🔴 **Cooldown 7 ngày CÓ HẠI**: xoá **15–20 TP** để bỏ **2–5 FP**
> mỗi horizon — insider tấn công nhiều ngày liên tiếp nên cooldown xoá đúng TP lặp.
> ⚠️ Precision thô **không so được** giữa các horizon có nền khác nhau — phải dùng **lift**.

📊 Toàn cảnh cả hai phase + kế hoạch chi tiết bước 4→9: **[`../docs/REPORT.md`](../docs/REPORT.md)**.

## Cấu trúc

```
phase2-ueba/
├── PLAN.md                    ← kế hoạch + 3 lớp đánh giá + decision log
├── README.md                  ← file này
├── docs/
│   ├── CERT-R42.md            ← ★ tham chiếu: "cái gì, bao nhiêu"
│   ├── Weaknesses.md          ← ★ điểm yếu + 6 thay đổi thiết kế bắt buộc
│   ├── PROBLEM-DEFINITION.md  ← ★ hợp đồng đo lường (bước 4) — không đổi về sau
│   ├── FEATURE-PLAN.md        ← ★ thiết kế đặc trưng: 6 nhóm + 3 quy tắc R1/R2/R3
│   ├── MODEL-PLAN.md          ← ★ tầng mô hình: 8 mô hình / 3 họ + cổng P7b + P8→P11
│   └── Details.md             ← ★ giải thích: "nghĩa là gì, vì sao" + từ điển chỉ số
├── dataset_selection/
│   ├── build_parquet.py       ← CSV → Parquet/zstd (~12 phút)
│   ├── verify_parquet.py      ← đối chiếu số dòng với CSV gốc
│   ├── eda_cert_r42.ipynb     ← bước 1–2: mọi số liệu + 6 hình (35 ô, 0 lỗi)
│   ├── weakness_probe.ipynb   ← bước 3: 7 phép kiểm + 6 hình (29 ô, 0 lỗi)
│   ├── probe_release_family.py← bước 3 (W8): đếm insider của cả họ r1→r6.2
│   ├── probe_step4_baseline.py← bước 4: trần rò rỉ persona + độ dài tấn công theo kịch bản
│   ├── probe_feature_design.py← bước 5: bảng độ phân giải + suy giảm novelty + ổn định LDAP
│   ├── probe_problem_def.py   ← bước 4: risk set 3 lớp + ngân sách + phá hoà
│   ├── split_users.csv        ← ★ SPLIT ĐÃ ĐÓNG BĂNG — chỉ đọc, không sinh lại
│   ├── check_doc.py           ← đối chiếu số trong .md với JSON (5 tài liệu, 815 giá trị)
│   ├── cert_r42_summary.json  ← nguồn số liệu cho CERT-R42.md
│   ├── weakness_summary.json  ← nguồn số liệu cho Weaknesses.md
│   ├── step4_baseline.json    ← nguồn số liệu cho mốc bước 4 (dùng trong ../../docs/REPORT.md)
│   ├── feature_design.json    ← nguồn số liệu cho FEATURE-PLAN.md
│   ├── problem_def.json       ← nguồn số liệu cho PROBLEM-DEFINITION.md
│   └── assets/                ← 12 biểu đồ
├── ueba/                      ← ★ thư viện bước 5: panel · split · manifest · metrics ·
│   │                            leakage · preprocess · features/g1..g5
│   ├── config.py              ← MỌI siêu tham số đọc từ JSON, không hardcode
│   ├── panel.py               ← ba mẫu số (464.687 / 330.452 / 241.331) + risk set
│   ├── leakage.py             ← cổng R2 · phép kiểm xáo/cắt thời gian · cổng lối tắt metadata
│   └── preprocess.py          ← hợp đồng §12, fit CHỈ trên dev → features/tien_xu_ly.json
├── features/                  ← (bước 5) feature store per-(user, ngày) — ✅ XONG
│   ├── feature_manifest.csv   ← ★ ALLOWLIST R1: builder chỉ được tạo cột có trong đây
│   ├── store/g1..g5.parquet   ← 109 cột đã dựng
│   ├── build_features.py      ← dựng store, `--group gN` hoặc `--all`
│   ├── audit_r2.py            ← cổng điều tra R2 → audit_r2.json
│   ├── audit_store.py         ← kiểm kê store → store_summary.json
│   ├── feature_summary.py     ← gộp 4 JSON + đồng hạng + cực trị + nhánh onset (§11b)
│   ├── feature_audit.ipynb    ← §13.2 — TRÌNH BÀY, không tính lại gì
│   └── tien_xu_ly.json        ← tham số tiền xử lý đã đóng băng (fit trên dev)
├── tests/                     ← 113 pytest — cổng kiểm của từng phase P0–P6
└── models/                    ← (bước 6–8) — ✅ P7 XONG
    ├── train.py               ← ★ CLI huấn luyện, `--list` xem 8 mô hình
    ├── gate.py                ← ★ CLI cổng P7b: contamination × nhánh × rolling-origin
    ├── report.py              ← gộp kết quả → model_summary.json
    └── ket_qua/               ← một JSON mỗi lượt chạy + so_vong.json (ngân sách R3)
```

Tám mô hình ở `ueba/models/`: **ECOD · HBOS · Copula Gauss · IForest** (họ CDF/cây) · **PCA · VAE** (họ tái
tạo) · **kNN · LOF** (họ khoảng cách). Cài bằng numpy/scipy/sklearn/torch, **không dùng `pyod`**.

Bảng dữ liệu dùng từ bước 5: **`panel_full.parquet`** (464.687 dòng, trong `data/CERT-r4.2/parquet/`) —
**không** dùng `panel.parquet` nữa, xem [`docs/Weaknesses.md`](docs/Weaknesses.md) §3.

Dữ liệu dùng chung tại [`../data/`](../data/) — **không** để trong thư mục này.

## Mang gì sang từ phase 1

| Tài sản | Vai trò ở đây |
|---|---|
| `E:\VIN_SOC\Algorithms\` — IF, LOF, OC-SVM, VAE đã chạy & so sánh | **chính là "kết hợp nhiều thuật toán"** mentor yêu cầu — dùng lại gần như nguyên |
| Hiểu biết tầng alert (dedup, triage, calibration) | tầng **risk scoring** của UEBA — nơi giảm FP |
| **Quy trình sàng suy biến** | công cụ kiểm tra CERT r4.2 **trước khi** đầu tư (bước 2) |
| Bài học *"AUC cao ≠ dùng được"* | định hình metric ngay từ đầu: precision@k, không phải ROC-AUC |

Không mang sang: pipeline parse AIT-ADS (giữ nguyên ở phase 1 làm hồ sơ).

**Vòng phản biện P8 (2026-08-07) — sửa lớp phòng vệ, chưa chạy thêm GPU.**
Một vòng phản biện ngoài phát hiện phép chấm guardrail của ensemble so `F1` **ngoài mẫu** với `copula`
**trong mẫu** — hiệu của **hai giao thức khác nhau**, nên kết luận rút từ nó không dùng được dù ra dương
hay âm. Đã sửa: `oof_ensemble` trả **ba** vector (`copula`/`vae`/`F1`) trên **cùng fold, cùng ô**; bốn
phép phản chứng chuyển sang điểm ngoài mẫu; tải vận hành lấy từ **backtest cuộn** (đọc lại P8a, đối chiếu
5 tham số, **không** trả 50 phút GPU lần thứ hai).

Thêm `NhomDuongOng` để `tho` và `khoi_phat` **dùng chung một lần fit** đúng như đăng ký cam kết (44 chứ
không phải 88), 4 dòng ablation với `eligible_for_promotion: false` **gắn cùng dòng với con số**, và
`tests/test_p8_duong_ong.py` — **9 test đường ống** (điều phối → schema artefact → xuất xứ → hợp đồng nền).

🔴 **Bốn trong mười mục đính chính của vòng này là lỗi của chính lớp phòng vệ**: một `assert` đếm nhầm đại
lượng nên xanh vĩnh viễn · một lá cờ *"chỉ để chẩn đoán"* đặt trong khi không dòng chẩn đoán nào được tính ·
một `assert … or True` · một bản sửa đẻ ra mâu thuẫn mới với đăng ký. Cơ chế an toàn hỏng **nguy hiểm hơn**
không có cơ chế. Khối `tham_do` cũ trong `ensemble.json` do bản code có lỗi sinh ra ⇒ **đã cách ly**, phải
chạy lại. **192** pytest · `check_doc` **1.089/1.089**. Chi tiết: `docs/ENSEMBLE-PLAN.md` §7 mục 12–21.

**P8 GĐ3 + GĐ4 (2026-08-11) — hai phép đo, hai phát hiện, và ba lỗi của lớp phòng vệ.**

**GĐ3** *(phản chứng ngoài mẫu, 5 fold user-OOF)*: ensemble **tổng quát** — khoảng cách
in-sample ↔ OOF chỉ **+0,98** điểm — nhưng **không mua được gì** (`F1` hơn `copula` **+0,16**
điểm, onset 9/42 = 9/42) và **trượt 2/7 guardrail** về tập trung cảnh báo (lift `role`
**4,88×**, trần 2,00). Nguồn là `VAE`. ⇒ Nhánh `copula + vae + X` **chết** theo một quy tắc
đăng ký **trước** khi thấy số.

**GĐ4** *(sàng không nhãn)*: 27/56 qua cổng ①; `X1 = hbos/rank/day_du/khoi_phat/c1`,
`X2 = knn/rank/day_du/khoi_phat/c1`. 🔴 Nhưng **hạt giống — chính là cấu hình sản xuất chốt ở
bước 6 — TRƯỢT cổng**: `top5` **0,2800** > trần **0,25**. Ngưỡng đã kiểm là không sai hiệu
chuẩn (30/48 qua, trung vị 0,2055, hạt giống xếp 34/48). Mẫu hình: `khoi_phat` qua **24/24**,
`tho` **6/24** — `diem_khoi_phat` phân tán cảnh báo theo **cấu tạo**.

★ **Tập trung cảnh báo nay đã ba lần hạ một cấu hình, ở ba giao thức độc lập** — OOF có nhãn ·
cùng-cột-khác-mô-hình · và cổng **không nhãn**. Không chỉ số nào khác trong dự án có thành tích đó.

🔴 **Ba lỗi của lớp phòng vệ, đều tự gây:** `kiem_chia_se` `assert` một tỉ lệ vốn sai khi cổng
thoát sớm và **huỷ mất 35 phút GPU** vì `_ghi()` nằm sau nó · `lof` ném lỗi làm **sập lượt chạy**
ở ứng viên thứ ba · `--phep tham_do` nạp thiếu ba nhóm đặc trưng. Quy tắc mới: **ghi trước, kiểm
sau**, và **một phép kiểm không được phá huỷ kết quả mà nó đang kiểm**.

⚠️ **Vấn đề mở chặn P9:** cổng ① **chưa tái lập được giữa hai tiến trình** — hai lượt khác nhau
2/56 trong khi `tai_lap` (chỉ kiểm trong cùng tiến trình) xanh cả hai.

**200** pytest · `check_doc` **1.205/1.205** · đăng ký `p8c` + `p8d` nối vào chuỗi băm (6 mắt).
Chi tiết: `ENSEMBLE-PLAN.md` §6.10/§6.12 + §7 mục 12–32 · `MODEL-PLAN.md` §6.11/§6.12 ·
`FEATURE-PLAN.md` §13.6.

**P8 GĐ5 (2026-08-11) — BƯỚC 7 ĐÓNG với kết luận âm, theo đúng quy tắc đăng ký trước.**

`copula + X1` (`X1 = hbos/rank/day_du/khoi_phat/c1`, chọn **không nhìn nhãn** ở GĐ4) chấm bằng
**OOF 5 fold**, nền `copula_OOF`: **trượt 5/7 guardrail**, `p@k` **10,65%** so với `copula`
**24,72%**. Paired bootstrap **−14,065** điểm, CI95 **[−19,107 … −8,156]** — **trọn dưới 0**.
Khác hẳn kết quả GĐ3: đó là *"không có bằng chứng cải thiện"*, đây là **bằng chứng mạnh về
một sự suy giảm**. ⇒ `neu_khong_vuot`: **giữ `copula` đơn + top-N/ngày, sang P9.**

🔴 **Bài học lớn nhất của bước 7 — không thể sàng CHẤT LƯỢNG khi không có nhãn.** §7 mục 1
*(viết 2026-08-06)* đã cảnh báo đúng nguy cơ này và dẫn đúng `hbos` làm ví dụ; bản sửa là thêm
**cổng ①**; rồi GĐ4 chạy cổng ① và **chọn đúng `hbos`**. Cổng ① chặn được mô hình **suy biến /
bất ổn**, nhưng đo **yếu** thì cần **nhãn** — mà GĐ4 theo thiết kế không được nhìn. *"Khác
`copula` nhất"* và *"tệ nhất"* thường **cùng một hướng**. `X1` qua cổng với `ρ` **0,9859**:
**rất ổn định, và ổn định ở chỗ sai**.

~~★ Ablation (OOF, không được thăng cấp): trục **`rank`** là thứ duy nhất mua được gì — **+0,73**
điểm.~~ 🔴 **Đã bị bác ngày 2026-08-12** — xem mục nhật ký dưới và `ENSEMBLE-PLAN.md` §7 mục 39.

**200** pytest · `check_doc` **1.241/1.241** · sáu phép của P8 đã chạy đủ.
Chi tiết: `ENSEMBLE-PLAN.md` §6.13 + §7 mục 33.

---

**Chẩn đoán "đầu bảng" (2026-08-12) — một phản biện đúng hướng nhưng sai đối tượng.**

Câu hỏi từ user: *"trong SOC thực tế analyst luôn ưu tiên đầu bảng, mà ensemble xếp hạng tốt hơn
ở đầu bảng, vậy vẫn chọn được"* — dựa trên `+5,85` điểm ở `k`=581. Kiểm bằng cách quét **9 mốc
`k`** với paired bootstrap theo user *(`docs/DINH-BANG-VA-GOP.md`, sinh tự động)*:

- Chênh `F1 − copula` **đổi dấu 5 lần**, chỉ có bằng chứng ở **1/9** mốc, và ở `k`=25 ensemble
  **thua 16,00 điểm** ⇒ `+5,85` là **một điểm trên đường dao động**, không phải một lợi thế.
- ⚠️ Nhưng trực giác chỉ đúng **đối tượng khác**: `vae` **một mình** hơn `copula` ở **5/9** mốc,
  **không đổi dấu lần nào**. Nó vẫn trượt **3/7** rào — tệ hơn cả ensemble (2/7).
- ★ **Cơ chế**: `F1` = **`mean_percentile`** — trung bình **CỘNG**, không phải điều hoà, và
  **không** phải cổng AND *(cách gọi sai của bản trước, `ENSEMBLE-PLAN` §7 mục 35)*. Nó **pha
  loãng tín hiệu đơn phương của CẢ HAI phía**: ở `k`=1.230 giữ **51/93** ô dương riêng của
  `copula` và **40/130** riêng của `vae` ⇒ net so với `copula` chỉ **+2** TP.
- 🔴 **Nhóm thứ tư**: một ô không thuộc top-`k` của mô hình nào vẫn có thể được ensemble nâng
  vào. `mean` tiêu **39** suất ở đó *(precision 10,3%)*, `min` tiêu **113** suất *(7,1% — dưới
  nền `copula`)*, `max` tiêu **0**. Bảng chỉ đếm TP không thấy chi phí này.
- 🔴 **Phát hiện mới**: `vae`/`F1` dồn vào **`ITAdmin`** *(lift 6,52× ở `k`=100)*, `copula` dồn
  vào `ProductionLineWorker` với lift ≈**1,05×** *(bằng tỉ trọng dân số)*. Ghép với điều 2 —
  đó là **đoán persona**.
- 🔴 `lift_role` đọc ở **một** `k` là không đủ: ở `k`=581 cả ba mô hình cùng cho 1,19×.
- 🔴 **Tầng rủi ro P8d đo trên ensemble F1 — cấu hình đã bị GĐ5 loại.** Phải đo lại trên
  `copula` đơn; điểm đã cache nên rẻ. **Chưa làm.**

Hướng nghiên cứu mở ra: **hai hàng đợi** *(`copula` gánh onset, `vae` gánh độ phủ)* thay vì gộp
điểm — dùng lại `hang_doi_theo_ngay`. **Chưa đăng ký, chưa chạy.**

---

**Trục `goc | rank` (2026-08-12) — một đường bị đọc sai, và một ô trống nằm đúng chỗ.**

Câu hỏi từ user: *"ensemble đang dùng ma trận gốc, vậy trục `rank` cũng là một hướng, đừng lãng
phí"*. Đo, **không nhãn**, trên đúng lát cắt GĐ4 *(`models/truc_rank.py` → `truc_rank.json`)*:

🔴 **`copula/rank` ≡ `copula/goc` — trục này chưa bao giờ mua được gì cho `copula`.** Spearman
**0,9946–0,9991** trên cả 4 tổ hợp, trùng top-`k` **97,8% – 100,0%**. Lý do là **cấu tạo**: copula
Gauss = `Φ⁻¹` của **thứ hạng biên** + Mahalanobis, nên `rank(rank(x)) = rank(x)`. ⇒ Dòng ablation
`→ rank` **`+0,73`** điểm ở `k`=1.230 (**≈9 ô**) đo một **quy ước phá hoà**. Bảng ablation
**không còn dòng nào dương**. Bốn tài liệu đã khẳng định ngược lại — đã sửa cả bốn.

★ **Nhưng ô trống của bảng rơi đúng vào `vae`.** `co_ban.MaTranThuHang` sinh ra vì 59 cột `rz_*`
chiếm **98,4%** phương sai, và docstring của nó liệt kê rõ *"và cả VAE nếu dùng loss MSE trần"* —
tức `vae` **là** mô hình phép đổi này được thiết kế để cứu. Mà GĐ4 đo trục `goc|rank` trên **7 mô
hình không có `vae`** (`vae_mien_cong_1`). Đo bù, 5 seed, không nhãn:

| | Spearman goc↔rank | trùng top-`k` | `top5` | cổng ≤ 0,25 |
|---|---:|---:|---:|:---|
| `copula/ca_nhan/tho` | 0,998909 | 272/275 | 0,2800 → 0,2764 | trượt → trượt |
| **`vae/ca_nhan/tho`** | **0,911036** | **153/275** | **0,2691 → 0,1964** | **trượt → đạt** |
| `vae/ca_nhan/khoi_phat` | 0,671128 | 157/275 | 0,1782 → 0,1164 | đạt → đạt |

`rank` biến `vae` thành **một mô hình khác thật** — chỉ **55,6%** đầu bảng trùng nhau — và đưa nó
**qua** cổng dồn cảnh báo. 🟡 Phép sàng 1 seed trước đó cho `0,2800 → 0,1418` *(−49%)*; bản 5 seed
chỉ **−27%**: gộp seed tự nó đã phân tán bớt, **không trích số của phép sàng**.

⚠️ Chưa chứng minh gì về `p@k`/`onset` — cả hai cần nhãn. `lift_role` *(rào `vae` trượt nặng nhất,
**5,55×**)* **không đo được** ở tiến trình không nhãn: nó cần `panel.role_tinh()`. Và `rank` **sẽ
không** sửa `onset` 5/42 của `vae` — đó là tính chất **thời điểm**, không phải **thang đo**.

🔴 **`CHINH["ma_tran"] = "nghiem_ngat"` là tham số đăng ký không ai đọc** — và không phải giá trị
của trục `goc|rank`. Cấu hình sản xuất chạy ma trận **gốc** vì không có gì bắt nó chạy khác.

**201** pytest · `check_doc` **1.257/1.257** *(nối `dinh_bang.json` + `truc_rank.json` vào cổng)*.
Chi tiết: `ENSEMBLE-PLAN.md` §7 mục **34–40** · `docs/DINH-BANG-VA-GOP.md`.

---

🔨 **P8-v2 (mở 2026-08-12) — ĐANG CHẠY. Kết quả nằm RIÊNG ở [`docs/P8-V2.md`](docs/P8-V2.md)**,
sinh tự động, không con số nào gõ tay. Hồ sơ bước 7 **đã đóng** vẫn ở `ENSEMBLE-PLAN.md` +
`KET-QUA-GD4-GD5.md`; tệp mới **chỉ** chứa việc mở lại.

⚠️ **`dang_ky_p8e.json` chưa ghi** ⇒ chưa ứng viên nào đủ tư cách thăng cấp, và **mọi số trong
đó đã bị nhìn** nên phải được khai khi đăng ký. Tóm tắt trạng thái:

- ✅ **Tầng 0** — bốn khuyết tật đã sửa. 🔴 Trong đó `+3,01` điểm của tầng risk score **đổi dấu**
  trên cấu hình thực sự giữ lại *(`ENSEMBLE-PLAN` §7 mục 41)*.
- ✅ **Tầng 1.2** — `max_percentile` **sống** dưới chính sách vận hành *(top-N/ngày)*: `+4,31`
  điểm, CI95 loại 0. 🔴 Nhưng **0 insider mới, 0 incident mới**, và **100%** phần tăng là
  **thêm ngày** của incident `copula` đã bắt — 83/86 là **kb2**. TTFA không cải thiện.
- ✅ **Backtest cuốn 4 chân trời** *(ngưỡng khớp trên CALIB rồi **đóng băng**, TEST **không
  chồng lấn** — giao thức mạnh hơn OOF-theo-user)*: `max` hơn `copula` ở **3/3** chân trời đo
  được, cả precision *(36,67/47,92/43,00% so với 33,33/39,58/34,00%)* lẫn số ô dương
  *(33/46/43 so với 30/38/34)*. 🔴 Nhưng **không cứu** cơ chế ngưỡng — `A_nguong_gia_tri` trôi
  ở **cả hai**; top-N/ngày vẫn là cơ chế duy nhất giữ được tải.
  ⚠️ Hai điều backtest **không** nói được: `do_troi` của top-N/ngày **giống hệt nhau theo cấu
  tạo** *(nó đo chính sách, không đo mô hình)*; và `n_bat` đếm **ô dương** chứ không đếm
  incident — số ngày khởi phát mỗi cửa sổ TEST chỉ **5·10·1·1**, quá nhỏ để đo.
  🔴 Nền so sánh ban đầu là **ensemble F1 — cấu hình đã loại**; đã chạy thêm nền `copula` đơn
  *(`--backtest-copula`)*, vì so với cấu hình không còn tồn tại là lặp lại đúng khuyết tật Tầng 0.
**Phạm vi chốt 2026-08-13 — P8-v2 KHÔNG phình thêm:**

- **Hợp đồng đo lường hai tầng.** `k` toàn cục = **benchmark xếp hạng lịch sử**, giữ nguyên 7 rào
  cũ và **chỉ có hiệu lực ở đó**. **top-N/ngày = hợp đồng vận hành chính**, căn cứ chọn chính
  sách mang sang P9. Backtest cuốn chỉ là **phép kiểm độ bền**, không phải hợp đồng thứ ba.
  Kết quả `k` toàn cục cũ **không xoá, không sửa**.
- 🔴 **Hai đại lượng `onset` được đổi tên dứt khoát**: `onset_head_precision_at_42` *(9/42, toàn
  cục)* và `onset_operational_recall` *(35/42, top-N/ngày)*. **Không dùng chữ `onset` trần** nữa.
- **Hợp đồng vận hành chỉ có 5 mục**, không phải bộ 7 rào thứ hai: primary precision > `copula` ·
  incident recall không suy giảm quá biên · `onset_operational_recall` không suy giảm quá biên ·
  macro + kb1/kb2/kb3 **báo cáo bắt buộc** · `top5` và `persona_excess` là **chỉ số an toàn**,
  chưa đặt ngưỡng tuyệt đối mới.
- **Phạm vi: đúng HAI cấu hình** — **A** `max(copula_goc, vae_goc)` *(đã đo)* và **B**
  `max(copula_goc, vae_rank)` *(chưa chạy)*. Một **ablation một biến**: chỉ đổi ma trận đầu vào
  của VAE. **Không** mở E1/E2/E3/Deep SVDD/RRCF.
- **Khuyến nghị hiện tại**: baseline an toàn `copula` + top-N/ngày · **bỏ** tầng risk score cũ ·
  `max` mới là **ứng viên trên development**, chưa phải khuyến nghị sản xuất.
- **P9 = amendment có kiểm soát cho bước 4**: giữ nguyên split và benchmark `k`=385, **bổ sung**
  top-N/ngày làm hợp đồng vận hành trước khi mở test. Không mở lại đặc trưng, họ mô hình, dữ liệu.
- ✅ **`dang_ky_p8e.json` ĐÃ GHI** — hash `7b792c9a4dfe`, **mắt thứ 7** của chuỗi băm, chuỗi
  nguyên vẹn. Biên: incident **0** *(không được mất incident nào)* · `onset_operational_recall`
  **−1** *(≥ 34/42)*. Luật chốt **TRƯỚC** khi B chạy.
- 🔴 **KẾT QUẢ: A thắng, B bị loại** *(OOF 5 fold, top-3/ngày)*:

  | chính sách | precision | `onset_op` | incident | macro | `top5` |
  |---|---:|---:|---:|---:|---:|
  | `copula` *(nền)* | 18,88% | 35/42 | **42/42** | 63,08% | 12,21% |
  | **A** `max(copula, vae_goc)` | **23,19%** | 35/42 | **42/42** | 64,38% | 13,26% |
  | **B** `max(copula, vae_rank)` | 17,41% | 34/42 | 41/42 | 58,59% | 13,43% |

  B trượt **2/3** cổng: precision **dưới nền**, và incident **41/42** *(biên = 0)*. Paired
  bootstrap B **−1,46** CI95 [−2,28, +1,38]; `vae_rank` đơn **−5,13** CI95 **[−7,16, −1,14]**
  — **trọn dưới 0**, bằng chứng **suy giảm**.
- 🔴 🔴 **Tín hiệu không nhãn đã đánh lừa, và theo hướng ngược hẳn.** `truc_rank` đo `vae_rank`
  **giảm** dồn cảnh báo *(top5 0,2691 → 0,1964, trượt → đạt)*; dưới nhãn nó là **18,63%**,
  **cao hơn** `vae_goc` **14,97%**. Sàng không nhãn chạy trên lát probe GĐ4; đây là OOF-theo-user
  dưới top-N/ngày — **không suy được từ cái nọ sang cái kia**. Lần thứ **ba** *(`ENSEMBLE-PLAN`
  §7 mục **43**)*.
- ★ **Ba lần độc lập mở rộng họ mô hình, ba lần âm**: GĐ5 `copula+hbos` −14,065 · GĐ3
  `copula+vae` trung bình cộng +0,16 CI chứa 0 · P8-v2 B `copula+vae_rank` −1,46 trượt 2/3 cổng.
  ⇒ Thứ duy nhất mua được gì là một **phép gộp** (`max`), **không** phải một mô hình mới.
- ✅ **Bootstrap 10.000 lượt (sau đăng ký) — kết luận KHÔNG đổi.** Điểm ước lượng giống hệt
  1.000 lượt, CI **rộng ra** ở cả ba đối tượng *(1.000 lượt hơi lạc quan về độ chặt, không sai
  về hướng)*:

  | | chênh vs `copula` | CI95 | `p` hai phía | Holm |
  |---|---:|:---|---:|:--|
  | **A** `max(copula, vae_goc)` | **+4,31** | [+1,88, +6,03] | **0,0000** | ✅ **bác bỏ H₀** *(< 0,0250)* |
  | **B** `max(copula, vae_rank)` | −1,46 | [−2,36, +1,46] | 0,6248 | ❌ không |
  | `vae_goc` đơn *(chẩn đoán)* | +2,69 | [+0,41, +5,38] | 0,0196 | ngoài họ |
  | `vae_rank` đơn *(chẩn đoán)* | **−5,13** | **[−7,41, −1,38]** | 0,0052 | ngoài họ |

  **A vượt cả sau hiệu chỉnh bội**, không phải kết quả biên. `p` của **B** là **0,6248** — nằm
  **giữa phân phối null**, không phải *"suýt đạt"*.
- ★ **Thu hẹp được một thứ chặn P9.** Vector `copula` của lát **A** và lát **B** sinh ở **hai
  tiến trình khác nhau**, cách nhau nhiều giờ → **trùng khớp bit-chính-xác**, **0/144.416** ô
  lệch, Spearman **1,000000000**. ⇒ Đường ống `store → TienXuLy → copula → chia fold → hiệu
  chỉnh phân vị` **tái lập được giữa các tiến trình**; chỗ không tái lập của cổng ① *(§7 mục 32)*
  khu trú ở `NhomDuongOng` hoặc `iforest`, **không** ở đường ống chung.
- ✅ **P8-v2 ĐÓNG với A.** Hai thứ từng gọi là "chặn P9" được **giải toả tường minh** —
  cổng ① không nằm trên đường đi của A; `g2` quarantine bằng **kiểm chứng** *(3 test dương)*.

---

## 🏁 P9 — LOCKED TEST ĐÃ MỞ, ĐÚNG MỘT LẦN *(2026-08-14)*

> Kết quả đầy đủ: **[`docs/P9.md`](docs/P9.md)** — sinh tự động, không con số nào gõ tay.
> Đăng ký `dang_ky_p9.json` hash `df85715e80a9`, **mắt thứ 8** của chuỗi băm, ghi **trước**
> khi nhãn test được mở. Marker `p9_da_mo.json` = `completed`.

**Chính sách xác nhận: `A = max_percentile(copula_goc, vae_goc)` → top-2/ngày.**

| locked test *(96.915 ô · 395 user · 385 ô dương · 28 insider)* | precision | `onset_op` | incident | macro | `top5` |
|---|---:|---:|---:|---:|---:|
| `copula` *(nền)* | 17,20% | **22/28** | **28/28** | 53,18% | 19,39% |
| `vae` | 20,49% | 13/28 | 26/28 | 48,43% | 23,54% |
| **A** `max_percentile` | **20,85%** | 21/28 | **28/28** | **57,76%** | 19,27% |

**Paired bootstrap 10.000 lượt theo user** *(chính sách áp lại trong từng lượt)*:
**A − `copula` = +3,66 điểm**, CI95 **[+1,73, +5,60]**, `p` **0,0002** — **CI loại 0**.

> ### ✅ Stop rule `chenh_duong_va_CI_loai_0` → **XÁC NHẬN NGOÀI MẪU. Giao A.**
> Kết luận rơi thẳng vào **một trong ba nhánh đã khai trước**, không diễn giải sau khi thấy số.

**Dev → test giữ được bao nhiêu:** chênh `A − copula` **+4,31 → +3,66** *(−0,65 điểm)*;
`incident` **42/42 → 28/28**; `macro` A **64,38% → 57,76%**. Mức tuyệt đối rơi ở cả hai
*(ngân sách test chặt hơn: top-2 thay vì top-3)* nhưng **chênh giữ được phần lớn**.

★ **Kiểm tái lập trước khi mở**: `copula`, `vae` và `max_percentile` đều **bit-exact** qua
**hai tiến trình sạch** — `0/144.416` ô lệch, `0/410` ngày khác, Spearman `1,000000000`.
Đây là lần đầu **VAE trên GPU** được chứng minh tất định, không chỉ `copula`.

🔴 **Locked test đã dùng.** Không còn tập độc lập nào trong r4.2. Xác nhận tiếp theo phải
đến từ **dữ liệu mới** — P11 với r5.2.

⚠️ **Bốn caveat bắt buộc** *(`P9.md` §7)*: `28/28` incident **đã bão hoà**, không phân biệt
được mô hình · con số có thể được **làm dễ** bởi cấu trúc r4.2 · A chỉ được trình bày là
**cải thiện xếp hạng ngày độc hại**, không phải phát hiện thêm/sớm hơn · luôn kèm bảng
kb1/kb2/kb3.

**213 pytest + 1 xpassed** · `check_doc` **1.266/1.266** *(số tại thời điểm đóng P9; xem mục đóng gói bên dưới cho trạng thái hiện tại)*.
  Hướng sau đó: **P10 nhánh onset-only §11b** *(trục phát hiện sớm chưa từng nhúc nhích)* và
  **P11 r5.2** *(kiểm `42/42` có sống ngoài r4.2 không)*. Chi tiết: `docs/P8-V2.md` §11.

---

## 📦 Đóng gói policy A — artefact chạy được *(2026-08-14)*

> Bàn giao đầy đủ: **[`docs/BAN-GIAO.md`](docs/BAN-GIAO.md)** · giải thích kết quả:
> **[`docs/P9-ERROR-ANALYSIS.md`](docs/P9-ERROR-ANALYSIS.md)** — cả hai **sinh tự động**.

### 🔴 Cổng G0 — `VAE.diem()` KHÔNG tất định, và nó suýt làm hỏng cả gói

`diem` rút `randn_like` **L=16 lần mỗi dòng** từ RNG **toàn cục**, mà `manual_seed` **chỉ**
gọi trong `fit`. ⇒ Nạp `state_dict` rồi chấm cho điểm **khác**.

| phép | bit-exact | `max│Δ│` | chồng lấn alert |
|---|:---:|---:|---:|
| gọi `diem()` hai lần liên tiếp | ❌ | 52,2874 | 98,70% |
| đảo thứ tự dòng | ❌ | 58,6882 | 99,10% |
| đổi cỡ lô | ❌ | 62,3118 | 98,78% |
| **khôi phục trạng thái RNG** | ✅ | 0,0000 | 100,00% |

★ **P9 vẫn đúng** — mỗi tiến trình chạy **lại toàn bộ chuỗi** *(seed → fit → chấm đúng thứ
tự)* nên trạng thái RNG lúc chấm giống hệt. Nó chưa bao giờ chứng minh *"nạp model đã lưu
rồi chấm"*. ⇒ Bundle phải lưu **`rng_state.npz`**, không chỉ `state_dict`.

⚠️ Điểm **thô** lệch tới `52,29` nhưng danh sách alert chỉ đổi
`1,30%` — điểm đi qua phân vị rồi mới tới top-N/ngày, nên nhiễu Monte-Carlo
phần lớn bị nuốt. **Con số vận hành là cái sau, không phải cái trước.**

### `artefacts/policy_A/` — gọi đúng tên nó là gì

Các object model của lần chạy P9 **không được lưu** và **không lấy lại được** *(dự án chưa
từng có `torch.save`)*. Nên đây **không phải** *"model gốc của P9"*, mà là:

> **bản tái dựng từ công thức đã đăng ký, đã chứng minh cho điểm BIT-EXACT với
> `p9__test.npz`.**

🔴 **Nghiệm thu ĐẠT**: `copula`, `vae`, `max_percentile` đều bit-exact — **0/96.915** ô lệch,
md5 khớp cả ba, **820/820** alert giống hệt.

### CLI `models/cham_alert.py` — ba chế độ ngân sách, **không có mặc định**

| chế độ | alert | P9 xác nhận? |
|---|---:|:---:|
| `locked-replay` *(N từ bundle + assert `hash_hang`)* | **820** — đúng số của P9 | ✅ |
| `--alerts-moi-ngay 3` | 1.229 | ❌ |
| `ty-le-ngay` *(bất biến lô)* | 923 | ❌ |

Không chọn chế độ ⇒ **báo lỗi**. Lý do: `N` suy từ trung bình ô/ngày **đổi theo cách chia
lô** *(cả lô → `N`=2, một ngày riêng → `N`=3)*, và một mặc định ngầm sẽ khoá lỗi đó lại.
Cổng an toàn **TỪ CHỐI** chứ không `drop`: cột nhãn · thiếu/thừa cột · trùng `(user, day)` ·
NaN/Inf sau tiền xử lý.

🔴 **CPU không tái dựng được P9** — `randn_like` trên CUDA dùng RNG của CUDA. Đo thật:
**923** so với **923** alert, chồng lấn **99,24%** *(7 ô mỗi phía)*.
Ghi thẳng vào README của bundle thay vì hứa *"chạy được trên mọi thiết bị"*.

### Error analysis — A mua được gì, đổi lấy gì *(development)*

Trong **cùng** ngân sách 1.229 alert: TP **232 → 285** *(thêm 86, mất 33)*;
FP bỏ 246, thêm mới 193. Mỗi TP thêm là **một FP bị đẩy ra**.

| làn | alert | TP | precision |
|---|---:|---:|---:|
| chỉ `copula` chọn | 284 | 45 | 15,85% |
| chỉ `vae` chọn | 279 | 86 | **30,82%** |
| cả hai cùng chọn | 666 | 154 | 23,12% |
| 🔴 **không bên nào chọn** | **0** | 0 | — |

★ **Làn thứ tư bằng 0 theo cấu tạo** — `max(a,b)` luôn bằng `a` hoặc `b` nên không nâng được
ô ngoài top-`k` của cả hai. Khác hẳn `mean`/`min` ở P8 *(tiêu 39 và 113 suất ở precision
10,3% và 7,1%, dưới cả nền)*. ⚠️ Nhưng **chỉ tính rỗng mới là theo cấu tạo** — rằng nó
làm `max` **tốt hơn** thì không suy ra được từ đây, vì việc `mean`/`min` tiêu suất ở
precision dưới nền là **sự thật thực nghiệm trên dữ liệu này**. `max` **giữ lại tín hiệu
mạnh của từng model thay vì pha loãng nó**; việc nó tốt hơn được xác nhận bằng **P9**.

★ **TP thêm nghiêng về NỬA ĐẦU chiến dịch** *(47 / 32 / 7 theo ba phần, trung vị 0,32)* —
nhưng ⚠️ **vẫn không phải phát hiện sớm hơn**: `onset` đo **ngày khởi phát** và ở đó A không
hơn. Nó làm **dày** hồ sơ của chiến dịch đã bị bắt.

★ **Ô `onset` bị mất, giải thích được chính xác**: `KRL0501` ngày 2010-11-22 — VAE chấm **thấp
hơn** `copula` nên `max` không nâng được, và ô bị đẩy xuống **hạng 4 khi `N` = 3** bởi ô
khác **cùng ngày** được nâng nhiều hơn. Ngân sách cố định: nâng ai đó là đẩy ai đó xuống.

🔴 **Cảnh báo an toàn phải theo dõi**: FP A **thêm mới** dồn vào `ITAdmin` — **63/193 =
32,64%**, so với chỉ 14,23% trong nhóm FP bị loại. Đúng `role` đã bị gắn cờ cho
`vae` từ trước. Nó **không** làm A trượt hợp đồng vận hành, nhưng là lý do cụ thể để **không
nới `N`** mà không đo lại.

### Cổng

**229 pytest + 1 xpassed** *(230 test, gồm 16 test riêng cho artefact)* ·
`check_doc` **1.336/1.336, 0 vấn đề**.

⚠️ Cổng tài liệu đã **mở rộng**: `report/BAO-CAO-PHASE2.md` trước đó **nằm ngoài** cổng —
đúng lỗ hổng đã bịt cho `REPORT.md` hồi 06/08. Lượt chạy đầu sau khi mở rộng bắt được **6
giá trị lệch**, tất cả là lỗi thật của người viết.

### Còn lại

**P10** nhánh onset-only §11b — **hoãn nguyên vẹn**, không bị thay thế bởi error analysis.
⚠️ Cột locked test của bảng mẫu số §11b nay **vô hiệu**; P10 chỉ còn chạy được trên
development. **P11 r5.2** — chưa tải dữ liệu thô, và **58 GB có thể không đủ** *(r4.2 đã
chiếm 26 GB, r5.2 có 2.000 user)*.

---

## 🎬 Tầng demo — bằng chứng thực thi *(2026-08-14)*

> Hướng dẫn thao tác: **[`docs/DEMO.md`](docs/DEMO.md)** — sinh tự động, chỉ chứa lệnh và
> điểm cần nói. **Không** lặp lại nội dung nghiên cứu của báo cáo.

Demo chứng minh đúng một điều: policy cuối **không phải một con số trong slide** — nó là
một thư mục chạy được, tự chứng minh được nó đúng là policy đã xác nhận, và **giải thích
được** vì sao một cảnh báo cụ thể được phát ra.

### Bốn lệnh, 20,8 giây máy *(đo thật, trung vị 3 lượt)*

| lệnh | đo được | chứng minh |
|---|---:|---|
| `nghiem_thu_A.py` | 7,6s | bundle **đúng là** policy đã xác nhận |
| `cham_alert.py --che-do locked-replay` | 7,2s | chấm lại ra **820** cảnh báo |
| `demo_chon_ca.py` | 6,0s | bảng một ngày cụ thể |
| `demo_trace.py --tu-demo-ca` | 9,6s | lần vết một ô qua **sáu tầng** |

Không lệnh nào phải huấn luyện lại ⇒ demo chạy trực tiếp được. 🔴 Nhưng `locked-replay`
**bắt buộc CUDA** — trên CPU nó vẫn in ra đúng số cảnh báo nhưng **tập ô khác**
*(chồng lấn 99,24%)*. Đúng con số, sai tuyên bố.

### Ngày demo: 2010-07-15 — chọn theo quy tắc đã đăng ký, không bằng mắt

![cơ chế top-N mỗi ngày](demo/assets/hinh2_top_n_ngay.png)

**393** ô được chấm, ngân sách **top-2**, và **5** ô là ngày tấn công thật.
Hạng 1 do `copula` quyết định, hạng 2 do `vae` — **hai model đều đóng góp**, thấy được
trong một ngày. Hạng 3 là một ngày tấn công **thật** và nó **bị cắt**, chênh
0,000143: không phải model sai, là **hết suất**.

★ **Và ngày này không phải ngày A thắng đẹp.** Cả `copula` đơn lẫn A đều dùng 2 suất để chọn 2 true positive — ngày đó có **5** ô
dương nên không policy nào bắt hết. Thứ A đổi là **thứ hạng** của 5 ô dương:
**1→1** · **6→2** · **2→3** · **28→8** · **46→11**.
Đúng caveat bắt buộc số 3 — *A cải thiện xếp hạng, không phải phát hiện* — nhưng mentor
**nhìn thấy** thay vì nghe nói.

### `demo_trace.py` — sáu tầng, và hai lỗi thật bắt được khi dựng

Hành vi **đã tổng hợp** trong ngày → feature theo họ → điểm từng model → vị trí trong ngày
→ **đóng góp vào điểm bất thường** → *cuối cùng mới đến* nhãn. Thứ tự **cưỡng chế bằng cấu
trúc**: hàm chấm không nhận `y_event`, có test dùng `ast` kiểm trên cây cú pháp.

🔴 **Tên cột sai.** Tiền xử lý bỏ 53 → 42 cột, mà tôi đánh nhãn đóng góp bằng
`cot_cua_nhanh` *(53 tên)*. Bảng in ra tên **sai** từ cột bị bỏ đầu tiên trở đi — và trông
**rất hợp lý**. Đúng loại lỗi đi thẳng vào demo dưới dạng một giải thích tự tin mà sai.

🔴 **Không tất định.** `set(c) - set(uu)` có thứ tự lặp khác nhau **giữa các tiến trình**,
nên khi hai cột cùng giá trị thì hai lượt chọn ra hai cột khác nhau. *(Không phải VAE —
VAE đã chặn bằng `manual_seed`.)*

★ Phân rã Mahalanobis **cộng đúng** *(sai số 2,3e-13)*, và phân vị tính lại **trùng khít**
điểm đã lưu. Phép kiểm thứ hai mới là phép kiểm thật — một phân rã có thể tự nhất quán mà
vẫn đang giải thích một mô hình **khác**.

★ Tầng 4 tìm được chi tiết dạy được: `n_events_chuan_truot` có `z` = **+4,32** *(cột lệch
nhất)* nhưng đóng góp **−41,5**. Một cột rất lệch mà **làm giảm** điểm — bằng chứng cụ thể
rằng *"đặc trưng này gây ra cảnh báo"* là **sai** với `copula`.

### Hai hình

![các chặng đã đo](demo/assets/hinh1_cac_chang.png)

Hình này **cố ý không** vẽ thành phễu thu hẹp đơn điệu. Lịch sử thật không phải một đường
đi lên: **ba lần mở rộng họ mô hình đều âm**, và thứ duy nhất mua được gì là một **phép
gộp**. Mỗi chặng vì vậy mang nhãn kết quả ngay trên hình.

⚠️ **Ba lỗi bố cục chỉ thấy khi mở ảnh ra**, không thấy khi đọc code: chữ đè lên thanh ·
phụ đề đè tiêu đề · nhãn tràn hai mép và mũi tên cắt ngang hình.

### Nghiệm thu

`models/demo_nghiem_thu.py` chạy **3 lượt** và so **8 artefact**
*(danh sách cảnh báo · trace JSON · hai hình)*: ✅ **tất định**, giống hệt từng byte.
⚠️ Phép so **không** đụng `output_terminal.txt` — tệp đó chứa thời gian chạy nên so nó sẽ
cho một kết quả **lệch giả**.

**240 pytest + 1 xpassed** · `check_doc` **1.372/1.372, 0 vấn đề**.

⏳ Còn lại: **bấm giờ khi diễn thử** — con số ở trên là thời gian **máy**, phần lớn 4–6 phút
là thời gian **nói**.

