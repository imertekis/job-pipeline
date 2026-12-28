"""T15: the model picks ids, the words in the CV are always the candidate's own."""

import pytest

from conftest import FIXTURES, ROOT

config = pytest.importorskip("job_pipeline.config")
models = pytest.importorskip("job_pipeline.models")
llm = pytest.importorskip("job_pipeline.llm")
master_cv = pytest.importorskip("job_pipeline.master_cv")
matching = pytest.importorskip("job_pipeline.matching")
document = pytest.importorskip("job_pipeline.cv_document")
cv_selection = pytest.importorskip("job_pipeline.cv_selection")

SONNET = config.ModelChoice(name="claude-sonnet-5-6", effort="low")
GOOD = {
    "project_ids": ["proj-buses", "proj-clinic"],
    "bullet_ids": ["buses-pandas", "clinic-db", "office-phone"],
    "skill_ids": ["sk-python", "sk-sql"],
}


@pytest.fixture(scope="module")
def cv():
    return master_cv.load_master_cv(FIXTURES / "master_cv_demo.yaml")


def problems(cv, variant="data", **changes) -> str:
    chosen = document.CvSelection(**{**GOOD, **changes})
    return " ".join(cv_selection.find_problems(chosen, cv, variant))


def test_a_sound_selection_has_no_problems(cv):
    assert problems(cv) == ""


@pytest.mark.parametrize(
    ("changes", "named"),
    [
        ({"bullet_ids": ["made-up"]}, "made-up"),
        ({"project_ids": ["proj-buses"], "bullet_ids": ["clinic-db"]}, "clinic-db"),
        ({"skill_ids": ["sk-kubernetes"]}, "sk-kubernetes"),
        ({"bullet_ids": ["buses-pandas", "buses-pandas"]}, "repeated"),
        ({"skill_ids": []}, "skill_ids"),
    ],
)
def test_bad_ids_are_named(cv, changes, named):
    assert named in problems(cv, **changes)


def test_the_page_limit_is_a_rule(cv):
    everything = ["clinic-api", "clinic-db", "clinic-docker", "buses-pandas", "office-phone"]
    assert problems(cv, "engineer", bullet_ids=everything) == ""
    assert "at most 4" in problems(cv, "office", bullet_ids=everything)


def test_every_word_comes_from_the_master_cv(cv):
    chosen = document.CvSelection(**GOOD)
    context = document.build_context(cv, chosen, variant="data", language="en")
    projects = context["entries"]["projects"]
    assert [p["title"] for p in projects] == ["bus-delays", "clinic-desk"]
    assert projects[1]["bullets"] == [
        "Modelled 9 PostgreSQL tables, with every schema change kept as versioned SQL."
    ]
    assert context["skills"] == "Python, pandas, SQL (PostgreSQL)"


def test_the_model_is_asked_without_contact_details(cv, raw_jobs):
    match = matching.MatchResult(
        requirements=[
            matching.RequirementMatch(
                text="SQL", kind="must", status="met", evidence=["clinic-db"], skill="sql"
            )
        ],
        blockers=[],
        variant="data",
        job_language="en",
        summary="",
    )
    fake = llm.FakeLLM([document.CvSelection(**GOOD)])
    prompt = llm.Prompt.load(ROOT / "prompts/select_cv.md")
    job = models.Job.model_validate(raw_jobs["data-engineer"])
    selection, _ = cv_selection.select_cv(fake, job, match, cv, model=SONNET, prompt=prompt)
    assert selection.project_ids == GOOD["project_ids"]
    assert "eleni@example.com" not in fake.calls[0]["user"]
    assert "<max_bullets>6</max_bullets>" in fake.calls[0]["user"]
