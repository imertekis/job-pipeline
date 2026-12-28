"""T05: a database that never loses or doubles anything."""

import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

models = pytest.importorskip("job_pipeline.models")
tracking = pytest.importorskip("job_pipeline.tracking")
storage = pytest.importorskip("job_pipeline.storage")

S = tracking.Status
NOW = datetime(2026, 12, 27, 8, 0, tzinfo=UTC)


@pytest.fixture
def db():
    database = storage.Database(":memory:")
    database.migrate()
    yield database
    database.close()


@pytest.fixture
def job(raw_jobs):
    return models.Job.model_validate(raw_jobs["support-greek"])


def test_migrating_twice_is_harmless(tmp_path):
    path = tmp_path / "nested" / "jobs.db"
    for _ in range(2):
        database = storage.Database(path)
        database.migrate()
        database.close()
    assert path.exists()


def test_a_newer_database_is_refused(tmp_path):
    path = tmp_path / "jobs.db"
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA user_version = 999")
    conn.close()
    database = storage.Database(path)
    with pytest.raises(RuntimeError):
        database.migrate()
    database.close()


def test_a_job_is_new_only_once(db, job):
    assert db.upsert_job(job, profile="thessaloniki", now=NOW) is True
    assert db.upsert_job(job, profile="office-thessaloniki", now=NOW + timedelta(days=1)) is False
    row = db.conn.execute("SELECT * FROM jobs").fetchall()
    assert len(row) == 1
    assert row[0]["first_seen_at"].startswith("2026-12-27")
    assert row[0]["last_seen_at"].startswith("2026-12-28")
    assert db.conn.execute("SELECT count(*) FROM job_profiles").fetchone()[0] == 2


def test_an_update_keeps_the_status(db, job):
    db.upsert_job(job, profile="p", now=NOW)
    db.set_status(job.public_slug, S.APPLIED, now=NOW)
    db.upsert_job(job.model_copy(update={"view_count": 99}), profile="p", now=NOW)
    assert db.status_of(job.public_slug) == S.APPLIED
    assert db.conn.execute("SELECT view_count FROM jobs").fetchone()[0] == 99


def test_greek_text_survives_the_round_trip(db, job):
    db.upsert_job(job, profile="p", now=NOW)
    [read] = db.jobs_with_status([S.NEW])
    assert read.title == "Υπάλληλος Υποστήριξης Πελατών"
    assert read == job


def test_every_change_is_written_down(db, job):
    db.upsert_job(job, profile="p", now=NOW)
    db.set_status(job.public_slug, S.APPROVED, now=NOW)
    db.set_status(job.public_slug, S.APPLIED, now=NOW + timedelta(hours=1), note="by email")
    events = db.conn.execute("SELECT * FROM status_events ORDER BY id").fetchall()
    assert [(e["from_status"], e["to_status"]) for e in events] == [
        (None, "new"),
        ("new", "approved"),
        ("approved", "applied"),
    ]
    assert events[-1]["note"] == "by email"


@pytest.mark.parametrize(
    ("path", "bad"),
    [
        ([], S.INTERVIEW),
        ([S.APPLIED, S.REJECTED], S.OFFER),
        ([S.APPLIED], S.NEW),
        ([S.SKIPPED], S.APPLIED),
    ],
)
def test_impossible_changes_are_refused(db, job, path, bad):
    db.upsert_job(job, profile="p", now=NOW)
    for step in path:
        db.set_status(job.public_slug, step, now=NOW)
    before = db.status_of(job.public_slug)
    with pytest.raises(tracking.TransitionError):
        db.set_status(job.public_slug, bad, now=NOW)
    assert db.status_of(job.public_slug) == before


def test_a_late_answer_is_possible(db, job):
    db.upsert_job(job, profile="p", now=NOW)
    for step in (S.APPLIED, S.EXPIRED, S.INTERVIEW, S.OFFER, S.ACCEPTED):
        db.set_status(job.public_slug, step, now=NOW)
    assert db.status_of(job.public_slug) == S.ACCEPTED


def test_an_unknown_slug_is_a_key_error(db):
    with pytest.raises(KeyError):
        db.status_of("nope")


def test_foreign_keys_are_enforced(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute("INSERT INTO job_profiles VALUES ('nope', 'p')")
