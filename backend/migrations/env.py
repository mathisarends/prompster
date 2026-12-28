import asyncio
from logging.config import fileConfig
from typing import Literal

from alembic import context
from alembic.autogenerate.api import AutogenContext
from alembic.operations.ops import MigrationScript
from sqlalchemy import Connection
from sqlmodel import SQLModel

# Importing the composition registers the tables of every feature.
import backend.composition  # noqa: F401
from backend.platform.database.di import create_database
from backend.platform.database.drops import reject_unapproved_drops
from backend.platform.database.settings import DatabaseSettings

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)


def _render_item(kind: str, item: object, autogen: AutogenContext) -> Literal[False]:
    if kind == "type" and type(item).__module__ == "sqlmodel.sql.sqltypes":
        autogen.imports.add("import sqlmodel.sql.sqltypes")
    return False


def _review_drops(
    _context: object, _revision: object, scripts: list[MigrationScript]
) -> None:
    approved = context.get_x_argument(as_dictionary=True).get("allow-drop", "")
    for script in scripts:
        if script.upgrade_ops is not None:
            reject_unapproved_drops(script.upgrade_ops, approved=approved.split(","))


def _run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=SQLModel.metadata,
        process_revision_directives=_review_drops,
        render_item=_render_item,
    )
    with context.begin_transaction():
        context.run_migrations()


async def _run_online() -> None:
    database = create_database(DatabaseSettings())
    async with database.open_engine() as engine, engine.connect() as connection:
        await connection.run_sync(_run_migrations)


asyncio.run(_run_online())
