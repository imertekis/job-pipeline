# freehire API: verified facts

Checked on 27 December 2026 against the live API, its [reference](https://freehire.me/docs/api), its
[terms](https://freehire.me/terms) and its [source](https://github.com/strelov1/freehire). If something
here stops being true, correct it here first.

Base address: `https://freehire.me/api/v1`. No key is needed to read jobs.

## Which endpoint

| Endpoint | Use it for |
| --- | --- |
| `GET /agent/jobs/search` | Every search. It returns the **full** description. Add `description_format=markdown` |
| `GET /jobs/{slug}` | One job, also after it closed (`closed_at`). It carries the `ghost` signal |
| `GET /jobs/facets?facets=category,skills` | Valid filter values, with counts |
| `GET /jobs/find?url=...` | Is this posting, seen elsewhere, already in freehire? `data` is null if not |
| `GET /jobs/{slug}/apply-form` | The questions of the application form, for a minority of jobs. 404 when unknown |
| `GET /jobs/{slug}/interview-prep` | Practice questions from the posting |

`GET /jobs/search` looks right but cuts the description to a preview: 995 characters instead of 10,941 for
the same posting. A score based on it would be worthless.

## Filters

- A comma means OR: `skills=python,sql`. `skills_mode=and` asks for all. `X_exclude=...` leaves out.
- Different filters are combined with AND, except places: `regions`, `countries`, `metros` and `cities`
  are one OR group. `regions=eu&countries=GR` means all of Europe.
- `metros=Thessaloníki (GR)`, with the accent, covers Kalamaria, Evosmos, Stavroupoli, Sykies, Neapoli,
  Pylaia, Panorama and more.
- An unknown filter is ignored, not refused. It appears in `meta.ignored_params`, unknown values in
  `meta.ignored_values`. Treat both as errors.
- `seniority=junior` alone hides every posting that states no level, which is about half of them. Add
  `seniority_include_unspecified=true`. The same goes for `experience_years_max` and
  `experience_include_unspecified=true`.
- `category=other` is every posting freehire could not file: 457 of the 1,114 open in Thessaloniki. The
  answer shows them with no `category` at all. Most are shops, hospitals and hotels, but a few are jobs
  like "IoT Developer Consultant", so we ask for them and keep only familiar titles.
- `open_within_days` counts from the day freehire first saw the job. `posted_within_days` uses the date on
  the board, and some boards rewrite it at every crawl.
- `sort=created_at&order=desc` gives a stable order. `limit` is at most 100, `offset + limit` at most 10,000.

## Fields

- `apply_url` is a freehire address that forwards to the employer's page. `url` is empty without a paid
  plan. Open `apply_url` only when the person wants to apply: it counts as a click.
- `enrichment.requirements` is a ready list with `priority` `required` or `preferred`. Two in three of our
  technical jobs have one. For the others our model reads the description.
- freehire's own model fills in the missing fields some time after a job is added, and only for technical
  jobs. Until then a filter may miss it, so `jp fetch` always looks back at least a week. That costs the
  same requests as one day.
- `work_mode` is missing in one of three local jobs. Missing means unknown, not on site.
- `reality.age_days` is the age of the posting. `reality.class` is `fresh`, `stale` or `likely-evergreen`.
- `ghost` is absent from `/agent/jobs/search`. Absent there does not mean the job is real.
- `applied_count` counts freehire users who marked an application. It was above zero in 3 of about 150 jobs,
  so it says nothing about competition. `view_count` per day does:

| Jobs | Median views per day |
| --- | --- |
| Thessaloniki, not remote | 1 |
| Remote, Greece only | 22 |
| Remote, several countries | 75 |

## Limits and terms

- 300 requests a minute per address. Requests with `offset`: 2 a second. HTTP 429 may carry `Retry-After`.
- Free for personal, non-commercial use: "your own job search, research, or a tool you run for yourself".
  Showing postings to others needs a paid plan, so no real posting belongs in this repository, not even in
  a test.
- CV tailoring and automatic applications on freehire.me itself are part of its paid Pro plan.

## What to expect from our profiles

Measured with `config/searches.yaml` as it is now, in a holiday week.

| Window | Requests | Postings | After the rules |
| --- | --- | --- | --- |
| 30 days (first run) | 20 | 1,594 | 698 |
| 14 days | 7 | 273 | 154 |
| 7 days (a normal run) | 7 | 133 | 69 |

So about ten new postings a day are worth a closer look. Per profile, in 14 days and after the rules:
thessaloniki 13, greece-remote 16, worldwide-remote 69, thessaloniki-other 1, greece-remote-other 6,
office-thessaloniki 12, office-remote 37.
