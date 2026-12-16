# Quickstart: Admin & Moderation Validation

This guide describes validation expected after Feature 010 implementation.
It does not run migrations, tests, or services during planning.

## Prerequisites

- Python and dependencies installed from `src/backend/requirements.txt`.
- A disposable local PostgreSQL database using the repository's Docker
  Compose configuration.
- Backend `.env` configured using `src/backend/.env.example`; do not include
  credentials or `.env` contents in logs or reports.
- A seeded Admin and Host account, or test fixtures that create active,
  suspended, soft-deleted, Host, and Admin records.
- Cloudinary is not required for ordinary Admin account, moderation, or
  Report tests when the existing deletion/outbox behavior is mocked.

## Local setup

From the repository root:

```powershell
docker compose up -d postgres
```

Then from `src/backend/`:

```powershell
alembic upgrade head
python scripts/seed_data.py
uvicorn app.main:asgi_app --reload --port 8000
```

The proposed session-revision migration must be reviewed and applied only to a
disposable or approved development database. The planning phase does not create
or run it.

## API validation scenarios

Use `/api/v1/docs` after implementation to inspect the generated OpenAPI
contract. Validate these flows with the Backend API:

1. Request every `/api/v1/admin/*` endpoint without a token, with Guest and
   Host tokens, with an inactive Admin, and with an active Admin. Only the
   active persisted Admin should receive data.
2. List Hosts with `all`, `active`, and `banned` filters and name/email search;
   verify pagination, Event counts, and absence of password/token fields.
3. Suspend an eligible Host with a reason; verify old access and refresh
   credentials stay invalid after reactivation, while owned Events, Photos,
   and Guest access remain unchanged.
4. Exercise each allowed and denied Photo transition, then verify Host/Guest
   album visibility and Feature 009 eligibility. Check approved/removal outbox
   rows commit only with a valid state change.
5. Accept and dismiss pending Reports, resolve one whose Photo is already
   soft-deleted, and retry terminal Reports. Verify existing status values,
   resolution timestamps, no deleted Photo metadata, and no duplicate cleanup
   work. For a live Photo, inject failures before the deletion commit and during
   commit; assert that Report, Photo, AuditLog, and outbox state all roll back.
   On success, assert that the existing `delete_photo()` call commits those
   changes together from the same request session and that the outbox dispatcher
   sees the work only after commit.
6. Compare overview counts and Live Events/Report list contents against
   controlled database rows; verify empty results and sanitized database
   failures.

## Test commands

After implementation adds the planned tests, run from `src/backend/`:

```powershell
pytest tests/contract/test_admin_api.py tests/integration/test_admin_accounts.py tests/integration/test_admin_moderation.py tests/integration/test_admin_reports.py -q
```

Run row-lock and concurrent resolution tests only against an explicitly
disposable PostgreSQL database, following the repository's
`SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL` pattern:

```powershell
$env:SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL = "<disposable PostgreSQL URL>"
pytest tests/integration/test_admin_concurrency.py -q
```

The ordinary in-memory SQLite fixture is useful for response and sequential
service tests, but it does not establish PostgreSQL `SELECT ... FOR UPDATE`
behavior. Do not point concurrency tests at a shared or production database.

## Expected results

- Unauthorized callers receive sanitized `401`/`403` responses and no
  administrative records.
- Suspended Host credentials remain unusable after reactivation; the Host
  must sign in again.
- Invalid moderation transitions and terminal Report retries do not mutate
  records or create duplicate audit/outbox entries.
- Accepted Report, Photo, AuditLog, and deletion outbox state persist together
  through the documented same-session ordering; injected pre-commit and commit
  failures leave no partial resolution or takedown. Feature 008 remains
  unchanged. These are required Feature 010 test results, not results produced
  by this planning phase.
- Dashboard counts match current eligible records and service failures never
  produce fabricated successful data.
- No local media or archive files are created.

Audit immutability and audit-history reads are not validation claims until the
Feature 010 Open Decision is resolved.
