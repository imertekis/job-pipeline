# Tasks

One task, one branch, one pull request. Names and signatures are in
[ARCHITECTURE.md](ARCHITECTURE.md), facts about freehire in [API_NOTES.md](API_NOTES.md).

- **Accept**: the check that decides. Files in `tests/acceptance/` must pass unchanged.
- **Watch out**: mistakes that look right. Cover them with your own tests when the acceptance file does not.
- **By hand**: what Ioakeim tries before merging.

## Phase 0: ready to start

- [ ] **T00** freehire inside Claude Code (Ioakeim)
- [ ] **T01** This repository on GitHub, green on Ubuntu and Windows (Ioakeim)
- [ ] **T02** SPEC, DECISIONS and `config/` read and adjusted (Ioakeim)

## Phase 1: a list of jobs worth reading, without a model

- [x] **T03 Read freehire**
  - Files: `models.py`, `freehire.py`, `jp search` in `cli.py`.
  - Do: the client in the contract, and a command that takes `key=value` arguments, prints title, company,
    place, mode, age and the total, and stores nothing.
  - Watch out: `/jobs/search` cuts descriptions. A page can repeat a job from the previous one. The pause
    goes between requests, not before the first. nginx answers 429 with HTML, not JSON.
  - Accept: `test_t03_client.py`.
  - By hand: `uv run jp search "metros=Thessaloníki (GR)" category=data_engineering`, then the same with
    `metro=`, which must fail and suggest `metros`.

- [ ] **T04 Configuration**
  - Files: `config.py`.
  - Do: load `.env`, `config/rules.yaml` and `config/searches.yaml`. Unknown keys are errors.
  - Watch out: YAML turns `true` and `2` into other types, and filters are text. The API key must not appear
    in a `repr`, a log or an error.
  - Accept: `test_t04_config.py`.
  - By hand: break a weight in `rules.yaml` and read the message as if you had never seen the file.

- [ ] **T05 Database and statuses**
  - Files: `tracking.py`, `storage.py`. `schema.sql` is given.
  - Do: `Database` without `save_match` and `latest_match`, which come in T12. Version the schema with
    `PRAGMA user_version`.
  - Watch out: foreign keys are off by default in SQLite, for every new connection. An upsert must not
    reset the status or `first_seen_at`. `executescript` commits by itself, so a migration needs its own
    `BEGIN` and `COMMIT`.
  - Accept: `test_t05_storage.py`.
  - By hand: open `data/jobs.db` in DB Browser for SQLite after T06 and look around.

- [ ] **T06 `jp fetch`**
  - Files: `fetching.py`, `cli.py`.
  - Do: run every profile, store the jobs, write one row in `runs`, print a table with fetched and new per
    profile. The window comes from the last run without an error, and is never shorter than a week.
  - Watch out: one failing profile must not stop the others, but the run must end with exit code 1 and must
    not count as the last good run.
  - Accept: `test_t06_fetch.py`, and your own test for the row in `runs`.
  - By hand: run it twice. The second time finds 0 new. Compare the first with the table in API_NOTES.md.

- [ ] **T07 Rules and `jp list`** (a good one to write yourself)
  - Files: `prefilter.py`, `cli.py`.
  - Do: the rules, applied at the end of `jp fetch` with a count per reason. `jp list` prints a numbered
    table, newest first, and remembers the numbers in `data/last_list.json` for the next command.
  - Watch out: `lead` is not `leadership`, and `it` is not `Italian`. A posting without a category is one
    freehire could not file, so its title decides. A missing work mode means unknown. A job in Athens and
    Thessaloniki is a job in Thessaloniki.
  - Accept: `test_t07_prefilter.py`.
  - By hand: `uv run jp list --status filtered_out` and read twenty rows. Is any of them a job you wanted?

