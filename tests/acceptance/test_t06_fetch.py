"""T06: one round of fetching, where one bad profile does not spoil the rest."""

from datetime import UTC, datetime, timedelta

import pytest

config = pytest.importorskip("job_pipeline.config")
models = pytest.importorskip("job_pipeline.models")
freehire = pytest.importorskip("job_pipeline.freehire")
storage = pytest.importorskip("job_pipeline.storage")
fetching = pytest.importorskip("job_pipeline.fetching")

NOW = datetime(2026, 12, 27, 8, 0, tzinfo=UTC)


class FakeSource:
    def __init__(self, answers: dict) -> None:
        self.answers = answers
        self.asked: list[dict] = []

    def search(self, params, *, max_jobs=500):
        self.asked.append(params)
        answer = self.answers[params["name_for_test"]]
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def db():
    database = storage.Database(":memory:")
    database.migrate()
    yield database
    database.close()


def searches(*names: str):
    return config.Searches(
        defaults={"category": "backend"},
        profiles=[config.Profile(name=n, params={"name_for_test": n}) for n in names],
    )


@pytest.mark.parametrize(
    ("days_ago", "window"), [(None, 30), (0, 7), (1, 7), (5, 7), (6, 8), (28, 30), (300, 30)]
)
def test_the_window_covers_days_without_a_run(days_ago, window):
    last = None if days_ago is None else NOW - timedelta(days=days_ago)
    assert fetching.window_days(last, NOW) == window


def test_second_round_finds_nothing_new(db, raw_jobs):
    jobs = [models.Job.model_validate(raw_jobs[n]) for n in ("data-engineer", "backend-greece")]
    source = FakeSource({"a": jobs, "b": jobs[:1]})
    first = fetching.fetch_all(source, db, searches("a", "b"), window=30, now=NOW)
    assert first.fetched == {"a": 2, "b": 1}
    assert first.new == {"a": 2, "b": 0}
    second = fetching.fetch_all(source, db, searches("a", "b"), window=2, now=NOW)
    assert second.new == {"a": 0, "b": 0}


def test_the_window_uses_the_date_freehire_first_saw_the_job(db):
    source = FakeSource({"a": []})
    fetching.fetch_all(source, db, searches("a"), window=3, now=NOW)
    assert source.asked[0]["open_within_days"] == "3"
    assert "posted_within_days" not in source.asked[0]  # boards rewrite that date
    assert source.asked[0]["category"] == "backend"


def test_one_failing_profile_does_not_stop_the_others(db, raw_jobs):
    job = models.Job.model_validate(raw_jobs["data-engineer"])
    source = FakeSource({"a": freehire.FreehireError("HTTP 503"), "b": [job]})
    summary = fetching.fetch_all(source, db, searches("a", "b"), window=2, now=NOW)
    assert summary.errors == {"a": "HTTP 503"}
    assert summary.new == {"b": 1}
