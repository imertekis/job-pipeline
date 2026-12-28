# What job-pipeline does

One person, one computer, a few minutes a day. The tool does the searching, the comparing and the
typing. The person decides what is worth an application, reads every document, and presses submit.

## A normal day

1. `jp daily` runs by itself in the morning. It asks freehire for new postings, drops the hopeless ones
   with plain rules, and lets a small model compare the rest with the master CV.
2. `jp review` shows the shortlist, best first: score, why, and what is missing. The person approves or
   skips. For an approved job the tool prepares a folder with the CV, the letter and a report.
3. `jp apply` checks that the posting is still open, opens its page, copies the letter, and asks whether
   the application was sent.
4. When an answer comes, `jp mark` records it. `jp stats` shows what works.

## Commands

| Command | What it does | Task |
| --- | --- | --- |
| `jp search key=value ...` | Asks freehire and prints a table. Stores nothing | T03 |
| `jp fetch` | Runs every search profile, stores what is new, applies the rules | T06, T07 |
| `jp list [--status S] [--limit N]` | A numbered table of stored jobs | T07 |
| `jp open JOB` | Opens the posting in the browser | T08 |
| `jp apply JOB` | Checks, opens, copies the letter, records the application | T08 |
| `jp mark JOB STATUS [--note TEXT]` | Records what happened | T08 |
| `jp cv check` | Checks the master CV and names every mistake | T09 |
| `jp cv build --variant V --lang L` | A CV without any model, for one variant | T14 |
| `jp score [--limit N]` | Compares new jobs with the CV and ranks them | T12 |
| `jp label`, `jp eval` | Collects your opinion, then compares it with the ranking | T13 |
| `jp package JOB` | Prepares the folder for one application | T17 |
| `jp review` | Goes through the shortlist | T18 |
| `jp daily` | `fetch` and `score`, with a summary and a log | T19 |
| `jp add` | Adds a job found elsewhere, from pasted text | T20 |
| `jp stats [--export]` | What works, and which skills are missing most often | T21 |
| `jp demo` | The whole flow with invented data, without keys or network | T22 |

`JOB` is the number from the last `jp list`, or any part of the slug that fits only one job.

## It never

1. submits a form or sends an email;
2. puts a fact in a CV or a letter that is not in the master CV;
3. sends contact details to a model;
4. shows a posting to anyone but its user. The repository contains invented postings only;
5. asks freehire more than once a second, or for something it already has;
6. hides a problem. A failed profile, a rejected answer or a doubtful sentence is always shown.

## Good enough when

- A morning run without problems needs nothing from the person, and one with problems says what happened
  in one line.
- Of the ten best jobs by score, at least seven are ones the person would apply to (`jp eval`).
- An application takes less than ten minutes from approval to submit.
- A month of use costs less than five dollars. The real amount is in the `runs` table.

## Not now

A web page, several users, automatic form filling, scraping of LinkedIn or Greek job boards. Jobs from
there come in by hand with `jp add`.
