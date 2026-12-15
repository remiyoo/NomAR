import json
from pathlib import Path

import pytest
from PIL import Image

from eval.labels import check_group_split, parse_csv, parse_label_txt, parse_nom_csv

REPO = Path(__file__).resolve().parents[2]


def img(p, size=(40, 40)):
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, "white").save(p)


def ann(text, difficult=False):
    return {"transcription": text, "points": [[0, 0], [1, 0], [1, 1], [0, 1]], "difficult": difficult}


def write_label_txt(root, lines):
    p = root / "Label.txt"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def test_label_txt_gt_theo_thu_tu_va_giu_phon_the(tmp_path):
    img(tmp_path / "imgs" / "a.jpg")
    p = write_label_txt(tmp_path, ["imgs/a.jpg\t" + json.dumps([ann("飲河"), ann("思源")], ensure_ascii=False)])
    recs, probs = parse_label_txt(p, include_synths=False)
    assert probs == [] and len(recs) == 1
    assert recs[0]["gt"] == "飲河思源" and recs[0]["condition"] == "original" and recs[0]["label_status"] == "UNVERIFIED"


def test_label_txt_synths_chung_group_va_gt(tmp_path):
    img(tmp_path / "imgs" / "a.jpg")
    for suf in ("_blur", "_rotate"):
        img(tmp_path / "synths" / f"a{suf}.jpg")
    p = write_label_txt(tmp_path, ["imgs/a.jpg\t" + json.dumps([ann("飲河")], ensure_ascii=False)])
    recs, probs = parse_label_txt(p)
    assert {r["condition"] for r in recs} == {"original", "blur", "rotate"}
    assert {r["group"] for r in recs} == {"a"} and {r["gt"] for r in recs} == {"飲河"}
    assert len([x for x in probs if "thiếu ảnh biến thể" in x]) == 3     # exposure, glare_noise, perspective bị báo


def test_label_txt_loi_duoc_bao_khong_bo_qua(tmp_path):
    img(tmp_path / "imgs" / "ok.jpg")
    p = write_label_txt(tmp_path, [
        "imgs/ok.jpg\t" + json.dumps([ann("飲")], ensure_ascii=False),
        "imgs/missing.jpg\t" + json.dumps([ann("河")], ensure_ascii=False),
        "imgs/ok.jpg\tnot json",
        "imgs/ok.jpg\t[]",
        'imgs/ok.jpg\t[{"transcription": "x", "points": [[0,0]], "difficult": false}]',
        'imgs/ok.jpg\t[{"transcription": "x", "points": [[0,0],[1,0],[1,1],[0,1]], "difficult": "no"}]',
        "no_tab_line",
    ])
    recs, probs = parse_label_txt(p, include_synths=False)
    assert len(recs) == 1
    assert any("thiếu ảnh imgs/missing.jpg" in x for x in probs)
    assert sum("nhãn lỗi" in x for x in probs) == 5


def test_label_txt_difficult(tmp_path):
    img(tmp_path / "imgs" / "a.jpg")
    p = write_label_txt(tmp_path, ["imgs/a.jpg\t" + json.dumps([ann("飲"), ann("河", True)], ensure_ascii=False)])
    assert parse_label_txt(p, include_synths=False)[0][0]["gt"] == "飲河"
    assert parse_label_txt(p, include_synths=False, exclude_difficult=True)[0][0]["gt"] == "飲"


def test_csv_chuan(tmp_path):
    img(tmp_path / "x.jpg")
    img(tmp_path / "y.jpg")
    c = tmp_path / "l.csv"
    c.write_text(
        "ten_anh,chu_han,condition,nguon_anh,nguon_dap_an,nguoi_gan,nguoi_kiem,trang_thai_nhan,ghi_chu\n"
        "x.jpg,飲河,hp,src,https://dapan,A,B,VERIFIED,\n"
        "y.jpg,思源,hp,src,,A,,VERIFIED,thiếu nguồn\n"
        "z.jpg,源,hp,src,s,A,B,UNVERIFIED,ảnh không tồn tại\n"
        "x.jpg,,hp,src,s,A,B,UNVERIFIED,gt rỗng\n"
        "x.jpg,源,hp,src,s,A,B,MAYBE,trạng thái lạ\n", encoding="utf-8")
    recs, probs = parse_csv(c, tmp_path)
    assert [r["label_status"] for r in recs] == ["VERIFIED", "UNVERIFIED"]      # y bị hạ vì thiếu nguồn/người kiểm
    assert any("hạ về UNVERIFIED" in x for x in probs)
    assert any("thiếu ảnh z.jpg" in x for x in probs)
    assert any("thiếu ten_anh hoặc chu_han" in x for x in probs)
    assert any("MAYBE" in x for x in probs)


def test_csv_thieu_cot(tmp_path):
    c = tmp_path / "l.csv"
    c.write_text("ten_anh,chu_han\nx.jpg,飲\n", encoding="utf-8")
    recs, probs = parse_csv(c, tmp_path)
    assert recs == [] and "thiếu cột" in probs[0]


def test_nom_csv_adapter_backslash_va_unverified(tmp_path):
    img(tmp_path / "data" / "nom" / "hoanh_phi" / "a.jpg")
    c = tmp_path / "label.csv"
    c.write_bytes("path,nguyên văn,phiên âm,nguồn\r\ndata\\nom\\hoanh_phi\\a.jpg,神功叵測,thần công phả trắc,nom_foundation".encode("utf-8"))
    recs, probs = parse_nom_csv(c, tmp_path)
    assert probs == [] and recs[0]["gt"] == "神功叵測" and recs[0]["label_status"] == "UNVERIFIED"


def test_chong_ro_ri_split():
    a = {"group": "p1", "split": "train"}
    b = {"group": "p1", "split": "test"}
    c = {"group": "p2", "split": "test"}
    assert len(check_group_split([a, b, c])) == 1
    assert check_group_split([b, c, {"group": "p1", "split": "test"}]) == []
    assert check_group_split([{"group": "p", "split": None}]) == []


@pytest.mark.skipif(not (REPO / "data" / "test-set" / "Label.txt").is_file(), reason="không có data/test-set")
def test_parse_label_txt_that_chi_doc():
    recs, probs = parse_label_txt(REPO / "data" / "test-set" / "Label.txt")
    assert probs == []
    assert sum(r["condition"] == "original" for r in recs) == 15 and len(recs) == 90
    assert all(r["label_status"] == "UNVERIFIED" for r in recs)
    assert all(r["gt"] for r in recs)
