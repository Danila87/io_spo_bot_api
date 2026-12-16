from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession
from app.database.db_connection import pg_engine


async def get_session() -> AsyncIterator[AsyncSession]:
    session = AsyncSession(pg_engine.get_engine())
    async with session.begin():
        yield session