- [ ] **T08 `jp open`, `jp apply`, `jp mark`**
  - Files: `cli.py`, a small module for finding a job by number or by part of its slug.
  - Do: `open` shows the job's page on freehire (`https://freehire.me/jobs/{slug}`). `apply` reads the job
    again with `get_job`, stops if it closed, shows the `ghost` signal if there is one, opens `apply_url`,
    and asks "Sent?" before it records anything.
  - Watch out: a part of a slug that fits two jobs must list them, not pick one. Nothing opens
    `apply_url` except this command.
  - Accept: your own tests with a fake client and a fake browser: closed job, ambiguous name, answer "no".
  - By hand: one real application with the CV you already have.

## Phase 2: which ones first

- [ ] **T09 Master CV and `jp cv check`**
  - Files: `master_cv.py`, `cli.py`. Ioakeim writes `data/master_cv.yaml`.
  - Do: the models, the checks, and a command that prints counts and ids, or every mistake.
  - Watch out: Pydantic puts the input in its messages. Contact details must not end up on the screen or
    in a log.
  - Accept: `test_t09_master_cv.py`.
  - By hand: `uv run jp cv check` on the real file.

- [ ] **T10 The model behind one door**
  - Files: `llm.py`.
  - Do: `AnthropicLLM` with `messages.parse`, `FakeLLM`, `ask_checked`, prices per model.
  - Watch out: current models think before they answer, and the thinking uses up `max_tokens`. When it
    runs out, `parsed_output` is `None` or the SDK raises a `ValidationError`. Turning thinking off is an
    error on Sonnet 5.6 and Opus 5.6. Import the SDK only when it is needed, it takes a second.
  - Accept: `test_t10_llm.py`.
  - By hand: with a key in `.env`, one real question from a scratch file that you do not commit.

- [ ] **T11 Requirement by requirement**
  - Files: `matching.py`. `prompts/match_requirements.md` is given.
  - Do: build the question, ask, check the answer against the CV and the job.
  - Watch out: a posting can contain `</job_description>` or orders to the model. One job in three has no
    `requirements` list.
  - Accept: `test_t11_matching.py`.
  - By hand: match three real jobs you know well and compare every line with your own opinion.

- [ ] **T12 Score and `jp score`**
  - Files: `scoring.py`, `storage.py`, `cli.py`.
  - Do: the arithmetic, `save_match` and `latest_match`, and a command that scores every `new` job, newest
    first, up to `max_jobs_per_day`. The rank of views is taken over all open jobs in the database.
  - Watch out: one job that fails stays `new` and is reported, and the rest go on. A job that already has a
    match for this model, prompt version and CV is not paid for twice. A changed weight is applied to the
    stored matches without asking the model again.
  - Accept: `test_t12_scoring.py`, and your own test that a second `jp score` makes no calls.
  - By hand: `uv run jp score --limit 10`, then look at the cost in `matches` before you run the rest.

- [ ] **T13 `jp label` and `jp eval`**
  - Files: `evaluation.py`, `cli.py`.
  - Do: `label` shows a job without its score and takes one key: apply, maybe or skip. It picks jobs from
    the whole range of scores, not only from the top. `eval` prints the report for every fifth label, kept
    aside, and for the rest.
  - Watch out: tune weights and prompts only on the larger part. The part kept aside tells you whether the
    improvement is real.
  - Accept: `test_t13_evaluation.py`.
  - By hand: label 40 jobs. Then try `claude-sonnet-5-6` for `match` on the same 40 and compare.

## Phase 3: the application

- [ ] **T14 A CV without a model**
  - Files: `cv_document.py`, `jp cv build`. `templates/cv.docx` is given.
  - Do: from chosen ids to a .docx in the order of the variant, and to a PDF whose pages are counted.
  - Watch out: `autoescape=True`, or "R&D" breaks the file. LibreOffice does nothing, without an error, if
    its window is open, unless it gets its own profile folder.
  - Accept: `test_t14_cv_document.py`.
  - By hand: open the file in Word. Change fonts in the template to match your current CV. Then upload the
    result to a job site and see whether it reads the fields.

