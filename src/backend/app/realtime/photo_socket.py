"""Authenticated Socket.IO rooms for Event-scoped photo updates."""

import uuid
from datetime import datetime, timezone
from typing import Optional

import socketio
from fastapi import HTTPException
from jose import JWTError
from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.deps import get_current_user, require_guest
from app.core.security import decode_jwt_token
from app.models.event import Event
from app.models.guest_session import GuestSession
from app.models.user import User
from app.schemas.auth import GuestPrincipal
from app.services import event_service

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.CORS_ORIGINS,
    logger=False,
    engineio_logger=False,
)


def _read_token(auth) -> str:
    if isinstance(auth, str):
        token = auth
    elif isinstance(auth, dict):
        token = auth.get("token") or auth.get("access_token") or ""
    else:
        token = ""
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    if not token:
        raise ValueError("A bearer token is required.")
    return token


async def _authenticate(token: str) -> tuple[str, GuestPrincipal | User]:
    try:
        payload = decode_jwt_token(token)
    except JWTError as exc:
        raise ValueError("Invalid or expired authentication token.") from exc

    from fastapi.security import HTTPAuthorizationCredentials

    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    if payload.get("type") == "guest" or payload.get("role") == "guest":
        guest = await require_guest(credentials)
        try:
            guest_id = uuid.UUID(guest.guest_id)
            event_id = uuid.UUID(guest.event_id)
        except ValueError as exc:
            raise ValueError("Malformed Guest session token.") from exc
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(GuestSession).where(
                    GuestSession.id == guest_id,
                    GuestSession.event_id == event_id,
                )
            )
            if result.scalar_one_or_none() is None:
                raise ValueError("Guest session is no longer available.")
        return "guest", guest

    async with AsyncSessionLocal() as db:
        user = await get_current_user(credentials, db)
        if user.role != "host":
            raise ValueError("Only Event Hosts may subscribe to Event rooms.")
        return "host", user


@sio.event
async def connect(sid, environ, auth):
    try:
        token = _read_token(auth)
        actor_type, actor = await _authenticate(token)
    except (ValueError, HTTPException):
        return False
    await sio.save_session(
        sid,
        {
            "actor_type": actor_type,
            "actor_id": (
                actor.guest_id if actor_type == "guest" else str(actor.id)
            ),
            "event_id": actor.event_id if actor_type == "guest" else None,
        },
    )
    return True


@sio.on("join_event")
async def join_event(sid, data):
    session = await sio.get_session(sid)
    try:
        event_id = uuid.UUID(str(data.get("event_id", "")))
        async with AsyncSessionLocal() as db:
            event_result = await db.execute(
                select(Event).where(
                    Event.id == event_id,
                    Event.deleted_at.is_(None),
                )
            )
            event = event_result.scalar_one_or_none()
            if event is None:
                raise ValueError("Event subscription is not authorized.")

            if session.get("actor_type") == "guest":
                if session.get("event_id") != str(event.id):
                    raise ValueError("Event subscription is not authorized.")
                guest_result = await db.execute(
                    select(GuestSession).where(
                        GuestSession.id == uuid.UUID(session["actor_id"]),
                        GuestSession.event_id == event.id,
                    )
                )
                if guest_result.scalar_one_or_none() is None:
                    raise ValueError("Event subscription is not authorized.")
                accepting, _reason = event_service.is_event_accepting_guests(
                    event,
                    now=datetime.now(timezone.utc),
                )
                if not accepting:
                    raise ValueError("Event subscription is not authorized.")
            elif session.get("actor_type") == "host":
                if (
                    event.status != "active"
                    or event.host_id != uuid.UUID(session["actor_id"])
                ):
                    raise ValueError("Event subscription is not authorized.")
            else:
                raise ValueError("Event subscription is not authorized.")

        previous_event_id: Optional[str] = session.get("joined_event_id")
        if previous_event_id:
            await sio.leave_room(sid, f"event:{previous_event_id}")
        room = f"event:{event_id}"
        await sio.enter_room(sid, room)
        session["joined_event_id"] = str(event_id)
        await sio.save_session(sid, session)
        return {"success": True, "event_id": str(event_id)}
    except (ValueError, TypeError, HTTPException):
        return {
            "success": False,
            "message": "Event subscription is not authorized.",
        }


@sio.on("leave_event")
async def leave_event(sid, _data=None):
    session = await sio.get_session(sid)
    event_id = session.get("joined_event_id")
    if event_id:
        await sio.leave_room(sid, f"event:{event_id}")
        session.pop("joined_event_id", None)
        await sio.save_session(sid, session)
    return {"success": True}


@sio.event
async def disconnect(sid, _reason=None):
    session = await sio.get_session(sid)
    event_id = session.get("joined_event_id")
    if event_id:
        await sio.leave_room(sid, f"event:{event_id}")
