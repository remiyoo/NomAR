import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .translation_backend import EraXBackend


logger = logging.getLogger(__name__)


class TranslationRequest(BaseModel):

    text: str = Field(
        min_length=1,
        max_length=500
    )


def create_app(backend=None):

    @asynccontextmanager
    async def lifespan(app):

        app.state.backend = (
            backend if backend is not None
            else EraXBackend()
        )

        yield

    app = FastAPI(
        title="NomAR Translation Service",
        lifespan=lifespan
    )


    @app.get("/health")
    def health():

        return {"status": "ok"}


    @app.get("/info")
    def info():

        return app.state.backend.info()


    @app.post("/translate")
    def translate(request: TranslationRequest):

        try:

            return app.state.backend.translate(
                request.text
            )

        except ValueError as exc:

            raise HTTPException(
                status_code=422,
                detail=str(exc)
            ) from exc

        except Exception as exc:

            logger.exception("Translation failed")

            raise HTTPException(
                status_code=500,
                detail="Translation failed"
            ) from exc

    return app


app = create_app()