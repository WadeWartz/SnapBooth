# Feature 009 Validation Quickstart

This is a planning guide only. No Feature 009 implementation or tests exist yet,
and no test, migration, or deployment command was run as part of `/speckit-plan`.
Create the feature-specific tests during the later implementation phase.

## Prerequisites

- Use the backend setup from the repository [README](../../README.md).
- Use a local/disposable PostgreSQL database for integration and performance
  tests. Do not point test commands at a shared or production database.
- Mock Cloudinary requests in automated tests. A manual cloud test, if later
  approved, must use an explicitly configured test account; never print or
  commit credentials.
- Keep media and ZIP bytes in memory. Validation must not create temporary
  archive files.

## Existing authorization baseline

From `src/backend/` in PowerShell, the current Feature 008 album and realtime
tests can be run to verify the existing authorization conventions:

```powershell
pytest -v tests/integration/test_photo_album.py tests/integration/test_photo_realtime.py
```

Expected result: the existing Guest/Host Event scoping, Guest lifecycle
visibility, album filtering, and Socket.IO room authorization tests pass. These
tests do not exercise Feature 009 downloads.

## Feature 009 validation after implementation

The implementation phase should add and run focused contract/integration tests
for the proposed download API. These future contract test paths match the file
names in `tasks.md` (they do not exist yet):

```powershell
pytest -v tests/contract/test_photo_download.py tests/contract/test_album_download.py
```

Run the planned unit and integration suites with:

```powershell
pytest -v tests/test_photo_download_helpers.py tests/test_download_service.py
pytest -v tests/integration/test_photo_download.py tests/integration/test_album_download.py tests/integration/test_download_operations.py
```

Verify these observable outcomes:

1. A same-Event Guest and the owning Host receive the requested approved
   individual original; Guests outside Feature 008's readable Event states
   (`active`, `locked`, `archived`), wrong-Event Guests, non-owner Hosts,
   Admin-only callers, missing credentials, and unapproved/deleted Photos
   receive sanitized errors.
2. The owning Host receives a valid ZIP containing only approved,
   non-deleted Photos from that Event, with original image bytes and safe entry
   names. Pending/rejected/hidden/deleted and cross-Event Photos are absent.
3. Empty albums fail clearly. Unavailable, corrupt, and truncated sources are
   never added as valid entries; omitted attempts increment both processed and
   skipped counts. Remaining valid sources produce a partial ZIP, while
   all-source failure produces a failed operation, not an empty success.
4. Exactly 500 and 501 approved, non-deleted Photos are exercised. For the
   above-500 case, the status response's retained transition history includes
   each applicable queued/preparing/ready/failed state without an ETA.
5. After ready, the client can retrieve the ZIP and resume an interrupted
   transfer using `Range` and the same operation validator. A range ending
   before the archive's final byte leaves the operation available for another
   range; a completed full transfer or range reaching EOF releases it. After
   expiry or process restart, the operation returns non-disclosing `404`;
   cancellation is out of scope.
6. Before archive bytes are served, Event ownership and the eligibility of
   every snapshotted Photo are revalidated. A changed Event/Photo invalidates
   the archive and returns no bytes.
7. Binary responses have attachment/media headers; pre-acceptance failures use
   the standard sanitized error envelope. A post-202 failure is visible as a
   failed status with sanitized code/message, and its file request returns
   `409`; expired/unavailable operations return non-disclosing `404`.

## Capacity validation

Run Feature 009's opt-in performance test only against an explicitly disposable
database, following the safety checks in the existing
`tests/performance/test_photo_album_performance.py`:

```powershell
pytest -v tests/performance/test_photo_download_performance.py
```

Run existing photo regressions as well:

```powershell
pytest -v tests/test_layouts_photos.py tests/integration/test_photo_upload.py tests/integration/test_photo_album.py tests/integration/test_photo_realtime.py tests/integration/test_photo_concurrency.py
```

The new capacity harness should use synthetic media and a mocked upstream
service, then repeat against a confirmed staging tier after its CPU, memory,
worker/instance topology, and Cloudinary limits are known.

Measure peak process memory, CPU, operation duration, source/ZIP bytes,
event-loop delay, executor use, cleanup, and normal Event service latency for
500 and 501 photos. Also cover larger aggregate source sizes, at least one
unusually large source image, multiple simultaneous ZIP operations, retained
ready archives, and simultaneous file transfers. Exercise the historical 30-
and 50-Guest event-load points separately; neither is a ZIP concurrency
guarantee. Test process restart and worker/instance changes. Confirm deployment
uses the process-local design's required one-worker/one-instance topology, then
derive and approve numeric admission, archive/source, timeout, retry, and expiry
limits from measurements before production release. The methodology alone does
not verify capacity.
