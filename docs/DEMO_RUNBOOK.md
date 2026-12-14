# DEMO_RUNBOOK

Cập nhật 14/12/2026 sau R1 (GPU Kaggle) và R2 (xác nhận của Human Reviewer). Trạng thái: GPU **VERIFIED**; camera **HUMAN_VERIFIED_PASS** (không có ảnh/video lưu trong repo).

## A. Trước buổi demo
1. Chạy GPU runtime (Kaggle đã dùng: 2 × Tesla T4, Accelerator GPU + Internet bật). Chạy `server/colab_launcher.ipynb` từ trên xuống theo [`R1_GPU_CHECKLIST.md`](R1_GPU_CHECKLIST.md).
2. Kiểm tra cell 8 báo `VERIFIED_GPU_INFERENCE`; `/info` báo `device_label: GPU`, `mock: false`.
3. Lấy URL tunnel từ cell cloudflared. **URL đổi theo mỗi phiên**; không ghi vào tài liệu hoặc commit. Trong R1 đã gặp HTTP 429 khi tạo Quick Tunnel; nếu gặp lại, chờ rồi chạy lại cell tunnel.
4. Trên máy demo: `cd web && npm run dev`, mở `http://localhost:5173` (camera chỉ hoạt động trên `localhost` hoặc HTTPS). Nhập URL tunnel, bấm **Kiểm tra server**. Dòng thông tin phải hiện `GPU` và không có nhãn MOCK.
5. Chuẩn bị ảnh dự phòng (tải ảnh lên) và phương án CPU (mục C).

## B. Trình tự demo camera snapshot AR
1. **Bật camera** → cấp quyền → xem trước.
2. Hướng vào hoành phi hoặc ảnh có chữ Hán → **Chụp và nhận dạng**. Ảnh chụp được đóng băng; polygon, chữ và phiên âm vẽ trên đúng ảnh đó.
3. Nói rõ: đây là **snapshot AR**. OCR diễn ra sau khi chụp; không theo dõi liên tục.
4. **Xóa kết quả** hoặc **Chụp tiếp** để chụp khung mới.
5. Có thể cho xem các số: `server_ms` (server), `request_total_ms` (tổng phía client), `client_overhead_ms` (phần ngoài server, không phải độ trễ mạng riêng). Coverage phiên âm là tỷ lệ tra được, không phải độ chính xác.
6. Dự phòng trong buổi demo: **Tải ảnh lên** (ảnh hoành phi trong `data/nom/hoanh_phi/`) hoặc (di động) **Chụp bằng ứng dụng camera**.

Số để nói (từ `results/SUMMARY.md`, không phải benchmark chính thức toàn bộ): thời gian server median ≈ 75 ms (cạnh 480) đến ≈ 218 ms (cạnh 1280); tổng phía client median ≈ 0,74–1,63 s qua URL công khai. Không nói số CER như kết quả đã xác nhận (nhãn UNVERIFIED).

## C. Dự phòng
| Tình huống | Xử lý |
|---|---|
| GPU runtime bị ngắt | Chạy lại từ cell 1; nếu chưa xong thì dùng ảnh tĩnh và nói rõ là ảnh đã có kết quả |
| Tunnel chết / URL đổi | Chạy lại cell tunnel, nhập URL mới; giao diện báo lỗi rõ ràng |
| Camera bị chặn | Kiểm HTTPS/localhost, quyền trình duyệt, camera đang bận; chuyển sang upload |
| Backend HTTP 500 / hết bộ nhớ GPU | Giảm "Cạnh dài tối đa" xuống 640 hoặc 960; xem log `uvicorn.log` |
| CPU fallback (chỉ khi GPU không dùng được) | Đặt `DEVICE = "cpu"` ở cell 1 và chạy từ cell 8. Ghi nhãn **CPU_FALLBACK**; chậm hơn nhiều; không gộp số với GPU |
| Không có mạng | FakeBackend local (`NOMAR_OCR_BACKEND=fake`), gắn nhãn **MOCK**, chỉ để minh họa luồng |

## D. Không làm
- Không dùng FakeBackend hoặc CPU để nói "đã chạy GPU".
- Không gọi snapshot là real-time.
- Không đưa số không có trong `results/SUMMARY.md`.
- Không đưa ra số tăng tốc GPU so với CPU (chưa có đối chứng).
- Không commit URL tunnel, `.env`, video.

## E. Live AR (thử nghiệm, P1)
1. Chuẩn bị như mục A (backend GPU, URL tạm, kiểm tra server dòng `GPU`).
2. Bấm **Live AR (thử nghiệm)** ở thanh chế độ; **Bật Live AR** và cấp quyền camera.
3. Giữ camera đứng yên 2–3 giây để có kết quả đầu tiên; sau đó di chuyển chậm để cho thấy polygon bám chữ.
4. Che camera vài giây để minh họa mất theo dõi và tái bắt (HUD "mất theo dõi – đang nhận dạng lại").
5. Nói rõ: đây là theo dõi cục bộ giữa các lần OCR theo chu kỳ, không phải nhận dạng thời gian thực. Số liệu đánh giá theo dõi là tổng hợp, không phải hiện trường.
6. Dự phòng: quay về **Chụp ảnh (ổn định)** để demo snapshot đã đóng gate P0.
