import json

import pytest
from PIL import Image

from eval import latency_sweep
from eval.stats import median, percentile_nearest_rank, summarize
from eval.tests.test_run_eval import InProcClient


def test_stats():
    assert median([3, 1, 2]) == 2 and median([1, 2, 3, 4]) == 2.5
    assert percentile_nearest_rank(list(range(1, 21)), 95) == 19
    s5 = summarize([10, 20, 30, 40, 50])
    assert (s5["n"], s5["median"], s5["min"], s5["max"]) == (5, 30, 10, 50) and s5["p95"] is None
    assert summarize(list(range(1, 21)))["p95"] == 19                    # đủ 20 lượt thì có p95
    assert summarize([None, None])["n"] == 0
    assert summarize([1, None, 3])["n"] == 2


@pytest.fixture
def image(tmp_path):
    p = tmp_path / "a.jpg"
    Image.new("RGB", (800, 600), "white").save(p)
    return p


def test_sweep_mock(tmp_path, image):
    out = tmp_path / "o"
    rc = latency_sweep.main(["--image", str(image), "--sizes", "480", "1024", "--out", str(out), "--tag", "t"],
                            client=InProcClient())
    assert rc == 0
    d = json.loads(next(out.glob("latency_t_*.json")).read_text(encoding="utf-8"))
    assert d["status"] == "MOCK" and d["header"]["info"]["mock"] is True
    for side, e in d["sizes"].items():
        assert len(e["warmup"]) == 2 and len(e["runs"]) == 5            # warm-up lưu riêng, không vào thống kê
        assert e["stats"]["server_ms"]["n"] == 5 and e["stats"]["server_ms"]["p95"] is None
        assert max(e["sent_size"]) == int(side)
    assert d["sizes"]["480"]["upscaled"] is False and d["sizes"]["1024"]["upscaled"] is True
    md = next(out.glob("latency_t_*.md")).read_text(encoding="utf-8")
    assert "MOCK" in md and "client_overhead_ms" in md and "n/a (n<20)" in md


def test_p95_khi_du_mau(tmp_path, image):
    res = latency_sweep.sweep(InProcClient(), image, sizes=[480], warmup=2, runs=20)
    assert res["sizes"]["480"]["stats"]["server_ms"]["p95"] is not None


def test_tu_choi_it_luot(tmp_path, image):
    assert latency_sweep.main(["--image", str(image), "--runs", "3", "--out", str(tmp_path)], client=InProcClient()) == 2


def test_loi_luot_duoc_ghi(tmp_path, image):
    class Hong(InProcClient):
        def ocr(self, *a, **k):
            raise ConnectionError("x")
    res = latency_sweep.sweep(Hong(), image, sizes=[480], warmup=2, runs=5)
    assert len(res["problems"]) == 7 and res["sizes"]["480"]["stats"]["server_ms"]["n"] == 0


def test_device_status():
    assert latency_sweep.device_status({"mock": True}) == "MOCK"
    assert latency_sweep.device_status({"mock": False, "device_label": "CPU_FALLBACK"}) == "CPU_FALLBACK"
    assert latency_sweep.device_status({"mock": False, "device_label": "GPU"}) == "GPU"
    assert latency_sweep.device_status(None) == "UNVERIFIED"
