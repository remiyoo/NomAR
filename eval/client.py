"""Client HTTP cho /info và /ocr, dùng chung cho run_eval và latency_sweep."""
import io
import time

import requests
from PIL import Image


def resize_bytes(data, max_side):
    """Thu nhỏ ảnh (cạnh dài <= max_side) và mã hóa JPEG q90. max_side falsy = gửi nguyên byte gốc."""
    if not max_side:
        return data, None
    im = Image.open(io.BytesIO(data))
    w, h = im.size
    s = min(1.0, max_side / max(w, h))
    if s < 1.0:
        im = im.convert("RGB").resize((round(w * s), round(h * s)), Image.LANCZOS)
    else:
        im = im.convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    return buf.getvalue(), im.size


class HttpClient:
    def __init__(self, base, timeout=180):
        self.base = base.rstrip("/")
        self.timeout = timeout

    def info(self):
        try:
            r = requests.get(self.base + "/info", timeout=30)
            r.raise_for_status()
            return r.json()
        except Exception:
            return None

    def ocr(self, image_bytes, huong="phai_sang_trai", name="a.jpg"):
        t0 = time.perf_counter()
        r = requests.post(self.base + "/ocr", files={"file": (name, image_bytes, "image/jpeg")},
                          params={"huong": huong}, timeout=self.timeout)
        total = (time.perf_counter() - t0) * 1000
        r.raise_for_status()
        d = r.json()
        return annotate(d, total)


def annotate(d, request_total_ms):
    """Thêm request_total_ms và client_overhead_ms (= total - server_ms; KHÔNG phải độ trễ mạng riêng)."""
    d["request_total_ms"] = round(request_total_ms, 1)
    if isinstance(d.get("server_ms"), (int, float)):
        d["client_overhead_ms"] = round(request_total_ms - d["server_ms"], 1)
    return d
