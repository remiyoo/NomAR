"""Đánh giá CER và tỷ lệ tra được phiên âm qua API /ocr.

Ví dụ:
  python -m eval.run_eval --api http://localhost:8000 --labels data/test-set/Label.txt --include-synths --out results/
  python -m eval.run_eval --api URL --format nom_csv --labels data/nom/label.csv --images . --out results/

CER raw (so sánh nguyên văn, không chuẩn hóa) là metric chính; các cấu hình chuẩn hóa là metric phụ, báo riêng.
Kết quả kèm trạng thái: MOCK (FakeBackend) / CPU_FALLBACK / GPU, và nhãn VERIFIED/UNVERIFIED tách riêng.
Không dùng test-set để train/tune; lỗi đọc ảnh/nhãn/API được ghi vào `problems`, không bỏ qua âm thầm.
"""
import argparse
import csv
import datetime
import json
import subprocess
import sys
from pathlib import Path

from .cer import cer_micro, edit_distance
from .client import HttpClient, resize_bytes
from .labels import check_group_split, parse_csv, parse_label_txt, parse_nom_csv
from .normalize import CONFIGS, normalize

ROOT = Path(__file__).resolve().parent.parent


def git_state():
    def run(*a):
        try:
            return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=15).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return ""
    return {"sha": run("rev-parse", "HEAD") or None, "dirty": bool(run("status", "--porcelain", "--untracked-files=no"))}


def evaluate(records, client, huong="phai_sang_trai", max_side=0):
    """Chạy OCR cho từng bản ghi. Trả (rows, problems). Lỗi từng ảnh nằm trong row['error']."""
    rows, problems = [], []
    s2t = None
    try:
        from opencc import OpenCC
        s2t = OpenCC("s2t").convert
    except ImportError:
        problems.append("Thiếu opencc: bỏ cấu hình nfkc_ws_han_s2t")
    for r in records:
        row = {"image": r["image"].name, "condition": r["condition"], "group": r["group"],
               "label_status": r["label_status"], "gt": r["gt"], "error": None}
        try:
            data, sent = resize_bytes(r["image"].read_bytes(), max_side)
            d = client.ocr(data, huong, r["image"].name)
        except Exception as e:  # lỗi mạng/HTTP/ảnh: ghi lại, không bỏ qua âm thầm
            row["error"] = f"{type(e).__name__}: {e}"
            problems.append(f"{r['image'].name}: {row['error']}")
            rows.append(row)
            continue
        pred = d.get("text", "")
        before = "".join(b["text"] for b in d.get("boxes", []))      # theo thứ tự đã sắp, chưa đảo chuỗi trong khung
        row.update(pred=pred, pred_before_reversal=before, sent_size=list(sent) if sent else None,
                   image_width=d.get("image_width"), image_height=d.get("image_height"),
                   phien_am_coverage=d.get("phien_am_coverage"), server_ms=d.get("server_ms"),
                   inference_ms=d.get("inference_ms"), request_total_ms=d.get("request_total_ms"),
                   client_overhead_ms=d.get("client_overhead_ms"), n_boxes=len(d.get("boxes", [])),
                   mock=d.get("mock"))
        row["metrics"] = {"raw": [r["gt"], pred], "before_reversal_raw": [r["gt"], before]}
        for name, cfg in CONFIGS.items():
            if cfg.get("to_traditional") and s2t is None:
                continue
            row["metrics"][name] = [normalize(r["gt"], s2t=s2t, **cfg), normalize(pred, s2t=s2t, **cfg)]
        row["edit_raw"] = edit_distance(r["gt"], pred)
        rows.append(row)
    return rows, problems


def aggregate(rows):
    ok = [r for r in rows if not r["error"]]
    out = {"n_images": len(rows), "n_errors": len(rows) - len(ok)}
    names = sorted({k for r in ok for k in r["metrics"]}, key=lambda k: (k != "raw", k))
    for name in names:
        out[name] = cer_micro(r["metrics"][name] for r in ok if name in r["metrics"])
    cov = [r["phien_am_coverage"] for r in ok if r.get("phien_am_coverage") is not None]
    out["phien_am_coverage_mean"] = {"n": len(cov), "mean": (sum(cov) / len(cov)) if cov else None}
    return out


def summarize(rows):
    def by(key):
        groups = {}
        for r in rows:
            groups.setdefault(r[key], []).append(r)
        return {k: aggregate(v) for k, v in sorted(groups.items())}
    return {"overall": aggregate(rows), "by_condition": by("condition"), "by_label_status": by("label_status")}


def run_status(info, rows):
    if info and info.get("mock"):
        return "MOCK"
    if any(r.get("mock") for r in rows):
        return "MOCK"
    if not info:
        return "UNVERIFIED"                 # không biết backend nào đã chạy
    if any(r["label_status"] != "VERIFIED" for r in rows):
        return "UNVERIFIED"                 # nhãn chưa kiểm chứng: chỉ mang tính tham khảo
    return "VERIFIED"


def pct(x):
    return "n/a" if x is None else f"{100 * x:.2f}%"


