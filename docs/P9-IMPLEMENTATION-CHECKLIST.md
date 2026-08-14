# P9 — Checklist triển khai mô hình thời gian và đồ thị

Mục tiêu P9 là thêm ba **ứng viên độc lập** vào UEBA: LSTM-VAE, VGAE và STL. Không thay đổi mô hình P7/P8 đang dùng cho đến khi ứng viên vượt các guardrail trên development; tập test vẫn khóa.

## Quy tắc không được phá vỡ

- [x] Score cao hơn luôn có nghĩa là bất thường hơn.
- [x] Không dùng `y_event`, định danh, nội dung email, URL, recipient, PC hay domain thô làm
      đầu vào mô hình.
- [x] Mọi biến đổi học được chỉ fit trên phần train của lượt chạy; không dùng ngày sau thời điểm
      đang chấm.
- [x] Các model mới trả một score đúng thứ tự user-day của risk set và lưu phần giải thích.
- [x] Model P7 cũ vẫn chạy bằng interface `fit(X)` / `diem(X)` không đổi.

## Hạ tầng chung

- [x] Thêm `requirements-p9.txt` gồm PyTorch, Statsmodels và dependency kiểm thử; cần một
      Python 3.10+ hợp lệ trước khi cài.
- [x] Thêm `NguCanhNgay` chứa user, day, tenure, feature columns và panel lịch.
- [x] Thêm adapter gọi detector có/không có ngữ cảnh, dùng được từ CLI và kiểm thử.
- [x] Đăng ký `lstm_vae`, `vgae`, `stl` trong registry P9, không đưa vào `--all` P7 mặc định.
- [x] Ghi seed, thiết bị, feature manifest và tham số vào artifact kết quả.
- [x] Loader P9 dùng `g1.parquet` và `khoa_risk_set.parquet` không-nhãn; không cần
      `panel_full.parquet` ngoài repository.

## LSTM-VAE

- [x] Tạo cửa sổ đủ 56 ngày lịch, gồm cuối tuần; không đủ lịch sử thì score là `NaN`.
- [x] LSTM encoder một chiều, latent Gaussian, decoder không teacher-forcing.
- [x] Tái tạo từng feature, KL warm-up, early-stop theo user validation.
- [x] Score tại bước cuối, kèm feature contributors; CPU fallback và seed tái lập.
- [x] CLI mặc định chạy 5 seed cho LSTM-VAE/VGAE và gộp score bằng phân vị giữa các seed.

## VGAE

- [x] Dựng graph k-NN Euclidean theo feature hành vi số, `k=10`, cạnh đối xứng.
- [x] Không đưa user/role/ID hoặc raw entity quan hệ vào node feature/cạnh.
- [x] GCN hai tầng + latent Gaussian + inner-product edge decoder.
- [x] Score node bằng edge reconstruction loss; ngày quá ít node không phát cảnh báo.

## STL

- [x] Dùng chính 11 `COUNTS` trong config, log1p và lịch đủ 7 ngày.
- [x] Robust STL: history 84 ngày, period 7, refit 14 ngày, chỉ dùng quá khứ.
- [x] Chuẩn hóa residual bằng MAD và gộp top-3 kênh.
- [x] Trả residual từng kênh qua `diem_chi_tiet` để giải thích alert.

## Kiểm thử và cổng đánh giá

- [x] Thêm unit/smoke test cho cửa sổ lịch, index alignment, VGAE và STL synthetic spike.
- [x] Chạy test runtime: `5 passed` trên Python 3.14.6.
- [x] CLI P9 huấn luyện không-nhãn và CLI đánh giá có-nhãn trên dev đều chặn `--tap test`.
- [ ] Chạy guardrail R1–R3, temporal cut/scramble và cross-user permutation trên dev.
- [ ] Chỉ candidate vượt guardrail mới được đánh giá ensemble OOF; test chỉ mở một lần sau khi
      cấu hình được chốt.

## Cách chạy sau khi có Python 3.10+

```powershell
python -m pip install -r requirements-p9.txt
python -m pytest tests/test_p9_models.py
python models/train_p9.py --model lstm_vae
python models/train_p9.py --model vgae
python models/train_p9.py --model stl
python models/evaluate_p9.py --model lstm_vae
```

Không truyền `--tap test`: cả hai CLI P9 sẽ từ chối. Chỉ chạy `evaluate_p9.py` sau khi score
tương ứng đã được tạo bởi `train_p9.py`.
