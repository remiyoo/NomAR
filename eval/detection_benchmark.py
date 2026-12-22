import argparse
import hashlib
import io
import json
import random
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

from eval.detection_eval import agg, score_page
from server.ocr_backend import PaddleBackend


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

    if not pages or not 0 <= args.limit <= len(pages):
        parser.error("Invalid manifest or limit")

    total = len(pages)

    if args.limit:
        pages = random.Random(args.seed).sample(
            pages, args.limit
        )

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)

    backend = PaddleBackend(device="gpu:0")
    info = backend.info()

    if info["mock"] or info["device_label"] != "GPU":
        raise RuntimeError("GPU backend is not verified")

    rows, problems = [], []

    with (out / "predictions.jsonl").open(
        "w", encoding="utf-8"
    ) as f:

        for idx, page in enumerate(pages, 1):

            try:
                raw = Path(page["image"]).read_bytes()

                if hashlib.sha256(raw).hexdigest() != page["sha256"]:
                    raise ValueError("Image hash mismatch")

                with Image.open(io.BytesIO(raw)) as im:

                    if im.size != (page["width"], page["height"]):
                        raise ValueError("Image dimension mismatch")

                    rgb = np.asarray(im.convert("RGB"))

                bgr = np.ascontiguousarray(
                    rgb[:, :, ::-1]
                )

                polygons = backend.detect_polygons(bgr)

                row = score_page(
                    page, polygons, thr=0.5
                )

                rows.append(row)

                f.write(json.dumps({
                    **row,
                    "polygons": polygons
                }, ensure_ascii=False) + "\n")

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

    groups = sorted({
        row["condition"] for row in rows
    })

    result = {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "status": "INCOMPLETE" if problems else (
            "SMOKE" if len(pages) < total else "COMPLETE"
        ),

        "manifest_sha256": hashlib.sha256(
            manifest
        ).hexdigest(),

        "label_status": "UNVERIFIED",
        "prediction_source": "dt_polys",
        "iou_type": "bounding_rectangle",
        "iou_threshold": 0.5,

        "seed": args.seed,
        "dataset_images": total,
        "requested_images": len(pages),

        "info": info,
        "overall": agg(rows),

        "ignored_gt": sum(
            r["ignored_gt"] for r in rows
        ),

        "ignored_pred": sum(
            r["ignored_pred"] for r in rows
        ),

        "by_group": {
            g: agg([
                r for r in rows
                if r["condition"] == g
            ])
            for g in groups
        },

        "problems": problems
    }

    (out / "summary.json").write_text(
        json.dumps(
            result, ensure_ascii=False, indent=2
        ),
        encoding="utf-8"
    )

    print(json.dumps(result["overall"], indent=2))
    print("Status:", result["status"])
    print("Problems:", len(problems))
    print("Output:", out)

    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()