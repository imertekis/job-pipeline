"""The `jp` command. Each task in docs/TASKS.md adds its commands here."""

import io
import sys
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from job_pipeline import __version__
from job_pipeline.freehire import FreehireClient, FreehireError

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


@app.command()
def search(
    filters: Annotated[
        list[str],
        typer.Argument(metavar="KEY=VALUE", help='For example "metros=Thessaloníki (GR)".'),
    ],
) -> None:
    """Ask freehire and print a table. Stores nothing."""
    params = _read_filters(filters)
    try:
        page = FreehireClient().search_page(params)
    except FreehireError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    table = Table("Title", "Company", "Place", "Mode", "Age")
    for job in page.data:
        place = job.location or ", ".join(job.countries).upper() or "?"
        age = "?" if job.age_days is None else f"{job.age_days} d"
        # Text, because Rich would read a title like "[remote] Developer" as markup.
        cells = (job.title, job.company, place, job.work_mode or "?", age)
        table.add_row(*(Text(cell) for cell in cells))
    Console().print(table)
    typer.echo(f"{len(page.data):,} of {page.meta.total:,} postings")


def _read_filters(filters: list[str]) -> dict[str, str]:
    params: dict[str, str] = {}
    for item in filters:
        key, _, value = item.partition("=")
        if not key or not value:
            raise typer.BadParameter(f"'{item}' is not KEY=VALUE.")
        if key in params:
            raise typer.BadParameter(f"'{key}' is there twice. For OR, write {key}=a,b.")
        params[key] = value
    return params
