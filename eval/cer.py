"""CER dựa trên khoảng cách Levenshtein theo ký tự (code point).

CER micro = tổng edit distance / tổng số ký tự ground truth (không phải trung bình CER từng ảnh).
Ground truth rỗng: ảnh vẫn đóng góp edit distance (= số ký tự dự đoán) vào tử số và 0 vào mẫu số;
nếu tổng ký tự ground truth bằng 0 thì CER là None (không xác định), không phải 0.
"""


def edit_distance(a, b):
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer_micro(pairs):
    """`pairs`: iterable (ground_truth, prediction). Trả dict n, edits, ref_chars, cer (None nếu ref_chars == 0)."""
    edits = ref = n = 0
    for gt, hyp in pairs:
        edits += edit_distance(gt, hyp)
        ref += len(gt)
        n += 1
    return {"n": n, "edits": edits, "ref_chars": ref, "cer": (edits / ref) if ref else None}
