"""Quét độ trễ API /ocr theo cạnh dài ảnh (480/640/800/1024/1280).

  python -m eval.latency_sweep --api http://localhost:8000 --image "web/src/assets/hoành phi test.jpg" --out results/ [--runs 20]

Quy tắc (ghi trước khi đo): mỗi kích thước chạy `--warmup` (mặc định 2) lượt khởi động BỎ KHỎI thống kê nhưng vẫn
được lưu trong JSON, rồi `--runs` (mặc định 5) lượt hợp lệ; không loại lượt chậm bất thường. p95 chỉ báo khi >= 20 lượt.
Ba đại lượng tách riêng: server_ms (backend báo), request_total_ms (client đo gửi→nhận xong),
client_overhead_ms = request_total_ms - server_ms (KHÔNG phải độ trễ mạng riêng). Thời gian khởi tạo/tải model
(cold start) lấy từ /info, tách khỏi số liệu sau warm-up. Kết quả gắn trạng thái MOCK/GPU/CPU_FALLBACK theo /info
và KHÔNG được gộp giữa các cấu hình. Ảnh nguồn nhỏ hơn cạnh dài đích sẽ được phóng to (ghi `upscaled`): đo chi phí theo
kích thước đầu vào chứ không thêm thông tin.
"""
import argparse
import datetime
import io
import json
import sys
from pathlib import Path

from PIL import Image

from .client import HttpClient
from .run_eval import git_state
from .stats import P95_MIN_SAMPLES, summarize

SIZES = (480, 640, 800, 1024, 1280)
METRICS = ("server_ms", "inference_ms", "request_total_ms", "client_overhead_ms")


def resize_exact(im, long_side):
    """Đưa cạnh dài về đúng `long_side` (có thể phóng to). Trả (bytes JPEG q90, (w, h), upscaled)."""
    w, h = im.size
    s = long_side / max(w, h)
    out = im.convert("RGB").resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=90)
    return buf.getvalue(), out.size, s > 1.0


def recompute_stats(res):
    """Tính lại thống kê từ từng lượt đo (dùng khi công thức thống kê thay đổi sau khi đo)."""
    for e in res["sizes"].values():
        e["stats"] = {m: summarize([r[m] for r in e["runs"]]) for m in METRICS}
    return res


def device_status(info):
    if not info:
        return "UNVERIFIED"
    if info.get("mock"):
        return "MOCK"
    return info.get("device_label") or "UNVERIFIED"


def sweep(client, image_path, sizes=SIZES, warmup=2, runs=5, huong="phai_sang_trai", on_size=None):
    src = Image.open(image_path)
    src.load()
    result = {"sizes": {}, "problems": []}
    for side in sizes:
        data, (w, h), upscaled = resize_exact(src, side)
        entry = {"long_side": side, "sent_size": [w, h], "upscaled": upscaled, "bytes": len(data),
                 "warmup": [], "runs": []}
        for i in range(warmup + runs):
            is_warm = i < warmup
            try:
                d = client.ocr(data, huong, "sweep.jpg")
            except Exception as e:
                result["problems"].append(f"{side}px lượt {i + 1}: {type(e).__name__}: {e}")
                continue
            row = {k: d.get(k) for k in METRICS}
            row["n_boxes"] = len(d.get("boxes", []))
            entry["warmup" if is_warm else "runs"].append(row)
        entry["stats"] = {m: summarize([r[m] for r in entry["runs"]]) for m in METRICS}
        result["sizes"][str(side)] = entry
        if on_size:
            on_size(result)     # lưu từng kích thước: không mất dữ liệu nếu runtime ngắt
    return result


