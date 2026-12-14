from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

app = FastAPI(title="Satellite Change Detection Assistant")


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str | None = Field(default=None, min_length=1)
    location: str | dict[str, Any] | list[Any] | None = None
    site_id: str | None = Field(default=None, min_length=1)
    question: str = Field(min_length=5, max_length=2000)
    radius_m: int = Field(default=500, ge=50, le=5000)
    period_before: str | dict[str, Any] | None = None
    period_after: str | dict[str, Any] | None = None
    event_date: str | None = None
    zones: list[dict[str, Any]] | None = None
    indicators: list[str] | None = None
    language: str = Field(default="en", min_length=2)

    @model_validator(mode="after")
    def require_one_location(self) -> "AskRequest":
        if (self.location is None) == (self.site_id is None):
            raise ValueError("Exactly one of location or site_id is required")
        return self


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(_: AskRequest):
    raise HTTPException(501, "Analysis pipeline intentionally not implemented")
