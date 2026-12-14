import json

from PIL import Image

from server import smoke_test


def test_smoke_fake_ghi_mock(tmp_path, monkeypatch):
    monkeypatch.setenv("NOMAR_OCR_BACKEND", "fake")
    img = tmp_path / "a.jpg"
    Image.new("RGB", (300, 200), "white").save(img)
    out = tmp_path / "ev" / "smoke.json"
    assert smoke_test.main(["--image", str(img), "--out", str(out), "--runs", "2"]) == 0
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["status"] == "MOCK"            # không bao giờ là bằng chứng GPU/OCR thật
    assert d["info"]["mock"] is True and d["image_size"] == [300, 200]
    assert d["n_boxes"] == 3 and d["all_points_inside_image"] is True
    assert len(d["inference_ms_each_run"]) == 2
    assert d["reading_order_text"] == "2026饮河思源NOMAR-FAKE"


def test_smoke_gpu_khong_co_thi_thoat_loi(tmp_path, monkeypatch):
    """Yêu cầu paddle+gpu trên máy không có Paddle/GPU phải lỗi, không được báo thành công."""
    import pytest
    monkeypatch.setenv("NOMAR_OCR_BACKEND", "paddle")
    monkeypatch.setenv("NOMAR_DEVICE", "gpu:0")
    img = tmp_path / "a.jpg"
    Image.new("RGB", (50, 50), "white").save(img)
    with pytest.raises(Exception):          # ImportError (không có paddle) hoặc RuntimeError (không có GPU)
        smoke_test.main(["--image", str(img), "--out", str(tmp_path / "o.json")])
    assert not (tmp_path / "o.json").exists()
