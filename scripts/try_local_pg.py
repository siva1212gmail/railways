"""One-off helper: verify passwordless (trust) access to local PostgreSQL
via 127.0.0.1 (IPv4 — the ::1 IPv6 line in pg_hba.conf still requires a
password) and create the app_db database if missing. Delete after use.
"""

import asyncio

import asyncpg

HOST = "127.0.0.1"  # force IPv4 -> matches the "trust" line in pg_hba.conf
PORT = 5433  # local PG17 instance with trust auth (PG12/Odoo owns 5432)


async def main() -> None:
    conn = await asyncpg.connect(
        user="postgres", host=HOST, port=PORT, database="postgres", timeout=3
    )
    print(f"CONNECTED without password via {HOST}:{PORT} (trust auth)")

    exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = 'app_db'")
    if exists:
        print("app_db already exists")
    else:
        await conn.execute("CREATE DATABASE app_db")
        print("created database app_db")

    await conn.close()


asyncio.run(main())
