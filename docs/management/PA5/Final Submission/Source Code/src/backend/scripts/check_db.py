"""
Standalone Database Connectivity Health Check Script.
Feature: 001-setup-database

Can be executed standalone:
    python scripts/check_db.py
"""

import sys
import time
import asyncio
from pathlib import Path

# Ensure backend root is on sys.path
backend_root = Path(__file__).resolve().parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))

from sqlalchemy import text
from app.core.config import settings
from app.core.database import async_engine


async def check_database_connection() -> bool:
    print(f"[*] Checking database connectivity at {settings.DATABASE_URL.split('@')[-1]}...")
    start_time = time.perf_counter()
    try:
        async with async_engine.connect() as conn:
            result = await conn.execute(text("SELECT version();"))
            db_version = result.scalar()
            latency_ms = (time.perf_counter() - start_time) * 1000

        print(f"[SUCCESS] Connected to PostgreSQL successfully!")
        print(f"          - Version: {db_version}")
        print(f"          - Ping Latency: {latency_ms:.2f} ms")
        print(f"          - Pool Size: {settings.DB_POOL_SIZE} (Max Overflow: {settings.DB_MAX_OVERFLOW})")
        return True
    except Exception as e:
        print(f"[ERROR] Database connection failed!")
        print(f"        Details: {e}")
        return False
    finally:
        await async_engine.dispose()


def main():
    success = asyncio.run(check_database_connection())
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
