from server.ordering import la_han, phan_lon_la_han, sap_thu_tu


def box(text, x0, y0, x1, y1):
    return {"points": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], "text": text, "score": 0.9}


def test_la_han():
    assert la_han("饮") and la_han("飲") and la_han("北")
    assert la_han("㐀")          # Extension A
    assert la_han("\U00020000")      # Extension B
    assert la_han("豈")          # Compatibility Ideographs
    assert not la_han("A") and not la_han("7") and not la_han("ạ") and not la_han("。")


def test_phan_lon_la_han():
    assert phan_lon_la_han("饮河思源")
    assert not phan_lon_la_han("饮河 abc")      # 2 Hán / 5 ký tự không phải khoảng trắng
    assert not phan_lon_la_han("NOMAR-02")
    assert not phan_lon_la_han("2026")
    assert not phan_lon_la_han("")
    assert not phan_lon_la_han("  ")
    assert phan_lon_la_han("源思河a")             # 3/4
    assert not phan_lon_la_han("源a")             # đúng 1/2 không "hơn một nửa"


def test_ngang_han_bi_dao_khi_phai_sang_trai():
    ds, text = sap_thu_tu([box("源思河饮", 100, 100, 500, 160)])
    assert ds[0]["doc_text"] == "饮河思源" and text == "饮河思源"
    assert ds[0]["la_han"] is True and ds[0]["doc"] is False


def test_latin_so_khong_bi_dao():
    ds, text = sap_thu_tu([box("NOMAR-02", 10, 10, 200, 40), box("2026", 300, 10, 400, 40)])
    assert [b["doc_text"] for b in ds] == ["2026", "NOMAR-02"]
    assert all(not b["la_han"] for b in ds)


def test_khung_doc_khong_bi_dao():
    ds, text = sap_thu_tu([box("天下為公", 100, 10, 140, 300)])
    assert ds[0]["doc"] is True
    assert ds[0]["doc_text"] == "天下為公"


def test_thu_tu_phai_sang_trai():
    cot_phai = box("甲乙", 300, 10, 340, 200)
    cot_trai = box("丙丁", 100, 10, 140, 200)
    ds, text = sap_thu_tu([cot_trai, cot_phai])
    assert text == "甲乙丙丁"
    assert ds[0]["cx"] > ds[1]["cx"]


def test_trong_cung_cot_tren_truoc_duoi():
    tren, duoi = box("甲乙", 300, 10, 340, 100), box("丙丁", 300, 120, 340, 220)
    _, text = sap_thu_tu([duoi, tren])
    assert text == "甲乙丙丁"


def test_trai_sang_phai_khong_dao_chuoi():
    ds, text = sap_thu_tu([box("饮河", 300, 10, 500, 60), box("思源", 100, 100, 300, 160)], "trai_sang_phai")
    assert text == "饮河思源"      # sắp theo cy, không đảo
    assert [b["text"] for b in ds] == [b["doc_text"] for b in ds]


def test_khong_sua_dau_vao():
    b = box("源思河饮", 1, 1, 100, 30)
    sap_thu_tu([b])
    assert set(b) == {"points", "text", "score"}


def test_huong_khong_hop_le():
    import pytest
    with pytest.raises(ValueError):
        sap_thu_tu([], "tren_xuong")


def test_rong():
    assert sap_thu_tu([]) == ([], "")
