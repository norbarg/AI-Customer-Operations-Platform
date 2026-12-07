from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.core.config import settings


async def create_checkpointer() -> AsyncPostgresSaver:
    checkpointer = AsyncPostgresSaver.from_conn_string(settings.langgraph_database_url)

    await checkpointer.__aenter__()

    return checkpointer
