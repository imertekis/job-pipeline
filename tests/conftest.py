"""Shared helpers. Nothing here, or in any test, may touch the network or a real model."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def search_page() -> dict:
    return json.loads((FIXTURES / "search_page.json").read_text(encoding="utf-8"))


@pytest.fixture
def raw_jobs(search_page: dict) -> dict[str, dict]:
    """The invented postings, by a short name: `data-engineer`, `trick`..."""
    names = {
        "data-engineer": "demo-junior-data-engineer-northwind-a1",
        "backend-greece": "demo-backend-developer-acropolis-b2",
        "java-europe": "demo-java-developer-eurowide-c3",
        "python-germany": "demo-python-developer-rhein-d4",
        "senior": "demo-senior-backend-engineer-olympus-e5",
        "support-greek": "demo-ypallilos-ypostirixis-aigaio-f6",
        "blank": "demo-mystery-role-blank-g7",
        "trick": "demo-data-analyst-trick-h8",
    }
    by_slug = {job["public_slug"]: job for job in search_page["data"]}
    return {name: by_slug[slug] for name, slug in names.items()}
