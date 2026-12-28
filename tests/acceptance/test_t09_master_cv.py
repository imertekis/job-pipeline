"""T09: the master CV is the only source of facts, so its mistakes must be loud."""

import pytest
import yaml

from conftest import FIXTURES

master_cv = pytest.importorskip("job_pipeline.master_cv")


@pytest.fixture
def damaged(tmp_path):
    """The demo CV after a change, written to a file."""

    def write(change):
        data = yaml.safe_load((FIXTURES / "master_cv_demo.yaml").read_text(encoding="utf-8"))
        change(data)
        path = tmp_path / "master_cv.yaml"
        path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
        return path

    return write


def test_the_demo_cv_is_valid():
    cv = master_cv.load_master_cv(FIXTURES / "master_cv_demo.yaml")
    assert {"clinic-api", "exp-office", "edu-uni"} <= set(cv.fact_ids())
    assert {"python", "pandas", "sql", "postgresql"} <= cv.skill_slugs()


def test_contact_details_never_reach_the_model():
    cv = master_cv.load_master_cv(FIXTURES / "master_cv_demo.yaml")
    sent = cv.for_llm()
    for private in ("Eleni", "Δήμου", "eleni@example.com", "+30 210", "github.com/example"):
        assert private not in sent
    assert "Spring Boot" in sent
    assert "Υλοποίησα" not in sent  # one language is enough for the model
    assert "Υλοποίησα" in cv.all_text()  # the letter checker reads both


def test_the_fingerprint_follows_the_facts(damaged):
    original = master_cv.load_master_cv(damaged(lambda d: None)).fingerprint()
    phone = damaged(lambda d: d["basics"].update(phone="+30 231 000 0000"))
    assert master_cv.load_master_cv(phone).fingerprint() == original
    text = damaged(lambda d: d["projects"][0]["bullets"][0]["text"].update(en="Something else."))
    assert master_cv.load_master_cv(text).fingerprint() != original


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda d: d["skills"][0].update(evidence=[]), "sk-java"),
        (lambda d: d["skills"][0].update(evidence=["nowhere"]), "nowhere"),
        (lambda d: d["projects"][1].update(id="proj-clinic"), "proj-clinic"),
        (lambda d: d["projects"][0]["bullets"][0]["text"].update(el=" "), "projects.0.bullets.0"),
        (
            lambda d: d["projects"][0]["bullets"][1]["alt"].update(typo=d["education"][0]["org"]),
            "typo",
        ),
        (lambda d: d["skills"][0].pop("slugs"), "slugs"),
    ],
)
def test_every_mistake_is_named(damaged, change, named):
    with pytest.raises(master_cv.CvError, match=named):
        master_cv.load_master_cv(damaged(change))


def test_error_messages_do_not_leak_the_cv(damaged):
    path = damaged(lambda d: d["basics"].pop("city"))
    with pytest.raises(master_cv.CvError) as error:
        master_cv.load_master_cv(path)
    assert "eleni@example.com" not in str(error.value)
    assert "+30" not in str(error.value)


def test_broken_yaml_points_at_the_line(tmp_path):
    path = tmp_path / "master_cv.yaml"
    path.write_text("basics:\n  name: {en: A\nskills: []\n", encoding="utf-8")
    with pytest.raises(master_cv.CvError, match=r"\d"):
        master_cv.load_master_cv(path)
