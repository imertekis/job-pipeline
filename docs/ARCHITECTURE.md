# Architecture

```mermaid
flowchart LR
    API[freehire API] --> fetch[fetching] --> db[(SQLite)]
    paste[pasted posting] --> db
    db --> rules[prefilter] --> match[matching: small model] --> score[scoring: plain arithmetic]
    cv[/master_cv.yaml/] --> match
    score --> person{{person approves}}
    person --> pack[packaging: CV, letter, report]
    cv --> pack
    pack --> person2{{person reads and sends}} --> track[tracking and stats]
```

Everything before the first person runs unattended. Nothing after it does.

## Shape

One flat package, `src/job_pipeline/`. `cli.py` reads arguments, calls one or two functions and prints. The
other modules know nothing about the terminal. Dependencies point downwards in this list:

| Module | Task | Job | Uses |
| --- | --- | --- | --- |
| `models.py` | T03 | What we read from freehire | |
| `freehire.py` | T03 | The only module that talks to freehire | models |
| `config.py` | T04 | `.env`, `config/rules.yaml`, `config/searches.yaml` | |
| `tracking.py` | T05 | Statuses and allowed changes | |
| `storage.py` | T05, T12 | The only module with SQL that writes | models, tracking |
| `fetching.py` | T06 | One round of fetching | config, freehire, storage |
| `prefilter.py` | T07 | Rules without a model | config, models, storage |
| `master_cv.py` | T09 | The candidate's facts | |
| `llm.py` | T10 | The only module that talks to a model | config |
| `matching.py` | T11 | Requirement by requirement | llm, master_cv, models |
| `scoring.py` | T12 | From a match to a number | config, matching, models |
| `evaluation.py` | T13 | Ranking against a person's labels | |
| `cv_document.py` | T14 | From chosen facts to .docx and .pdf | master_cv |
| `cv_selection.py` | T15 | Which facts suit a job | cv_document, llm, matching |
| `letter.py` | T16 | The letter and its checks | config, llm, matching |
| `packaging.py` | T17 | One folder per application | all of the above |
| `stats.py` | T21 | Reading queries and tables | storage |

## Contracts

The acceptance tests rely on these names. Add what you need, but do not rename.

