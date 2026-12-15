"""Kiểm tra logic PaddleBackend bằng module paddle/paddleocr GIẢ (offline, không cần Paddle/GPU).

Các test này chỉ kiểm tra logic chọn thiết bị, tham số truyền vào PaddleOCR và phân tích kết quả.
Chúng KHÔNG chứng minh PaddleOCR thật chạy được trên GPU — việc đó cần smoke test trên runtime GPU.
"""
import sys
import types

import numpy as np
import pytest

from server import ocr_backend


def cai_paddle_gia(monkeypatch, cuda=False, n_gpu=0, ocr_result=None):
    created = {}

    paddle = types.ModuleType("paddle")
    paddle.__version__ = "0.0-stub"
    paddle.is_compiled_with_cuda = lambda: cuda
    paddle.device = types.SimpleNamespace(
        get_device=lambda: "gpu:0" if cuda else "cpu",
        cuda=types.SimpleNamespace(device_count=lambda: n_gpu),
    )
    paddle.version = types.SimpleNamespace(cuda=lambda: "12.x-stub", cudnn=lambda: "9.x-stub")

    class PaddleOCR:
        def __init__(self, **kw):
            created.update(kw)

        def predict(self, img):
            created["last_shape"] = img.shape
            if ocr_result is None:
                return [{"rec_texts": ["源思河饮"], "rec_scores": [np.float32(0.97)],
                         "rec_polys": [np.array([[10, 20], [110, 20], [110, 60], [10, 60]], dtype=np.int16)]}]
            return ocr_result

    po = types.ModuleType("paddleocr")
    po.__version__ = "0.0-stub"
    po.PaddleOCR = PaddleOCR
    monkeypatch.setitem(sys.modules, "paddle", paddle)
    monkeypatch.setitem(sys.modules, "paddleocr", po)
    monkeypatch.setattr(ocr_backend, "_nvidia_smi_query", lambda *a, **k: [])
    return created


def test_gpu_khong_co_cuda_thi_loi_ro_rang_khong_fallback(monkeypatch):
    created = cai_paddle_gia(monkeypatch, cuda=False)
    with pytest.raises(RuntimeError, match="gpu:0"):
        ocr_backend.PaddleBackend(device="gpu:0")
    assert created == {}          # PaddleOCR chưa hề được khởi tạo


def test_gpu_build_cuda_nhung_khong_thay_gpu(monkeypatch):
    cai_paddle_gia(monkeypatch, cuda=True, n_gpu=0)
    with pytest.raises(RuntimeError):
        ocr_backend.PaddleBackend(device="gpu:0")


def test_cpu_truyen_tham_so_tuong_minh_va_gan_nhan_cpu_fallback(monkeypatch):
    created = cai_paddle_gia(monkeypatch)
    b = ocr_backend.PaddleBackend(device="cpu")
    assert created["device"] == "cpu" and created["enable_mkldnn"] is False
    assert created["text_detection_model_name"] == "PP-OCRv5_server_det"
    assert created["text_recognition_model_name"] == "PP-OCRv5_server_rec"
    i = b.info()
    assert i["actual_device"] == "cpu" and i["device_label"] == "CPU_FALLBACK" and i["mock"] is False
    assert i["paddle_version"] == "0.0-stub" and i["models"]["recognition"] == "PP-OCRv5_server_rec"


def test_phan_tich_ket_qua(monkeypatch):
    cai_paddle_gia(monkeypatch)
    b = ocr_backend.PaddleBackend(device="cpu")
    boxes = b.predict(np.zeros((100, 200, 3), dtype=np.uint8))
    assert boxes == [{"points": [[10.0, 20.0], [110.0, 20.0], [110.0, 60.0], [10.0, 60.0]],
                      "text": "源思河饮", "score": pytest.approx(0.97, abs=1e-6)}]
    assert isinstance(boxes[0]["score"], float)


def test_ket_qua_rong(monkeypatch):
    cai_paddle_gia(monkeypatch, ocr_result=[])
    assert ocr_backend.PaddleBackend(device="cpu").predict(np.zeros((10, 10, 3), dtype=np.uint8)) == []


def test_gpu_xac_minh_bang_nvidia_smi_cua_chinh_tien_trinh(monkeypatch):
    cai_paddle_gia(monkeypatch, cuda=True, n_gpu=1)
    mib = iter([300, 900])                  # trước init, sau suy luận
    monkeypatch.setattr(ocr_backend, "_gpu_used_mib", lambda index=0: next(mib))
    monkeypatch.setattr(ocr_backend, "_own_gpu_mib", lambda: 512)
    b = ocr_backend.PaddleBackend(device="gpu:0")
    assert b.actual_device == "gpu:0" and b.info()["device_label"] == "GPU"
    assert b.device_evidence["gpu_used_delta_mib"] == 600
    assert b.enable_mkldnn is None          # enable_mkldnn không áp dụng cho cấu hình GPU


def test_gpu_khong_co_bang_chung_suy_luan_thi_tu_choi(monkeypatch):
    cai_paddle_gia(monkeypatch, cuda=True, n_gpu=1)
    monkeypatch.setattr(ocr_backend, "_gpu_used_mib", lambda index=0: 300)   # bộ nhớ GPU không đổi
    monkeypatch.setattr(ocr_backend, "_own_gpu_mib", lambda: None)
    with pytest.raises(RuntimeError, match="không xác minh được"):
        ocr_backend.PaddleBackend(device="gpu:0")


def test_bo_qua_kiem_tra_thiet_bi_van_bao_unverified(monkeypatch):
    cai_paddle_gia(monkeypatch, cuda=True, n_gpu=1)
    monkeypatch.setattr(ocr_backend, "_gpu_used_mib", lambda index=0: 300)
    monkeypatch.setattr(ocr_backend, "_own_gpu_mib", lambda: None)
    monkeypatch.setenv("NOMAR_SKIP_DEVICE_CHECK", "1")
    b = ocr_backend.PaddleBackend(device="gpu:0")
    assert b.info()["actual_device"] == "unverified" and b.info()["device_label"] == "UNVERIFIED"
