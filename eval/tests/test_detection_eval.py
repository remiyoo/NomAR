import pytest

from eval.detection_eval import agg, match, score_page


def box(x, y, w=10, h=10):
    return [
        [x, y],
        [x+w, y],
        [x+w, y+h],
        [x, y+h]
    ]


def page(valid, ignored=()):
    return {
        "image": "sample.jpg",
        "group": "sample",
        "annotations": [
            {
                "points": p,
                "ignored": flag,
                "valid_geometry": True,
            }
            for polygons, flag in [
                (valid, False),
                (ignored, True)
            ]
            for p in polygons
        ],
    }


A, B, C = box(0, 0), box(20, 0), box(40, 0)


@pytest.mark.parametrize(
    "valid,ignored,preds,expected",
    [
        ([A, B], [], [A, B], (2, 2, 2, 0)),
        ([A, B], [], [A, C], (2, 2, 1, 0)),
        ([A], [], [A, A], (1, 2, 1, 0)),
        ([A], [], [], (1, 0, 0, 0)),
        ([A], [B], [A, B, C], (1, 2, 1, 1)),
        ([A], [A], [A, A], (1, 2, 1, 0)),
        ([A], [], [box(2, 0, 6, 10)], (1, 1, 1, 0)),
        ([A], [], [box(3, 0, 4, 10)], (1, 1, 0, 0)),
    ]
)
def test_score_page(valid, ignored, preds, expected):
    row = score_page(page(valid, ignored), preds)

    assert (
        row["gt"],
        row["pred"],
        row["tp"],
        row["ignored_pred"]
    ) == expected


def test_micro_aggregation():
    rows = [
        score_page(page([A]), [A, C]),
        score_page(page([A, B, C]), [A]),
    ]

    result = agg(rows)

    assert result["tp"] == 2
    assert result["pred_boxes"] == 3
    assert result["gt_boxes"] == 4

    assert result["precision"] == pytest.approx(2/3)
    assert result["recall"] == pytest.approx(1/2)
    assert result["f1"] == pytest.approx(4/7)


def test_legacy_match():
    assert match(
        [(0, 0, 10, 10)],
        [(0, 0, 10, 10)],
        0.5
    ) == [1.0]