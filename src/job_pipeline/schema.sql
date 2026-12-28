-- Schema version 1. Times are UTC, ISO 8601. Lists are JSON arrays.

CREATE TABLE jobs (
    slug           TEXT PRIMARY KEY,
    source         TEXT NOT NULL CHECK (source IN ('freehire', 'manual')),
    title          TEXT NOT NULL,
    company        TEXT NOT NULL,
    location       TEXT,
    work_mode      TEXT CHECK (work_mode IN ('remote', 'hybrid', 'onsite')),
    category       TEXT,
    seniority      TEXT,
    experience_min INTEGER,
    language       TEXT,
    countries      TEXT NOT NULL DEFAULT '[]',
    metros         TEXT NOT NULL DEFAULT '[]',
    skills         TEXT NOT NULL DEFAULT '[]',
    apply_url      TEXT,
    description    TEXT NOT NULL,
    posted_at      TEXT,
    listed_at      TEXT,                       -- when freehire first saw it
    closed_at      TEXT,
    view_count     INTEGER NOT NULL DEFAULT 0,
    raw            TEXT NOT NULL,              -- the full API object
    first_seen_at  TEXT NOT NULL,              -- when we first saw it
    last_seen_at   TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'new',
    status_reason  TEXT
) STRICT;

CREATE INDEX jobs_status ON jobs (status);

-- One job can be found by several search profiles.
CREATE TABLE job_profiles (
    slug    TEXT NOT NULL REFERENCES jobs (slug) ON DELETE CASCADE,
    profile TEXT NOT NULL,
    PRIMARY KEY (slug, profile)
) STRICT;

-- Append-only history. The funnel in `jp stats` is built from this table.
CREATE TABLE status_events (
    id          INTEGER PRIMARY KEY,
    slug        TEXT NOT NULL REFERENCES jobs (slug) ON DELETE CASCADE,
    from_status TEXT,
    to_status   TEXT NOT NULL,
    at          TEXT NOT NULL,
    note        TEXT
) STRICT;

CREATE INDEX status_events_slug ON status_events (slug, id);

CREATE TABLE matches (
    id             INTEGER PRIMARY KEY,
    slug           TEXT NOT NULL REFERENCES jobs (slug) ON DELETE CASCADE,
    model          TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    cv_hash        TEXT NOT NULL,
    fit            INTEGER NOT NULL CHECK (fit BETWEEN 0 AND 100),
    final          INTEGER NOT NULL CHECK (final BETWEEN 0 AND 100),
    parts          TEXT NOT NULL,              -- JSON: competition, prospects, ...
    blockers       TEXT NOT NULL DEFAULT '[]',
    variant        TEXT NOT NULL,
    job_language   TEXT NOT NULL CHECK (job_language IN ('en', 'el')),
    summary        TEXT NOT NULL,
    input_tokens   INTEGER NOT NULL DEFAULT 0,
    output_tokens  INTEGER NOT NULL DEFAULT 0,
    cost_usd       REAL NOT NULL DEFAULT 0,
    created_at     TEXT NOT NULL,
    UNIQUE (slug, model, prompt_version, cv_hash)
) STRICT;

CREATE TABLE match_requirements (
    match_id INTEGER NOT NULL REFERENCES matches (id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    text     TEXT NOT NULL,
    kind     TEXT NOT NULL CHECK (kind IN ('must', 'nice')),
    status   TEXT NOT NULL CHECK (status IN ('met', 'partial', 'missing')),
    skill    TEXT,                             -- freehire skill slug, if any
    evidence TEXT NOT NULL DEFAULT '[]',       -- ids from the master CV
    PRIMARY KEY (match_id, position)
) STRICT;

-- Your own opinion, given without seeing the score. `jp eval` compares the two.
CREATE TABLE labels (
    slug       TEXT PRIMARY KEY REFERENCES jobs (slug) ON DELETE CASCADE,
    label      TEXT NOT NULL CHECK (label IN ('apply', 'maybe', 'skip')),
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE packages (
    slug       TEXT PRIMARY KEY REFERENCES jobs (slug) ON DELETE CASCADE,
    folder     TEXT NOT NULL,
    variant    TEXT NOT NULL,
    language   TEXT NOT NULL,
    findings   TEXT NOT NULL DEFAULT '[]',     -- what the verifier reported
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE runs (
    id          INTEGER PRIMARY KEY,
    command     TEXT NOT NULL,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    fetched     INTEGER NOT NULL DEFAULT 0,
    new_jobs    INTEGER NOT NULL DEFAULT 0,
    filtered    INTEGER NOT NULL DEFAULT 0,
    scored      INTEGER NOT NULL DEFAULT 0,
    cost_usd    REAL NOT NULL DEFAULT 0,
    error       TEXT
) STRICT;
