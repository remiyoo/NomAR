import requests

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field


class TranslationRequest(BaseModel):

    text: str = Field(
        min_length=1,
        max_length=500
    )


def create_translation_router(base_url):

    router = APIRouter(prefix="/translate")

    base_url = (base_url or "").rstrip("/")


    def forward(method, path, payload=None):

        if not base_url:
            raise HTTPException(
                status_code=503,
                detail="Translation service is not configured"
            )

        try:

            response = requests.request(
                method,
                base_url + path,
                json=payload,
                timeout=(3, 90),
                allow_redirects=False
            )

        except requests.Timeout as exc:

            raise HTTPException(
                status_code=504,
                detail="Translation timeout"
            ) from exc

        except requests.RequestException as exc:

            raise HTTPException(
                status_code=503,
                detail="Translation service unavailable"
            ) from exc

        if response.status_code == 422:

            raise HTTPException(
                status_code=422,
                detail="Invalid translation input"
            )

        if response.status_code != 200:

            raise HTTPException(
                status_code=502,
                detail="Translation backend failed"
            )

        try:

            result = response.json()

        except ValueError as exc:

            raise HTTPException(
                status_code=502,
                detail="Invalid translation response"
            ) from exc

        if not isinstance(result, dict):

            raise HTTPException(
                status_code=502,
                detail="Invalid translation response"
            )

        return result


    @router.get("/info")
    def translation_info():

        return forward("GET", "/info")


    @router.post("")
    def translate(request: TranslationRequest):

        text = request.text.strip()

        if not text:

            raise HTTPException(
                status_code=422,
                detail="Empty source text"
            )

        result = forward(
            "POST",
            "/translate",
            {"text": text}
        )

        if (
            result.get("source") != text
            or not isinstance(result.get("translation"), str)
            or not result["translation"].strip()
        ):

            raise HTTPException(
                status_code=502,
                detail="Invalid translation output"
            )

        return result

    return router