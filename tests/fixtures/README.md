# Fixtures

Everything here is invented. The field names and shapes copy the freehire API as it answered on
27 December 2026, but no text comes from a real posting: freehire's terms do not allow showing its
postings to others without a plan, and this repository is public.

- `search_page.json`: one page of `GET /agent/jobs/search`.
- `rules.yaml`, `searches.yaml`: frozen copies of the files in `config/`. The tests read these, so changing
  your own weights or searches never breaks one.
- `master_cv_demo.yaml`: a made-up candidate, used by the tests and by `jp demo`.
