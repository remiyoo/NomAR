import json

import pytest

from server.build_unihan import build, parse_readings
from server.phien_am_service import KHONG_TRA_DUOC, PhienAmService, load_overrides, load_table

# Từ điển giả cho test (không phải dữ liệu Unihan thật).
BANG = {"飲": "ẩm", "河": "hà", "思": "tư", "源": "nguồn", "國": "quốc"}


def s2t_gia(ch):
    return {"饮": "飲", "国": "國"}.get(ch, ch)


def svc(**kw):
    return PhienAmService(BANG, s2t=kw.pop("s2t", s2t_gia), **kw)


def test_tra_ban_phon_the():
    assert svc()("飲河思源") == ("ẩm hà tư nguồn", 1.0)


def test_gian_the_doi_sang_phon_the():
    am, cov = svc()("饮河")
    assert am == "ẩm hà" and cov == 1.0


def test_khong_tra_duoc_cho_ra_hoi_cham_va_coverage_giam():
    am, cov = svc()("飲龘")
    assert am == f"ẩm {KHONG_TRA_DUOC}" and cov == 0.5


def test_tat_s2t_thi_gian_the_khong_tra_duoc():
    am, cov = svc(s2t=None)("饮")
    assert am == KHONG_TRA_DUOC and cov == 0.0


def test_latin_giu_nguyen_va_khong_tinh_coverage():
    am, cov = svc()("NOMAR-02")
    assert am == "NOMAR-02" and cov is None
    am, cov = svc()("河 A1 思")
    assert am == "hà A1 tư" and cov == 1.0


def test_chuoi_rong():
    assert svc()("") == ("", None)


def test_overrides_uu_tien_hon_bang():
    s = svc(overrides={"北": "bắc", "源": "nguyên"})
    assert s("北源") == ("bắc nguyên", 1.0)
    assert s.info()["overrides"] == 2


def test_info():
    i = svc().info()
    assert i["entries"] == len(BANG) and i["opencc_s2t"] is True


def test_load_table_thieu_file(tmp_path):
    table, meta = load_table(tmp_path / "khong_co.json")
    assert table == {} and meta["loaded"] is False


def test_load_table_va_overrides(tmp_path):
    p = tmp_path / "t.json"
    p.write_text(json.dumps({"meta": {"entries": 1}, "table": {"河": "hà"}}), encoding="utf-8")
    table, meta = load_table(p)
    assert table == {"河": "hà"} and meta["loaded"] is True and meta["entries"] == 1
    o = tmp_path / "o.tsv"
    o.write_text("# chú thích\n北\tbắc\n\n", encoding="utf-8")
    assert load_overrides(o) == {"北": "bắc"}
    assert load_overrides(tmp_path / "none.tsv") == {}


def test_parse_readings_lay_am_dau_tien():
    text = "# kVietnamese\nU+6E90\tkVietnamese\tnguồn nguyên\nU+4E00\tkVietnamese\tnhất\nU+4E00\tkMandarin\tyī\n"
    table, nhieu = parse_readings(text)
    assert table == {"源": "nguồn", "一": "nhất"} and nhieu == 1


def test_build_tu_zip_gia(tmp_path):
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("Unihan_Readings.txt",
                   "# Date: 2026-07-31 00:00:00 GMT\n# Unicode Version 18.0.0\nU+6CB3\tkVietnamese\thà\n")
    out = build(buf.getvalue())
    assert out["table"] == {"河": "hà"}
    assert out["meta"]["unicode_version"] == "18.0.0" and out["meta"]["entries"] == 1


@pytest.mark.skipif(not (__import__("pathlib").Path(__file__).parents[1] / "data" / "unihan_vi.json").is_file(),
                    reason="chưa dựng bảng Unihan (python -m server.build_unihan)")
def test_bang_unihan_that_neu_co():
    from pathlib import Path
    table, meta = load_table(Path(__file__).parents[1] / "data" / "unihan_vi.json")
    s = PhienAmService(table, overrides=load_overrides(Path(__file__).parents[1] / "phien_am_overrides.tsv"))
    assert meta["entries"] > 8000
    assert s("北")[0] == "bắc"            # nhờ overrides (Unihan không có kVietnamese cho 北)
    assert s("源")[0] == "nguồn"          # giới hạn đã biết: âm đầu của Unihan là âm thuần Việt
    am, cov = s("饮河思源")               # giản thể → phồn thể qua OpenCC
    assert cov == 1.0 and am.split()[0] == "ẩm"
