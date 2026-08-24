"""Request-scoped database session dependency.

get_db() is called FRESH per request: it borrows one connection from the
shared pool, commits on success, rolls back on any exception, then returns
the connection to the pool for reuse. Controllers inject it via
Depends(get_db) and pass the session straight to the service layer.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.logger import get_logger
from app.database.session import AsyncSessionLocal

logger = get_logger("database")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a fresh AsyncSession per request (NOT a single shared connection)."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            logger.exception("Request failed — rolling back database transaction")
            await session.rollback()
            raise
