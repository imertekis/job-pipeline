"""The only module that talks to freehire. What we know about its API is in docs/API_NOTES.md."""

import time
from collections.abc import Callable, Mapping
from urllib.parse import quote

import httpx2
from pydantic import BaseModel, ValidationError

from job_pipeline.models import Job, SearchMeta, SearchPage

PAGE_SIZE = 100  # the most freehire gives at once
LONGEST_WAIT = 60  # seconds
SET_BY_US = {"description_format", "limit", "offset"}
TEMPORARY = (httpx2.TimeoutException, httpx2.NetworkError, httpx2.RemoteProtocolError)


class FreehireError(Exception):
    """freehire did not give a usable answer."""


class IgnoredParamsError(FreehireError):
    """freehire ignored a filter, so the postings are not the ones we asked for."""


class _JobAnswer(BaseModel):
    data: Job


class FreehireClient:
    def __init__(
        self,
        base_url: str = "https://freehire.me/api/v1",
        *,
        transport: httpx2.BaseTransport | None = None,
        sleep: Callable[[float], object] = time.sleep,
        min_interval: float = 1.0,
        max_attempts: int = 4,
    ) -> None:
        self._http = httpx2.Client(base_url=base_url, transport=transport, timeout=30)
        self._sleep = sleep
        self._min_interval = min_interval
        self._max_attempts = max_attempts
        self._asked_before = False

    def search(self, params: Mapping[str, str], *, max_jobs: int = 500) -> list[Job]:
        """The postings that fit the filters, newest first, each one once."""
        found: dict[str, Job] = {}
        offset = 0
        while len(found) < max_jobs:
            page = self.search_page(params, offset=offset)
            for job in page.data:
                found.setdefault(job.public_slug, job)
            offset += len(page.data)
            if not page.data or offset >= page.meta.total:
                break
        return list(found.values())[:max_jobs]

    def search_page(self, params: Mapping[str, str], *, offset: int = 0) -> SearchPage:
        """One page of at most 100 postings, with the total in `meta`."""
        if taken := SET_BY_US & params.keys():
            raise FreehireError(f"Leave out {', '.join(sorted(taken))}. The tool sets it itself.")
        query = {
            "sort": "created_at",
            "order": "desc",
            **params,
            "description_format": "markdown",
            "limit": str(PAGE_SIZE),
            "offset": str(offset),
        }
        # /jobs/search looks right but cuts the descriptions.
        page = _read(SearchPage, self._get("/agent/jobs/search", query))
        if ignored := _ignored(page.meta):
            raise IgnoredParamsError(f"freehire does not know {'; '.join(ignored)}")
        return page

    def get_job(self, slug: str) -> Job:
        """One posting, also after it closed."""
        return _read(_JobAnswer, self._get(f"/jobs/{quote(slug, safe='')}")).data

    def _get(self, path: str, params: Mapping[str, str] | None = None) -> bytes:
        wait = 0.0
        for attempt in range(1, self._max_attempts + 1):
            if self._asked_before:
                self._sleep(max(wait, self._min_interval))
            self._asked_before = True
            wait = 2.0**attempt
            try:
                response = self._http.get(path, params=params)
            except TEMPORARY as error:
                problem = f"no answer ({type(error).__name__})"
                continue
            except httpx2.HTTPError as error:
                raise FreehireError(f"Cannot reach freehire: {error}") from error
            if response.is_success:
                return response.content
            problem = _describe(response)
            if response.status_code != 429 and response.status_code < 500:
                raise FreehireError(f"freehire refused the request: {problem}")
            asked_to_wait = _retry_after(response)
            if asked_to_wait is None:
                continue
            if asked_to_wait > LONGEST_WAIT:
                raise FreehireError(
                    f"freehire asked us to wait {asked_to_wait} seconds. Try later. ({problem})"
                )
            wait = asked_to_wait
        raise FreehireError(f"freehire failed {self._max_attempts} times. The last time: {problem}")


def _read[T: BaseModel](model: type[T], content: bytes) -> T:
    try:
        return model.model_validate_json(content)
    except ValidationError as error:
        first = error.errors(include_url=False)[0]
        place = ".".join(str(part) for part in first["loc"]) or "the whole answer"
        raise FreehireError(f"freehire sent something new in {place}: {first['msg']}") from error


def _ignored(meta: SearchMeta) -> list[str]:
    problems = []
    for item in meta.ignored_params:
        hint = item.get("did_you_mean")
        suggestion = f" (did you mean '{hint}'?)" if hint else ""
        problems.append(f"the filter '{item.get('param')}'{suggestion}")
    for name, values in meta.ignored_values.items():
        problems.append(f"the {name} '{', '.join(values)}'")
    return problems


def _describe(response: httpx2.Response) -> str:
    """The status and freehire's own words. An error page from nginx is HTML and stays out."""
    try:
        detail = response.json()["error"]
    except ValueError, KeyError, TypeError:
        detail = response.reason_phrase
    return f"HTTP {response.status_code} {detail}"


def _retry_after(response: httpx2.Response) -> int | None:
    """Seconds. The header can also be a date, and then our own waiting times are good enough."""
    value = response.headers.get("Retry-After", "")
    return int(value) if value.isdecimal() else None
