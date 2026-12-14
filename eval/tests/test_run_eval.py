import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from eval import run_eval
from eval.client import annotate
from server.app import create_app
from server.ocr_backend import FakeBackend
from server.phien_am_service import PhienAmService

BANG = {"飲": "ẩm", "河": "hà", "思": "tư", "源": "nguồn"}


class InProcClient:
    """Cùng giao diện HttpClient nhưng gọi thẳng app FastAPI trong process (offline)."""

    def __init__(self):
        self.c = TestClient(create_app(FakeBackend(), PhienAmService(BANG, s2t=lambda ch: {"饮": "飲"}.get(ch, ch))))

    def info(self):
        return self.c.get("/info").json()

    def ocr(self, data, huong="phai_sang_trai", name="a.jpg"):
        r = self.c.post("/ocr", files={"file": (name, data, "image/jpeg")}, params={"huong": huong})
        r.raise_for_status()
        return annotate(r.json(), 12.0)


def make_set(tmp_path, gt="饮河思源"):
    (tmp_path / "imgs").mkdir()
    (tmp_path / "synths").mkdir()
    for p in (tmp_path / "imgs" / "a.jpg", tmp_path / "synths" / "a_blur.jpg"):
        Image.new("RGB", (400, 300), "white").save(p)
    ann = [{"transcription": gt, "points": [[0, 0], [1, 0], [1, 1], [0, 1]], "difficult": False}]
    (tmp_path / "Label.txt").write_text("imgs/a.jpg\t" + json.dumps(ann, ensure_ascii=False) + "\n", encoding="utf-8")
    return tmp_path / "Label.txt"


def test_run_eval_fake_danh_dau_mock_va_ghi_file(tmp_path, capsys):
    labels = make_set(tmp_path)
    out = tmp_path / "out"
    rc = run_eval.main(["--labels", str(labels), "--out", str(out), "--include-synths", "--tag", "t"], client=InProcClient())
    assert rc == 0
    js = next(out.glob("eval_t_*.json"))
    d = json.loads(js.read_text(encoding="utf-8"))
    assert d["status"] == "MOCK"                       # FakeBackend không bao giờ là VERIFIED
    assert d["header"]["info"]["mock"] is True and d["header"]["n_images"] == 2
    ov = d["summary"]["overall"]
    # pred FakeBackend = "2026饮河思源NOMAR-FAKE" (22 ký tự... ) so với GT "饮河思源"
    assert ov["raw"]["ref_chars"] == 8 and ov["raw"]["edits"] == 2 * len("2026NOMAR-FAKE")
    assert ov["nfkc_ws_han"]["cer"] == 0.0             # sau khi chỉ giữ chữ Hán thì khớp GT
    assert d["summary"]["by_label_status"]["UNVERIFIED"]["n_images"] == 2
    assert set(d["summary"]["by_condition"]) == {"original", "blur"}
    md = next(out.glob("eval_t_*.md")).read_text(encoding="utf-8")
    assert "MOCK" in md and "UNVERIFIED" in md and "raw" in md
    assert next(out.glob("eval_t_*.csv")).exists()
    assert "status=MOCK" in capsys.readouterr().out


def test_raw_va_normalized_tach_rieng(tmp_path):
    labels = make_set(tmp_path, gt="飲河思源")        # GT phồn thể, FakeBackend trả giản thể 饮
    out = tmp_path / "o"
    run_eval.main(["--labels", str(labels), "--out", str(out), "--tag", "t"], client=InProcClient())
    d = json.loads(next(out.glob("*.json")).read_text(encoding="utf-8"))["summary"]["overall"]
    assert d["nfkc_ws_han"]["edits"] == 1              # 飲 vs 饮
    assert d["nfkc_ws_han_s2t"]["cer"] == 0.0          # chỉ metric phụ s2t mới khớp
    assert d["raw"]["cer"] > d["nfkc_ws_han"]["cer"] > 0


def test_loi_api_duoc_ghi_khong_bo_qua(tmp_path):
    labels = make_set(tmp_path)

    class Hong(InProcClient):
        def ocr(self, *a, **k):
            raise ConnectionError("tunnel chết")

    out = tmp_path / "o"
    run_eval.main(["--labels", str(labels), "--out", str(out), "--tag", "t"], client=Hong())
    d = json.loads(next(out.glob("*.json")).read_text(encoding="utf-8"))
    assert d["summary"]["overall"]["n_errors"] == 1 and d["rows"][0]["error"].startswith("ConnectionError")
    assert any("tunnel chết" in p for p in d["problems"])


def test_khong_co_ban_ghi_hop_le_tra_loi(tmp_path):
    (tmp_path / "Label.txt").write_text("imgs/none.jpg\t[]\n", encoding="utf-8")
    assert run_eval.main(["--labels", str(tmp_path / "Label.txt"), "--out", str(tmp_path / "o")], client=InProcClient()) == 2


def test_run_status():
    row_u = {"label_status": "UNVERIFIED"}
    row_v = {"label_status": "VERIFIED"}
    assert run_eval.run_status({"mock": True}, [row_v]) == "MOCK"
    assert run_eval.run_status({"mock": False}, [row_v, row_u]) == "UNVERIFIED"
    assert run_eval.run_status({"mock": False}, [row_v]) == "VERIFIED"
    assert run_eval.run_status(None, [row_v]) == "UNVERIFIED"
