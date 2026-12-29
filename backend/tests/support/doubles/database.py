from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from secrets import token_hex

from canon import Application
from canon.testing import instance
from dishka import AsyncContainer, Provider
from sqlalchemy import MetaData, Table
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.schema import CreateSchema, DropSchema

from backend.platform.database.di import DatabaseProvider
from backend.platform.database.settings import DatabaseSettings


@asynccontextmanager
async def database(
    *tables: Table, url: str = "sqlite://", providers: tuple[Provider, ...] = ()
) -> AsyncIterator[AsyncContainer]:
    settings = DatabaseSettings(db_uri=url)
    app = Application(
        DatabaseProvider(), instance(DatabaseSettings, settings), *providers
    )
    metadata = MetaData()
    for table in tables:
        table.to_metadata(metadata)
    async with app.open() as runtime:
        engine = await runtime.container.get(AsyncEngine)
        schema = None
        if engine.dialect.name == "postgresql":
            schema = f"prompster_test_{token_hex(8)}"
            engine.update_execution_options(schema_translate_map={None: schema})
        async with engine.begin() as connection:
            if schema:
                await connection.execute(CreateSchema(schema))
            await connection.run_sync(metadata.create_all)
        try:
            yield runtime.container
        finally:
            if schema:
                async with engine.begin() as connection:
                    await connection.execute(DropSchema(schema, cascade=True))
