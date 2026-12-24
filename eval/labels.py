"""Đọc nhãn: Label.txt (PaddleOCR), CSV chuẩn (labels.template.csv) và data/nom/label.csv.

Mỗi bản ghi: image (Path), gt (chuỗi theo thứ tự đọc, giữ nguyên phồn thể), condition, group (ảnh nguồn),
split, label_status, nguon_dap_an, ghi_chu. Lỗi đọc KHÔNG bị bỏ qua: được trả về trong danh sách `problems`.
"""
import csv
import json
from pathlib import Path

SYNTH_SUFFIXES = ("_blur", "_exposure", "_glare_noise", "_perspective", "_rotate")
STATUSES = ("VERIFIED", "UNVERIFIED")
CSV_COLUMNS = ["ten_anh", "chu_han", "condition", "nguon_anh", "nguon_dap_an", "nguoi_gan", "nguoi_kiem",
               "trang_thai_nhan", "ghi_chu"]


def _rec(image, gt, condition, group, label_status, nguon="", ghi_chu="", split=None):
    return {"image": Path(image), "gt": gt, "condition": condition, "group": group, "split": split,
            "label_status": label_status, "nguon_dap_an": nguon, "ghi_chu": ghi_chu}


def parse_label_txt(path, root=None, include_synths=True, exclude_difficult=False, label_status="UNVERIFIED"):
    """Label.txt: mỗi dòng `rel/path.jpg<TAB>[{"transcription","points","difficult"}...]`.

    Ảnh biến thể trong `synths/` dùng GT của ảnh gốc cùng stem (cùng group → cùng split).
    """
    path = Path(path)
    root = Path(root) if root else path.parent
    records, problems = [], []
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rel, payload = line.split("\t", 1)
            anns = json.loads(payload)
            if not isinstance(anns, list) or not anns:
                raise ValueError("annotation rỗng hoặc không phải danh sách")
            parts = []
            for a in anns:
                if not isinstance(a.get("transcription"), str):
                    raise ValueError("thiếu transcription")
                pts = a.get("points")
                if not (isinstance(pts, list) and len(pts) >= 4 and all(len(p) == 2 for p in pts)):
                    raise ValueError("points sai (cần >= 4 điểm [x, y])")
                if not isinstance(a.get("difficult"), bool):
                    raise ValueError("difficult phải là true/false")
                if not (exclude_difficult and a["difficult"]):
                    parts.append(a["transcription"])
        except (ValueError, AttributeError, TypeError) as e:
            problems.append(f"{path.name}:{ln}: nhãn lỗi ({e})")
            continue
        gt = "".join(parts)
        img = root / rel
        stem = Path(rel).stem
        if not img.is_file():
            problems.append(f"{path.name}:{ln}: thiếu ảnh {rel}")
        else:
            records.append(_rec(img, gt, "original", stem, label_status, "Label.txt"))
        if include_synths:
            for suf in SYNTH_SUFFIXES:
                sp = root / "synths" / f"{stem}{suf}{Path(rel).suffix}"
                if sp.is_file():
                    records.append(_rec(sp, gt, suf[1:], stem, label_status, "Label.txt (GT của ảnh gốc)"))
                else:
                    problems.append(f"{path.name}:{ln}: thiếu ảnh biến thể {sp.name}")
    return records, problems


def parse_csv(path, images_dir):
    """CSV chuẩn của dự án (xem eval/data_templates/labels.template.csv). Cột `split` là tùy chọn."""
    images_dir = Path(images_dir)
    records, problems = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in CSV_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            return [], [f"{Path(path).name}: thiếu cột {missing}"]
        for ln, row in enumerate(reader, 2):
            name, gt = (row["ten_anh"] or "").strip(), (row["chu_han"] or "").strip()
            status = (row["trang_thai_nhan"] or "").strip().upper()
            if not name or not gt:
                problems.append(f"{Path(path).name}:{ln}: thiếu ten_anh hoặc chu_han")
                continue
            if status not in STATUSES:
                problems.append(f"{Path(path).name}:{ln}: trang_thai_nhan phải là VERIFIED/UNVERIFIED, nhận {status!r}")
                continue
            if status == "VERIFIED" and not (row["nguon_dap_an"].strip() and (row["nguoi_kiem"] or "").strip()):
                problems.append(f"{Path(path).name}:{ln}: VERIFIED thiếu nguon_dap_an hoặc nguoi_kiem; hạ về UNVERIFIED")
                status = "UNVERIFIED"
            img = images_dir / name
            if not img.is_file():
                problems.append(f"{Path(path).name}:{ln}: thiếu ảnh {name}")
                continue
            records.append(_rec(img, gt, (row["condition"] or "unknown").strip(), Path(name).stem, status,
                                row["nguon_dap_an"].strip(), row["ghi_chu"].strip(),
                                (row.get("split") or "").strip() or None))
    return records, problems


def parse_nom_csv(path, root):
    """Adapter cho data/nom/label.csv (cột: path,nguyên văn,phiên âm,nguồn). Luôn UNVERIFIED (chưa có người kiểm)."""
    root = Path(root)
    records, problems = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        need = ["path", "nguyên văn", "nguồn"]
        if any(c not in (reader.fieldnames or []) for c in need):
            return [], [f"{Path(path).name}: thiếu cột {need}"]
        for ln, row in enumerate(reader, 2):
            rel = (row["path"] or "").replace("\\", "/").strip()
            gt = (row["nguyên văn"] or "").strip()
            if not rel or not gt:
                problems.append(f"{Path(path).name}:{ln}: thiếu path hoặc nguyên văn")
                continue
            img = root / rel
            if not img.is_file():
                problems.append(f"{Path(path).name}:{ln}: thiếu ảnh {rel}")
                continue
            records.append(_rec(img, gt, "hoanh_phi", Path(rel).stem, "UNVERIFIED",
                                f"{row['nguồn'].strip()} (chưa có người kiểm)"))
    return records, problems


def check_group_split(records):
    """Chống rò rỉ: mọi ảnh cùng `group` phải cùng `split`. Trả danh sách lỗi."""
    seen, problems = {}, []
    for r in records:
        if r["split"] is not None:
            seen.setdefault(r["group"], set()).add(r["split"])
    for g, splits in seen.items():
        if len(splits) > 1:
            problems.append(f"Rò rỉ split: nhóm {g} nằm ở nhiều split {sorted(splits)}")
    return problems

def iter_nomna_pages(path):
    """Đọc annotation cấp trang của NomNaOCR.

    Trả về từng cặp (image_path, annotations).
    Giữ nguyên transcription và polygon gốc.
    """
    path = Path(path)
    seen = set()

    for n, line in enumerate(
        path.read_text(encoding="utf-8-sig").splitlines(), 1
    ):
        if not line.strip():
            continue

        rel, raw = line.split("\t", 1)
        image = path.parent / rel

        if image in seen:
            raise ValueError(f"Dòng {n}: ảnh trùng {rel}")

        seen.add(image)

        if not image.is_file():
            raise FileNotFoundError(image)

        anns = json.loads(raw)

        if not isinstance(anns, list) or not anns:
            raise ValueError(f"Dòng {n}: nhãn không hợp lệ")

        for a in anns:
            if (
                not isinstance(a.get("transcription"), str)
                or len(a["points"]) != 4
            ):
                raise ValueError(f"Dòng {n}: lỗi annotation")

        yield image, anns