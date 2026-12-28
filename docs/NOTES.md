# Notes

What surprised us, newest first. One or two lines each, with the task.

- **T03** `search()` stops at `max_jobs` and does not say so. `search_page()` gives the total, if `jp fetch`
  wants to report that postings were left out.
- **T03** Rich reads square brackets in a table cell as markup: a title like `[remote] Developer` loses its
  first word and one with `[/b]` crashes. Put text from postings in `rich.text.Text`.
- **T01** `except ValueError, OSError:` without parentheses is correct. Python 3.14 allows it and
  `ruff format` writes it that way.
