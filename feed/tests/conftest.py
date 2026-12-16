import os

BASE = "postgresql+asyncpg://jobbot:jobbot123@localhost:5432"
os.environ["DATABASE_URL"] = os.environ.get("FEED_TEST_DATABASE_URL", f"{BASE}/feed_test")
os.environ["SOURCE_DATABASE_URL"] = os.environ.get(
    "FEED_SOURCE_TEST_DATABASE_URL", f"{BASE}/feed_source_test"
)
for name in ("DATABASE_URL", "SOURCE_DATABASE_URL"):
    if not os.environ[name].rsplit("/", 1)[-1].endswith("_test"):
        raise RuntimeError(f"Refusing to run tests: {name} is not a *_test database")

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_core import engine, get_session, get_source, source_engine
from app.db.models_db import Base
from app.main import app

SOURCE_TABLES = """
DROP TABLE IF EXISTS feed_open_jobs, feed_raises, feed_agency_signals;
CREATE TABLE feed_agency_signals (board text, company text, open_jobs bigint, client_posts bigint, titles text[]);
CREATE TABLE feed_open_jobs (board text, company text, title text, url text, location text, salary_min float,
  salary_max float, salary_currency text, first_seen_at timestamptz, skills jsonb);
CREATE TABLE feed_raises (board text, legal_name text, raised bigint, filed_on date, cik text, accession text);
"""


@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with source_engine.begin() as conn:
        for statement in filter(str.strip, SOURCE_TABLES.split(";")):
            await conn.exec_driver_sql(statement)
    yield
    await engine.dispose()
    await source_engine.dispose()


async def _rolled_back(bind_engine):
    conn = await bind_engine.connect()
    trans = await conn.begin()
    return (
        conn,
        trans,
        AsyncSession(bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False),
    )


@pytest_asyncio.fixture
async def session():
    conn, trans, s = await _rolled_back(engine)
    app.dependency_overrides[get_session] = lambda: s
    yield s
    await s.close()
    await trans.rollback()
    await conn.close()


@pytest_asyncio.fixture
async def source():
    conn, trans, s = await _rolled_back(source_engine)
    app.dependency_overrides[get_source] = lambda: s
    yield s
    await s.close()
    await trans.rollback()
    await conn.close()


@pytest_asyncio.fixture
async def client(session, source):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://feed") as c:
        yield c
    app.dependency_overrides.clear()
