"""Phân tích lỗi từ một file JSON của eval.run_eval (không gửi request mới).

  python -m eval.error_analysis results/eval_gpu/eval_gpu_testset_<ts>.json --labels data/test-set/Label.txt --out results/eval_gpu

Phân loại: thay thế (sub), chèn (ins), xóa (del) theo DP Levenshtein có truy vết; cặp nhầm lẫn phổ biến;
so số khung dự đoán với số annotation (dấu hiệu lỗi phát hiện/tách dòng); tác động giản→phồn (raw − s2t).
"""
import argparse
import collections
import json
import sys
from pathlib import Path


def align_ops(gt, hyp):
    """Trả Counter các thao tác ('sub', 'ins', 'del', 'ok') theo truy vết DP tối thiểu, và các cặp thay thế."""
    n, m = len(gt), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (gt[i - 1] != hyp[j - 1]))
    ops, subs = collections.Counter(), collections.Counter()
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (gt[i - 1] != hyp[j - 1]):
            if gt[i - 1] == hyp[j - 1]:
                ops["ok"] += 1
            else:
                ops["sub"] += 1
                subs[(gt[i - 1], hyp[j - 1])] += 1
            i, j = i - 1, j - 1
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            ops["del"] += 1
            i -= 1
        else:
            ops["ins"] += 1
            j -= 1
    return ops, subs


def gt_line_counts(label_path):
    counts = {}
    for line in Path(label_path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or "\t" not in line:
            continue
        rel, payload = line.split("\t", 1)
        try:
            counts[Path(rel).stem] = len(json.loads(payload))
        except json.JSONDecodeError:
            continue
    return counts


def analyse(result, labels=None):
    rows = [r for r in result["rows"] if not r.get("error")]
    total = collections.Counter()
    confusions = collections.Counter()
    per_image = []
    line_mismatch = []
    counts = gt_line_counts(labels) if labels else {}
    for r in rows:
        ops, subs = align_ops(r["gt"], r["pred"])
        total.update(ops)
        confusions.update(subs)
        per_image.append((r["edit_raw"] / max(1, len(r["gt"])), r["image"], r["condition"], ops))
        stem = Path(r["image"]).stem
        for suf in ("_blur", "_exposure", "_glare_noise", "_perspective", "_rotate"):
            if stem.endswith(suf):
                stem = stem[:-len(suf)]
        if stem in counts and counts[stem] != r["n_boxes"]:
            line_mismatch.append((r["image"], counts[stem], r["n_boxes"]))
    return {"total": total, "confusions": confusions, "per_image": sorted(per_image, reverse=True),
            "line_mismatch": line_mismatch, "n": len(rows)}


def render(a, result):
    t = a["total"]
    edits = t["sub"] + t["ins"] + t["del"]
    ref = sum(t[k] for k in ("ok", "sub", "del"))
    o = [f"# Phân tích lỗi — {result['header'].get('labels')}", "",
         f"Trạng thái: **{result['status']}** (nhãn UNVERIFIED nên đây chỉ là phân tích tham khảo).", "",
         f"Ảnh: {a['n']} · ký tự GT: {ref} · thao tác sửa: {edits} (thay thế {t['sub']}, chèn {t['ins']}, xóa {t['del']}) · "
         f"CER raw ≈ {100 * edits / max(ref, 1):.2f}%", "",
         f"Tỷ lệ thao tác: thay thế {100 * t['sub'] / max(edits, 1):.1f}% · xóa {100 * t['del'] / max(edits, 1):.1f}% · chèn {100 * t['ins'] / max(edits, 1):.1f}%.",
         "Thay thế (ký tự GT bị đọc thành ký tự khác) là nhóm lớn nhất. Xóa (ký tự GT không có trong dự đoán) có thể do bỏ sót khi phát hiện hoặc khi nhận dạng; số liệu này không tách được hai nguyên nhân. Chèn (ký tự thừa) có thể do khung nhiễu hoặc tách dòng sai.", ""]
    o += ["## Cặp nhầm lẫn phổ biến (GT → dự đoán; chỉ thao tác thay thế)", "", "| GT | dự đoán | số lần |", "|---|---|---|"]
    o += [f"| {g} | {p} | {c} |" for (g, p), c in a["confusions"].most_common(25)]
    o += ["", "## Ảnh có CER cao nhất", "", "| CER ảnh | ảnh | điều kiện | sub | ins | del |", "|---|---|---|---|---|---|"]
    o += [f"| {100 * c:.1f}% | {img} | {cond} | {ops['sub']} | {ops['ins']} | {ops['del']} |"
          for c, img, cond, ops in a["per_image"][:10]]
    o += ["", "## Số khung dự đoán khác số annotation (dấu hiệu lỗi phát hiện/tách dòng)", ""]
    if a["line_mismatch"]:
        o += ["| ảnh | số annotation | số khung dự đoán |", "|---|---|---|"]
        o += [f"| {i} | {g} | {p} |" for i, g, p in a["line_mismatch"]]
    else:
        o += ["Không có ảnh nào lệch số dòng (hoặc không cung cấp --labels)."]
    o += ["", "## Tác động của chuẩn hóa", "",
          "Chênh lệch raw − nfkc_ws_han_s2t gộp **nhiều phép chuẩn hóa** (NFKC, bỏ khoảng trắng, chỉ giữ chữ Hán, giản→phồn). "
          "Số liệu này không tách riêng được phần giản/phồn; không diễn giải chênh lệch là lỗi giản/phồn thuần túy.", ""]
    return "\n".join(o) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("json_path")
    ap.add_argument("--labels")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    result = json.loads(Path(a.json_path).read_text(encoding="utf-8"))
    res = analyse(result, a.labels)
    md = render(res, result)
    out = Path(a.out) if a.out else Path(a.json_path).parent
    dest = out / (Path(a.json_path).stem + "_errors.md")
    dest.write_text(md, encoding="utf-8")
    print(f"-> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
