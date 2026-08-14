# UEBA Dashboard

Dashboard local để trình bày kết quả phát hiện bất thường trên `Development / CERT r4.2`. Mã dashboard nằm hoàn toàn trong thư mục này; không sửa pipeline P7/P9 hiện hữu.

## 1. Cài dependency

Từ thư mục gốc dự án, chạy một lần:

```powershell
.\.venv\Scripts\python.exe -m pip install -r dashboard\requirements.txt
npm.cmd install --prefix dashboard\web
```

## 2. Chuẩn bị score P7 cho Alert Explorer

IForest, LOF, VAE, Gaussian Copula và ECOD có metric JSON nhưng pipeline cũ không lưu danh sách score theo user-ngày. Chạy lệnh này một lần để tạo score thật dưới `data/ueba-dashboard/` (đã được Git bỏ qua):

```powershell
.\.venv\Scripts\python.exe dashboard\export_p7_scores.py
```

`vae` có thể mất vài phút trên CPU. Có thể xuất riêng model nhanh hơn:

```powershell
.\.venv\Scripts\python.exe dashboard\export_p7_scores.py --models copula,ecod
```

## 3. Chạy dashboard local

Mở hai PowerShell tại thư mục gốc.

Terminal 1:

```powershell
.\.venv\Scripts\python.exe -m uvicorn dashboard.api.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
npm.cmd run dev --prefix dashboard\web
```

Mở URL Vite in ra (mặc định `http://127.0.0.1:5173`). API chỉ bind local và chỉ chấp nhận CORS từ Vite localhost.

## Dữ liệu và trạng thái model

- IForest, LOF, VAE, ECOD: metric lấy từ cấu hình `goc/c1/day_du/diem_tho`; alert xuất hiện sau khi export score P7.
- Gaussian Copula: metric lấy từ cấu hình đã chọn `goc/c1/ca_nhan/diem_tho`; alert xuất hiện sau khi export score P7.
- LSTM-VAE, VGAE, STL: đọc score Parquet và JSON evaluate P9 hiện có.
- One-Class SVM: thể hiện `Chờ train`, không có metric giả và không thể bấm đánh giá lại.
- Nút **Đánh giá lại** không train model. Với P7 nó đánh giá score đã export; với P9 nó chạy `models/evaluate_p9.py` khi score artefact có sẵn. Mỗi lúc chỉ chạy một job.

Mọi metric đều là kết quả development, không phải locked test hoặc kết luận production.
