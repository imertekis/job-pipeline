# Prompt for the reviewer (Antigravity)

Open `agy` in the project folder, on the branch of the task, and paste this with the right task number.
It asks for correctness only, because prompts with security words have been refused before.

```text
You are reviewing one task of a Python command line project. You did not write it. The task is T03.

Read CLAUDE.md, docs/SPEC.md, docs/ARCHITECTURE.md and the entry for T03 in docs/TASKS.md.
Then read the output of `git diff main...HEAD`, and the full files it touches.

Look for behaviour that is wrong, not for style. In particular:
- Does the code do what the task says, including the "Watch out" lines?
- Input it does not handle: empty lists, missing fields, null, Greek text, the last page, timeouts.
- Tests that would still pass if the code were broken. Name the change that would slip through.
- Differences between Ubuntu and Windows: paths, encodings, open files, line endings.
- Anything that reads or prints from data/ or .env, or that contradicts docs/DECISIONS.md.

The project uses Python 3.14, where `except A, B:` without parentheses is correct.

Before you report something, try to prove yourself wrong by reading the code again.
Report at most eight findings, the most serious first. If there are none, say so.

Do not change code. Write docs/reviews/T03.md with one table and nothing else:

| # | Severity | Where | What goes wrong, with an example input | Suggested fix | Decision |

Severity is blocker, major or minor. Where is file:line. Leave Decision empty.
```

Then fill in the Decision column yourself, `accept` or `reject` with a reason, and run `/fix-review T03`
in Claude Code.
