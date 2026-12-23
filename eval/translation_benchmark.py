import argparse
import csv
import json
import os
import unicodedata

from pathlib import Path

import requests
import sacrebleu


MODEL = "erax-ai/EraX-Translator-V1.0"


def normalize(text):
    return unicodedata.normalize("NFC", text).strip()


def edit_distance(a, b):
    prev = list(range(len(b) + 1))

    for i, x in enumerate(a, 1):
        curr = [i]

        for j, y in enumerate(b, 1):
            curr.append(min(
                curr[j - 1] + 1,
                prev[j] + 1,
                prev[j - 1] + (x != y),
            ))

        prev = curr

    return prev[-1]


def metrics(rows):
    if not rows:
        return None

    refs = [
        normalize(r["reference_vi"])
        for r in rows
    ]

    preds = [
        normalize(r["prediction"])
        for r in rows
    ]

    char_errors = sum(
        edit_distance(p, r)
        for p, r in zip(preds, refs)
    )

    word_errors = sum(
        edit_distance(p.split(), r.split())
        for p, r in zip(preds, refs)
    )

    chars = sum(len(r) for r in refs)

    words = sum(len(r.split()) for r in refs)

    return {
        "samples": len(rows),
        "cer": char_errors / max(chars, 1),
        "wer": word_errors / max(words, 1),
        "exact_match": sum(
            p == r for p, r in zip(preds, refs)
        ) / len(rows),
        "bleu": sacrebleu.corpus_bleu(
            preds, [refs]
        ).score,
        "chrf": sacrebleu.corpus_chrf(
            preds, [refs]
        ).score,
        "truncated": sum(
            bool(r.get("truncated")) for r in rows
        ),
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--labels",
        default="data/translation/nom_benchmark.csv",
    )

    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int)

    args = parser.parse_args()

    api = os.environ.get(
        "NOMAR_API_URL", ""
    ).strip().rstrip("/")

    if not api:
        raise RuntimeError("Missing NOMAR_API_URL")

    labels = Path(args.labels)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    with labels.open(
        encoding="utf-8-sig", newline=""
    ) as f:
        samples = list(csv.DictReader(f))

    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be positive")

        samples = samples[:args.limit]

    if not samples:
        raise RuntimeError("Empty benchmark dataset")

    results = []
    problems = []

    with requests.Session() as session:
        for i, sample in enumerate(samples, 1):
            source = sample["source_text"].strip()

            try:
                response = session.post(
                    f"{api}/translate",
                    json={"text": source},
                    timeout=120,
                )

                response.raise_for_status()

                data = response.json()

                if data.get("source") != source:
                    raise ValueError("Source mismatch")

                if data.get("model") != MODEL:
                    raise ValueError("Unexpected model")

                prediction = data.get("translation")

                if (
                    not isinstance(prediction, str)
                    or not prediction.strip()
                ):
                    raise ValueError("Empty prediction")

                results.append({
                    **sample,
                    "prediction": prediction,
                    "latency_ms": data.get("latency_ms"),
                    "input_tokens": data.get("input_tokens"),
                    "output_tokens": data.get("output_tokens"),
                    "truncated": data.get("truncated", False),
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

    groups = sorted({
        r["group"] for r in samples
    })

    report = {
        "status": (
            "INCOMPLETE" if problems
            else "SMOKE" if args.limit is not None
            else "COMPLETE"
        ),
        "model": MODEL,
        "mode": "translation_only",
        "reference_status": sorted({
            r["reference_status"] for r in samples
        }),
        "sacrebleu_version": sacrebleu.__version__,
        "expected_samples": len(samples),
        "successful_samples": len(results),
        "success_rate": len(results) / len(samples),

        "overall": metrics(results),

        "by_group": {
            group: metrics([
                r for r in results
                if r["group"] == group
            ])
            for group in groups
        },

        "with_pua": metrics([
            r for r in results
            if r.get("has_pua", "").lower() == "true"
        ]),

        "without_pua": metrics([
            r for r in results
            if r.get("has_pua", "").lower() == "false"
        ]),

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
                json.dumps(row, ensure_ascii=False) + "\n"
            )

    print(json.dumps(
        report,
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()