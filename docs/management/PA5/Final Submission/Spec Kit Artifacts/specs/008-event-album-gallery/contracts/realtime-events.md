# Real-Time Contract: Event Album & Gallery

**Transport**: Socket.IO over the FastAPI ASGI application  
**Room format**: `event:{event_uuid}`  
**Photo events selected by the user**: `new_photo_approved`, `photo_removed`

Socket.IO is not installed or initialized in the current runtime. This document is
the proposed Feature 008 server/client contract; it does not add a frontend
implementation.

## Connection and room authorization

- Client connects with its credential in Socket.IO authentication data. The server
  validates the existing Guest JWT or Host access token using the authentication
  rules already used by REST.
- Client requests `join_event` with an Event ID. The server loads the Event and
  derives the room itself; a client-provided room name is never trusted.
- Guest may join only when the token is scoped to the Event and the Event satisfies
  the existing Guest-acceptance rule.
- Host may join only when the authenticated Host owns a non-deleted, active Event.
- Unknown, deleted, wrong-Event, expired, or unauthorized requests are rejected and
  no Event data is emitted.
- `leave_event` leaves the authenticated Event room. Disconnect also leaves rooms.
- On Event soft deletion, emit `event_unavailable`, clear client display, and close
  the Event subscription. The existing Event soft-delete operation must atomically
  enqueue this invalidation with its state change.

## Server events

### `new_photo_approved`

Emitted after a Photo is committed as `approved`, whether approval is initial
unmoderated upload or a later Admin approval/restore.

```json
{
  "notification_id": "outbox-uuid",
  "event_id": "event-uuid",
  "photo": {
    "id": "photo-uuid",
    "image_url": "https://...",
    "thumbnail_url": "https://...",
    "layout_type": "1x4",
    "created_at": "2026-12-04T12:00:00Z"
  }
}
```

Never include image bytes, Guest credentials, moderation notes, or private account
data. Emit only to the matching Event room.

### `photo_removed`

Emitted when a previously visible approved Photo becomes unavailable due to
moderation or explicit deletion.

```json
{
  "notification_id": "outbox-uuid",
  "event_id": "event-uuid",
  "photo_id": "photo-uuid"
}
```

Pending or rejected photos that were never visible do not produce an approved-photo
event. A status change is committed before the removal event is queued.

### `event_unavailable`

Emitted when the Event is soft-deleted.

```json
{
  "notification_id": "outbox-uuid",
  "event_id": "event-uuid"
}
```

The client clears all Event photos and leaves the room. Event and Photo records and
Cloudinary media are retained according to the confirmed retention policy.

## Reconnect and recovery

1. Socket.IO client uses built-in reconnect with bounded retry/backoff.
2. After every new connection, authenticate and rejoin the authorized Event room.
3. Then call the authorized paginated REST album endpoint.
4. Merge REST results and socket notifications by `photo.id`; ignore duplicates.
5. On `photo_removed`, remove the matching Photo immediately.
6. On `event_unavailable`, clear the display and disconnect/leave the Event room.

Joining before REST resynchronization prevents a notification gap; photo-ID
deduplication handles updates received both through REST and Socket.IO.

## Delivery and failure handling

- Photo state transition and outbox row commit atomically.
- A dispatcher emits only committed outbox records and marks them delivered only
  after the Socket.IO server accepts the emit.
- Transient failures retry with capped exponential backoff; errors and attempt
  counts remain observable in PostgreSQL and structured logs.
- Delivery is at-least-once. Clients must be idempotent by Photo ID and
  `notification_id`.
- A process restart resumes due/expired-lease records.
- If all retries continue failing, the row remains visible for operator
  reconciliation; REST remains the source of truth.
- The initial deployment baseline is a single Socket.IO application instance.
  Multi-instance room fan-out requires a shared Socket.IO manager and is not included
  without an approved infrastructure dependency.

## Moderation ownership

Feature 010 owns Admin moderation endpoints and transitions. It must add the
outbox event in the same transaction as approval, rejection, hide, or restore.
Feature 008 owns delivery and Guest/Live Wall visibility filtering. PA3's planned
Host moderation controls conflict with this clarified Admin-only policy.
