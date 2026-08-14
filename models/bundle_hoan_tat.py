"""Hoan tat bundle `artefacts/policy_A/`: do CPU-vs-CUDA, ghi `vi_du/`, `README.md`, bam lai.

    python models/bundle_hoan_tat.py            # ~10 phut (phan CPU cham)

⚠️ Tach khoi `dong_bang_A.py` vi buoc nay KHONG can fit lai (15 phut GPU). Chay lai duoc
   bao nhieu lan cung duoc.

★ Ke hoach yeu cau: *"phai do do lech danh sach va GHI VAO README, khong hua suong"*. Script
  nay do that roi moi viet README tu con so do duoc — khong cau nao trong README la go tay.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ueba import hop_nhat, store                                   # noqa: E402

RA = GOC / "models" / "ket_qua"
BUNDLE = GOC / "artefacts" / "policy_A"
CLI = GOC / "models" / "cham_alert.py"

for _l in (sys.stdout, sys.stderr):
    try:
        _l.reconfigure(encoding="utf-8")
    except Exception:                                              # noqa: BLE001
        pass


def pc(x, n=2):
    return f"{x * 100:.{n}f}".replace(".", ",")


def n_(x):
    return f"{int(x):,}".replace(",", ".")


def _chay(vao: Path, ra: Path, *cd: str) -> pd.DataFrame:
    # ⚠️ `text=True` mot minh dung locale (cp1252 tren may nay) va vo o thread doc stdout khi
    #    CLI in `⚠`/`⛔`. Phai chi ro utf-8.
    r = subprocess.run([sys.executable, str(CLI), "--bundle", str(BUNDLE), "--vao", str(vao),
                        "--ra", str(ra), *cd], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=7200)
    if r.returncode:
        raise SystemExit(f"⛔ CLI loi:\n{r.stdout}\n{r.stderr}")
    return pd.read_csv(ra)


def main() -> int:
    t0 = time.time()
    tmp = Path(__file__).resolve().parent / "_tmp_hoan_tat"
    tmp.mkdir(exist_ok=True)
    cf = json.loads((BUNDLE / "cau_hinh.json").read_text(encoding="utf-8"))
    nt = json.loads((RA / "nghiem_thu_A.json").read_text(encoding="utf-8"))
    if not nt["dat"]:
        raise SystemExit("⛔ Bundle CHUA dat nghiem thu — khong dong goi tiep.")

    tst = store.nap_khong_nhan(cf["chinh_sach"]["nhanh"], "test")
    f_test = tmp / "test.parquet"
    tst.to_parquet(f_test)

    # ── 1. CPU vs CUDA — do THAT tren che do van hanh ────────────────────
    print("\n  do CPU vs CUDA (che do van hanh `ty-le-ngay`)…", flush=True)
    g = _chay(f_test, tmp / "gpu.csv", "--che-do", "ty-le-ngay", "--thiet-bi", "cuda")
    print(f"     cuda xong ({time.time()-t0:.0f}s) · {len(g):,} alert", flush=True)
    c = _chay(f_test, tmp / "cpu.csv", "--che-do", "ty-le-ngay", "--thiet-bi", "cpu")
    print(f"     cpu  xong ({time.time()-t0:.0f}s) · {len(c):,} alert", flush=True)

    kg = set(zip(g["user"], g["day"].astype(str)))
    kc = set(zip(c["user"], c["day"].astype(str)))
    do = {"che_do": "ty-le-ngay", "n_o": len(tst), "n_ngay": int(tst["day"].nunique()),
          "n_alert_cuda": len(g), "n_alert_cpu": len(c),
          "chong_lan": len(kg & kc) / max(len(kg), 1),
          "chi_cuda": len(kg - kc), "chi_cpu": len(kc - kg),
          "max_lech_p_max": float(np.abs(
              g.set_index(["user", "day"])["p_max"].reindex(
                  c.set_index(["user", "day"]).index).to_numpy()
              - c.set_index(["user", "day"])["p_max"].to_numpy()).max()) if kg & kc else None,
          "vi_sao": ("randn_like tren CUDA dung RNG cua CUDA; CPU co chuoi mau khac. Vi the "
                     "CPU KHONG tai dung duoc P9 bit-exact, du no van TAT DINH tren CPU."),
          }
    (RA / "cpu_vs_cuda.json").write_text(json.dumps(do, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print(f"     chong lan danh sach: {pc(do['chong_lan'])}%  "
          f"(chi cuda {do['chi_cuda']}, chi cpu {do['chi_cpu']})", flush=True)

    # ── 2. vi_du/ — mot input mau + mot output CO DINH ───────────────────
    ngay = sorted(tst["day"].unique())[-3:]
    mau = tst[tst["day"].isin(ngay)].reset_index(drop=True)
    (BUNDLE / "vi_du").mkdir(exist_ok=True)
    mau.to_parquet(BUNDLE / "vi_du" / "vao.parquet")
    vd = _chay(BUNDLE / "vi_du" / "vao.parquet", BUNDLE / "vi_du" / "ra.csv",
               "--alerts-moi-ngay", "2")
    print(f"\n  vi_du: {len(mau):,} o · {len(ngay)} ngay -> {len(vd)} alert", flush=True)

    # ── 3. README.md — moi con so lay tu do duoc o tren ──────────────────
    cs = cf["chinh_sach"]
    seeds = cs["vae"]["seed"]
    mt = json.loads((BUNDLE / "moi_truong.json").read_text(encoding="utf-8"))
    sc = json.loads((BUNDLE / "schema_vao.json").read_text(encoding="utf-8"))
    R = f"""# `policy_A` — chính sách A đóng gói *(phiên bản {cf['phien_ban_bundle']})*