```python
# models.py
class Job(BaseModel): ...          # fields as in tests/fixtures/search_page.json; .age_days property
class SearchPage(BaseModel):       # data: list[Job], meta: SearchMeta

# freehire.py
class FreehireError(Exception): ...
class IgnoredParamsError(FreehireError): ...
class FreehireClient:
    def __init__(self, base_url=..., *, transport=None, sleep=time.sleep,
                 min_interval=1.0, max_attempts=4): ...
    def search(self, params: Mapping[str, str], *, max_jobs: int = 500) -> list[Job]: ...
    def search_page(self, params: Mapping[str, str], *, offset: int = 0) -> SearchPage: ...
    def get_job(self, slug: str) -> Job: ...

# config.py
class ConfigError(Exception): ...
class Settings(BaseSettings): ...  # anthropic_api_key: SecretStr | None, freehire_api_url, data_dir
class ModelChoice(BaseModel): ...  # name, effort
class Rules(BaseModel): ...        # models, prefilter, scoring, letter: same shape as rules.yaml
class Profile(BaseModel): ...      # name, params
class Searches(BaseModel):         # defaults, profiles
    def params_for(self, profile: Profile) -> dict[str, str]: ...
def load_rules(path: Path) -> Rules: ...
def load_searches(path: Path) -> Searches: ...

# tracking.py
class Status(StrEnum): ...         # NEW, FILTERED_OUT, SCORED, SHORTLISTED, SKIPPED, APPROVED,
                                   # PACKAGE_READY, APPLIED, SCREENING, INTERVIEW, OFFER, ACCEPTED,
                                   # REJECTED, WITHDRAWN, EXPIRED
class TransitionError(ValueError): ...
def check_transition(current: Status, target: Status) -> None: ...

# storage.py
class Database:
    conn: sqlite3.Connection       # row_factory = sqlite3.Row
    def __init__(self, path: Path | str) -> None: ...
    def migrate(self) -> None: ...
    def close(self) -> None: ...
    def upsert_job(self, job, *, profile: str, now, source="freehire") -> bool: ...  # True if new
    def status_of(self, slug: str) -> Status: ...
    def set_status(self, slug: str, target: Status, *, now, note=None) -> None: ...
    def jobs_with_status(self, statuses: Iterable[Status]) -> list[Job]: ...
    def save_match(self, slug, match, score, *, model, prompt_version, cv_hash, usage, now): ...
    def latest_match(self, slug: str) -> MatchResult | None: ...

# fetching.py
@dataclass
class FetchSummary: ...            # fetched, new, errors: each a dict by profile name
def window_days(last_good_run: datetime | None, now: datetime) -> int: ...
def fetch_all(source, db, searches, *, window: int, now) -> FetchSummary: ...

# prefilter.py
@dataclass(frozen=True)
class Decision: ...                # keep: bool, reason: str | None
def check(job: Job, rules: PrefilterRules, *, today: date) -> Decision: ...
def apply_prefilter(db: Database, rules: PrefilterRules, *, now) -> Counter[str]: ...

# master_cv.py
class CvError(Exception): ...
class MasterCV(BaseModel):
    def fact_ids(self) -> list[str]: ...      # entries and bullets
    def skill_slugs(self) -> set[str]: ...
    def for_llm(self) -> str: ...             # English facts as JSON, never `basics`
    def all_text(self) -> str: ...            # both languages, never `basics`
    def fingerprint(self) -> str: ...         # changes only when the facts change
def load_master_cv(path: Path) -> MasterCV: ...

# llm.py
class LLMError(Exception): ...
@dataclass(frozen=True)
class Usage: ...                   # input_tokens, output_tokens, +, cost_usd(model_name)
@dataclass(frozen=True)
class Prompt: ...                  # version, system; Prompt.load(path)
class LLM(Protocol):
    def ask(self, *, model: ModelChoice, system: str, user: str, schema: type[T]) -> tuple[T, Usage]: ...
class AnthropicLLM: ...            # AnthropicLLM(client, max_tokens=16_000)
class FakeLLM: ...                 # FakeLLM(answers); .calls is a list of {model, system, user}
def ask_checked(llm, *, model, system, user, schema, check) -> tuple[T, Usage]: ...

# matching.py
class RequirementMatch(BaseModel): ...  # text, kind, status, evidence, skill
class MatchResult(BaseModel): ...       # requirements, blockers, variant, job_language, summary
def untrusted(text: str) -> str: ...    # cannot open or close one of our tags
def match_job(llm, job, cv, *, model, prompt) -> tuple[MatchResult, Usage]: ...

# scoring.py
@dataclass(frozen=True)
class Score: ...                   # fit, final, parts: dict[str, float], shortlisted
def fit_score(match, rules) -> int: ...
def views_per_day(job, now) -> float: ...
def percentile(value, population) -> float: ...
def competition(job, views_rank, rules, *, home: str) -> float: ...
def score(job, match, rules, *, home: str, views_rank: float) -> Score: ...

# evaluation.py
@dataclass(frozen=True)
class Report: ...                  # labelled, precision_at_k, missed, wasted
def evaluate(scores, labels, *, shortlist: int, k: int = 10) -> Report: ...

# cv_document.py
class CvSelection(BaseModel): ...  # project_ids, bullet_ids, skill_ids
def default_selection(cv, variant: str) -> CvSelection: ...
def build_context(cv, selection, *, variant: str, language: str) -> dict: ...
def render_docx(context, template: Path, target: Path) -> Path: ...
def find_soffice() -> str | None: ...
def to_pdf(docx: Path) -> Path | None: ...
def count_pages(pdf: Path) -> int: ...

# cv_selection.py
def find_problems(selection, cv, variant: str) -> list[str]: ...
def select_cv(llm, job, match, cv, *, model, prompt) -> tuple[CvSelection, Usage]: ...

# letter.py
class CoverLetter(BaseModel): ...  # language, paragraphs: list of {text, evidence}
@dataclass(frozen=True)
class Finding: ...                 # level "error" or "warning", code, detail
def verify_letter(letter, *, company, gaps, cv, rules) -> list[Finding]: ...
def write_letter(llm, job, match, cv, *, model, prompt) -> tuple[CoverLetter, Usage]: ...

# packaging.py
@dataclass(frozen=True)
class Package: ...                 # folder, findings, cost_usd
def safe_name(text: str) -> str: ...
def build_package(job, match, *, cv, rules, llm, prompts, template, out_dir, now) -> Package: ...
```

## Conventions

- **Errors.** Each module has one error class whose message a person can act on. `cli.py` prints it in one
  line and exits with 1. A traceback means a bug.
- **Time.** UTC, passed in as `now`. Only `cli.py` reads the clock.
- **Money.** Every call to a model returns its `Usage`. The cost is stored with the result.
- **Text from outside.** Postings are data. They pass through `untrusted()` and sit in their own tag. What
  the model answers is checked by code before it is stored.
- **Private data.** `basics` in the master CV is read only by `cv_document.py` and `packaging.py`.
- **Tests.** Pure functions get table tests. The API and the model are faked at the edge, never deeper.
