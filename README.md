# NomAR

## Cấu trúc repository

```text
NomAR/
├── data/
│   ├── NomNaOCR/           # Dữ liệu Hán–Nôm
│   ├── nom/               # Ảnh hoành phi và nhãn
│   ├── test-set/          # Bộ ảnh đánh giá OCR
│   └── translation/       # Tập đánh giá dịch
├── server/
│   ├── app.py
│   ├── ocr_backend.py
│   ├── ordering.py
│   ├── phien_am_service.py
│   ├── translation_backend.py
│   ├── translation_app.py
│   ├── translation_proxy.py
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── requirements-translation.txt
│   ├── colab_launcher.ipynb
│   └── dual_gpu_launcher.ipynb
├── web/                   # React/Vite, Snapshot và Live AR
├── eval/                  # Script benchmark
├── results/               # Kết quả và bằng chứng
├── docs/                  # Hướng dẫn, API, metric, hạn chế
└── scripts/
```

## 1. Chạy backend trên Kaggle

1. Mở `server/dual_gpu_launcher.ipynb`, chọn Accelerator **GPU T4 x2**, bật Internet.
2. Chạy lần lượt các cell từ đầu, bỏ qua cell dừng dịch vụ. Nhánh mặc định là `demo`.
3. Chờ `DUAL_GPU_PASS` và `PUBLIC_PROXY_PASS`, sao chép URL Cloudflare hiện tại.
4. Khi chỉ cần OCR, có thể dùng `server/colab_launcher.ipynb` trên Kaggle/Colab GPU. Colab chỉ chạy chế độ Dual GPU nếu được cấp hai GPU phù hợp.

Không commit URL tunnel, weights hoặc file môi trường. Dừng notebook khi không sử dụng.

## 2. Chạy frontend local

Yêu cầu Node.js và npm. Từ thư mục gốc:

```cmd
cd web
npm install
npm run dev
```

Mở http://localhost:5173, nhập URL tunnel, bấm **Kiểm tra server**. Tải ảnh hoặc bật camera; dùng Snapshot hoặc Live AR. Camera yêu cầu localhost hoặc HTTPS.

## 3. Chạy thử giao diện không có GPU (Windows CMD)

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r server/requirements-dev.txt
python -m server.build_unihan
set NOMAR_OCR_BACKEND=fake
python -m uvicorn server.app:app --host 127.0.0.1 --port 8000
```

Mở terminal khác, chạy frontend như mục 2, nhập http://127.0.0.1:8000. FakeBackend chỉ trả MOCK; không có dịch EraX thật.

## 4. Chạy kiểm thử

Từ thư mục gốc, trong môi trường Python đã cài dependencies:

```cmd
python -m pytest -q
cd web
npm test
npm run lint
npm run build
```
