"""The `jp` command. Each task in docs/TASKS.md adds its commands here."""

import io
import sys
from typing import Annotated

import typer

from job_pipeline import __version__

app = typer.Typer(
    help="Find, score and prepare job applications. You approve and send every one.",
    no_args_is_help=True,
)


def _show_version(wanted: bool) -> None:
    if wanted:
        typer.echo(f"job-pipeline {__version__}")
        raise typer.Exit


@app.callback()
def main(
    version: Annotated[
        bool, typer.Option("--version", callback=_show_version, is_eager=True, help="Show version.")
    ] = False,
) -> None:
    # Windows would otherwise fail on Greek text when the output goes to a file.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")
