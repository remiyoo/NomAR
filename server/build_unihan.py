"""Dựng bảng phiên âm từ Unihan `kVietnamese`.

Chạy:  python -m server.build_unihan [--zip Unihan.zip] [--out server/data/unihan_vi.json]

Không có `--zip` thì tải Unihan.zip từ unicode.org (~8 MB). Chỉ đọc `Unihan_Readings.txt`
bên trong zip, không giải nén ra đĩa. File kết quả nằm ngoài Git (`server/data/`).
Với mỗi mã điểm chỉ giữ âm đầu tiên của `kVietnamese`.
"""
import argparse
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path

URL = "https://www.unicode.org/Public/UCD/latest/ucd/Unihan.zip"
MAC_DINH = Path(__file__).resolve().parent / "data" / "unihan_vi.json"


def parse_readings(text):
    """Trả `({chữ: âm đầu tiên}, số mã điểm có nhiều âm)` từ nội dung Unihan_Readings.txt."""
    table, nhieu_am = {}, 0
    for line in text.splitlines():
        if line.startswith("#") or "\tkVietnamese\t" not in line:
            continue
        cp, _field, val = line.split("\t", 2)
        am = val.split()
        if not am:
            continue
        if len(am) > 1:
            nhieu_am += 1
        table[chr(int(cp[2:], 16))] = am[0]
    return table, nhieu_am


def build(zip_bytes):
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        text = z.read("Unihan_Readings.txt").decode("utf-8")
    table, nhieu_am = parse_readings(text)
    head = text[:2000]
    date = re.search(r"# Date: (.+)", head)
    ver = re.search(r"# Unicode Version (\S+)", head)
    meta = {
        "source": "Unicode Unihan Database, field kVietnamese (Unihan_Readings.txt)",
        "url": URL,
        "unihan_date": date.group(1).strip() if date else None,
        "unicode_version": ver.group(1) if ver else None,
        "entries": len(table),
        "entries_with_multiple_readings": nhieu_am,
        "policy": "first reading only",
    }
    return {"meta": meta, "table": table}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", help="đường dẫn Unihan.zip có sẵn (bỏ qua bước tải)")
    ap.add_argument("--out", default=str(MAC_DINH))
    a = ap.parse_args()
    if a.zip:
        data = Path(a.zip).read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=120) as r:
            data = r.read()
    out = build(data)
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Đã ghi {p}: {out['meta']['entries']} chữ (Unicode {out['meta']['unicode_version']})")


if __name__ == "__main__":
    main()
