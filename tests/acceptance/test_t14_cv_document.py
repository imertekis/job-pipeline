"""T14: a .docx that a person likes and a machine can read."""

import pytest

from conftest import FIXTURES, ROOT

docx = pytest.importorskip("docx")
master_cv = pytest.importorskip("job_pipeline.master_cv")
document = pytest.importorskip("job_pipeline.cv_document")

TEMPLATE = ROOT / "templates/cv.docx"


@pytest.fixture(scope="module")
def cv():
    return master_cv.load_master_cv(FIXTURES / "master_cv_demo.yaml")


def lines(path) -> list[str]:
    """The text in reading order, the way an application system extracts it."""
    return [p.text.strip() for p in docx.Document(path).paragraphs if p.text.strip()]


def build(cv, target, variant="engineer", language="en"):
    selection = document.default_selection(cv, variant)
    context = document.build_context(cv, selection, variant=variant, language=language)
    return document.render_docx(context, TEMPLATE, target)


def test_everything_is_there_and_in_order(cv, tmp_path):
    text = lines(build(cv, tmp_path / "new folder" / "cv.docx"))
    assert text[0] == "Eleni Demou"
    assert "eleni@example.com" in text[1]
    headings = [t for t in text if t in {"Projects", "Experience", "Education", "Technical skills"}]
    assert headings == ["Projects", "Experience", "Education", "Technical skills"]
    assert any(t.startswith("Built 14 REST endpoints") for t in text)
    assert "Java, Spring Boot, SQL (PostgreSQL), Docker, Python, pandas, Excel" in text
    assert not any("{" in t or "%" in t for t in text)


def test_the_variant_decides_the_order_and_the_wording(cv, tmp_path):
    text = lines(build(cv, tmp_path / "cv.docx", variant="data"))
    assert text.index("Education") < text.index("Experience")
    assert "Modelled 9 PostgreSQL tables, with every schema change kept as versioned SQL." in text


def test_greek(cv, tmp_path):
    text = lines(build(cv, tmp_path / "cv.docx", language="el"))
    assert text[0] == "Ελένη Δήμου"
    assert "Επαγγελματική εμπειρία" in text


def test_an_empty_section_has_no_heading(cv, tmp_path):
    assert "Military service" not in lines(build(cv, tmp_path / "cv.docx"))


def test_special_characters_do_not_break_the_file(cv, tmp_path):
    odd = cv.model_copy(deep=True)
    odd.projects[0].bullets[0].text.en = "R&D for <widgets> & more"
    assert "R&D for <widgets> & more" in lines(build(odd, tmp_path / "cv.docx"))


def test_no_tables_and_no_header(cv, tmp_path):
    made = docx.Document(build(cv, tmp_path / "cv.docx"))
    assert made.tables == []  # application systems often read tables in the wrong order
    assert not any(p.text.strip() for p in made.sections[0].header.paragraphs)


@pytest.mark.parametrize("variant", ["engineer", "data", "office"])
@pytest.mark.parametrize("language", ["en", "el"])
def test_it_fits_on_one_page(cv, tmp_path, variant, language):
    if document.find_soffice() is None:
        pytest.skip("LibreOffice is not installed")
    pdf = document.to_pdf(build(cv, tmp_path / "cv.docx", variant, language))
    assert document.count_pages(pdf) == 1