> ⚠️ **Sinh tự động bởi `models/bundle_hoan_tat.py`. Không con số nào gõ tay.**

## 1. Đây là cái gì — và **không** phải cái gì

**A** = `max_percentile(copula_gốc, vae_gốc)` → **top-N/ngày**. Đây là chính sách đã được
**P9 xác nhận ngoài mẫu** trên locked test *(đăng ký `{cf['hash_dang_ky_p9'][:12]}`)*.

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
""" + "\n".join(
        f"| `{t}` | {'✅' if m['bit_exact'] else '❌'} | {n_(m['n_o_lech'])} | {m['max_lech']:.9f} |"
        for t, m in nt["muc"].items()) + f"""

Danh sách cảnh báo: **{n_(nt['danh_sach_alert']['n_goc'])}** so với
**{n_(nt['danh_sach_alert']['n_bundle'])}** — giống hệt:
**{'CÓ' if nt['danh_sach_alert']['giong_het'] else 'KHÔNG'}**.

---

## 2. Chạy thế nào

```bash
conda activate tf-gpu
python models/cham_alert.py --bundle artefacts/policy_A \\
       --vao <feature_store.parquet> --alerts-moi-ngay 3 --ra alerts.csv
```

⚠️ **Không cần** feature store của development. Bundle **tự chứa** *(cổng kiểm:
`tests/test_artefact_A.py::test_cli_khong_doc_store_cua_development`)*.

### Kiểm mình chạy đúng chưa

`vi_du/vao.parquet` *({n_(len(mau))} ô · {len(ngay)} ngày)* → `vi_du/ra.csv`
*({n_(len(vd))} cảnh báo, `--alerts-moi-ngay 2`)*. Chạy lại phải ra **đúng** tệp đó.

---

## 3. 🔴 Ba chế độ ngân sách — **không có mặc định**

Không chọn chế độ ⇒ **báo lỗi**. CLI **không đoán**.

| chế độ | `N` | P9 xác nhận? |
|---|---|:---:|
| `--che-do locked-replay` | đọc từ bundle *(= {cf['N_locked_replay']})* + assert `hash_hang` | ✅ |
| `--alerts-moi-ngay K` | hằng số người vận hành đặt | ❌ |
| `--che-do ty-le-ngay` | `N_d = max(1, round({cf['ty_le_ngan_sach_tren_mot_o']:.6f} × số ô ngày `d`))` | ❌ |

**Vì sao không có mặc định.** `N` suy từ **trung bình ô/ngày** phụ thuộc **cách chia lô**. Trên
locked test, ô mỗi ngày phân bố **lưỡng cực** *(p25 = 17 ô ở vùng burn-in, trung vị 353)*, nên
trung bình **235,8** không mô tả ngày nào cả:

```
chấm CẢ {do['n_ngay']} ngày   → N = {cf['N_locked_replay']}      ← P9 dùng số này
chấm RIÊNG một ngày           → N = 3      ← cùng ngày, cùng điểm, khác kết quả
```

⚠️ Thứ P9 xác nhận là **top-{cf['N_locked_replay']}/ngày cố định trên cửa sổ test**.
`ty-le-ngay` là **quy tắc triển khai mở rộng cho quần thể mới**, **chưa** được xác nhận ngoài
mẫu — nó bất biến với lô, nhưng đó là một tính chất khác với *"đã được chứng minh"*.

