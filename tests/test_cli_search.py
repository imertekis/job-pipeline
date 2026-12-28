from functools import partial

import httpx2
import pytest
from typer.testing import CliRunner

from job_pipeline import cli
from job_pipeline.freehire import FreehireClient


@pytest.fixture
def run(monkeypatch):
    """Runs `jp search` against one prepared answer. Returns the result and the requests."""
    monkeypatch.setenv("COLUMNS", "200")

    def run(*arguments, jobs=(), **meta):
        requests = []

        def answer(request):
            requests.append(request)
            meta.setdefault("total", len(jobs))
            return httpx2.Response(200, json={"data": list(jobs), "meta": meta})

        fake = partial(FreehireClient, transport=httpx2.MockTransport(answer))
        monkeypatch.setattr(cli, "FreehireClient", fake)
        return CliRunner().invoke(cli.app, ["search", *arguments]), requests

    return run


def test_prints_a_row_per_posting_and_the_total(run, raw_jobs):
    result, requests = run("metros=Thessaloníki (GR)", jobs=raw_jobs.values(), total=1_114)
    assert result.exit_code == 0
    row = next(line for line in result.output.splitlines() if "Junior Data Engineer" in line)
    for cell in ("Northwind Demo", "Thessaloniki, Greece", "hybrid", "3 d"):
        assert cell in row
    assert "Υπάλληλος Υποστήριξης Πελατών" in result.output
    assert "8 of 1,114 postings" in result.output
    assert [r.url.params["metros"] for r in requests] == ["Thessaloníki (GR)"]


def test_what_is_not_stated_is_a_question_mark(run, raw_jobs):
    raw = raw_jobs["blank"] | {"reality": None}
    result, _ = run("category=backend", jobs=[raw, raw | {"countries": None}])
    rows = [line for line in result.output.splitlines() if "Blank Demo" in line]
    assert "GR" in rows[0] and rows[0].count("?") == 2
    assert rows[1].count("?") == 3


@pytest.mark.parametrize("title", ["[remote] Developer", "Developer [/b]", "C++ [bold red]"])
def test_a_title_is_text_and_not_markup(run, raw_jobs, title):
    result, _ = run("category=backend", jobs=[raw_jobs["data-engineer"] | {"title": title}])
    assert result.exit_code == 0
    assert title in result.output


def test_an_ignored_filter_is_one_line_and_exit_code_1(run, raw_jobs):
    ignored = [{"param": "metro", "did_you_mean": "metros"}]
    result, _ = run("metro=x", jobs=[raw_jobs["data-engineer"]], ignored_params=ignored)
    assert result.exit_code == 1
    assert "did you mean 'metros'?" in result.stderr
    assert len(result.stderr.splitlines()) == 1
    assert result.stdout == ""


@pytest.mark.parametrize(
    "arguments", [[], ["python"], ["=python"], ["skills="], ["skills=python", "skills=sql"]]
)
def test_a_mistake_in_the_arguments_asks_nothing(run, arguments):
    result, requests = run(*arguments)
    assert result.exit_code == 2
    assert requests == []
