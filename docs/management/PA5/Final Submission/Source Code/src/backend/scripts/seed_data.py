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
    print("[*] Seeding Decorative Assets (Stickers, Frames & Filters)...")
    sample_assets = [
        # --- Existing core sample assets (keep 'vibrant' exclusively on these 2 for GIN test parity) ---
        {
            "name": "Party Hat Sticker",
            "public_id": "assets/stickers/party_hat_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/party_hat.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/party_hat_thumb.png",
            "tags": {
                "theme": ["party", "birthday"],
                "mood": ["fun", "vibrant"],
                "color": ["bright", "gold"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Sparkles Sticker",
            "public_id": "assets/stickers/sparkles_02",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/sparkles.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/sparkles_thumb.png",
            "tags": {
                "theme": ["party", "wedding"],
                "mood": ["fun", "glam"],
                "color": ["gold", "white"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Vintage Polaroid Frame",
            "public_id": "assets/frames/vintage_polaroid_01",
            "type": "frame",
            "file_url": "/frames/vintage-polaroid.svg",
            "preview_url": "/frames/vintage-polaroid.svg",
            "tags": {
                "theme": ["retro", "party", "wedding"],
                "mood": ["vintage", "classic"],
                "color": ["warm", "white"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Cyberpunk Neon Frame",
            "public_id": "assets/frames/cyberpunk_neon_02",
            "type": "frame",
            "file_url": "/frames/cyberpunk-neon.svg",
            "preview_url": "/frames/cyberpunk-neon.svg",
            "tags": {
                "theme": ["party", "retro"],
                "mood": ["fun", "vibrant"],
                "color": ["neon", "blue"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        # --- Graduation ---
        {
            "name": "Graduation Cap Sticker",
            "public_id": "assets/stickers/grad_cap_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/grad_cap.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/grad_cap_thumb.png",
            "tags": {
                "theme": ["graduation"],
                "mood": ["youth", "fun"],
                "color": ["gold", "blue"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Class of 2026 Ribbon Sticker",
            "public_id": "assets/stickers/grad_ribbon_02",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/grad_ribbon.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/grad_ribbon_thumb.png",
            "tags": {
                "theme": ["graduation", "party"],
                "mood": ["youth", "fun"],
                "color": ["bright", "gold"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Yearbook Classic Frame",
            "public_id": "assets/frames/yearbook_classic_01",
            "type": "frame",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/yearbook_classic.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/yearbook_classic_thumb.png",
            "tags": {
                "theme": ["graduation"],
                "mood": ["youth", "classic"],
                "color": ["white", "blue"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        # --- Wedding & Romantic ---
        {
            "name": "Floral Arch Sticker",
            "public_id": "assets/stickers/wedding_floral_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/wedding_floral.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/wedding_floral_thumb.png",
            "tags": {
                "theme": ["wedding", "romantic"],
                "mood": ["romantic", "elegant"],
                "color": ["pastel", "white"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Golden Rings Sticker",
            "public_id": "assets/stickers/wedding_rings_02",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/wedding_rings.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/wedding_rings_thumb.png",
            "tags": {
                "theme": ["wedding", "romantic"],
                "mood": ["romantic", "classic", "elegant"],
                "color": ["gold", "warm"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Warm Blush Film Filter",
            "public_id": "assets/filters/warm_blush_01",
            "type": "filter",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/filters/warm_blush.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/filters/warm_blush_thumb.png",
            "tags": {
                "theme": ["wedding", "romantic", "retro"],
                "mood": ["romantic", "vintage"],
                "color": ["pastel", "warm", "pink"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        # --- Birthday ---
        {
            "name": "Birthday Cake Sticker",
            "public_id": "assets/stickers/birthday_cake_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/birthday_cake.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/birthday_cake_thumb.png",
            "tags": {
                "theme": ["birthday", "party"],
                "mood": ["fun", "cute"],
                "color": ["pastel", "pink"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Confetti Balloons Sticker",
            "public_id": "assets/stickers/birthday_balloons_02",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/birthday_balloons.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/birthday_balloons_thumb.png",
            "tags": {
                "theme": ["birthday", "party"],
                "mood": ["fun", "youth"],
                "color": ["bright", "pink"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        # --- Retro / Vintage ---
        {
            "name": "90s Cassette Tape Sticker",
            "public_id": "assets/stickers/retro_cassette_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/retro_cassette.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/retro_cassette_thumb.png",
            "tags": {
                "theme": ["retro"],
                "mood": ["vintage", "fun"],
                "color": ["neon", "warm"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Monochrome Film Grain Filter",
            "public_id": "assets/filters/retro_mono_01",
            "type": "filter",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/filters/retro_mono.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/filters/retro_mono_thumb.png",
            "tags": {
                "theme": ["retro", "corporate"],
                "mood": ["vintage", "minimal", "classic"],
                "color": ["monochrome", "white"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        # --- Tet / Lunar New Year ---
        {
            "name": "Lucky Red Envelope Sticker",
            "public_id": "assets/stickers/tet_lixi_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/tet_lixi.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/tet_lixi_thumb.png",
            "tags": {
                "theme": ["tet", "party"],
                "mood": ["fun", "classic"],
                "color": ["warm", "gold"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Apricot Blossom Sticker",
            "public_id": "assets/stickers/tet_blossom_02",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/tet_blossom.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/tet_blossom_thumb.png",
            "tags": {
                "theme": ["tet"],
                "mood": ["elegant", "classic"],
                "color": ["gold", "bright"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Spring Lantern Frame",
            "public_id": "assets/frames/tet_lantern_01",
            "type": "frame",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/tet_lantern.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/tet_lantern_thumb.png",
            "tags": {
                "theme": ["tet"],
                "mood": ["elegant", "glam"],
                "color": ["warm", "gold"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        # --- Corporate & Travel ---
        {
            "name": "Minimal Gala Frame",
            "public_id": "assets/frames/corporate_gala_01",
            "type": "frame",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/corporate_gala.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/corporate_gala_thumb.png",
            "tags": {
                "theme": ["corporate"],
                "mood": ["minimal", "elegant"],
                "color": ["monochrome", "gold"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Summer Passport Stamp Sticker",
            "public_id": "assets/stickers/travel_passport_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/travel_passport.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/travel_passport_thumb.png",
            "tags": {
                "theme": ["travel"],
                "mood": ["youth", "fun"],
                "color": ["blue", "bright"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        # --- Explicitly tagged "Others" (MUST be 100% excluded by AI Concept Advisor - BR-09.1) ---
        {
            "name": "Misc Doodle Sticker",
            "public_id": "assets/stickers/others_doodle_01",
            "type": "sticker",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/others_doodle.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/stickers/others_doodle_thumb.png",
            "tags": {
                "theme": ["Others"],
                "mood": ["fun"],
                "color": ["bright"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
        {
            "name": "Plain Utility Border",
            "public_id": "assets/frames/others_border_01",
            "type": "frame",
            "file_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/others_border.png",
            "preview_url": "https://res.cloudinary.com/demo/image/upload/snapbooth/frames/others_border_thumb.png",
            "tags": {
                "theme": ["Others"],
                "mood": ["minimal"],
                "color": ["white"],
            },
            "is_system": True,
            "is_active": True,
            "created_by": admin_user.id,
        },
    ]

    for item in sample_assets:
        res = await session.execute(select(Asset).where(Asset.public_id == item["public_id"]))
        existing = res.scalar_one_or_none()
        if not existing:
            asset = Asset(**item)
            session.add(asset)
            print(f"    [+] Created Asset: {item['name']} ({item['public_id']})")
        else:
            existing.tags = item["tags"]
            if item["type"] == "frame":
                existing.file_url = item["file_url"]
                existing.preview_url = item["preview_url"]
            print(f"    [~] Synced existing asset metadata: {item['public_id']}")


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