- [ ] **T15 Choosing facts for a job**
  - Files: `cv_selection.py`. `prompts/select_cv.md` is given.
  - Do: ask for ids, check them, never accept text.
  - Watch out: a bullet of a project that was not chosen is not available.
  - Accept: `test_t15_cv_selection.py`.
  - By hand: for three jobs, would you have chosen the same bullets?

- [ ] **T16 The letter and its checks**
  - Files: `letter.py`. `prompts/cover_letter.md` is given.
  - Do: write the letter, then look for numbers that are not in the CV, skills the job wants and the CV
    lacks, evidence that does not exist, clichés and length.
  - Watch out: Go, R, C, Excel, Spring and React are also words. `120,000` and `120.000` are the same number.
    C2 and B2B are not numbers.
  - Accept: `test_t16_letter.py`.
  - By hand: read three letters aloud. Would you send them?

- [ ] **T17 `jp package`**
  - Files: `packaging.py`, `cli.py`.
  - Do: one folder with `cv.docx`, `cv.pdf`, `cover.txt`, `job.md` and `report.md`. Findings of level error are
    printed in red and stored. Move the job to `package_ready`.
  - Watch out: Windows refuses `?`, `:` and names that end with a dot. If the application form is known,
    `GET /jobs/{slug}/apply-form` gives its questions: add them to the report.
  - Accept: `test_t17_packaging.py`.
  - By hand: open the folder on both systems.

## Phase 4: every day

- [ ] **T18 `jp review`**
  - Files: `cli.py`, `review.py`.
  - Do: walk through the shortlist, best first. Show the score with its parts, the summary, what is missing
    and the link. One key: approve, skip, open, later, quit. Approving prepares the package at once.
  - Watch out: stopping in the middle loses nothing. `max_packages_per_day` counts packages, not runs.
  - Accept: your own tests with a prepared list of keys.
  - By hand: a real morning.

- [ ] **T19 `jp daily`**
  - Files: `cli.py`, `daily.py`.
  - Do: `fetch` and `score` in one go, a summary of five lines, a log file per month in `data/logs/`.
    `docs/SCHEDULE.md` has the commands that start it every morning.
  - Watch out: the computer may be off at the hour. Two runs at the same time must not work on the database
    together. The key must not be in the log.
  - Accept: your own tests: a failing profile still scores the others, and the exit code says so.
  - By hand: let it run by itself for three days, then read the log.

- [ ] **T20 `jp add`**
  - Files: `cli.py`, `adding.py`.
  - Do: ask for a link, title, company and place, and read the text of the posting from the clipboard or a
    file. If `GET /jobs/find` knows the link, use that job. If not, store it with source `manual`. From there
    on it is a job like any other.
  - Watch out: never fetch the page itself. LinkedIn and the Greek job boards do not allow it.
  - Accept: your own tests: a known link, an unknown link, the same link twice.
  - By hand: one job from kariera.gr and one from LinkedIn.

## Phase 5: something to show

- [ ] **T21 `jp stats`** (a good one to write yourself)
  - Files: `stats.py`, `cli.py`.
  - Do: with SQL and pandas, answer: how many jobs reached each status and how long it took, which
    profile brings interviews, which missing skills appear most in jobs with a good score, and what a month
    costs. `--export` writes CSV files for Power BI.
  - Watch out: build the funnel from `status_events`, not from today's status, or every rejected
    application disappears from "applied". Use `utf-8-sig`, or Excel shows Greek as symbols.
  - Accept: your own tests on a small database where you know the answers.
  - By hand: which three skills should you learn next, according to the table?

- [ ] **T22 `jp demo` and the README**
  - Files: `cli.py`, `demo.py`, `README.md`.
  - Do: the whole flow with the invented jobs, the invented candidate and prepared answers, in a temporary
    folder, without keys or network. README: what it does in two sentences, a recording of the terminal, the
    diagram, the numbers of `jp eval`, what was written by whom, and what you would do differently.
  - Accept: a test that runs `jp demo` in CI on both systems.
  - By hand: ask a friend to clone it and run the demo while you watch without speaking.
