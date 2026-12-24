import argparse
import hashlib
import io
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image
from opencc import OpenCC

from server.ocr_backend import PaddleBackend
from server.ordering import sap_thu_tu

from eval.cer import cer_micro
from eval.normalize import normalize, CONFIGS
from eval.detection_eval import rect, iou


def evaluate_page(page, backend, s2t):

    raw = Path(page["image"]).read_bytes()

    if hashlib.sha256(raw).hexdigest() != page["sha256"]:
        raise ValueError("Image hash mismatch")

    with Image.open(io.BytesIO(raw)) as im:

        if im.size != (page["width"], page["height"]):
            raise ValueError("Image dimension mismatch")

        rgb = np.asarray(im.convert("RGB"))

    bgr = np.ascontiguousarray(rgb[:, :, ::-1])

    raw_boxes = backend.predict(bgr)

    valid = [
        a for a in page["annotations"]
        if not a["ignored"] and a["valid_geometry"]
    ]

    ignored = [
        a for a in page["annotations"]
        if a["ignored"]
    ]

    gt = "".join(a["transcription"] for a in valid)

    valid_rects = [rect(a["points"]) for a in valid]
    ignored_rects = [rect(a["points"]) for a in ignored]

    filtered = []

    for box in raw_boxes:

        r = rect(box["points"])

        matches_valid = any(
            iou(r, v) >= 0.5 for v in valid_rects
        )

        matches_ignored = any(
            iou(r, v) >= 0.5 for v in ignored_rects
        )

        if matches_ignored and not matches_valid:
            continue

        filtered.append(box)

    boxes, pred = sap_thu_tu(
        filtered,
        "phai_sang_trai"
    )

    _, pred_all = sap_thu_tu(
        raw_boxes,
        "phai_sang_trai"
    )

    before_reversal = "".join(
        b["text"] for b in boxes
    )

    metrics = {
        "raw": [gt, pred],
        "raw_all_predictions": [gt, pred_all],
        "before_reversal_raw": [gt, before_reversal]
    }

    for name, cfg in CONFIGS.items():

        metrics[name] = [
            normalize(gt, s2t=s2t, **cfg),
            normalize(pred, s2t=s2t, **cfg)
        ]

    return {
        "image": page["image"],
        "group": page["group"],
        "gt": gt,
        "pred": pred,
        "pred_all": pred_all,
        "ignored_gt": len(ignored),
        "ignored_predictions": (
            len(raw_boxes) - len(filtered)
        ),
        "n_boxes": len(filtered),
        "boxes": boxes,
        "metrics": metrics
    }


def aggregate(rows):

    result = {"images": len(rows)}

    names = {
        key
        for row in rows
        for key in row["metrics"]
    }

    for name in sorted(names):

        result[name] = cer_micro(
            row["metrics"][name]
            for row in rows
            if name in row["metrics"]
        )

    return result


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--manifest",
        default="results/dataset/manifest.jsonl"
    )
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", required=True)

    args = parser.parse_args()

    manifest = Path(args.manifest).read_bytes()

    pages = [
        json.loads(line)
        for line in manifest.decode("utf-8").splitlines()
        if line.strip()
    ]

    total = len(pages)

    if not pages or not 0 <= args.limit <= total:
        raise ValueError("Invalid manifest or limit")

    if args.limit:
        pages = random.Random(args.seed).sample(
            pages, args.limit
        )

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)

    backend = PaddleBackend(device="gpu:0")
    info = backend.info()

    if info["mock"] or info["device_label"] != "GPU":
        raise RuntimeError("GPU inference not verified")

    s2t = OpenCC("s2t").convert

    rows = []
    problems = []

    with (out / "predictions.jsonl").open(
        "w", encoding="utf-8"
    ) as f:

        for idx, page in enumerate(pages, 1):

            try:

                row = evaluate_page(
                    page, backend, s2t
                )

                rows.append(row)

                f.write(
                    json.dumps(
                        row, ensure_ascii=False
                    ) + "\n"
                )

                f.flush()

            except Exception as exc:

                problems.append({
                    "image": page["image"],
                    "error": str(exc)
                })

            if idx % 20 == 0 or idx == len(pages):
                print(
                    f"{idx}/{len(pages)} processed",
                    flush=True
                )

    groups = sorted({r["group"] for r in rows})

    result = {
        "status": "INCOMPLETE" if problems else (
            "SMOKE" if len(pages) < total
            else "COMPLETE"
        ),
        "label_status": "UNVERIFIED",
        "manifest_sha256": hashlib.sha256(
            manifest
        ).hexdigest(),
        "seed": args.seed,
        "requested_images": len(pages),
        "info": info,

        "overall": aggregate(rows),

        "without_ignored_regions": aggregate([
            r for r in rows if r["ignored_gt"] == 0
        ]),

        "by_group": {
            g: aggregate([
                r for r in rows if r["group"] == g
            ])
            for g in groups
        },

        "problems": problems
    }

    (out / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(result["overall"], indent=2))
    print("Status:", result["status"])
    print("Problems:", len(problems))

    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()