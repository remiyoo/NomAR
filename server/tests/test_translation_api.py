from fastapi.testclient import TestClient

from server.translation_app import create_app


class FakeTranslator:

    def info(self):

        return {"model": "fake", "mock": True}

    def translate(self, text):

        if not text.strip():
            raise ValueError("Empty source text")

        return {
            "source": text,
            "translation": "Uống nước nhớ nguồn",
            "mock": True
        }


def test_health():

    with TestClient(create_app(FakeTranslator())) as client:

        response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "ok"


def test_info():

    with TestClient(create_app(FakeTranslator())) as client:

        response = client.get("/info")

        assert response.status_code == 200
        assert response.json()["mock"] is True


def test_translate():

    with TestClient(create_app(FakeTranslator())) as client:

        response = client.post(
            "/translate",
            json={"text": "飲水思源"}
        )

        assert response.status_code == 200
        assert response.json()["translation"] == (
            "Uống nước nhớ nguồn"
        )


def test_empty_text():

    with TestClient(create_app(FakeTranslator())) as client:

        response = client.post(
            "/translate",
            json={"text": ""}
        )

        assert response.status_code == 422


def test_whitespace_text():

    with TestClient(create_app(FakeTranslator())) as client:

        response = client.post(
            "/translate",
            json={"text": "   "}
        )

        assert response.status_code == 422


def test_input_too_long():

    with TestClient(create_app(FakeTranslator())) as client:

        response = client.post(
            "/translate",
            json={"text": "字" * 501}
        )

        assert response.status_code == 422