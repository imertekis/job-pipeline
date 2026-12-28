"""T17: one folder with everything for one application."""

from datetime import UTC, datetime

import pytest

from conftest import FIXTURES, ROOT

config = pytest.importorskip("job_pipeline.config")
models = pytest.importorskip("job_pipeline.models")
llm = pytest.importorskip("job_pipeline.llm")
master_cv = pytest.importorskip("job_pipeline.master_cv")
matching = pytest.importorskip("job_pipeline.matching")
document = pytest.importorskip("job_pipeline.cv_document")
letter = pytest.importorskip("job_pipeline.letter")
packaging = pytest.importorskip("job_pipeline.packaging")


@pytest.mark.parametrize(
    ("text", "safe"),
    [
        ("Northwind Demo", "Northwind-Demo"),
        ("C++ / C# Dev: R&D?", "C-C-Dev-R-D"),
        ("Αιγαίο Α.Ε.", "Αιγαίο-Α-Ε"),
        ("x" * 80, "x" * 40),
        ("???", "job"),
    ],
)
def test_names_that_windows_accepts(text, safe):
    assert packaging.safe_name(text) == safe


@pytest.fixture
def make(tmp_path, raw_jobs):
    """Build a package with a prepared letter instead of a model."""

    def run(claim: str = ""):
        need = matching.RequirementMatch
        match = matching.MatchResult(
            requirements=[
                need(text="SQL", kind="must", status="met", evidence=["clinic-db"], skill="sql"),
                need(text="Airflow", kind="nice", status="missing", evidence=[], skill="airflow"),
            ],
            blockers=[],
            variant="data",
            job_language="en",
            summary="Αξίζει να το δεις.",
        )
        body = letter.CoverLetter(
            language="en",
            paragraphs=[
                {"text": "I am writing about the role at Northwind Demo. " * 8, "evidence": []},
                {
                    "text": "I designed 9 PostgreSQL tables. " * 10 + claim,
                    "evidence": ["clinic-db"],
                },
                {"text": "I would be glad to talk on a call.", "evidence": []},
            ],
        )
        chosen = document.CvSelection(
            project_ids=["proj-clinic"], bullet_ids=["clinic-db"], skill_ids=["sk-sql"]
        )
        names = ("select_cv", "cover_letter")
        return packaging.build_package(
            models.Job.model_validate(raw_jobs["data-engineer"]),
            match,
            cv=master_cv.load_master_cv(FIXTURES / "master_cv_demo.yaml"),
            rules=config.load_rules(FIXTURES / "rules.yaml"),
            llm=llm.FakeLLM([chosen, body]),
            prompts={n: llm.Prompt.load(ROOT / f"prompts/{n}.md") for n in names},
            template=ROOT / "templates/cv.docx",
            out_dir=tmp_path,
            now=datetime(2026, 12, 27, 8, 0, tzinfo=UTC),
        )

    return run


def test_the_folder_is_complete(make):
    package = make()
    assert package.folder.name == "2026-12-27_Northwind-Demo_Junior-Data-Engineer"
    assert {"cv.docx", "cover.txt", "job.md", "report.md"} <= {
        f.name for f in package.folder.iterdir()
    }
    assert [f for f in package.findings if f.level == "error"] == []
    assert package.cost_usd > 0
    cover = (package.folder / "cover.txt").read_text(encoding="utf-8")
    assert cover.startswith("Dear Northwind Demo team,")
    assert cover.rstrip().endswith("Eleni Demou")  # added by the program, never seen by the model


def test_the_report_warns_about_a_false_claim(make):
    package = make(claim="I also run Airflow in production.")
    assert ("claims_gap", "airflow") in [(f.code, f.detail) for f in package.findings]
    report = (package.folder / "report.md").read_text(encoding="utf-8")
    assert "airflow" in report
    assert "Αξίζει να το δεις." in report
    assert "/api/v1/go/" in report  # the link to apply
