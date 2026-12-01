"""
Database Seed Script for Local Development.
Feature: 001-setup-database

Idempotent: Safe to run multiple times without duplicate key errors.
Usage:
    python scripts/seed_data.py
"""

import sys
import asyncio
from pathlib import Path

# Ensure backend root is on sys.path
backend_root = Path(__file__).resolve().parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))

from sqlalchemy import select
from app.core.database import AsyncSessionLocal, async_engine
from app.core.security import get_password_hash
from app.models.user import User
from app.models.event import Event
from app.models.asset import Asset


async def seed_users(session) -> tuple[User, User]:
    print("[*] Seeding Users...")
    
    # 1. Admin User
    admin_result = await session.execute(select(User).where(User.email == "admin@snapbooth.local"))
    admin_user = admin_result.scalar_one_or_none()
    if not admin_user:
        admin_user = User(
            email="admin@snapbooth.local",
            hashed_password=get_password_hash("Admin123!@#"),
            full_name="System Administrator",
            role="admin",
            is_active=True
        )
        session.add(admin_user)
        print("    [+] Created Admin: admin@snapbooth.local")
    else:
        print("    [-] Admin already exists: admin@snapbooth.local")

    # 2. Host User
    host_result = await session.execute(select(User).where(User.email == "host@snapbooth.local"))
    host_user = host_result.scalar_one_or_none()
    if not host_user:
        host_user = User(
            email="host@snapbooth.local",
            hashed_password=get_password_hash("Host123!@#"),
            full_name="Demo Host",
            role="host",
            is_active=True
        )
        session.add(host_user)
        print("    [+] Created Host: host@snapbooth.local")
    else:
        print("    [-] Host already exists: host@snapbooth.local")

    await session.flush()
    return admin_user, host_user


async def seed_events(session, host_user: User) -> Event:
    print("[*] Seeding Demo Event...")
    event_result = await session.execute(select(Event).where(Event.event_code == "DEMO2026"))
    demo_event = event_result.scalar_one_or_none()

    if not demo_event:
        demo_event = Event(
            host_id=host_user.id,
            title="Demo Event 2026",
            description="Initial demonstration event for SnapBooth photobooth testing",
            event_code="DEMO2026",
            qr_code_url="https://res.cloudinary.com/demo/image/upload/snapbooth/qr_demo2026.png",
            status="active",
            is_moderated=False,
            countdown_sec=5,
            allowed_layouts=["1x4", "2x2"]
        )
        session.add(demo_event)
        print("    [+] Created Demo Event: DEMO2026 (Demo Event 2026)")
    else:
        print("    [-] Demo Event already exists: DEMO2026")

    await session.flush()
    return demo_event


async def seed_assets(session, admin_user: User):
    print("[*] Seeding Decorative Assets (Stickers & Frames)...")
    sample_assets = [
        {
            "name": "Party Hat Sticker",
            "public_id": "assets/stickers/party_hat_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/party_hat.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/party_hat_thumb.png",
            "tags": {
                "mood": ["fun", "vibrant"],
                "occasion": ["party", "birthday"],
                "style": ["cartoon"]
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id
        },
        {
            "name": "Sparkles Sticker",
            "public_id": "assets/stickers/sparkles_02",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/sparkles.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/sparkles_thumb.png",
            "tags": {
                "mood": ["fun", "glam"],
                "occasion": ["celebration", "wedding"],
                "style": ["sparkle"]
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id
        },
        {
            "name": "Vintage Polaroid Frame",
            "public_id": "assets/frames/vintage_polaroid_01",
            "type": "frame",
            "file_url": "/frames/vintage-polaroid.svg",
            "preview_url": "/frames/vintage-polaroid.svg",
            "tags": {
                "mood": ["nostalgic", "classic"],
                "occasion": ["party", "anniversary"],
                "style": ["vintage"]
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id
        },
        {
            "name": "Cyberpunk Neon Frame",
            "public_id": "assets/frames/cyberpunk_neon_02",
            "type": "frame",
            "file_url": "/frames/cyberpunk-neon.svg",
            "preview_url": "/frames/cyberpunk-neon.svg",
            "tags": {
                "mood": ["energetic", "vibrant"],
                "occasion": ["party", "nightout"],
                "style": ["cyberpunk", "neon"]
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id
        }
    ]

    for item in sample_assets:
        res = await session.execute(select(Asset).where(Asset.public_id == item["public_id"]))
        existing = res.scalar_one_or_none()
        if not existing:
            asset = Asset(**item)
            session.add(asset)
            print(f"    [+] Created Asset: {item['name']} ({item['public_id']})")
        else:
            if item["type"] == "frame":
                existing.file_url = item["file_url"]
                existing.preview_url = item["preview_url"]
                print(f"    [~] Updated sample frame URL: {item['public_id']}")
            else:
                print(f"    [-] Asset already exists: {item['public_id']}")


async def run_seed():
    print("==================================================")
    print("       SnapBooth Database Seed (Development)      ")
    print("==================================================")
    async with AsyncSessionLocal() as session:
        async with session.begin():
            admin_user, host_user = await seed_users(session)
            await seed_events(session, host_user)
            await seed_assets(session, admin_user)

    print("\n[SUCCESS] Database seeding completed successfully!")
    await async_engine.dispose()


if __name__ == "__main__":
    asyncio.run(run_seed())
