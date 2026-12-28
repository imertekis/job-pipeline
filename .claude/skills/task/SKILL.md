---
name: task
description: Implement one task from docs/TASKS.md, from plan to commit.
argument-hint: "[T03]"
disable-model-invocation: true
---

Implement task $ARGUMENTS.

Current branch: !`git branch --show-current`
Uncommitted files: !`git status --short`

1. If the branch is `main` or there are uncommitted files, stop and tell me.
2. Read CLAUDE.md, docs/SPEC.md, docs/ARCHITECTURE.md, the entry for $ARGUMENTS in docs/TASKS.md, and its
   acceptance test. Read docs/API_NOTES.md if the task talks to freehire.
3. Show me a plan before you change anything: the files, the functions with their signatures, the tests
   you will add, and anything in the task that is unclear or that you would do differently. Wait for my
   answer.
4. Write the code until the acceptance file passes. Do not touch other tasks.
5. Add your own tests for the cases the acceptance file leaves out.
6. Run `uv run pytest`, `uv run ruff check --fix .` and `uv run ruff format .`.
7. Tick the task in docs/TASKS.md. Add to docs/NOTES.md only what would surprise the next reader.
8. Commit as `$ARGUMENTS: <what it does now>`.
9. Finish with: what I should try by hand, copied from the "By hand" line of the task, and the one
   decision in this change you are least sure about.
