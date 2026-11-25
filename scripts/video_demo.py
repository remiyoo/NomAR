"""
Demo video: lấy keyframe gửi lên API OCR, giữa các keyframe dùng optical flow
để khung chữ bám theo hình. Chạy ngoại tuyến (offline), xuất demo_out.mp4.

Cài:   pip install opencv-python pillow requests numpy
Chạy:  python video_demo.py clip.mp4 https://xxxx.trycloudflare.com --step 3 --track
"""
import argparse
import time

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("video", help="đường dẫn video đầu vào")
ap.add_argument("api", help="URL server (cloudflared), không có dấu / cuối")
ap.add_argument("--step", type=float, default=3.0, help="số giây giữa hai keyframe")
ap.add_argument("--track", action="store_true", help="bật tracking giữa các keyframe")
ap.add_argument("--huong", default="phai_sang_trai",
                help="phai_sang_trai (hoành phi) hoặc trai_sang_phai")
ap.add_argument("--out", default="demo_out.mp4", help="tên file video đầu ra")
a = ap.parse_args()

API = a.api.rstrip("/")
MAX_SIDE = 960
FONT_PATH = "/System/Library/Fonts/PingFang.ttc"  # đổi nếu máy bạn dùng font khác

try:
    font = ImageFont.truetype(FONT_PATH, 28)
except Exception:
    font = ImageFont.load_default()  # nhãn có thể hiện ô vuông

cap = cv2.VideoCapture(a.video)
if not cap.isOpened():
    raise SystemExit(f"Không mở được video: {a.video}")

fps = cap.get(cv2.CAP_PROP_FPS) or 30
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
out = cv2.VideoWriter(a.out, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
step = max(1, int(fps * a.step))


def call_api(frame):
    """Gửi 1 khung hình lên /ocr, trả về (danh sách khung chữ, ms)."""
    s = min(1.0, MAX_SIDE / max(frame.shape[:2]))
    small = cv2.resize(frame, None, fx=s, fy=s) if s < 1 else frame
    ok, buf = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 90])
    t = time.perf_counter()
    r = requests.post(
        API + "/ocr",
        files={"file": ("f.jpg", buf.tobytes(), "image/jpeg")},
        params={"huong": a.huong},
        timeout=120,
    )
    r.raise_for_status()
    ms = (time.perf_counter() - t) * 1000
    boxes = r.json()["boxes"]
    for b in boxes:  # đưa tọa độ về khung hình gốc
        b["points"] = [[x / s, y / s] for x, y in b["points"]]
    return boxes, ms


def draw(frame, boxes):
    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(img)
    for i, b in enumerate(boxes, 1):
        pts = [tuple(p) for p in b["points"]]
        d.line(pts + [pts[0]], fill=(225, 29, 72), width=3)
        label = f'{i}. {b["doc_text"]} {b.get("phien_am", "")}'
        d.text((pts[0][0], max(0, pts[0][1] - 34)), label, font=font,
               fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def track(prev_gray, gray, boxes):
    """Dịch chuyển các khung theo chuyển động chung giữa hai khung hình liên tiếp."""
    p0 = cv2.goodFeaturesToTrack(prev_gray, 200, 0.01, 8)
    if p0 is None:
        return
    p1, st, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, p0, None)
    g0, g1 = p0[st.ravel() == 1], p1[st.ravel() == 1]
    if len(g0) < 6:
        return
    M, _ = cv2.estimateAffinePartial2D(g0, g1)
    if M is None:
        return
    for b in boxes:
        pts = np.array(b["points"], dtype=np.float32).reshape(-1, 1, 2)
        b["points"] = cv2.transform(pts, M).reshape(-1, 2).tolist()


boxes, prev_gray, lat, i = [], None, [], 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    if a.track and prev_gray is not None and boxes:
        track(prev_gray, gray, boxes)

    if i % step == 0:
        boxes, ms = call_api(frame)
        lat.append(ms)
        print(f"khung {i}: {len(boxes)} khung chữ, {ms:.0f} ms:",
              [b["doc_text"] for b in boxes])

    out.write(draw(frame, boxes))
    prev_gray = gray
    i += 1

cap.release()
out.release()
if lat:
    print(f"Xong: {i} khung hình, {len(lat)} keyframe, "
          f"TB {np.mean(lat):.0f} ms/keyframe -> {a.out}")
else:
    print("Không có keyframe nào được xử lý")
