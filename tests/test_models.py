from datetime import date

import pytest
from pydantic import ValidationError

from job_pipeline.models import Job, SearchPage


def test_the_deadline_is_a_date_or_nothing(raw_jobs):
    raw = raw_jobs["data-engineer"]
    assert Job.model_validate(raw).application_deadline is None
    with_deadline = Job.model_validate(raw | {"application_deadline": "2026-12-27"})
    assert with_deadline.application_deadline == date(2026, 12, 27)


@pytest.mark.parametrize("change", [{}, {"reality": None, "enrichment": None, "view_count": None}])
def test_missing_and_null_mean_the_same(raw_jobs, change):
    absent = ("reality", "enrichment", "view_count")
    raw = {k: v for k, v in raw_jobs["data-engineer"].items() if k not in absent}
    job = Job.model_validate(raw | change)
    assert job.age_days is None
    assert job.enrichment.requirements == []
    assert job.view_count == 0


def test_no_result_can_come_as_null():
    assert SearchPage.model_validate({"data": None, "meta": {"total": 0}}).data == []


def test_every_posting_survives_json_with_the_fields_we_do_not_know(search_page):
    """The database stores this JSON as the full API object."""
    for raw in search_page["data"]:
        job = Job.model_validate(raw)
        again = Job.model_validate_json(job.model_dump_json())
        assert again == job
        stored = again.model_dump(mode="json")
        assert raw.keys() <= stored.keys()
        assert stored["reality"]["class"] == raw["reality"]["class"]
    blank = next(raw for raw in search_page["data"] if "a_field_added_tomorrow" in raw)
    assert Job.model_validate(blank).model_dump()["a_field_added_tomorrow"] == {"nested": True}


def test_a_posting_without_a_title_is_refused(raw_jobs):
    with pytest.raises(ValidationError, match="title"):
        Job.model_validate(raw_jobs["data-engineer"] | {"title": None})
