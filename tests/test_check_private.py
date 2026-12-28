import importlib.util

import pytest

from conftest import ROOT

spec = importlib.util.spec_from_file_location("check_private", ROOT / "scripts/check_private.py")
check_private = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_private)


@pytest.fixture
def commit(tmp_path):
    cv = tmp_path / "master_cv.yaml"
    cv.write_text(
        'basics: {phone: "+30 690 123 4567", email: someone@example.com}\n', encoding="utf-8"
    )

    def run(text: str, master_cv=cv) -> int:
        staged = tmp_path / "staged.md"
        staged.write_text(text, encoding="utf-8")
        return check_private.main([str(staged)], master_cv)

    return run


def test_contact_details_stop_the_commit(commit):
    assert commit("Call me: 6901234567") == 1
    assert commit("Write to Someone@Example.com") == 1


def test_api_keys_stop_the_commit(commit, tmp_path):
    key = "sk-ant-" + "a1B2" * 8  # put together here, so that this file does not stop itself
    assert commit(f"ANTHROPIC_API_KEY={key}") == 1
    assert commit(f"ANTHROPIC_API_KEY={key}", master_cv=tmp_path / "missing.yaml") == 1


def test_everything_else_passes(commit, tmp_path):
    assert commit("Nothing private, 14 endpoints, 2026-12-27.") == 0
    assert commit("Call me: 6901234567", master_cv=tmp_path / "missing.yaml") == 0
