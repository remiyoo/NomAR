import pytest

from eval.cer import cer_micro, edit_distance
from eval.normalize import normalize


def test_edit_distance():
    assert edit_distance("", "") == 0
    assert edit_distance("abc", "abc") == 0
    assert edit_distance("", "abc") == 3
    assert edit_distance("abc", "") == 3
    assert edit_distance("kitten", "sitting") == 3
    assert edit_distance("飲河思源", "饮河思源") == 1          # phồn ≠ giản tính là một lỗi


def test_cer_micro_la_tong_edit_chia_tong_ky_tu():
    # ảnh 1: 1 lỗi / 4 ký tự; ảnh 2: 0 lỗi / 6 ký tự -> 1/10, KHÔNG phải trung bình (25% + 0%)/2
    r = cer_micro([("飲河思源", "飲河思原"), ("一二三四五六", "一二三四五六")])
    assert (r["n"], r["edits"], r["ref_chars"]) == (2, 1, 10)
    assert r["cer"] == pytest.approx(0.1)


def test_cer_gt_rong():
    # GT rỗng: tử số vẫn tính ký tự thừa, mẫu số 0 từ ảnh đó
    r = cer_micro([("abcd", "abcd"), ("", "xy")])
    assert r["edits"] == 2 and r["ref_chars"] == 4 and r["cer"] == 0.5
    assert cer_micro([("", "xy")])["cer"] is None          # không xác định, không phải 0
    assert cer_micro([])["cer"] is None


def test_normalize_cac_buoc_tach_rieng():
    assert normalize("ＡＢ １２") == "ＡＢ １２"                       # mặc định không đổi gì
    assert normalize("ＡＢ １２", nfkc=True) == "AB 12"
    assert normalize("饮 河\n思源", strip_ws=True) == "饮河思源"
    assert normalize("饮河 NOMAR-02。", han_only=True) == "饮河"
    assert normalize("饮河", to_traditional=True) == "飲河"
    assert normalize("饮河 ABC", nfkc=True, strip_ws=True, han_only=True, to_traditional=True) == "飲河"


def test_normalize_khong_xoa_ky_tu_han_hiem():
    assert normalize("𭓇䘮凣", nfkc=True, strip_ws=True, han_only=True) == "𭓇䘮凣"