def render_md(result):
    h = result["header"]
    L = [f"# Kết quả đánh giá — trạng thái **{result['status']}**", ""]
    if result["status"] == "MOCK":
        L += ["> **MOCK**: kết quả từ FakeBackend, không phải PaddleOCR; không dùng làm số đánh giá.", ""]
    if "UNVERIFIED" in result["summary"]["by_label_status"]:
        L += ["> Có nhãn **UNVERIFIED**: kết quả chỉ mang tính tham khảo, không phải benchmark đã xác nhận.", ""]
    info = h.get("info") or {}
    L += ["| Trường | Giá trị |", "|---|---|"]
    for k in ("timestamp_utc", "git_sha", "git_dirty", "labels", "label_format", "split", "n_images",
              "max_side", "huong", "normalization_configs"):
        L.append(f"| {k} | {h.get(k)} |")
    for k in ("backend", "mock", "device_label", "requested_device", "actual_device", "gpu_name", "nvidia_driver",
              "cuda_runtime", "paddle_version", "paddleocr_version"):
        L.append(f"| info.{k} | {info.get(k)} |")
    L.append(f"| info.models | {info.get('models')} |")
    L += ["", "CER micro = tổng edit distance / tổng số ký tự ground truth. **raw** là metric chính (không chuẩn hóa); "
          "các cấu hình khác là metric phụ, không thay thế raw.", ""]

    def table(title, groups):
        names = ["raw"] + sorted({k for g in groups.values() for k in g if k in CONFIGS}) + ["before_reversal_raw"]
        L.extend([f"### {title}", "", "| nhóm | ảnh | lỗi | ký tự GT | " + " | ".join(names) + " | coverage phiên âm (TB) |",
                  "|---|---|---|---|" + "---|" * len(names) + "---|"])
        for k, g in groups.items():
            ref = g.get("raw", {}).get("ref_chars", 0)
            cells = [pct(g[n]["cer"]) if n in g else "—" for n in names]
            L.append(f"| {k} | {g['n_images']} | {g['n_errors']} | {ref} | " + " | ".join(cells) +
                     f" | {pct(g['phien_am_coverage_mean']['mean'])} |")
        L.append("")
    table("Tổng", {"all": result["summary"]["overall"]})
    table("Theo trạng thái nhãn", result["summary"]["by_label_status"])
    table("Theo điều kiện", result["summary"]["by_condition"])
    L += ["`phien_am_coverage` là tỷ lệ chữ Hán tra được trong bảng phiên âm, **không phải độ chính xác**. "
          "`before_reversal_raw`: CER khi KHÔNG áp dụng bước đảo chuỗi trong từng khung ngang chữ Hán (thứ tự khung vẫn theo thuật toán sắp thứ tự). Đây không phải đo toàn bộ thuật toán sắp thứ tự đọc.", ""]
    if result["problems"]:
        L += ["## Vấn đề ghi nhận (không bị bỏ qua)", ""] + [f"- {p}" for p in result["problems"]] + [""]
    return "\n".join(L)


def build_result(records, rows, problems, info, args):
    status = run_status(info, rows)
    return {
        "status": status,
        "header": {
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "git_sha": git_state()["sha"], "git_dirty": git_state()["dirty"],
            "labels": str(args.labels), "label_format": args.format, "split": args.split,
            "n_images": len(rows), "max_side": args.max_side or "original", "huong": args.huong,
            "normalization_configs": CONFIGS, "info": info,
        },
        "summary": summarize(rows),
        "rows": rows,
        "problems": problems,
    }


def write_outputs(result, out_dir, tag):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stamp = result["header"]["timestamp_utc"].replace(":", "").replace("-", "")[:15]
    base = out / f"eval_{tag}_{stamp}"
    slim = json.loads(json.dumps(result, default=str, ensure_ascii=False))
    for r in slim["rows"]:
        r.pop("metrics", None)
    base.with_suffix(".json").write_text(json.dumps(slim, ensure_ascii=False, indent=1), encoding="utf-8")
    base.with_suffix(".md").write_text(render_md(result), encoding="utf-8")
    cols = ["image", "condition", "group", "label_status", "gt", "pred", "edit_raw", "phien_am_coverage",
            "server_ms", "request_total_ms", "client_overhead_ms", "error"]
    with open(base.with_suffix(".csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(result["rows"])
    return base


def main(argv=None, client=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", help="URL server (bỏ qua nếu truyền client trong code)")
    ap.add_argument("--labels", required=True)
    ap.add_argument("--images", help="thư mục ảnh (label_txt: gốc chứa imgs/ synths/, mặc định cạnh Label.txt)")
    ap.add_argument("--format", choices=["label_txt", "csv", "nom_csv"], default="label_txt")
    ap.add_argument("--include-synths", action="store_true")
    ap.add_argument("--exclude-difficult", action="store_true")
    ap.add_argument("--split", default="test")
    ap.add_argument("--huong", default="phai_sang_trai")
    ap.add_argument("--max-side", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="chỉ chạy N ảnh đầu (kiểm thử nhanh)")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--out", default="results")
    args = ap.parse_args(argv)

    if args.format == "label_txt":
        records, problems = parse_label_txt(args.labels, args.images, args.include_synths, args.exclude_difficult)
    elif args.format == "csv":
        records, problems = parse_csv(args.labels, args.images or Path(args.labels).parent)
    else:
        records, problems = parse_nom_csv(args.labels, args.images or ".")
    for r in records:
        r["split"] = r["split"] or args.split
    problems += check_group_split(records)
    if args.limit:
        records = records[:args.limit]
    if not records:
        print("Không có bản ghi hợp lệ:", *problems, sep="\n  ", file=sys.stderr)
        return 2
    client = client or HttpClient(args.api)
    info = client.info()
    rows, p2 = evaluate(records, client, args.huong, args.max_side)
    result = build_result(records, rows, problems + p2, info, args)
    tag = args.tag or (info or {}).get("device_label", "unknown").lower()
    base = write_outputs(result, args.out, tag)
    raw = result["summary"]["overall"].get("raw", {})
    print(f"status={result['status']} ảnh={len(rows)} lỗi={result['summary']['overall']['n_errors']} "
          f"CER raw={pct(raw.get('cer'))} vấn đề={len(result['problems'])} -> {base}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
