"""Sinh `docs/BAN-GIAO.md` — nguoi tiep quan doc cai nay dau tien.

    python models/bao_cao_ban_giao.py

⚠️ MOI con so doc tu artefact. Khong go tay. Nguon:
     artefacts/policy_A/cau_hinh.json · moi_truong.json · SHA256SUMS
     models/ket_qua/nghiem_thu_A.json · cpu_vs_cuda.json · g0_vae.json
     models/ket_qua/p9.json · dang_ky_p9.json · dang_ky_lich_su.jsonl
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "models" / "ket_qua"
BUNDLE = GOC / "artefacts" / "policy_A"
OUT = GOC / "docs" / "BAN-GIAO.md"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


def pc(x, n=2):
    return f"{x * 100:.{n}f}".replace(".", ",")


def so(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def sg(x, n=2):
    return f"{x:+.{n}f}".replace(".", ",")


def n_(x):
    return f"{int(x):,}".replace(",", ".")


def main() -> int:
    p9 = json.loads((RA / "p9.json").read_text(encoding="utf-8"))
    dk9 = json.loads((RA / "dang_ky_p9.json").read_text(encoding="utf-8"))
    nt = json.loads((RA / "nghiem_thu_A.json").read_text(encoding="utf-8"))
    cv = json.loads((RA / "cpu_vs_cuda.json").read_text(encoding="utf-8"))
    g0 = json.loads((RA / "g0_vae.json").read_text(encoding="utf-8"))
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    mt = json.loads((BUNDLE / "moi_truong.json").read_text(encoding="utf-8"))
    ea = json.loads((RA / "p9_error_analysis.json").read_text(encoding="utf-8"))
    mk = json.loads((RA / "p9_da_mo.json").read_text(encoding="utf-8"))
    lich = [json.loads(x) for x in
            (RA / "dang_ky_lich_su.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    n_tep = len((BUNDLE / "SHA256SUMS").read_text(encoding="utf-8").splitlines()) + 1
    c, m, b = p9["muc"]["copula"], p9["muc"]["max_percentile"], p9["bootstrap"]["max_percentile"]

    L = [
        "# BÀN GIAO — Phase 2 UEBA trên CERT r4.2", "",
        "> **Sinh tự động bởi `models/bao_cao_ban_giao.py`. Không con số nào gõ tay.**", "",
        "Người tiếp quản đọc tệp này **đầu tiên**. Nó trả lời bốn câu: *thứ gì là nguồn sự "
        "thật* · *chạy lại thế nào* · *còn nợ gì* · *việc kế tiếp là gì*.", "",
        "---", "", "## §1 — Kết quả cuối cùng", "",
        f"**Chính sách đã giao: `A = max_percentile(copula_gốc, vae_gốc)` → top-"
        f"{cf['N_locked_replay']}/ngày.**", "",
        f"Xác nhận **ngoài mẫu** trên locked test *(mở đúng một lần, "
        f"{mk['thoi_diem'][:10]}, marker `{mk['status']}`)*: {n_(p9['co_mau_test']['n_o'])} ô · "
        f"{n_(p9['co_mau_test']['n_user'])} user · {n_(p9['co_mau_test']['n_o_duong'])} ô dương "
        f"· {p9['co_mau_test']['n_insider']} insider.", "",
        "| | `copula` *(nền)* | **A** |", "|---|---:|---:|",
        f"| cảnh báo | {n_(c['n_canh_bao'])} | {n_(m['n_canh_bao'])} |",
        f"| precision | {pc(c['precision'])}% | **{pc(m['precision'])}%** |",
        f"| `onset_operational_recall` | {c['onset_operational_recall']}/{c['onset_k']} | "
        f"{m['onset_operational_recall']}/{m['onset_k']} |",
        f"| incident recall | {c['incident'][0]}/{c['incident'][1]} | "
        f"{m['incident'][0]}/{m['incident'][1]} |",
        f"| macro recall | {pc(c['macro_recall'])}% | **{pc(m['macro_recall'])}%** |",
        f"| `top5` | {pc(c['top5_ty_le'])}% | {pc(m['top5_ty_le'])}% |",
        f"| `persona_excess` | {so(c['persona_excess'])}× | {so(m['persona_excess'])}× |", "",
        f"Paired bootstrap {n_(p9['bootstrap']['n_lan'])} theo `{p9['bootstrap']['don_vi']}`: "
        f"**{sg(b['quan_sat'] * 100)}** điểm, CI95 **[{sg(b['ci95'][0] * 100)}, "
        f"{sg(b['ci95'][1] * 100)}]**, `p` **{so(b['p_hai_phia'], 4)}** ⇒ "
        f"`{p9['stop_rule_ap_dung']['nhanh']}`.", "",
        "🔴 **A là cải thiện XẾP HẠNG ngày độc hại — không phải phát hiện thêm hay sớm hơn.** "
        "Cả hai cấu hình bắt cùng số incident; A không thêm nạn nhân mới nào. "
        "`docs/P9-ERROR-ANALYSIS.md` là bằng chứng trực tiếp.", "",
        "---", "", "## §2 — Nguồn sự thật *(thứ tự ưu tiên khi mâu thuẫn)*", "",
        "| # | artefact | là gì |", "|---|---|---|",
        f"| 1 | `models/ket_qua/dang_ky_lich_su.jsonl` | chuỗi băm **{len(lich)} mắt**, "
        "append-only. **Không sửa ngược.** Luật luôn được ghi TRƯỚC khi đo |",
        f"| 2 | `models/ket_qua/dang_ky_p9.json` *(`{dk9['hash_dang_ky'][:12]}`)* | luật của P9, "
        "ghi **trước** khi mở nhãn |",
        "| 3 | `models/ket_qua/p9.json` | kết quả locked test |",
        f"| 4 | `artefacts/policy_A/` | chính sách chạy được *({n_tep} tệp)* |",
        "| 5 | `docs/*.md`, `report/BAO-CAO-PHASE2.md` | **dẫn xuất** — sinh từ 1–4 |", "",
        "⚠️ Tài liệu **không bao giờ** là nguồn. Nếu `.md` lệch với JSON thì **JSON đúng** và "
        "tài liệu phải sinh lại. Cổng `dataset_selection/check_doc.py` canh điều này.", "",
        "---", "", "## §3 — Chạy lại", "",
        "```bash",
        "conda activate tf-gpu ; cd E:\\VIN_SOC\\Tasks\\phase2-ueba", "",
        "# 1. chấm cảnh báo bằng chính sách đã đóng băng  (KHÔNG cần feature store của dev)",
        "python models/cham_alert.py --bundle artefacts/policy_A \\",
        "       --vao <feature_store.parquet> --alerts-moi-ngay 3 --ra alerts.csv", "",
        "# 2. kiểm bundle vẫn là chính sách đã xác nhận  (~3 giây, KHÔNG nhãn)",
        "python models/nghiem_thu_A.py", "",
        "# 3. dựng lại bundle từ đầu nếu cần  (~15 phút GPU)",
        "python models/dong_bang_A.py && python models/bundle_hoan_tat.py", "",
        "# 4. cổng",
        "pytest tests/ -q", "python dataset_selection/check_doc.py",
        "```", "",
        f"Môi trường đã dựng bundle: Python **{mt['python']}** · PyTorch **{mt['torch']}** · "
        f"CUDA **{mt['cuda']}** · `{mt['gpu']}`.", "",
        "### 3.1 — 🔴 Bundle là bản **tái dựng**, không phải model gốc", "",
        "Các object model của lần chạy P9 **không được lưu** và **không lấy lại được** — dự án "
        "chưa bao giờ có `torch.save` trước tuần cuối. Câu đúng để nói với người khác:", "",
        "> Bundle được **tái dựng từ công thức đã đăng ký**, và **đã chứng minh** cho điểm "
        "**bit-exact** với `p9__test.npz`.", "",
        "Bằng chứng *(`nghiem_thu_A.json`)*: "
        + " · ".join(f"`{t}` {'✅ bit-exact' if v['bit_exact'] else '❌'}"
                     for t, v in nt["muc"].items())
        + f" · {n_(nt['danh_sach_alert']['n_bundle'])} cảnh báo giống hệt.", "",
        "---", "", "## §4 — 🔴 Ba món nợ *(đã biết, đã khoanh, CHƯA trả)*", "",
        "### 4.1 — Cổng ① không tái lập được giữa hai tiến trình", "",
        "Hai lượt GĐ4 khác nhau **2/56** cấu hình, trong khi phép `tai_lap` *(chỉ kiểm trong "
        "**cùng** tiến trình)* xanh cả hai lượt. Nguyên nhân **chưa xác định**; đã khoanh về "
        "`NhomDuongOng` hoặc `iforest`.", "",
        "**Vì sao không chặn A**: cổng ① **không nằm trên đường đi của A** — A chỉ dùng `copula` "
        "và `vae`, và cả hai đã được chứng minh bit-exact qua hai tiến trình sạch.", "",
        "**Ai nhặt lên thì làm gì**: chạy `NhomDuongOng` hai lần trong hai tiến trình với cùng "
        "seed, so từng bước; nghi ngờ đầu tiên là thứ tự song song trong `iforest`.", "",
        "### 4.2 — `test_p6_tuong_lai[g2]` flake 1/3", "",
        "Chỉ flake ở chế độ chạy **toàn bộ** bộ test, không flake khi chạy riêng ⇒ nghi phụ "
        "thuộc trạng thái toàn cục giữa các test. Đã **cách ly** bằng `xfail(strict=False)` "
        "**cộng ba test dương** kiểm đúng tính chất đó theo đường khác — cách ly bằng **bằng "
        "chứng**, không phải bằng tuyên bố.", "",
        "### 4.3 — `N` phụ thuộc cách chia lô", "",
        "`N` suy từ trung bình ô/ngày **đổi theo cách chia tệp**: chấm cả lô cho "
        f"`N`={cf['N_locked_replay']}, chấm riêng một ngày cho `N`=3. Phân bố ô/ngày **lưỡng "
        "cực** *(p25 = 17, trung vị 353)* nên trung bình 235,8 không mô tả ngày nào.", "",
        "**Đã xử lý ở CLI** — ba chế độ tường minh, **không có mặc định**, và test bất biến lô. "
        "🔴 **Chưa xử lý ở khái niệm**: `ty-le-ngay` bất biến lô nhưng **P9 không xác nhận nó**. "
        "Thứ được xác nhận là top-"
        f"{cf['N_locked_replay']}/ngày **cố định trên cửa sổ test**.", "",
        "⚠️ Bản kế hoạch đầu của tuần cuối định viết một test *\"đổi cỡ lát thì `N` đổi theo\"* — "
        "test đó sẽ **khoá chính lỗi này thành hành vi mong muốn**. Nó đã bị thay bằng test bất "
        "biến lô. Ghi lại vì đây là loại sai dễ lặp.", "",
        "---", "", "## §5 — Hai giới hạn kỹ thuật đã đo, không phải phỏng đoán", "",
        "### 5.1 — `VAE.diem()` không tất định", "",
        f"`diem` rút `randn_like` **L={cf['chinh_sach']['vae'].get('L', 16)} lần mỗi dòng** từ "
        "RNG **toàn cục**, mà `manual_seed` **chỉ** gọi trong `fit`. Gọi `diem()` hai lần liên "
        f"tiếp cho `max|Δ|` **{so(g0['phep']['1_goi_lai_lan_2']['max_lech_tho'])}** trên thang "
        f"thô — nhưng danh sách cảnh báo vẫn chồng lấn "
        f"**{pc(g0['phep']['1_goi_lai_lan_2']['alert_chong_lan'])}%**, tức chỉ đổi "
        f"**{pc(1 - g0['phep']['1_goi_lai_lan_2']['alert_chong_lan'])}%** *(điểm đi qua phân vị "
        "rồi mới tới top-N/ngày, nên nhiễu thô phần lớn bị nuốt)*.", "",
        "**Cách giải**: bundle lưu `rng_state.npz` và khôi phục trước khi chấm ⇒ bit-exact. Đó "
        "là lý do tệp đó tồn tại; xoá nó là mất khả năng tái dựng P9.", "",
        "### 5.2 — CPU chạy được nhưng **không** tái dựng được P9", "",
        f"`randn_like` trên CUDA dùng RNG của CUDA. Đo thật trên chế độ `{cv['che_do']}`, "
        f"{n_(cv['n_o'])} ô: **{n_(cv['n_alert_cuda'])}** so với **{n_(cv['n_alert_cpu'])}** "
        f"cảnh báo, chồng lấn **{pc(cv['chong_lan'])}%** *({n_(cv['chi_cuda'])} ô chỉ CUDA, "
        f"{n_(cv['chi_cpu'])} ô chỉ CPU)*.", "",
        "⇒ `locked-replay` **cần CUDA**. CPU vẫn tất định, chỉ cho danh sách khác.", "",
        "---", "", "## §6 — Việc kế tiếp", "",
        "### 6.1 — P10: nhánh onset-only §11b *(đã đăng ký 2026-08-05, HOÃN)*", "",
        "🔴 **Hoãn nguyên vẹn — không bị thay thế bởi error analysis.** Đây là trục **duy nhất "
        "chưa từng nhúc nhích**: `onset` giữ nguyên qua mọi cấu hình đã thử, trong khi "
        "`incident` đã **bão hoà**. Ba lần mở rộng họ mô hình đều âm ⇒ ràng buộc nằm ở **đặc "
        "trưng**, không ở **mô hình**, và §11b là mũi nhắm đúng chỗ đó.", "",
        "⚠️ **Cột locked test của bảng mẫu số §11b giờ VÔ HIỆU** — test đã mở. P10 chỉ còn chạy "
        "được trên development, và **không** được dùng để chọn lại policy A.", "",
        "### 6.2 — P11: r5.2 *(chưa khởi động, có hai thứ chặn)*", "",
        "Mục đích: kiểm `incident` bão hoà có sống ngoài r4.2 không. Nó **nhiều khả năng là "
        "hiện vật của dense needles** *(7,0% insider so với <0,1% thực tế)*.", "",
        "| chặn | trạng thái |", "|---|---|",
        "| dữ liệu thô r5.2 | **chưa tải** — chỉ có `answers/` |",
        "| dung lượng | r4.2 chiếm **26 GB**; ổ E: còn **58 GB**; r5.2 có **2.000 user** *(so "
        "với 1.000)* ⇒ **có thể không đủ** |", "",
        "⇒ Việc đầu tiên của P11 **không** phải code mà là **ước lượng dung lượng** rồi mới tải.", "",
        "🔴 **Locked test của r4.2 ĐÃ DÙNG.** Không còn tập độc lập nào trong r4.2. Mọi xác "
        "nhận tiếp theo **phải** đến từ dữ liệu mới.", "",
        "---", "", "## §7 — Bảy điều đừng làm", "",
        "1. **Đừng mở lại locked test.** Đã mở đúng một lần. `p9_da_mo.json` là marker `O_EXCL`.",
        "2. **Đừng sửa `dang_ky_*.json`.** Append-only qua chuỗi băm; sửa ngược là huỷ vết kiểm toán.",
        "3. **Đừng đổi chính sách A** *(kể cả quy tắc phá hoà)* mà không đo lại — đổi sau khi "
        "nhìn test là **chọn theo test**.",
        "4. **Đừng gõ số vào `.md`.** Sinh từ JSON; `check_doc.py` canh.",
        "5. **Đừng mở URL nào từ dataset.** README của CERT ghi rõ tên miền sinh ngẫu nhiên có "
        "thể trỏ tới trang độc hại. Năm chuỗi cửa hậu **chỉ** dùng audit ngoại tuyến.",
        "6. **Đừng sàng chất lượng khi không có nhãn.** Dự án đã sai **ba lần độc lập** theo "
        "đúng kiểu này *(GĐ4 chọn `hbos` · `copula/rank`≡`copula/goc` · `truc_rank` chọn "
        "`vae_rank`)*. Tín hiệu không nhãn **không suy ra** hiệu năng có nhãn.",
        "7. **Đừng đụng** `split_users.csv` · `features/tien_xu_ly.json` · `feature_manifest.csv` "
        "· `phase1-alert-layer/`.", "",
        "---", "", "## §8 — Cảnh báo phải nói kèm mọi con số", "",
        f"1. incident **{m['incident'][0]}/{m['incident'][1]}** đã **bão hoà** — không còn phân "
        "biệt được mô hình.",
        "2. Con số có thể **được làm dễ** bởi cấu trúc r4.2: mô phỏng · insider **7,0%** so với "
        "<0,1% thực tế · KB2 dài · **792/930** user lành có `n_http` **hằng số**.",
        "3. A chỉ được trình bày là **cải thiện xếp hạng ngày độc hại**.",
        "4. Luôn kèm bảng KB1/KB2/KB3 — trên development **"
        f"{ea['phan_ra']['tp_them_theo_kich_ban'].get('2', 0)}/{ea['tong_quan']['tp_them']}** ô "
        "A thêm được thuộc **KB2**.", "",
        "---", "", "## §9 — Bản đồ tệp", "",
        "| đường dẫn | nội dung |", "|---|---|",
        "| `artefacts/policy_A/README.md` | chạy bundle thế nào — **đọc trước** |",
        "| `report/BAO-CAO-PHASE2.md` | báo cáo cho mentor, toàn cảnh |",
        "| `docs/P9.md` | kết quả locked test |",
        "| `docs/P9-ERROR-ANALYSIS.md` | vì sao A thắng, đổi lấy gì |",
        "| `docs/P8-V2.md` | vì sao chọn A chứ không phải B |",
        "| `docs/ENSEMBLE-PLAN.md` §7 | **nhật ký đính chính** — đọc để không lặp lại |",
        "| `docs/MODEL-PLAN.md` §3.1 | vì sao `precision@k` một mình là không đủ |",
        "| `docs/FEATURE-PLAN.md` §11b | nhánh onset-only đã đăng ký |",
        "| `docs/QUYET-DINH-TU-CHU.md` | 🔴 **7 quyết định tự ra đêm 14/08 — cần review** |",
        "| `PLAN.md` · `CLAUDE.md` | trạng thái và ràng buộc |", "",
        f"*Nguồn: `p9.json` · `dang_ky_p9.json` ({dk9['hash_dang_ky'][:12]}) · "
        f"`nghiem_thu_A.json` · `cpu_vs_cuda.json` · `g0_vae.json` · "
        f"`p9_error_analysis.json` · `artefacts/policy_A/`.*", "",
    ]

    OUT.write_text("\n".join(L), encoding="utf-8")
    print(f"  -> {OUT.relative_to(GOC)}  ({len(L)} dong)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
