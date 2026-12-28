"""What the acceptance file of T03 leaves out: waiting, odd answers, and our own mistakes."""

import httpx2
import pytest

from job_pipeline.freehire import FreehireClient, FreehireError

HTML = "<html><body>nginx</body></html>"


def client_for(*answers, **options):
    """A client that gets these answers in order, the requests it made, and its pauses."""
    requests, slept = [], []
    left = iter(answers)

    def answer(request):
        requests.append(request)
        reply = next(left)
        if isinstance(reply, Exception):
            raise reply
        return reply

    client = FreehireClient(
        "https://freehire.test/api/v1",
        transport=httpx2.MockTransport(answer),
        sleep=slept.append,
        **options,
    )
    return client, requests, slept


def page(jobs, total=None):
    total = len(jobs or []) if total is None else total
    return httpx2.Response(200, json={"data": jobs, "meta": {"total": total}})


def numbered(raw, start, count):
    return [raw | {"public_slug": f"job-{n}"} for n in range(start, start + count)]


def busy(retry_after):
    return httpx2.Response(429, headers={"Retry-After": retry_after}, text=HTML)


def test_two_searches_are_also_a_second_apart():
    client, _, slept = client_for(page([]), page([]))
    client.search({})
    assert slept == []
    client.search({})
    assert slept == [1.0]


def test_waits_longer_after_every_failure():
    client, _, slept = client_for(*[httpx2.Response(503)] * 3, page([]))
    client.search({})
    assert slept == [2.0, 4.0, 8.0]


@pytest.mark.parametrize(
    ("retry_after", "pause"),
    [
        ("60", 60),
        ("0", 1.0),  # never faster than once a second, whatever the server allows
        ("Tue, 29 Dec 2026 10:00:00 GMT", 2.0),
        ("soon", 2.0),
    ],
)
def test_how_long_retry_after_makes_us_wait(retry_after, pause):
    client, requests, slept = client_for(busy(retry_after), page([]))
    client.search({})
    assert slept == [pause]
    assert len(requests) == 2


@pytest.mark.parametrize("status", [429, 503])
def test_does_not_wait_more_than_a_minute(status):
    answer = httpx2.Response(status, headers={"Retry-After": "61"}, text=HTML)
    client, requests, slept = client_for(answer, page([]))
    with pytest.raises(FreehireError, match="wait 61 seconds"):
        client.search({})
    assert slept == []
    assert len(requests) == 1


def test_an_html_error_page_stays_out_of_the_message():
    client, requests, _ = client_for(*[httpx2.Response(429, text=HTML)] * 4)
    with pytest.raises(FreehireError, match="429") as caught:
        client.search({})
    assert "<" not in str(caught.value)
    assert len(requests) == 4


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        (httpx2.Response(200, text=HTML), "Invalid JSON"),
        (httpx2.Response(200, json={"data": [{"title": "x"}], "meta": {"total": 1}}), "data.0."),
        (httpx2.Response(200, json={"data": []}), "meta"),
        (httpx2.Response(301, headers={"Location": "https://elsewhere.test"}), "301"),
        (httpx2.UnsupportedProtocol("no such protocol"), "no such protocol"),
    ],
)
def test_an_answer_we_cannot_use_is_an_error_at_once(answer, message):
    client, requests, _ = client_for(answer)
    with pytest.raises(FreehireError, match=message):
        client.search({})
    assert len(requests) == 1


def test_an_empty_page_ends_the_search(raw_jobs):
    first = page(numbered(raw_jobs["data-engineer"], 0, 100), total=300)
    client, requests, _ = client_for(first, page(None, total=300))
    assert len(client.search({})) == 100
    assert len(requests) == 2


def test_a_server_with_smaller_pages_loses_nothing(raw_jobs):
    raw = raw_jobs["data-engineer"]
    pages = [page(numbered(raw, start, 50), total=150) for start in (0, 50, 100)]
    client, requests, _ = client_for(*pages)
    assert len(client.search({})) == 150
    assert [r.url.params["offset"] for r in requests] == ["0", "50", "100"]


@pytest.mark.parametrize("name", ["limit", "offset", "description_format"])
def test_refuses_what_the_client_sets_itself(name):
    client, requests, _ = client_for()
    with pytest.raises(FreehireError, match=name):
        client.search({name: "5"})
    assert requests == []


def test_a_posting_that_does_not_exist():
    client, requests, _ = client_for(httpx2.Response(404, json={"error": "job not found"}))
    with pytest.raises(FreehireError, match="404 job not found"):
        client.get_job("nope")
    assert len(requests) == 1


def test_a_slug_cannot_change_the_address():
    client, requests, _ = client_for(httpx2.Response(404))
    with pytest.raises(FreehireError):
        client.get_job("../me?x=1")
    assert requests[0].url.raw_path == b"/api/v1/jobs/..%2Fme%3Fx%3D1"
