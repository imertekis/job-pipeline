# job-pipeline

A command line tool that finds job postings through the public [freehire](https://freehire.me) API,
scores them against a hand-written CV, and prepares a CV and a cover letter for the ones I approve. I
read and send every application myself.

**Status:** being built, task by task. See [docs/TASKS.md](docs/TASKS.md).

## Quick start

You need [uv](https://docs.astral.sh/uv/). It installs Python by itself.

```
git clone https://github.com/imertekis/job-pipeline
cd job-pipeline
uv sync
uv run jp --help
```

## How it is built

- [What it does and must never do](docs/SPEC.md)
- [Modules and contracts](docs/ARCHITECTURE.md)
- [Decisions, with their reasons](docs/DECISIONS.md)

Job data comes from freehire.me under its terms for personal use. Nothing in this repository is a real
posting or a real candidate.

## License

[MIT](LICENSE)
