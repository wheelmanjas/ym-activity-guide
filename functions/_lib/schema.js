// D1 schema. Tables are created lazily on the first request of each isolate (see db.js),
// so a deploy needs no manual migration. functions/_schema.sql holds the same statements
// for reading or running by hand (regenerate it with: node tools/gen_schema.mjs).
export const SCHEMA = [
`CREATE TABLE IF NOT EXISTS plans (
  id TEXT PRIMARY KEY,              -- internal random id, never shown
  code TEXT NOT NULL UNIQUE,        -- short plan code, e.g. TEAL4821 (stored without the dash)
  edit_secret TEXT NOT NULL,        -- long random secret, reserved for a later edit-only-by-secret link
  view_id TEXT NOT NULL UNIQUE,     -- long random id for the view-only link /v/<view_id>
  side TEXT NOT NULL,               -- ym | yw
  night INTEGER NOT NULL,           -- 0-6 (day of week)
  start_month TEXT NOT NULL,        -- YYYY-MM
  months INTEGER NOT NULL,
  placed TEXT NOT NULL,             -- JSON [[activity_id, "YYYY-MM-DD"], ...]   (tracker reads this)
  pool TEXT NOT NULL,               -- JSON [activity_id, ...]                    (tracker reads this)
  city TEXT, region TEXT, country TEXT,   -- from request.cf at create time; never the IP
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,         -- the plan's own updatedAt (concurrency token)
  touched_at INTEGER NOT NULL,      -- server time (ms) of the last save or open
  label TEXT,                       -- ward label the leader typed. PRIVATE: owner + email subject only, never the tracker
  body TEXT NOT NULL                -- full plan JSON so the owner can reopen it anywhere. PRIVATE: never the tracker
)`,
`CREATE INDEX IF NOT EXISTS plans_updated ON plans(updated_at)`,
`CREATE TABLE IF NOT EXISTS plan_emails (
  plan_id TEXT NOT NULL,
  email_hash TEXT NOT NULL,         -- SHA-256(pepper + lowercased trimmed email). The address itself is never stored
  added_at INTEGER NOT NULL,
  PRIMARY KEY (plan_id, email_hash)
)`,
`CREATE INDEX IF NOT EXISTS plan_emails_hash ON plan_emails(email_hash)`,
`CREATE TABLE IF NOT EXISTS plan_versions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id TEXT NOT NULL,
  saved_at INTEGER NOT NULL,
  placed_count INTEGER NOT NULL,
  body TEXT NOT NULL
)`,
`CREATE INDEX IF NOT EXISTS plan_versions_plan ON plan_versions(plan_id, id)`,
`CREATE TABLE IF NOT EXISTS events (
  day TEXT NOT NULL,                -- YYYY-MM-DD (UTC)
  activity_id TEXT NOT NULL,
  kind TEXT NOT NULL,               -- pool | place
  n INTEGER NOT NULL,
  PRIMARY KEY (day, activity_id, kind)
)`,
`CREATE TABLE IF NOT EXISTS rl (
  k TEXT PRIMARY KEY,               -- e.g. "rec:e:<email_hash>" or "get:ip:<daily ip hash>"; no raw IPs
  n INTEGER NOT NULL,
  exp INTEGER NOT NULL
)`,
`CREATE TABLE IF NOT EXISTS meta (
  k TEXT PRIMARY KEY,
  v TEXT
)`
];
