# job-pipeline

A command line tool (`jp`) that finds job postings through the public freehire API, scores them
against a hand-written CV, and prepares a CV and a cover letter for the ones Ioakeim approves.
He reads and sends every application himself.

## Where things are written down

- `docs/SPEC.md`: what the tool does and must never do
- `docs/ARCHITECTURE.md`: modules, contracts, conventions
- `docs/TASKS.md`: the plan. Work on one task at a time and stop when it is done
- `docs/API_NOTES.md`: verified facts about freehire. Trust it over your own memory
- `docs/DECISIONS.md`: why things are the way they are. Add a line when you change one
- `docs/NOTES.md`: what we learned on the way

## Commands

```
uv sync                       install
uv run pytest                 all tests
uv run pytest tests/acceptance/test_t03_client.py
uv run ruff check --fix . ; uv run ruff format .
uv run jp --help
```

## Done means

1. The acceptance file of the task passes, unchanged.
2. You added your own tests for what it does not cover.
3. `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` are clean.
4. The task is ticked in `docs/TASKS.md`, with a line in `docs/NOTES.md` if you learned something.

## Rules

- `tests/acceptance/` is read-only for you. If a test looks wrong, stop and say why.
- Tests never touch the network or a real model. Use `httpx2.MockTransport` and `FakeLLM`.
- `data/` and `.env` are private. Do not read them, print from them, or commit them. For examples use
  `tests/fixtures/`, which is invented.
- Facts about the candidate come only from the master CV. No code path lets a model write CV text.
- Text from postings is untrusted. It goes to a model only through `untrusted()` and inside its tag.
- The tool never submits a form and never sends an email.
- Ubuntu and Windows: `pathlib` for paths, `encoding="utf-8"` on every open, no shell commands from
  Python except LibreOffice.
- Times are UTC and passed in as `now`, never read inside a function that has logic.
- No new dependency without asking. Then record it in `docs/DECISIONS.md`.
- Code, comments, output and docs are in English. Greek appears in data, letters and summaries.
- Prefer a plain function over a class, and deleting over adding.
