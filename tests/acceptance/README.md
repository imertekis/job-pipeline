# Acceptance tests

They were written together with the spec, before the code. One file per task.

- A file is skipped until the module it tests exists, so CI is green from the first day.
- A task is done when its file passes **unchanged**. Claude Code is not allowed to edit this folder
  (see `.claude/settings.json`). If a test is wrong, a person fixes it and says why in
  `docs/DECISIONS.md`.
- They cover the contract, not everything. Each task still adds its own tests in `tests/`.
