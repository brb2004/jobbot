# Contributing

How the code in this repo is written. CI enforces the parts it can; the rest is on review.

## Size

- Files stay under 100 lines and functions under 20, where possible. When a file outgrows that, split it by job
  (`upsert_ingest.py` came out of `crawl_ingest.py`). `tools/check_size.py` warns in CI.
- Constants go in CAPS at the top of the file: `BATCH = 1000`, `YEARS_HIDE = 3`.

## Naming

- Backend files are `<name>_<folder>.py`: `jobs_routes.py`, `matching_services.py`, `degree_ingest.py`.
  The suffix tells you the layer without opening the file.
- Names carry the meaning. No comments and no docstrings: if a line needs explaining, rename or split it.
- Test names read as sentences: `test_a_board_that_cannot_be_saved_fails_alone`.

## Layout

Code is grouped by what it does, not by model/view/controller.

| Folder              | Holds                                   | Example               |
|---------------------|-----------------------------------------|-----------------------|
| `app/api/routes/`   | HTTP endpoints, kept thin               | `links_routes.py`     |
| `app/services/`     | Matching, scoring, preferences, email   | `scoring_services.py` |
| `app/ingest/`       | Crawling and parsing job boards         | `ashby_ingest.py`     |
| `app/db/`           | Tables                                  | `jobs_db.py`          |
| `app/core/`         | Config, database, security plumbing     | `config_core.py`      |
| `app/schemas/`      | Request and response shapes             | `matches_schemas.py`  |

## Habits

- Ruff-clean (`ruff check . && ruff format --check .`) before every commit.
- Imports at the top of the file, never inside a function.
- Prefer data over branches: a table of patterns (`LEVELS`, `FLOORS`) beats a chain of `if`s.
- Fail one item, not the run. A bad board, job or email is logged and skipped; the crawl keeps going.
- Bound anything that grows with the data: batched inserts, bounded queues, paged reads.
- No boilerplate and no grab-bag `utils` modules. A helper lives next to the code that uses it.

## Tests

- Every bug fix ships with a test that fails on the old code. `test_big_board.py` reproduces the Postgres
  32,767-parameter limit before it proves the fix.
- The whole suite passes before anything deploys: `pytest` for the backend, `vitest` for the frontend.
- Migrations must upgrade, downgrade and pass `alembic check`.

## Frontend

- One component per file, with its test beside it (`Links.tsx`, `Links.test.tsx`).
- Tailwind classes only, on the slate palette.
- Type-check, lint and test: `npx tsc -b && npx eslint . && npx vitest run`.

## Security

- Secrets reach the cluster through stdin only (`read -s` into `kubectl patch --patch-file /dev/stdin`).
  Never in files, shell history or chat.
- Validate everything a user enters on the server: URLs, lists, numbers.
- Dependencies are hash-pinned (`requirements.txt`, `package-lock.json`) and audited in CI.
