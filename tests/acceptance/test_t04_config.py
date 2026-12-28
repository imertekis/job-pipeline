"""T04: configuration that explains its own mistakes."""

import pytest
import yaml

from conftest import FIXTURES, ROOT

config = pytest.importorskip("job_pipeline.config")


@pytest.fixture
def rules_file(tmp_path):
    """A copy of the frozen rules that a test may damage."""

    def write(change):
        data = yaml.safe_load((FIXTURES / "rules.yaml").read_text(encoding="utf-8"))
        change(data)
        path = tmp_path / "rules.yaml"
        path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
        return path

    return write


def test_the_files_you_really_use_are_valid():
    """Holds whatever you change in config/, as long as it makes sense."""
    rules = config.load_rules(ROOT / "config/rules.yaml")
    searches = config.load_searches(ROOT / "config/searches.yaml")
    assert "default" in rules.scoring.prospects
    assert searches.profiles


def test_every_value_arrives():
    rules = config.load_rules(FIXTURES / "rules.yaml")
    searches = config.load_searches(FIXTURES / "searches.yaml")
    assert rules.prefilter.home_metros == ["Thessaloníki (GR)"]
    assert rules.models.match.effort == "low"
    assert rules.scoring.weights.competition == 0.30
    assert [p.name for p in searches.profiles][:3] == [
        "thessaloniki",
        "greece-remote",
        "worldwide-remote",
    ]


def test_profile_values_win_over_defaults():
    searches = config.load_searches(FIXTURES / "searches.yaml")
    office = next(p for p in searches.profiles if p.name == "office-remote")
    params = searches.params_for(office)
    assert params["category"] == "administration,operations,support"
    assert params["seniority_include_unspecified"] == "true"


def test_weights_must_add_up(rules_file):
    path = rules_file(lambda d: d["scoring"]["weights"].update(fit=0.9))
    with pytest.raises(config.ConfigError, match="weights"):
        config.load_rules(path)


def test_a_typo_is_named(rules_file):
    path = rules_file(lambda d: d["prefilter"].update(max_experience_yaers=2))
    with pytest.raises(config.ConfigError, match="max_experience_yaers"):
        config.load_rules(path)


def test_unquoted_true_is_reported_not_guessed(tmp_path):
    path = tmp_path / "searches.yaml"
    path.write_text(
        "profiles:\n  - name: x\n    params: {seniority_include_unspecified: true}\n",
        encoding="utf-8",
    )
    with pytest.raises(config.ConfigError, match="seniority_include_unspecified"):
        config.load_searches(path)


def test_a_missing_file_is_a_config_error(tmp_path):
    with pytest.raises(config.ConfigError, match=r"rules\.yaml"):
        config.load_rules(tmp_path / "rules.yaml")


def test_the_api_key_never_prints(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-secret")
    settings = config.Settings()
    assert "sk-ant-secret" not in repr(settings)
    assert settings.anthropic_api_key.get_secret_value() == "sk-ant-secret"
