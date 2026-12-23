from types import SimpleNamespace

import requests
from fastapi.testclient import TestClient

from server.app import create_app
from server.ocr_backend import FakeBackend


def make_client(monkeypatch, url="http://127.0.0.1:8001"):

    monkeypatch.setenv(
        "NOMAR_TRANSLATION_URL", url
    )

    return TestClient(
        create_app(backend=FakeBackend())
    )


def test_proxy_translation(monkeypatch):

    def fake_request(
        method, url, json, timeout, allow_redirects
    ):

        assert method == "POST"
        assert url == "http://127.0.0.1:8001/translate"
        assert json == {"text": "飲水思源"}

        return SimpleNamespace(
            status_code=200,
            json=lambda: {
                "source": "飲水思源",
                "translation": "Uống nước nhớ nguồn"
            }
        )

    monkeypatch.setattr(
        requests, "request", fake_request
    )

    client = make_client(monkeypatch)

    response = client.post(
        "/translate",
        json={"text": "飲水思源"}
    )

    assert response.status_code == 200
    assert response.json()["translation"] == (
        "Uống nước nhớ nguồn"
    )


def test_translation_info(monkeypatch):

    monkeypatch.setattr(
        requests,
        "request",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=200,
            json=lambda: {"model": "erax"}
        )
    )

    client = make_client(monkeypatch)

    response = client.get("/translate/info")

    assert response.status_code == 200
    assert response.json()["model"] == "erax"


def test_not_configured(monkeypatch):

    client = make_client(monkeypatch, url="")

    response = client.post(
        "/translate",
        json={"text": "飲水思源"}
    )

    assert response.status_code == 503


def test_timeout(monkeypatch):

    def fail(*args, **kwargs):
        raise requests.Timeout()

    monkeypatch.setattr(requests, "request", fail)

    client = make_client(monkeypatch)

    response = client.post(
        "/translate",
        json={"text": "飲水思源"}
    )

    assert response.status_code == 504


def test_backend_failure(monkeypatch):

    monkeypatch.setattr(
        requests,
        "request",
        lambda *args, **kwargs: SimpleNamespace(
            status_code=500
        )
    )

    client = make_client(monkeypatch)

    response = client.post(
        "/translate",
        json={"text": "飲水思源"}
    )

    assert response.status_code == 502


def test_empty_text(monkeypatch):

    client = make_client(monkeypatch)

    response = client.post(
        "/translate",
        json={"text": "  "}
    )

    assert response.status_code == 422