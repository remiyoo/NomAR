"""Thống kê độ trễ nhỏ, không phụ thuộc numpy."""
import math

P95_MIN_SAMPLES = 20      # chỉ báo p95 khi có ít nhất ngần này lượt hợp lệ


def median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def percentile_nearest_rank(v, p):
    s = sorted(v)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def summarize(values):
    """Bỏ giá trị None (thiếu). Trả n, mean, median (= p50), min, max và p95 (None nếu n < P95_MIN_SAMPLES)."""
    v = [x for x in values if x is not None]
    if not v:
        return {"n": 0, "mean": None, "median": None, "min": None, "max": None, "p95": None}
    return {"n": len(v), "mean": round(sum(v) / len(v), 1), "median": round(median(v), 1),
            "min": round(min(v), 1), "max": round(max(v), 1),
            "p95": round(percentile_nearest_rank(v, 95), 1) if len(v) >= P95_MIN_SAMPLES else None}