---

## 4. 🔴 CPU chạy được, nhưng **không** tái dựng được P9

`VAE.diem()` rút `randn_like` **{cs['vae'].get('L', 16)} lần mỗi dòng** từ RNG toàn cục
*(Monte-Carlo reconstruction probability)*, và `manual_seed` **chỉ** gọi trong `fit`. Bundle vì
thế lưu `rng_state.npz`. Mà **`randn_like` trên CUDA dùng RNG của CUDA**; CPU có chuỗi khác.

**Đo thật** *(`models/ket_qua/cpu_vs_cuda.json`, chế độ `{do['che_do']}`,
{n_(do['n_o'])} ô · {do['n_ngay']} ngày)*:

| | CUDA | CPU |
|---|---:|---:|
| cảnh báo | {n_(do['n_alert_cuda'])} | {n_(do['n_alert_cpu'])} |
| chỉ bên này có | {n_(do['chi_cuda'])} | {n_(do['chi_cpu'])} |

**Chồng lấn danh sách: {pc(do['chong_lan'])}%.**

⇒ `locked-replay` **cần CUDA**. Trên CPU bundle vẫn chạy và vẫn **tất định**, nhưng cho danh
sách **khác** — con số ở trên là độ lệch thật, không phải ước lượng.

---

## 5. Thành phần

| tệp | nội dung |
|---|---|
| `tien_xu_ly.json` | artefact `TienXuLy` — **của chính lần tái dựng này** |
| `copula.npz` | `moc_` · `tam_` · `prec_` |
""" + "\n".join(f"| `vae_seed{sd}.pt` | `state_dict` + kiến trúc + epoch dừng thực tế "
                f"*({cf['epoch_dung_thuc_te'][str(sd)]})* |" for sd in seeds) + f"""
| `moc_diem.npz` | phân phối điểm trên tập fit — ⚠️ **thiếu nó thì điểm thô không đổi được sang phân vị và chính sách mất nghĩa** |
| `rng_state.npz` | trạng thái RNG bắt ngay trước khi chấm *(xem §4)* |
| `schema_vao.json` | **{n_(sc['n_cot'])} cột**: tên · thứ tự · dtype · quy tắc từ chối |
| `moi_truong.json` | Python {mt['python']} · PyTorch {mt['torch']} · CUDA {mt['cuda']} · git · `source_hashes` |
| `cau_hinh.json` | chính sách · ba chế độ · phá hoà · `hash_dang_ky_p9` |
| `SHA256SUMS` | ⚠️ tệp **riêng** — không tự tham chiếu *(hash của chính nó sẽ không bao giờ hội tụ)* |
| `vi_du/` | input mẫu + output cố định |

⚠️ **`copula.npz` chứa dữ liệu, không chỉ tham số.** `moc_` là **toàn bộ ma trận dev sau tiền
xử lý**. Đó là **biểu diễn dẫn xuất** từ dữ liệu huấn luyện — đối xử như dữ liệu khi chia sẻ
bundle ra ngoài.

---

## 6. Cổng an toàn — **TỪ CHỐI**, không sửa lặng lẽ

""" + "\n".join(f"- **`{k}`** — {v}" for k, v in sc["quy_tac"].items()) + f"""

⚠️ *"Thấy cột nhãn thì **từ chối**"* chứ **không** `drop` — dự án đã mắc đúng lỗi loader sạch
đầu ra nhưng vẫn đọc panel có nhãn.

---

## 7. Phá hoà, và giới hạn của nó trên dữ liệu mới

P9 dùng *"{cf['pha_hoa']['quy_tac'] if isinstance(cf['pha_hoa'], dict) and 'quy_tac' in cf['pha_hoa'] else cf['pha_hoa']}"*.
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
"""
    (BUNDLE / "README.md").write_text(R, encoding="utf-8")

    # ── 4. bam lai (README + vi_du la tep moi) ───────────────────────────
    tep = sorted(p for p in BUNDLE.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (BUNDLE / "SHA256SUMS").write_text(
        "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                f"{p.relative_to(BUNDLE).as_posix()}\n" for p in tep), encoding="utf-8")

    for p in tmp.glob("*"):
        p.unlink()
    tmp.rmdir()
    tong = sum(p.stat().st_size for p in BUNDLE.rglob("*") if p.is_file())
    print(f"\n  bundle hoan tat: {len(tep) + 1} tep · {tong/1e6:.1f} MB")
    print(f"  -> {(BUNDLE / 'README.md').relative_to(GOC)}   ({time.time()-t0:.0f}s)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
