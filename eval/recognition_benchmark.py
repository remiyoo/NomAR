import argparse
import hashlib
import io
import json
import random
from pathlib import Path

import numpy as np
from PIL import Image

from eval.cer import edit_distance
from server.ocr_backend import MODEL_REC, _own_gpu_mib


def crop_region(rgb, points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]

    x1, x2 = min(xs), max(xs)
    y1, y2 = min(ys), max(ys)

    crop = rgb[y1:y2, x1:x2]

    if crop.size == 0:
        raise ValueError("Empty crop")

    h, w = crop.shape[:2]

    if h / w >= 1.5:
        crop = np.rot90(crop)

    return np.ascontiguousarray(crop[:, :, ::-1])


def aggregate(rows):
    n_chars = sum(len(r["gt"]) for r in rows)
    errors = sum(r["edit_distance"] for r in rows)

    return {
        "regions": len(rows),
        "characters": n_chars,
        "edit_distance": errors,
        "cer_raw": errors / n_chars if n_chars else None,
        "exact_match": sum(
            r["gt"] == r["pred"] for r in rows
        ) / len(rows) if rows else None
    }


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

    import paddle
    import paddleocr
    from paddleocr import TextRecognition

    if not paddle.is_compiled_with_cuda():
        raise RuntimeError("CUDA unavailable")

    if paddle.device.cuda.device_count() < 1:
        raise RuntimeError("GPU unavailable")

    paddle.device.set_device("gpu:0")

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

    model = TextRecognition(
        model_name=MODEL_REC,
        device="gpu:0"
    )

    rows = []
    problems = []

    expected = sum(
        1
        for page in pages
        for a in page["annotations"]
        if not a["ignored"] and a["valid_geometry"]
    )

    with (out / "predictions.jsonl").open(
        "w", encoding="utf-8"
    ) as f:

        for idx, page in enumerate(pages, 1):

            try:
                raw = Path(page["image"]).read_bytes()

                if hashlib.sha256(raw).hexdigest() != page["sha256"]:
                    raise ValueError("Image hash mismatch")

                with Image.open(io.BytesIO(raw)) as im:
                    rgb = np.asarray(im.convert("RGB"))

                annotations = [
                    (i, a)
                    for i, a in enumerate(page["annotations"])
                    if not a["ignored"] and a["valid_geometry"]
                ]

                if not annotations:
                    continue

                crops = [
                    crop_region(rgb, a["points"])
                    for _, a in annotations
                ]

                predictions = list(model.predict(
                    input=crops,
                    batch_size=8
                ))

                if len(predictions) != len(annotations):
                    raise ValueError("Prediction count mismatch")

                for (ann_idx, ann), pred in zip(
                    annotations, predictions
                ):
                    gt = ann["transcription"]
                    text = str(pred["rec_text"])

                    row = {
                        "image": page["image"],
                        "group": page["group"],
                        "annotation_index": ann_idx,
                        "gt": gt,
                        "pred": text,
                        "score": float(pred["rec_score"]),
                        "edit_distance": edit_distance(gt, text)
                    }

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
                    f"{idx}/{len(pages)} pages, "
                    f"{len(rows)} regions",
                    flush=True
                )

    gpu_memory = _own_gpu_mib()

    complete = (
        not problems
        and len(rows) == expected
        and (gpu_memory or 0) > 0
    )

    status = (
        "INCOMPLETE" if not complete
        else "SMOKE" if len(pages) < total
        else "COMPLETE"
    )

    groups = sorted({r["group"] for r in rows})

    result = {
        "status": status,
        "model": MODEL_REC,
        "device": paddle.device.get_device(),
        "paddle_version": paddle.__version__,
        "paddleocr_version": paddleocr.__version__,
        "gpu_process_memory_mib": gpu_memory,
        "label_status": "UNVERIFIED",
        "manifest_sha256": hashlib.sha256(
            manifest
        ).hexdigest(),
        "seed": args.seed,
        "pages": len(pages),
        "expected_regions": expected,
        "crop_source": "ground_truth",
        "rotation": "90 CCW if height/width >= 1.5",
        "overall": aggregate(rows),
        "by_group": {
            group: aggregate([
                r for r in rows if r["group"] == group
            ])
            for group in groups
        },
        "problems": problems
    }

    (out / "summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))

    if not complete:
        raise SystemExit(1)


if __name__ == "__main__":
    main()