import csv
import json
import random
import re
import unicodedata

from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path("data/NomNaOCR")
PAGES = ROOT / "Pages"
RAW = ROOT / "Raw"

OUT = Path("data/translation/nom_benchmark.csv")

SEED = 42

QUOTAS = {
    "Luc Van Tien": 20,
    "Tale of Kieu 1866": 10,
    "Tale of Kieu 1871": 10,
    "Tale of Kieu 1872": 10,
}


def source_key(text):
    return "".join(text.split())


def reference_key(text):
    text = unicodedata.normalize("NFC", text).casefold()

    return "".join(
        c for c in text
        if c.isalnum()
    )


def has_unknown(text):
    return bool(
        re.search(r"\[UNK\]|\[\?\]|�|###", text, re.I)
    )


def has_pua(text):
    return any(
        unicodedata.category(c) == "Co"
        for c in text
    )


def load_parallel_pages(group):
    path = RAW / group / "automa.json"

    records = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    pages = defaultdict(lambda: defaultdict(set))

    for record in records:
        filename = Path(record["url"]).name

        lines = record["text"].splitlines()

        if len(lines) % 2 != 0:
            continue

        for i in range(0, len(lines), 2):
            source = lines[i].strip()
            target = lines[i + 1].strip()

            if not source or not target:
                continue

            if has_unknown(source) or has_unknown(target):
                continue

            pages[filename][source_key(source)].add(target)

    return pages


def main():
    rng = random.Random(SEED)

    parallel = {
        group: load_parallel_pages(group)
        for group in QUOTAS
    }

    candidates = defaultdict(list)
    rejected = Counter()

    label_file = PAGES / "PaddleOCR-Validate.txt"

    for line in label_file.read_text(
        encoding="utf-8-sig"
    ).splitlines():

        if not line.strip():
            continue

        rel_path, annotations_json = line.split("\t", 1)

        rel_path = rel_path.replace("\\", "/")
        rel = Path(rel_path)

        group = rel.parts[0]

        if group not in QUOTAS:
            continue

        image_path = PAGES / rel

        if not image_path.is_file():
            rejected["missing_image"] += 1
            continue

        page_pairs = parallel[group].get(rel.name, {})

        annotations = json.loads(annotations_json)

        source_counts = Counter(
            source_key(a["transcription"])
            for a in annotations
        )

        for index, annotation in enumerate(annotations):
            source = annotation["transcription"].strip()

            if not source or has_unknown(source):
                rejected["invalid_source"] += 1
                continue

            if annotation.get("difficult"):
                rejected["difficult"] += 1
                continue

            key = source_key(source)

            if source_counts[key] != 1:
                rejected["ambiguous_region"] += 1
                continue

            references = page_pairs.get(key, set())

            if len(references) != 1:
                rejected["missing_or_ambiguous_reference"] += 1
                continue

            reference = next(iter(references))

            candidates[group].append({
                "id": f"{group}_{rel.stem}_{index}",
                "group": group,
                "task": "nom_to_quoc_ngu",
                "image_path": image_path.as_posix(),
                "source_text": source,
                "reference_vi": reference,
                "points": json.dumps(annotation["points"]),
                "has_pua": has_pua(source),
                "reference_source": (
                    RAW / group / "automa.json"
                ).as_posix(),
                "reference_status": "DATASET_UNVERIFIED",
                "split": "validation",
            })

    selected = []

    seen_sources = set()
    seen_references = set()

    for group, quota in QUOTAS.items():
        rows = sorted(
            candidates[group],
            key=lambda x: x["id"],
        )

        rng.shuffle(rows)

        accepted = 0

        for row in rows:
            src = source_key(row["source_text"])
            ref = reference_key(row["reference_vi"])

            if src in seen_sources or ref in seen_references:
                rejected["duplicate_content"] += 1
                continue

            seen_sources.add(src)
            seen_references.add(ref)

            selected.append(row)

            accepted += 1

            if accepted >= quota:
                break

        print(
            f"{group}: "
            f"{accepted}/{quota} selected "
            f"from {len(rows)} candidates"
        )

    if not selected:
        raise RuntimeError("No valid translation samples")

    OUT.parent.mkdir(parents=True, exist_ok=True)

    with OUT.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(selected[0].keys()),
        )

        writer.writeheader()
        writer.writerows(selected)

    print("\n===== TRANSLATION DATASET =====")
    print("Seed:", SEED)
    print("Samples:", len(selected))
    print("Expected:", sum(QUOTAS.values()))

    print(
        "Samples containing PUA:",
        sum(row["has_pua"] for row in selected),
    )

    print("Groups:", dict(Counter(
        row["group"] for row in selected
    )))

    print("Rejections:", dict(rejected))
    print("Output:", OUT)


if __name__ == "__main__":
    main()