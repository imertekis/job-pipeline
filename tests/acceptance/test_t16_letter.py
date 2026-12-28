"""T16: the letter is the only text a model writes freely, so it is checked line by line."""

import pytest

from conftest import FIXTURES

config = pytest.importorskip("job_pipeline.config")
master_cv = pytest.importorskip("job_pipeline.master_cv")
letter_module = pytest.importorskip("job_pipeline.letter")

FILLER = (
    "The posting says that the team keeps its reports in a small set of pipelines and checks them "
    "before every release, which is the kind of careful work I look for in a first role. "
)
FACTS = (
    "In clinic-desk I built 14 REST endpoints with Java 21 and Spring Boot, and I designed the "
    "PostgreSQL schema behind them. In bus-delays I cleaned 120,000 rows of public data with "
    "Python and pandas and charted the delays per line. "
)


@pytest.fixture(scope="module")
def cv():
    return master_cv.load_master_cv(FIXTURES / "master_cv_demo.yaml")


@pytest.fixture(scope="module")
def rules():
    return config.load_rules(FIXTURES / "rules.yaml").letter


@pytest.fixture
def check(cv, rules):
    """Findings for a good letter to which a test adds one sentence."""

    def run(extra="", evidence=("clinic-api", "buses-pandas"), gaps=(), company="Northwind Demo"):
        letter = letter_module.CoverLetter(
            language="en",
            paragraphs=[
                {
                    "text": f"I am writing about the junior role at Northwind Demo. {FILLER}",
                    "evidence": [],
                },
                {"text": f"{FACTS}{FILLER}{extra}", "evidence": list(evidence)},
                {
                    "text": "I would be glad to talk on a call, at a time that suits you.",
                    "evidence": [],
                },
            ],
        )
        found = letter_module.verify_letter(letter, company=company, gaps=gaps, cv=cv, rules=rules)
        return [(f.level, f.code, f.detail) for f in found]

    return run


def test_an_honest_letter_passes(check):
    assert check() == []


@pytest.mark.parametrize(
    ("extra", "detail"),
    [
        ("I have 5 years of experience.", "5"),
        ("I have 5+ years of experience.", "5"),
        ("I improved speed by 40%.", "40"),
        ("I led a team of 12.", "12"),
        ("It serves 1.5 million users.", "1.5"),
    ],
)
def test_numbers_that_are_not_in_the_cv(check, extra, detail):
    assert ("error", "number", detail) in check(extra)


@pytest.mark.parametrize(
    "extra", ["My English is at C2 level.", "It is a B2B product.", "I handled 120.000 rows."]
)
def test_numbers_that_are_fine(check, extra):
    assert check(extra) == []


@pytest.mark.parametrize(
    ("extra", "slug"),
    [
        ("I deployed it on Kubernetes.", "kubernetes"),
        ("I deployed it on k8s.", "kubernetes"),
        ("I also write C#.", "csharp"),
        ("I also know .NET well.", "dotnet"),
        ("I set up CI/CD for it.", "ci-cd"),
        ("I built dashboards in Power BI.", "powerbi"),
        ("I write Go every day.", "go"),
        ("I use R for statistics.", "r"),
    ],
)
def test_claiming_a_gap_is_an_error(check, extra, slug):
    assert ("error", "claims_gap", slug) in check(extra, gaps=[slug])


@pytest.mark.parametrize(
    ("extra", "slug"),
    [
        ("I am ready to go further.", "go"),
        ("I react well to feedback.", "react"),
        ("I can start in spring.", "spring"),
        ("I also know C# a little.", "c"),
        ("PostgreSQL is the database I know best.", "sql"),
    ],
)
def test_everyday_words_are_not_skills(check, extra, slug):
    assert check(extra, gaps=[slug]) == []


def test_what_the_cv_says_the_letter_may_say(check):
    assert check("I know Python.", gaps=["python"]) == []  # a skill in the CV
    assert check("It is a REST service.", gaps=["rest"]) == []  # a word in one of its bullets


def test_evidence_must_exist(check):
    assert ("error", "unknown_evidence", "made-up") in check(evidence=["made-up"])
    assert "no_evidence" in [code for _, code, _ in check(evidence=[])]


def test_matters_of_taste_are_only_warnings(check):
    assert check("I am passionate about data.") == [("warning", "cliche", "passionate")]
    assert ("warning", "company", "Other Company") in check(company="Other Company")
    assert [f[:2] for f in check(FILLER * 6)] == [("warning", "length")]
