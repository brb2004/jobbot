from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config_core import get_settings

engine = create_async_engine(get_settings().DATABASE_URL, pool_pre_ping=True, pool_size=3)
source_engine = create_async_engine(get_settings().SOURCE_DATABASE_URL, pool_pre_ping=True, pool_size=3)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
SourceLocal = async_sessionmaker(source_engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as s:
        yield s


async def get_source() -> AsyncIterator[AsyncSession]:
    async with SourceLocal() as s:
        yield s
