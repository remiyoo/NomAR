import argparse
import io
import json
import os
import time

from pathlib import Path

import requests
from PIL import Image, ImageOps

from eval.translation_benchmark import (
    metrics,
    edit_distance,
    MODEL,
)


def prepare_image(sample):
    with Image.open(sample["image_path"]) as image:

        if sample.get("points"):
            image = image.convert("RGB")

            points = json.loads(sample["points"])

            xs = [p[0] for p in points]
            ys = [p[1] for p in points]

            image = image.crop((
                int(min(xs)),
                int(min(ys)),
                int(max(xs)),
                int(max(ys)),
            ))

            image = ImageOps.expand(
                image,
                border=8,
                fill="white",
            )

        else:
            image = ImageOps.exif_transpose(
                image
            ).convert("RGB")

        image.thumbnail((1280, 1280))

        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=90)

        return buf.getvalue()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--baseline", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int)

    args = parser.parse_args()

    api = os.environ["NOMAR_API_URL"].rstrip("/")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    with open(args.baseline, encoding="utf-8") as f:
        baseline = [
            json.loads(line)
            for line in f
            if line.strip()
        ]

    # Chỉ giữ mẫu đã căn chỉnh được ảnh.
    samples = [
        row for row in baseline
        if row.get("points")
        or row["group"] == "Hoanh phi"
    ]

    if args.limit is not None:
        samples = samples[:args.limit]

    if not samples:
        raise RuntimeError("No eligible images")

    results = []
    problems = []

    with requests.Session() as session:

        response = session.get(
            f"{api}/info",
            timeout=30,
        )

        response.raise_for_status()
        info = response.json()

        if (
            info.get("mock") is not False
            or info.get("backend") != "paddle"
            or not str(
                info.get("actual_device", "")
            ).startswith("gpu")
        ):
            raise RuntimeError("Real GPU OCR required")

        for i, sample in enumerate(samples, 1):
            try:
                image_bytes = prepare_image(sample)

                start = time.perf_counter()

                response = session.post(
                    f"{api}/ocr",
                    params={
                        "huong": "phai_sang_trai",
                    },
                    files={
                        "file": (
                            "sample.jpg",
                            image_bytes,
                            "image/jpeg",
                        ),
                    },
                    timeout=120,
                )

                response.raise_for_status()
                ocr = response.json()

                if ocr.get("mock") is not False:
                    raise RuntimeError("Unexpected mock OCR")

                ocr_text = ocr["text"].strip()

                translation = ""

                translation_ms = None
                truncated = False

                if ocr_text:
                    response = session.post(
                        f"{api}/translate",
                        json={"text": ocr_text},
                        timeout=120,
                    )

                    response.raise_for_status()
                    data = response.json()

                    if data.get("model") != MODEL:
                        raise RuntimeError("Unexpected model")

                    if data.get("source") != ocr_text:
                        raise RuntimeError("Source mismatch")

                    translation = data["translation"]
                    translation_ms = data.get("latency_ms")
                    truncated = data.get("truncated", False)

                results.append({
                    **sample,
                    "translation_only_prediction": (
                        sample["prediction"]
                    ),
                    "ocr_text": ocr_text,
                    "prediction": translation,
                    "ocr_inference_ms": ocr.get("inference_ms"),
                    "translation_latency_ms": translation_ms,
                    "empty_ocr": not bool(ocr_text),
                    "truncated": truncated,
                    "pipeline_total_ms": round(
                        (time.perf_counter() - start) * 1000,
                        2,
                    ),
                })

            except Exception as exc:
                problems.append({
                    "id": sample["id"],
                    "error_type": type(exc).__name__,
                })

            print(
                f"{i}/{len(samples)} processed | "
                f"Success: {len(results)} | "
                f"Errors: {len(problems)}"
            )

    matched_ids = {r["id"] for r in results}

    matched_baseline = [
        r for r in samples
        if r["id"] in matched_ids
    ]

    ocr_errors = sum(
        edit_distance(
            r["ocr_text"],
            r["source_text"],
        )
        for r in results
    )

    source_chars = sum(
        len(r["source_text"])
        for r in results
    )

    report = {
        "status": (
            "INCOMPLETE" if problems
            else "SMOKE" if args.limit is not None
            else "COMPLETE"
        ),
        "mode": "ocr_to_translation",
        "translation_model": MODEL,
        "ocr_models": info.get("models"),
        "device": info.get("actual_device"),
        "gpu": info.get("gpu_name"),
        "expected_samples": len(samples),
        "successful_samples": len(results),
        "empty_ocr": sum(
            r["empty_ocr"] for r in results
        ),
        "ocr_cer": (
            ocr_errors / source_chars
            if source_chars else None
        ),
        "translation_only": metrics(matched_baseline),
        "end_to_end": metrics(results),
        "problems": problems,
    }

    (out / "summary.json").write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    with (out / "predictions.jsonl").open(
        "w", encoding="utf-8"
    ) as f:
        for row in results:
            f.write(
                json.dumps(
                    row,
                    ensure_ascii=False,
                ) + "\n"
            )

    print(json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()