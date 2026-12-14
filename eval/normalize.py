"""Chuẩn hóa chuỗi cho CER phụ. CER raw (chính) KHÔNG đi qua module này.

Mỗi cấu hình chuẩn hóa được báo cáo riêng, không gộp:
- nfkc_ws: NFKC + bỏ mọi khoảng trắng.
- nfkc_ws_han: như trên + chỉ giữ chữ Hán (loại Latin/số/dấu câu).
- nfkc_ws_han_s2t: như trên + đổi giản thể→phồn thể bằng OpenCC `s2t` (metric phụ, ghi rõ).
"""
import unicodedata

from server.ordering import la_han

CONFIGS = {
    "nfkc_ws": dict(nfkc=True, strip_ws=True),
    "nfkc_ws_han": dict(nfkc=True, strip_ws=True, han_only=True),
    "nfkc_ws_han_s2t": dict(nfkc=True, strip_ws=True, han_only=True, to_traditional=True),
}


def _s2t():
    from opencc import OpenCC
    return OpenCC("s2t").convert


def normalize(text, nfkc=False, strip_ws=False, han_only=False, to_traditional=False, s2t=None):
    if nfkc:
        text = unicodedata.normalize("NFKC", text)
    if strip_ws:
        text = "".join(c for c in text if not c.isspace())
    if han_only:
        text = "".join(c for c in text if la_han(c))
    if to_traditional:
        text = (s2t or _s2t())(text)
    return text
