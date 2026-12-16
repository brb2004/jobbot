import os

os.environ["DATABASE_URL"] = os.environ.get(
    "CONTACTS_TEST_DATABASE_URL",
    "postgresql+asyncpg://jobbot:jobbot123@localhost:5432/contacts_test",
)
os.environ["SERVICE_TOKEN"] = "test-service-token"
if not os.environ["DATABASE_URL"].rsplit("/", 1)[-1].endswith("_test"):
    raise RuntimeError("Refusing to run tests: DATABASE_URL is not a *_test database")

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_core import engine, get_session
from app.db.models_db import Base
from app.main import app

AUTH = {"Authorization": "Bearer test-service-token"}


@pytest_asyncio.fixture(scope="session", loop_scope="session", autouse=True)
async def tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


@pytest_asyncio.fixture
async def session():
    async with engine.connect() as conn:
        trans = await conn.begin()
        s = AsyncSession(bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False)
        app.dependency_overrides[get_session] = lambda: s
        yield s
        app.dependency_overrides.clear()
        await s.close()
        await trans.rollback()


@pytest_asyncio.fixture
async def client(session):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://contacts") as c:
        yield c
