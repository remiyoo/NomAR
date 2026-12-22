from types import SimpleNamespace

import numpy as np
import pytest

from server.ocr_backend import PaddleBackend


def make_backend(result):
    backend = PaddleBackend.__new__(PaddleBackend)

    backend._ocr = SimpleNamespace(
        predict=lambda image: [result]
    )

    return backend


def test_detection_uses_dt_polys():
    polygon1 = [[0, 0], [10, 0], [10, 10], [0, 10]]
    polygon2 = [[20, 0], [30, 0], [30, 10], [20, 10]]

    backend = make_backend({
        "dt_polys": [polygon1, polygon2],
        "rec_polys": [polygon1]
    })

    image = np.zeros((40, 40, 3), dtype=np.uint8)

    result = backend.detect_polygons(image)

    assert result == [polygon1, polygon2]


def test_empty_detection():
    backend = make_backend({"dt_polys": []})

    image = np.zeros((40, 40, 3), dtype=np.uint8)

    assert backend.detect_polygons(image) == []


def test_missing_detection_output():
    backend = make_backend({"rec_polys": []})

    image = np.zeros((40, 40, 3), dtype=np.uint8)

    with pytest.raises(KeyError):
        backend.detect_polygons(image)