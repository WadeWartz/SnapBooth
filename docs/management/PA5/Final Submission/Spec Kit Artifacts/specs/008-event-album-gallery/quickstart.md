# Quickstart Validation: Event Album & Gallery

This is a future implementation validation guide. No application code, dependency,
database migration, or frontend change is made by this planning task.

## Prerequisites

- Python/backend dependencies from `src/backend/requirements.txt`, including
  `python-socketio[asyncio_client]` for async Socket.IO client verification.
- A disposable PostgreSQL database using the repository's configured
  `src/backend/alembic.ini` migration path.
- Test settings and credentials provided through a local `.env`; never commit them.
- Cloudinary calls mocked for normal tests. A separately configured non-production
  Cloudinary account may be used for manual end-to-end testing.
- Guest, Host, and Admin test principals scoped to separate Events.

## Setup on a disposable database

From `src/backend/`, provide a dedicated disposable PostgreSQL URL. The migration
test must not read or fall back to the application's `.env`/`DATABASE_URL`.
`SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL` is an explicit opt-in for the isolated
migration/performance tests:

```powershell
if (-not $env:SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL) {
    throw "Set SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL to a disposable PostgreSQL database."
}
$env:DATABASE_URL = $env:SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL
alembic upgrade head
```

Confirm the applied revision is `004_event_album_gallery` and the configured
migration chain resolves through `003_create_photos_table`. Do not run this against
a shared or production database. This setup and migration test are for future
implementation validation only; they are not run during Specify, Plan, Tasks, or
Task Audit.

Run the migration-chain and downgrade test from `src/backend/` with the same
explicit disposable URL:

```powershell
pytest -q tests/integration/test_photo_migration.py
```

## Focused backend tests

From `src/backend/`, run the existing photo regression suites and the Feature 008
test modules added during implementation:

```powershell
pytest -q tests/test_layouts_photos.py tests/integration/test_photo_upload.py tests/integration/test_photo_concurrency.py tests/integration/test_photo_album.py tests/integration/test_photo_outbox.py tests/integration/test_photo_realtime.py tests/integration/test_event_lifecycle.py
```

Expected coverage:

1. Both upload adapters require a Guest token, validate the actual image and enforce
   the decoded 5 MiB limit.
2. A mismatched Guest/Event identity, inactive/out-of-schedule upload, or deleted
   Event is rejected before Cloudinary is called.
3. Moderated uploads are pending and return only `id`/`status` (no media URLs);
   unmoderated uploads are approved and may return media URLs. Only approved photos
   produce `new_photo_approved`.
4. Same key/same bytes returns the stored Photo; same key/different bytes is a
   conflict. Same Guest/Event/content under another key returns the existing Photo.
   A match to a soft-deleted Photo returns 410 and creates no Cloudinary object.
   Historical rows without Feature 008 hashes are not treated as dedup matches.
5. Simultaneous identical submissions produce one Photo row and one retained
   Cloudinary object; losing uploads are cleaned up.
6. Cloudinary failure, database failure after upload, cleanup failure, and outbox
   dispatch failure return explicit outcomes and leave retry/reconciliation state.
7. Album access is Event-scoped; Guest sees approved rows, owning Host sees all
   non-deleted statuses, and neither can read a soft-deleted Event.
8. Paginated requests use deterministic order and report page, size, and total in
   response headers while retaining an array in the response envelope.
9. A soft-deleted Event notifies connected clients to clear the Live Wall and close
   the room subscription.

## Realtime recovery test

Run an ASGI Socket.IO test with separate Event rooms:

1. Connect a Host owner and same-Event Guest; reject a missing/invalid token, a
   cross-Event Guest, and a non-owner Host.
2. Commit an approved Photo and assert the Event room receives
   `new_photo_approved` only after commit.
3. Hide/delete a visible Photo and assert `photo_removed` reaches only its Event.
4. Simulate an emit failure, restart the dispatcher, and verify pending outbox work
   is retried. Duplicate deliveries must not duplicate gallery items.
5. Disconnect/reconnect, rejoin, fetch the paginated REST album, and deduplicate by
   Photo ID.
6. Soft-delete an Event with a connected Live Wall; assert `event_unavailable`,
   cleared display, and room departure.

## Performance and consistency checks

- The opt-in harness is `tests/performance/test_photo_album_performance.py`. It
  requires `SNAPBOOTH_DISPOSABLE_TEST_DATABASE_URL` and a dedicated disposable
  PostgreSQL database; it must not replace the default in-memory SQLite fixture.

```powershell
pytest -q -s tests/performance/test_photo_album_performance.py
```

- Seed at least 10,000 Photos in a disposable PostgreSQL database. Measure first-page
  authorized album reads and verify p95 is under 1 second for the documented baseline.
- Run at least 50 concurrent distinct Guest submissions across Events and verify one
  row/object per logical submission, no cross-Event visibility, and no event-loop
  blocking around Cloudinary operations.
- Measure approved-photo notification latency from database commit to connected
  test client; verify p95 is under 2 seconds.
- Do not claim either performance target is met until the harness emits and records
  actual measurements for the run.
- Inspect database columns and Cloudinary calls to ensure no image bytes or local
  image files are persisted.

## Expected outcome

All API and Socket.IO contracts in `contracts/` pass; Guest/Host visibility and
Event isolation match `spec.md`; outbox rows remain recoverable after transient
failures; and no image binary is written to local disk or PostgreSQL.
