"""T12: numbers a person can check with a pencil."""

from datetime import UTC, datetime

import pytest

from conftest import FIXTURES

config = pytest.importorskip("job_pipeline.config")
models = pytest.importorskip("job_pipeline.models")
llm = pytest.importorskip("job_pipeline.llm")
matching = pytest.importorskip("job_pipeline.matching")
storage = pytest.importorskip("job_pipeline.storage")
scoring = pytest.importorskip("job_pipeline.scoring")

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def rules():
    return config.load_rules(FIXTURES / "rules.yaml").scoring


def match(*statuses: tuple[str, str], blockers=()):
    needs = [
        matching.RequirementMatch(text="x", kind=k, status=s, evidence=[], skill=None)
        for k, s in statuses
    ]
    return matching.MatchResult(
        requirements=needs, blockers=list(blockers), variant="data", job_language="en", summary=""
    )


MET, HALF, MISS = ("must", "met"), ("must", "partial"), ("must", "missing")
NICE, NO_NICE = ("nice", "met"), ("nice", "missing")


@pytest.mark.parametrize(
    ("statuses", "fit"),
    [
        ([MET, MET, MET, NO_NICE], 90),  # 9 of 10 points
        ([MET, HALF, MISS], 50),  # 4.5 of 9
        ([MISS, MISS, NICE], 14),  # 1 of 7
        ([NICE, NO_NICE], 50),
        ([MISS], 0),
    ],
)
def test_fit(rules, statuses, fit):
    assert scoring.fit_score(match(*statuses), rules) == fit


def test_a_blocker_caps_the_fit(rules):
    assert scoring.fit_score(match(MET, MET, blockers=["language"]), rules) == 30
    assert scoring.fit_score(match(MISS, blockers=["language"]), rules) == 0


def test_local_jobs_have_the_least_competition(raw_jobs, rules):
    def value(name, rank=0.5, **change):
        job = models.Job.model_validate({**raw_jobs[name], **change})
        return scoring.competition(job, rank, rules, home="gr")

    local, home, world = value("data-engineer"), value("backend-greece"), value("java-europe")
    assert (local, home, world) == pytest.approx((0.85, 0.57, 0.29))
    assert value("data-engineer", work_mode=None) == pytest.approx(local)
    assert value("backend-greece", countries=["gr", "it"]) == pytest.approx(world)
    assert value("backend-greece", rank=0.0) > value("backend-greece", rank=1.0)


def test_views_are_compared_per_day(raw_jobs):
    raw = raw_jobs["java-europe"] | {"created_at": "2026-12-17T12:00:00Z", "view_count": 900}
    assert scoring.views_per_day(models.Job.model_validate(raw), NOW) == pytest.approx(90)
    fresh = raw | {"created_at": "2026-12-27T11:00:00Z"}
    assert scoring.views_per_day(models.Job.model_validate(fresh), NOW) == pytest.approx(900)


def test_percentile():
    assert scoring.percentile(5, [1, 2, 5, 9]) == 0.5
    assert scoring.percentile(0, [1, 2]) == 0
    assert scoring.percentile(3, []) == 0.5


def test_the_whole_sum(raw_jobs, rules):
    job = models.Job.model_validate(raw_jobs["data-engineer"])
    s = scoring.score(job, match(MET, MET, MET, NO_NICE), rules, home="gr", views_rank=0.5)
    # 0.30*0.85 + 0.25*0.90 + 0.20*1.0 + 0.15*1.0 + 0.10*0.90 = 0.92
    assert s.fit == 90
    assert s.final == 92
    assert s.shortlisted
    assert set(s.parts) == {"competition", "fit", "prospects", "work_mode", "freshness"}


def test_a_great_job_with_a_poor_fit_is_not_shortlisted(raw_jobs, rules):
    job = models.Job.model_validate(raw_jobs["data-engineer"])
    s = scoring.score(job, match(MET, MISS, MISS), rules, home="gr", views_rank=0.0)
    assert s.final >= rules.shortlist
    assert s.fit < rules.min_fit
    assert not s.shortlisted


def test_an_unknown_category_uses_the_default(raw_jobs, rules):
    job = models.Job.model_validate(raw_jobs["data-engineer"] | {"category": "wizardry"})
    s = scoring.score(job, match(MET), rules, home="gr", views_rank=0.5)
    assert s.parts["prospects"] == rules.prospects["default"]


def test_a_judgement_survives_the_database(raw_jobs, rules):
    job = models.Job.model_validate(raw_jobs["data-engineer"])
    judged = match(MET, NO_NICE, blockers=["degree"])
    numbers = scoring.score(job, judged, rules, home="gr", views_rank=0.5)
    db = storage.Database(":memory:")
    db.migrate()
    db.upsert_job(job, profile="p", now=NOW)
    assert db.latest_match(job.public_slug) is None
    for _ in range(2):  # judging again with the same model, prompt and CV replaces the first one
        db.save_match(
            job.public_slug,
            judged,
            numbers,
            model="claude-haiku-5-5",
            prompt_version="1",
            cv_hash="abc",
            usage=llm.Usage(1_000, 200),
            now=NOW,
        )
    assert db.latest_match(job.public_slug) == judged
    row = db.conn.execute("SELECT count(*), max(final), max(cost_usd) FROM matches").fetchone()
    assert tuple(row) == (1, numbers.final, pytest.approx(0.0002))
    assert db.conn.execute("SELECT count(*) FROM match_requirements").fetchone()[0] == 2
    db.close()
