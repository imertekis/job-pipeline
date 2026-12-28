"""What we read from freehire."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _FromFreehire(BaseModel):
    """Keeps fields we do not know, because the database stores the whole posting."""

    model_config = ConfigDict(extra="allow")

    @model_validator(mode="before")
    @classmethod
    def _null_means_absent(cls, data: Any) -> Any:
        """freehire sends null for an empty list. The default of the field is what we want then."""
        if not isinstance(data, dict):
            return data
        return {k: v for k, v in data.items() if v is not None or k not in cls.model_fields}


class Requirement(_FromFreehire):
    text: str
    priority: str | None = None


class Enrichment(_FromFreehire):
    seniority: str | None = None
    experience_years_min: int | None = None
    posting_language: str | None = None
    requirements: list[Requirement] = []


class Reality(_FromFreehire):
    age_days: int | None = None


class Job(_FromFreehire):
    public_slug: str
    title: str
    company: str
    location: str | None = None
    description: str = ""
    apply_url: str | None = None
    category: str | None = None
    work_mode: str | None = None  # missing means unknown, not on site
    countries: list[str] = []
    regions: list[str] = []
    cities: list[str] = []
    metros: list[str] = []
    skills: list[str] = []
    posted_at: datetime | None = None
    created_at: datetime  # when freehire first saw it
    closed_at: datetime | None = None
    application_deadline: date | None = None
    view_count: int = 0
    enrichment: Enrichment = Field(default_factory=Enrichment)
    reality: Reality = Field(default_factory=Reality)

    @property
    def age_days(self) -> int | None:
        return self.reality.age_days


class SearchMeta(_FromFreehire):
    total: int
    ignored_params: list[dict[str, str | None]] = []
    ignored_values: dict[str, list[str]] = {}


class SearchPage(_FromFreehire):
    data: list[Job] = []
    meta: SearchMeta
