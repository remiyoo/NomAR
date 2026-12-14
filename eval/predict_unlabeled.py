"""Chạy OCR trên ảnh KHÔNG có nhãn (ví dụ test-set/real-images/). Chỉ ghi dự đoán, KHÔNG tính CER.

  python -m eval.predict_unlabeled --api URL --images data/test-set/real-images --out results/

Không coi đầu ra là ground truth: đây chỉ là dự đoán để phân tích lỗi; mọi thứ ở đây có trạng thái UNLABELED.
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

from .client import HttpClient, resize_bytes

EXT = {".jpg", ".jpeg", ".png"}


def main(argv=None, client=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--api")
    ap.add_argument("--images", required=True)
    ap.add_argument("--huong", default="phai_sang_trai")
    ap.add_argument("--max-side", type=int, default=0)
    ap.add_argument("--out", default="results")
    a = ap.parse_args(argv)
    client = client or HttpClient(a.api)
    info = client.info()
    files = sorted(p for p in Path(a.images).iterdir() if p.suffix.lower() in EXT)
    rows, problems = [], []
    for p in files:
        try:
            data, _ = resize_bytes(p.read_bytes(), a.max_side)
            d = client.ocr(data, a.huong, p.name)
        except Exception as e:
            problems.append(f"{p.name}: {type(e).__name__}: {e}")
            rows.append({"image": p.name, "label_status": "UNLABELED", "error": str(e)})
            continue
        rows.append({
            "image": p.name, "label_status": "UNLABELED", "error": None,
            "pred_text": d.get("text", ""), "phien_am": d.get("phien_am", ""),
            "n_boxes": len(d.get("boxes", [])), "image_width": d.get("image_width"),
            "image_height": d.get("image_height"), "server_ms": d.get("server_ms"),
            "inference_ms": d.get("inference_ms"), "request_total_ms": d.get("request_total_ms"),
            "client_overhead_ms": d.get("client_overhead_ms"), "mock": d.get("mock"),
            "boxes": [{"text": b["text"], "doc_text": b["doc_text"], "score": b["score"],
                       "points": b["points"]} for b in d.get("boxes", [])],
        })
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    payload = {"status": "UNLABELED_PREDICTIONS", "timestamp_utc": stamp, "info": info,
               "images_dir": str(a.images), "rows": rows, "problems": problems}
    base = out / f"unlabeled_predictions_{stamp}"
    base.with_suffix(".json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# Dự đoán OCR trên ảnh KHÔNG có nhãn — {len(rows)} ảnh", "",
             "> Không có ground truth: không tính CER; không coi là đúng/sai đã xác nhận.", "",
             "| ảnh | số khung | dự đoán | phiên âm | server_ms | lỗi |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['image']} | {r.get('n_boxes', '—')} | {r.get('pred_text', '')} | "
                     f"{r.get('phien_am', '')} | {r.get('server_ms', '—')} | {r.get('error') or ''} |")
    base.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"unlabeled: {len(rows)} ảnh, lỗi={len(problems)} -> {base}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
