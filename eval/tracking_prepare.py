"""Tạo cache ảnh xám cho thí nghiệm theo dõi (results/tracking/_cache, không commit).

  python -m eval.tracking_prepare

Đọc ảnh nguồn data/nom/hoanh_phi/tnvnpf-ct-004.jpg (chỉ đọc) và ghi cache uint8 ảnh xám.
Hình chữ nhật tham chiếu nằm trong results/tracking/config.json (chú thích thủ công, không lấy từ OCR).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "nom" / "hoanh_phi" / "tnvnpf-ct-004.jpg"
CACHE = ROOT / "results" / "tracking" / "_cache"


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    a = np.asarray(Image.open(SRC).convert("L"), dtype=np.uint8)
    a.tofile(CACHE / "ct004_gray.u8")
    meta = {"w": int(a.shape[1]), "h": int(a.shape[0]), "dtype": "uint8",
            "source": "data/nom/hoanh_phi/tnvnpf-ct-004.jpg (grayscale, PIL convert L)"}
    (CACHE / "ct004_gray.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("ok", a.shape)


if __name__ == "__main__":
    main()
