"""T03: read the freehire API without surprises."""

import copy

import pytest

httpx2 = pytest.importorskip("httpx2")
models = pytest.importorskip("job_pipeline.models")
freehire = pytest.importorskip("job_pipeline.freehire")


class Server:
    """A fake freehire. Give it answers in order; it records what it was asked."""

    def __init__(self, *answers) -> None:
        self.answers = list(answers)
        self.requests: list = []
        self.slept: list[float] = []

    def __call__(self, request):
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def client(self, **options):
        return freehire.FreehireClient(
            "https://freehire.test/api/v1",
            transport=httpx2.MockTransport(self),
            sleep=self.slept.append,
            **options,
        )


def page(jobs: list[dict], total: int | None = None, **meta):
    total = len(jobs) if total is None else total
    return httpx2.Response(
        200, json={"data": jobs, "meta": {"total": total, "limit": 100, "offset": 0, **meta}}
    )


def numbered(job: dict, count: int, start: int = 0) -> list[dict]:
    return [{**job, "public_slug": f"job-{n}"} for n in range(start, start + count)]


def test_reads_every_invented_posting(search_page):
    jobs = models.SearchPage.model_validate(search_page).data
    assert len(jobs) == 8
    first = jobs[0]
    assert first.metros == ["Thessaloníki (GR)"]
    assert [r.priority for r in first.enrichment.requirements][-1] == "preferred"


def test_null_lists_and_new_fields_do_not_break_anything(raw_jobs):
    job = models.Job.model_validate(raw_jobs["blank"])
    assert job.skills == [] and job.metros == [] and job.enrichment.requirements == []
    assert job.work_mode is None and job.age_days == 70


def test_uses_the_endpoint_with_full_descriptions(raw_jobs):
    server = Server(page([raw_jobs["data-engineer"]]))
    server.client().search({"countries": "GR"})
    asked = server.requests[0].url
    assert asked.path == "/api/v1/agent/jobs/search"  # /jobs/search cuts the description short
    assert asked.params["description_format"] == "markdown"
    assert asked.params["limit"] == "100"
    assert asked.params["countries"] == "GR"


def test_walks_all_pages_and_stops(raw_jobs):
    job = raw_jobs["data-engineer"]
    server = Server(
        page(numbered(job, 100), total=250),
        page(numbered(job, 100, start=100), total=250),
        page(numbered(job, 50, start=200), total=250),
    )
    jobs = server.client().search({})
    assert len(jobs) == 250
    assert [r.url.params["offset"] for r in server.requests] == ["0", "100", "200"]


def test_a_posting_that_moves_between_pages_is_kept_once(raw_jobs):
    job = raw_jobs["data-engineer"]
    server = Server(
        page(numbered(job, 100), total=150), page(numbered(job, 60, start=90), total=150)
    )
    slugs = [j.public_slug for j in server.client().search({})]
    assert len(slugs) == len(set(slugs)) == 150


def test_respects_max_jobs(raw_jobs):
    server = Server(page(numbered(raw_jobs["data-engineer"], 100), total=5_000))
    assert len(server.client().search({}, max_jobs=40)) == 40
    assert len(server.requests) == 1


def test_pauses_between_requests(raw_jobs):
    job = raw_jobs["data-engineer"]
    server = Server(
        page(numbered(job, 100), total=101), page(numbered(job, 1, start=100), total=101)
    )
    server.client(min_interval=1.0).search({})
    assert server.slept == [1.0]


def test_waits_as_long_as_the_server_asks(raw_jobs):
    server = Server(
        httpx2.Response(429, headers={"Retry-After": "7"}, text="slow down"),
        page([raw_jobs["data-engineer"]]),
    )
    assert len(server.client(min_interval=0).search({})) == 1
    assert 7.0 in server.slept


def test_survives_a_short_outage(raw_jobs):
    server = Server(
        httpx2.Response(503, text="<html>down</html>"),
        httpx2.ConnectTimeout("no answer"),
        page([raw_jobs["data-engineer"]]),
    )
    assert len(server.client().search({})) == 1


def test_gives_up_with_a_clear_error():
    server = Server(*[httpx2.Response(503)] * 4)
    with pytest.raises(freehire.FreehireError, match="503"):
        server.client(max_attempts=4).search({})
    assert len(server.requests) == 4


def test_does_not_retry_our_own_mistakes():
    server = Server(httpx2.Response(400, json={"error": "pagination too deep"}))
    with pytest.raises(freehire.FreehireError, match="pagination too deep"):
        server.client().search({})
    assert len(server.requests) == 1


def test_stops_when_a_filter_was_ignored(raw_jobs):
    ignored = [{"param": "skill", "did_you_mean": "skills"}]
    server = Server(page([raw_jobs["data-engineer"]], ignored_params=ignored))
    with pytest.raises(freehire.IgnoredParamsError, match="skills"):
        server.client().search({"skill": "python"})


def test_stops_when_a_filter_value_is_unknown(raw_jobs):
    server = Server(page([raw_jobs["data-engineer"]], ignored_values={"category": ["bakend"]}))
    with pytest.raises(freehire.IgnoredParamsError, match="bakend"):
        server.client().search({"category": "bakend"})


def test_reads_one_posting(raw_jobs):
    closed = copy.deepcopy(raw_jobs["data-engineer"]) | {"closed_at": "2026-12-26T10:00:00Z"}
    server = Server(httpx2.Response(200, json={"data": closed}))
    job = server.client().get_job("demo-junior-data-engineer-northwind-a1")
    assert job.closed_at is not None
    assert server.requests[0].url.path.endswith("/jobs/demo-junior-data-engineer-northwind-a1")
