"""Đo Detection (Precision, Recall, F1, IoU) của /ocr so với khung trong data/test-set/Label.txt.

Cách chạy (ở gốc repo, server GPU đang chạy, URL là URL tunnel của phiên đó):
    python3 -m eval.detection_eval --server https://<url-tunnel> [--iou 0.5] [--include-photometric]

- Chỉ dùng ảnh gốc theo mặc định: khung trong Label.txt vẽ cho ảnh gốc. Ảnh biến thể rotate/perspective
  làm đổi hình học nên KHÔNG dùng được nhãn khung này. blur/exposure/glare_noise giữ nguyên hình học,
  chỉ thêm khi có --include-photometric.
- Gửi ảnh nguyên byte (không thu nhỏ) để tọa độ dự đoán cùng hệ pixel với nhãn.
- Từ chối chạy nếu /info không trả về hoặc backend là mock (kết quả MOCK không được vào số liệu thật).
- IoU tính trên hình chữ nhật bao của mỗi khung. Ghép 1-1 tham lam theo IoU giảm dần.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .client import HttpClient

PHOTOMETRIC = ("_blur", "_exposure", "_glare_noise")


def rect(points):
    xs = [float(p[0]) for p in points]
    ys = [float(p[1]) for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def match(preds, gts, thr, *, return_used=False):
    pairs = sorted(((iou(p, g), i, j) for i, p in enumerate(preds) for j, g in enumerate(gts)), reverse=True)
    used_p, used_g, hits = set(), set(), []
    for v, i, j in pairs:
        if v < thr:
            break
        if i in used_p or j in used_g:
            continue
        used_p.add(i)
        used_g.add(j)
        hits.append(v)
    return (hits, used_p) if return_used else hits

def score_page(page, polygons, thr=0.5):
    """Đánh giá Detection trên một trang NomNaOCR."""

    gt, ignore = [], []

    for a in page["annotations"]:

        if not a["valid_geometry"]:
            raise ValueError(page["image"])

        target = ignore if a["ignored"] else gt
        target.append(rect(a["points"]))

    preds = [rect(poly) for poly in polygons]

    hits, used = match(
        preds,
        gt,
        thr,
        return_used=True
    )

    skipped = sum(
        i not in used
        and not any(iou(p, g) >= thr for g in gt)
        and any(iou(p, g) >= thr for g in ignore)
        for i, p in enumerate(preds)
    )

    return {
        "image": page["image"],
        "condition": page["group"],
        "gt": len(gt),
        "pred": len(preds) - skipped,
        "tp": len(hits),
        "iou_matched": hits,
        "ignored_gt": len(ignore),
        "ignored_pred": skipped,
    }

def load_label_boxes(label_txt):
    """Trả dict stem -> danh sách hình chữ nhật (bỏ khung difficult? KHÔNG: giữ tất cả, như CER)."""
    out = {}
    for line in Path(label_txt).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rel, payload = line.split("\t", 1)
        out[Path(rel).stem] = [rect(a["points"]) for a in json.loads(payload)]
    return out


def collect_images(root, stems, include_photometric):
    items = []
    for stem in sorted(stems):
        orig = root / "imgs" / f"{stem}.jpg"
        if orig.is_file():
            items.append((orig, stem, "original"))
        if include_photometric:
            for suf in PHOTOMETRIC:
                p = root / "synths" / f"{stem}{suf}.jpg"
                if p.is_file():
                    items.append((p, stem, suf.lstrip("_")))
    return items


def run(client, items, gts, thr):
    rows, problems = [], []
    for path, stem, cond in items:
        try:
            d = client.ocr(path.read_bytes(), "phai_sang_trai", path.name)
            preds = [rect(b["points"]) for b in d.get("boxes", [])]
        except Exception as e:  # ghi lại, không bỏ qua âm thầm
            problems.append(f"{path.name}: {type(e).__name__}: {e}")
            continue
        hits = match(preds, gts[stem], thr)
        rows.append({"image": path.name, "condition": cond, "tp": len(hits), "pred": len(preds),
                     "gt": len(gts[stem]), "iou_matched": [round(h, 4) for h in hits],
                     "image_width": d.get("image_width"), "image_height": d.get("image_height")})
    return rows, problems


def agg(rows):
    tp = sum(r["tp"] for r in rows)
    npred = sum(r["pred"] for r in rows)
    ngt = sum(r["gt"] for r in rows)
    ious = [v for r in rows for v in r["iou_matched"]]
    p = tp / npred if npred else 0.0
    r_ = tp / ngt if ngt else 0.0
    f1 = 2 * p * r_ / (p + r_) if p + r_ else 0.0
    return {"images": len(rows), "tp": tp, "pred_boxes": npred, "gt_boxes": ngt, "precision": p,
            "recall": r_, "f1": f1, "mean_iou_matched": sum(ious) / len(ious) if ious else 0.0}


def render(result):
    h, a = result["header"], result["overall"]
    pct = lambda x: f"{x * 100:.2f}%"
    o = ["# Detection — Precision / Recall / F1 / IoU (nhãn khung UNVERIFIED, chỉ tham khảo)", "",
         f"- Thời điểm: {h['timestamp_utc']} · ngưỡng ghép IoU ≥ {h['iou_threshold']} · ghép 1-1 tham lam, IoU trên hình chữ nhật bao",
         f"- Server: backend {h['info'].get('backend')} · thiết bị {h['info'].get('device_label')} · {h['info'].get('gpu_name')} · mock={h['info'].get('mock')}",
         f"- Nhãn: {h['labels']} · ảnh gửi nguyên kích thước; chỉ điều kiện: {', '.join(h['conditions'])}", "",
         "| Nhóm | Ảnh | TP | Khung dự đoán | Khung nhãn | Precision | Recall | F1 | IoU TB (cặp ghép) |", "|---|---|---|---|---|---|---|---|---|"]
    for name, g in [("Tất cả", a)] + sorted(result["by_condition"].items()):
        o.append(f"| {name} | {g['images']} | {g['tp']} | {g['pred_boxes']} | {g['gt_boxes']} | {pct(g['precision'])} | "
                 f"{pct(g['recall'])} | {pct(g['f1'])} | {g['mean_iou_matched']:.3f} |")
    o += ["", "Ghi chú: gộp micro trên toàn bộ ảnh. Nhãn khung chưa được người kiểm chứng. Khung nhãn là khung từng dòng; "
          "nếu model tách/gộp dòng khác cách gán nhãn thì IoU thấp dù chữ đọc đúng.", ""]
    if result["problems"]:
        o += ["## Lỗi", ""] + [f"- {p}" for p in result["problems"]]
    return "\n".join(o)


def main(argv=None, client=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", help="URL gốc của server (bắt buộc nếu không truyền client)")
    ap.add_argument("--root", default="data/test-set")
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--include-photometric", action="store_true")
    ap.add_argument("--out-dir", default="results/detection")
    args = ap.parse_args(argv)
    client = client or HttpClient(args.server)
    info = client.info()
    if not info:
        sys.exit("Không gọi được /info: dừng (kiểm tra URL tunnel với curl -i <URL>/health).")
    if info.get("mock"):
        sys.exit("Backend là MOCK: dừng, kết quả MOCK không được dùng làm số liệu thật.")
    root = Path(args.root)
    gts = load_label_boxes(root / "Label.txt")
    items = collect_images(root, gts, args.include_photometric)
    rows, problems = run(client, items, gts, args.iou)
    conds = sorted({r["condition"] for r in rows})
    result = {"header": {"timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "iou_threshold": args.iou, "labels": str(root / "Label.txt"), "conditions": conds, "info": info},
              "overall": agg(rows), "by_condition": {c: agg([r for r in rows if r["condition"] == c]) for c in conds},
              "rows": rows, "problems": problems}
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    (out / f"detection_{tag}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    md = render(result)
    (out / f"detection_{tag}.md").write_text(md, encoding="utf-8")
    print(md)
    return result


if __name__ == "__main__":
    main()
