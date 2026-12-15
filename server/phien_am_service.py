"""Phiên âm Hán–Việt từ bảng tra Unihan `kVietnamese`.

Nguồn dữ liệu: Unicode Unihan Database, trường `kVietnamese` (Unihan_Readings.txt),
được dựng thành JSON bởi `server/build_unihan.py`. Ghi chú về hành vi:

- Mỗi chữ Hán tra bảng; nếu không có thì thử đổi giản thể→phồn thể bằng OpenCC (`s2t`)
  rồi tra lại; nếu vẫn không có thì trả `[?]`.
- Khi Unihan liệt kê nhiều âm (ngăn cách bằng dấu cách) chỉ lấy âm **đầu tiên**.
  Âm đầu có thể là âm thuần Việt chứ không phải âm Hán–Việt chuẩn (ví dụ 源 → nguồn).
- `coverage` = số chữ Hán tra được / tổng số chữ Hán. Đây là tỷ lệ tra được,
  KHÔNG phải độ chính xác của phiên âm. Chuỗi không có chữ Hán → `None`.
- Ký tự không phải chữ Hán (Latin, số, dấu) được giữ nguyên thành một token, không tính vào coverage.
"""
import json
from pathlib import Path

from .ordering import la_han

KHONG_TRA_DUOC = "[?]"


def load_table(path):
    """Đọc file JSON do `build_unihan.py` tạo. Trả `(bang, meta)`.

    Nếu file không tồn tại trả `({}, {"loaded": False, ...})` để server vẫn chạy được
    nhưng `/info` cho thấy bảng rỗng.
    """
    p = Path(path)
    if not p.is_file():
        return {}, {"loaded": False, "path": str(p)}
    data = json.loads(p.read_text(encoding="utf-8"))
    meta = {**data.get("meta", {}), "loaded": True, "path": str(p)}
    return data["table"], meta


def _s2t_opencc():
    try:
        from opencc import OpenCC
    except ImportError:
        return None
    cc = OpenCC("s2t")
    return cc.convert


class PhienAmService:
    def __init__(self, table, s2t="auto", overrides=None, meta=None):
        """`table`: {chữ: âm}. `s2t`: hàm đổi giản→phồn, `None` để tắt, `"auto"` để dùng OpenCC nếu có.
        `overrides`: {chữ: âm} bổ sung thủ công, được ưu tiên hơn `table`."""
        self.table = {**table, **(overrides or {})}
        self.s2t = _s2t_opencc() if s2t == "auto" else s2t
        self.overrides = dict(overrides or {})
        self.meta = meta or {}

    def tra(self, ch):
        """Âm của một chữ Hán hoặc `None`."""
        am = self.table.get(ch)
        if am is None and self.s2t is not None:
            phon = self.s2t(ch)
            if phon != ch:
                am = self.table.get(phon)
        return am

    def __call__(self, chuoi):
        """Trả `(phien_am, coverage)`."""
        tokens, other, n_han, n_ok = [], [], 0, 0
        for ch in chuoi:
            if la_han(ch):
                if other:
                    tokens.append("".join(other))
                    other = []
                n_han += 1
                am = self.tra(ch)
                if am is None:
                    tokens.append(KHONG_TRA_DUOC)
                else:
                    n_ok += 1
                    tokens.append(am)
            elif ch.isspace():
                if other:
                    tokens.append("".join(other))
                    other = []
            else:
                other.append(ch)
        if other:
            tokens.append("".join(other))
        return " ".join(tokens), (n_ok / n_han if n_han else None)

    def info(self):
        return {
            "entries": len(self.table),
            "overrides": len(self.overrides),
            "opencc_s2t": self.s2t is not None,
            "dictionary": self.meta,
        }


def load_overrides(path):
    """Đọc TSV `chữ<TAB>âm` (dòng bắt đầu bằng # là chú thích)."""
    p = Path(path)
    out = {}
    if not p.is_file():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        ch, am = line.split("\t")[:2]
        out[ch] = am.strip()
    return out
