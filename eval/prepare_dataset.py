"""Audit and prepare NomNaOCR validation dataset."""

import json
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

from .labels import iter_nomna_pages


PAGES = Path("data/NomNaOCR/Pages")
VALIDATION = PAGES / "PaddleOCR-Validate.txt"
TRAIN = PAGES / "PaddleOCR-Train.txt"

OLD_TEST = Path("data/test-set/imgs")
OUTPUT = Path("results/dataset")


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def polygon_area(points):
    """Calculate polygon area using the shoelace formula."""
    n = len(points)

    return abs(
        sum(
            points[i][0] * points[(i + 1) % n][1]
            - points[(i + 1) % n][0] * points[i][1]
            for i in range(n)
        )
    ) / 2


def audit_dataset():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    stats = Counter()
    groups = defaultdict(Counter)

    manifest = []
    problems = []
    seen_hashes = {}

    print("Loading training image paths...")

    train_paths = {
        PAGES / line.split("\t", 1)[0]
        for line in TRAIN.read_text(
            encoding="utf-8-sig"
        ).splitlines()
        if line.strip()
    }

    print("Checking training image hashes...")

    train_hashes = {
        file_hash(p)
        for p in train_paths
        if p.is_file()
    }

    stats["missing_train_images"] = sum(
        not p.is_file() for p in train_paths
    )

    old_test_hashes = {
        file_hash(p)
        for p in OLD_TEST.glob("*.jpg")
    }

    print("Auditing validation dataset...")

    for image_path, annotations in iter_nomna_pages(VALIDATION):

        group = image_path.relative_to(PAGES).parts[0]

        stats["images"] += 1
        groups[group]["images"] += 1

        try:
            with Image.open(image_path) as img:
                img.load()
                width, height = img.size

        except OSError as e:
            stats["unreadable_images"] += 1

            problems.append({
                "image": image_path.as_posix(),
                "error": str(e)
            })
            continue

        digest = file_hash(image_path)

        if digest in seen_hashes:
            stats["duplicate_images"] += 1

            problems.append({
                "image": image_path.as_posix(),
                "error": "duplicate_image",
                "duplicate_of": seen_hashes[digest]
            })

        seen_hashes[digest] = image_path.as_posix()

        if digest in train_hashes:
            stats["train_overlap"] += 1

            problems.append({
                "image": image_path.as_posix(),
                "error": "train_overlap"
            })

        if digest in old_test_hashes:
            stats["old_test_overlap"] += 1

            problems.append({
                "image": image_path.as_posix(),
                "error": "old_test_overlap"
            })

        prepared_annotations = []

        for idx, ann in enumerate(annotations):

            points = ann["points"]
            text = ann["transcription"]

            stats["annotations"] += 1
            groups[group]["annotations"] += 1

            ignored = text.strip() == "###"

            if ignored:
                stats["ignored"] += 1
                groups[group]["ignored"] += 1

            if not text.strip():
                stats["empty_text"] += 1

            out_of_bounds = any(
                x < 0 or x > width or
                y < 0 or y > height
                for x, y in points
            )

            zero_area = polygon_area(points) == 0

            if out_of_bounds:
                stats["out_of_bounds"] += 1

            if zero_area:
                stats["zero_area"] += 1

            valid_geometry = not out_of_bounds and not zero_area

            if not valid_geometry:
                problems.append({
                    "image": image_path.as_posix(),
                    "annotation_index": idx,
                    "points": points,
                    "out_of_bounds": out_of_bounds,
                    "zero_area": zero_area
                })

            if valid_geometry and not ignored and text.strip():
                stats["usable_annotations"] += 1
                groups[group]["usable_annotations"] += 1

            prepared_annotations.append({
                "transcription": text,
                "points": points,
                "ignored": ignored,
                "valid_geometry": valid_geometry
            })

        manifest.append({
            "image": image_path.as_posix(),
            "group": group,
            "width": width,
            "height": height,
            "sha256": digest,
            "annotations": prepared_annotations
        })

        if stats["images"] % 100 == 0:
            print(f"Processed {stats['images']} images")

    summary = {
        "source": VALIDATION.as_posix(),
        "source_sha256": file_hash(VALIDATION),
        "split": "validation",
        "label_status": "UNVERIFIED",
        "statistics": dict(stats),
        "groups": {
            name: dict(values)
            for name, values in sorted(groups.items())
        },
        "n_problems": len(problems)
    }

    with (OUTPUT / "manifest.jsonl").open(
        "w", encoding="utf-8"
    ) as f:
        for record in manifest:
            f.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    (OUTPUT / "dataset_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    (OUTPUT / "problems.json").write_text(
        json.dumps(problems, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n===== DATASET AUDIT =====")

    for key in [
        "images",
        "annotations",
        "ignored",
        "usable_annotations",
        "empty_text",
        "unreadable_images",
        "out_of_bounds",
        "zero_area",
        "duplicate_images",
        "train_overlap",
        "old_test_overlap",
        "missing_train_images"
    ]:
        print(f"{key}: {stats[key]}")

    print("\n===== GROUP DISTRIBUTION =====")

    for name, values in sorted(groups.items()):
        print(
            f"{name}: "
            f"{values['images']} images, "
            f"{values['annotations']} annotations"
        )

    print(f"\nProblems: {len(problems)}")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    audit_dataset()