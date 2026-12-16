import asyncio
import re

from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

from app.core.config_core import get_settings

SAFE = re.compile(r"^[A-Za-z0-9]{24,}$")
NAME = re.compile(r"^[a-z_]{3,30}$")


async def _exists(conn: AsyncConnection, sql: str, name: str) -> bool:
    return bool((await conn.exec_driver_sql(sql, (name,))).scalar())


async def provision(
    conn: AsyncConnection, password: str, role: str = "contacts", db: str = "contacts"
) -> None:
    if not SAFE.match(password) or not NAME.match(role) or not NAME.match(db):
        raise ValueError("contacts password must be 24+ letters and digits, names lowercase")
    if not await _exists(conn, "SELECT 1 FROM pg_roles WHERE rolname = $1", role):
        await conn.exec_driver_sql(f"CREATE ROLE {role} LOGIN")
    await conn.exec_driver_sql(f"ALTER ROLE {role} WITH LOGIN PASSWORD '{password}'")
    await conn.exec_driver_sql(f"GRANT {role} TO CURRENT_USER")
    if not await _exists(conn, "SELECT 1 FROM pg_database WHERE datname = $1", db):
        await conn.exec_driver_sql(f"CREATE DATABASE {db} OWNER {role}")
    main = (await conn.exec_driver_sql("SELECT current_database()")).scalar()
    await conn.exec_driver_sql(f'REVOKE CONNECT ON DATABASE "{main}" FROM PUBLIC')
    await conn.exec_driver_sql(f"REVOKE CONNECT ON DATABASE {db} FROM PUBLIC")
    await conn.exec_driver_sql(f"GRANT CONNECT ON DATABASE {db} TO {role}")


async def main() -> None:
    settings = get_settings()
    if not settings.CONTACTS_DB_PASSWORD:
        print("contacts database: skipped (no password set)")
        return
    engine = create_async_engine(settings.DATABASE_URL, isolation_level="AUTOCOMMIT")
    async with engine.connect() as conn:
        await provision(conn, settings.CONTACTS_DB_PASSWORD)
    await engine.dispose()
    print("contacts database: ready")


if __name__ == "__main__":
    asyncio.run(main())
