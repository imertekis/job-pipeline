"""T07: cheap rules that decide what deserves a closer look."""

from collections import Counter
from datetime import UTC, date, datetime

import pytest

from conftest import FIXTURES

config = pytest.importorskip("job_pipeline.config")
models = pytest.importorskip("job_pipeline.models")
storage = pytest.importorskip("job_pipeline.storage")
prefilter = pytest.importorskip("job_pipeline.prefilter")

TODAY = date(2026, 12, 27)


@pytest.fixture(scope="module")
def rules():
    return config.load_rules(FIXTURES / "rules.yaml").prefilter


# name of the invented posting, what changes in it, expected reason (None = keep)
CASES = [
    ("data-engineer", {}, None),
    ("backend-greece", {}, None),
    ("java-europe", {}, None),
    ("support-greek", {}, None),
    ("trick", {}, None),
    ("python-germany", {}, "location"),
    ("senior", {}, "seniority:senior"),
    ("blank", {}, "age:70"),
    ("data-engineer", {"closed_at": "2026-12-26T00:00:00Z"}, "closed"),
    ("data-engineer", {"application_deadline": "2026-12-26"}, "deadline"),
    ("data-engineer", {"application_deadline": "2026-12-27"}, None),
    ("data-engineer", {"enrichment": {"posting_language": "de"}}, "language:de"),
    ("data-engineer", {"enrichment": {"posting_language": None}}, None),
    ("data-engineer", {"enrichment": {"experience_years_min": 2}}, None),
    ("data-engineer", {"enrichment": {"experience_years_min": 3}}, "experience:3"),
    ("data-engineer", {"title": "Sr. Data Engineer"}, "title:sr"),
    ("data-engineer", {"title": "Head of Data"}, "title:head of"),
    ("data-engineer", {"title": "Leadership Program, Data"}, None),
    ("data-engineer", {"title": "Misrouted Mail Analyst"}, None),
    # freehire could not file these, so the title has to say something familiar.
    ("data-engineer", {"category": None, "title": "IoT Developer Consultant"}, None),
    ("data-engineer", {"category": None, "title": "Εκπαιδευτικός Πληροφορικής"}, None),
    ("data-engineer", {"category": None, "title": "ΠΡΟΓΡΑΜΜΑΤΙΣΤΗΣ"}, None),
    ("data-engineer", {"category": None, "title": "Italian Customer Advisor"}, "uncategorized"),
    ("data-engineer", {"category": None, "title": "Νοσηλευτές / Νοσηλεύτριες"}, "uncategorized"),
    ("support-greek", {"title": "Reservations Agent"}, None),
    # An office in Athens is out of reach, a remote job in Greece is not.
    ("data-engineer", {"metros": ["Athens (GR)"]}, "location"),
    ("data-engineer", {"metros": ["Athens (GR)"], "work_mode": "remote"}, None),
    ("data-engineer", {"metros": ["Athens (GR)", "Thessaloníki (GR)"]}, None),
    ("java-europe", {"countries": ["de", "gr", "it"]}, None),
]


@pytest.mark.parametrize(("name", "change", "reason"), CASES)
def test_decision(raw_jobs, rules, name, change, reason):
    job = models.Job.model_validate({**raw_jobs[name], **change})
    decision = prefilter.check(job, rules, today=TODAY)
    assert decision.reason == reason
    assert decision.keep is (reason is None)


def test_reasons_are_stored_and_counted(raw_jobs, rules):
    now = datetime(2026, 12, 27, 8, 0, tzinfo=UTC)
    db = storage.Database(":memory:")
    db.migrate()
    for raw in raw_jobs.values():
        db.upsert_job(models.Job.model_validate(raw), profile="p", now=now)
    reasons = prefilter.apply_prefilter(db, rules, now=now)
    assert reasons == Counter({"location": 1, "seniority": 1, "age": 1})
    row = db.conn.execute(
        "SELECT status, status_reason FROM jobs WHERE slug = ?",
        (raw_jobs["senior"]["public_slug"],),
    ).fetchone()
    assert tuple(row) == ("filtered_out", "seniority:senior")
    db.close()
