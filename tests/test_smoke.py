from typer.testing import CliRunner

from job_pipeline import __version__
from job_pipeline.cli import app


def test_version() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output
