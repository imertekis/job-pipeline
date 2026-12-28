---
name: fix-review
description: Fix the findings I accepted in a review file.
argument-hint: "[T03]"
disable-model-invocation: true
---

Read docs/reviews/$ARGUMENTS.md. If a row has no decision, stop and tell me. Work only on the rows whose
Decision column says `accept`. If there are none, commit the file as it is and stop.

For each one:

1. Check that the finding is real. If it is not, do not change code. Say why in your answer.
2. Write a test that fails because of it.
3. Fix it with the smallest change, and see the test pass.

Then run `uv run pytest`, `uv run ruff check --fix .` and `uv run ruff format .`, write `fixed` in the
Decision column, and commit as `$ARGUMENTS: review fixes`.