def render_md(res):
    h = res["header"]
    info = h.get("info") or {}
    L = [f"# Độ trễ API /ocr — cấu hình **{res['status']}**", ""]
    if res["status"] == "MOCK":
        L += ["> **MOCK**: FakeBackend, chỉ để kiểm script; không phải số đo OCR/GPU.", ""]
    if res["status"] == "CPU_FALLBACK":
        L += ["> **CPU_FALLBACK**: không gộp/so trực tiếp với kết quả GPU nếu khác môi trường/phiên bản/model/tiền xử lý.", ""]
    L += ["| Trường | Giá trị |", "|---|---|"]
    for k in ("timestamp_utc", "git_sha", "git_dirty", "image", "source_size", "warmup_per_size", "runs_per_size",
              "p95_min_samples", "huong"):
        L.append(f"| {k} | {h.get(k)} |")
    for k in ("backend", "mock", "device_label", "requested_device", "actual_device", "gpu_name", "nvidia_driver",
              "cuda_runtime", "paddle_version", "paddleocr_version", "python_version", "enable_mkldnn",
              "init_ms", "first_inference_ms"):
        L.append(f"| info.{k} | {info.get(k)} |")
    L.append(f"| info.models | {info.get('models')} |")
    L += ["", "`init_ms` / `first_inference_ms` là cold start (khởi tạo + suy luận đầu tiên khi bật server), tách khỏi số liệu bên dưới.", ""]
    for m in METRICS:
        L += [f"### {m} (ms, sau warm-up)", "", "| cạnh dài | ảnh gửi | upscaled | n | mean | p50 | min | max | p95 |", "|---|---|---|---|---|---|---|---|---|"]
        for e in res["sizes"].values():
            s = e["stats"][m]
            L.append(f"| {e['long_side']} | {e['sent_size'][0]}×{e['sent_size'][1]} | {e['upscaled']} | {s['n']} | "
                     f"{s['mean']} | {s['median']} | {s['min']} | {s['max']} | {s['p95'] if s['p95'] is not None else 'n/a (n<20)'} |")
        L.append("")
    L += ["`client_overhead_ms` = request_total_ms − server_ms: phần ngoài server, không khẳng định là độ trễ mạng.", "",
          "## Từng lượt", ""]
    for e in res["sizes"].values():
        L += [f"**{e['long_side']} px** — warm-up (loại): " +
              ", ".join(str(r["server_ms"]) for r in e["warmup"]) +
              " | hợp lệ (server_ms): " + ", ".join(str(r["server_ms"]) for r in e["runs"]), ""]
    if res["problems"]:
        L += ["## Vấn đề ghi nhận", ""] + [f"- {p}" for p in res["problems"]] + [""]
    return "\n".join(L)


def main(argv=None, client=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api")
    ap.add_argument("--image", required=True)
    ap.add_argument("--sizes", type=int, nargs="+", default=list(SIZES))
    ap.add_argument("--warmup", type=int, default=2)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--huong", default="phai_sang_trai")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--out", default="results")
    a = ap.parse_args(argv)
    if a.warmup < 2 or a.runs < 5:
        print("Cần --warmup >= 2 và --runs >= 5 theo kế hoạch.", file=sys.stderr)
        return 2
    client = client or HttpClient(a.api)
    info = client.info()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    partial = out / f".latency_{a.tag or 'run'}_partial.json"
    res = sweep(client, a.image, a.sizes, a.warmup, a.runs, a.huong,
                on_size=lambda r: partial.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8"))
    res = recompute_stats(res)
    g = git_state()
    res["status"] = device_status(info)
    res["header"] = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "git_sha": g["sha"], "git_dirty": g["dirty"], "image": Path(a.image).name,
        "source_size": list(Image.open(a.image).size), "warmup_per_size": a.warmup, "runs_per_size": a.runs,
        "p95_min_samples": P95_MIN_SAMPLES, "huong": a.huong, "info": info,
    }
    tag = a.tag or res["status"].lower()
    base = out / f"latency_{tag}_{res['header']['timestamp_utc'].replace(':', '').replace('-', '')[:15]}"
    base.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    base.with_suffix(".md").write_text(render_md(res), encoding="utf-8")
    med = {k: v["stats"]["server_ms"]["median"] for k, v in res["sizes"].items()}
    print(f"status={res['status']} median server_ms theo cạnh dài: {med} vấn đề={len(res['problems'])} -> {base}.md")
    return 0 if not res["problems"] else 1


if __name__ == "__main__":
    sys.exit(main())
