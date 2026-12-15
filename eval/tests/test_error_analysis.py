from eval.error_analysis import align_ops


def test_align_ops_dem_dung():
    ops, subs = align_ops("飲河思源", "饮河思源")
    assert ops["sub"] == 1 and ops["ok"] == 3 and ops["ins"] == 0 and ops["del"] == 0
    assert subs[("飲", "饮")] == 1


def test_align_ops_xoa_va_chen():
    ops, _ = align_ops("飲河思源", "飲思")
    assert ops["del"] == 2 and ops["ok"] == 2 and ops["ins"] == 0
    ops, _ = align_ops("飲思", "飲河思")
    assert ops["ins"] == 1 and ops["ok"] == 2


def test_tong_thao_tac_bang_edit_distance():
    from eval.cer import edit_distance
    gt, hyp = "一二三四五", "一X三五六七"
    ops, _ = align_ops(gt, hyp)
    assert ops["sub"] + ops["ins"] + ops["del"] == edit_distance(gt, hyp)
