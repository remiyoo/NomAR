import csv
import json
import random
import re

from pathlib import Path


ROOT = Path("data/NomNaOCR")
OUT = Path("data/translation/han_benchmark.csv")

rng = random.Random(42)

validation = set()

for line in (
    ROOT / "Pages/PaddleOCR-Validate.txt"
).read_text(encoding="utf-8-sig").splitlines():

    if line.strip():
        path = line.split("\t", 1)[0]
        validation.add(path.replace("\\", "/"))

rows = []

# 13 mẫu hoành phi
with open(
    "data/nom/label.csv",
    encoding="utf-8-sig",
    newline="",
) as f:

    for i, row in enumerate(csv.DictReader(f), 1):
        rows.append({
            "id": f"HP-{i:02d}",
            "group": "Hoanh phi",
            "source_text": row["nguyên văn"],
            "phien_am": row["phiên âm"],
            "reference_vi": "",
            "image_path": row["path"].replace("\\", "/"),
            "reference_status": "PENDING",
        })


# Hai câu từ mỗi nhóm Đại Việt sử ký toàn thư
seen = set()

for folder in sorted((ROOT / "Raw").glob("DVSKTT-*")):
    candidates = []

    valid_images = {
        Path(path).name: path
        for path in validation
        if path.split("/")[0] == folder.name
    }

    for file in sorted(folder.glob("*.json")):
        records = json.loads(
            file.read_text(encoding="utf-8-sig")
        )

        for record in records:
            name = Path(record["url"]).name

            if name not in valid_images:
                continue

            lines = record["text"].splitlines()

            if len(lines) % 2 != 0:
                continue

            for i in range(0, len(lines), 2):
                raw = lines[i].strip()
                phien_am = lines[i + 1].strip()

                if not re.search(
                    r"\[\d+[ab]\*\d+\*\d+\]\s*$",
                    raw,
                ):
                    continue

                source = re.sub(
                    r"\[\d+[ab]\*\d+\*\d+\]\s*$",
                    "",
                    raw,
                )

                source = "".join(source.split())

                if not source.endswith((".", "。")):
                    continue

                if not 6 <= len(source) <= 25:
                    continue

                if not phien_am or any(
                    mark in source + phien_am
                    for mark in ["[UNK]", "[?]", "�", "..."]
                ):
                    continue

                candidates.append({
                    "group": folder.name,
                    "source_text": source,
                    "phien_am": phien_am,
                    "reference_vi": "",
                    "image_path": (
                        ROOT / "Pages" / valid_images[name]
                    ).as_posix(),
                    "reference_status": "PENDING",
                })

    rng.shuffle(candidates)

    count = 0

    for sample in candidates:
        if sample["source_text"] in seen:
            continue

        seen.add(sample["source_text"])

        rows.append({
            "id": f"HAN-{len(seen):02d}",
            **sample,
        })

        count += 1

        if count == 2:
            break

    print(folder.name, "Selected:", count)


OUT.parent.mkdir(parents=True, exist_ok=True)

if OUT.exists():
    raise FileExistsError(
        f"{OUT} already exists; preserve existing labels."
    )

with OUT.open(
    "w", encoding="utf-8-sig", newline=""
) as f:
    writer = csv.DictWriter(
        f,
        fieldnames=list(rows[0].keys()),
    )

    writer.writeheader()
    writer.writerows(rows)

print("Total samples:", len(rows))
print("Output:", OUT)