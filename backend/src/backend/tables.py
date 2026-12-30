from sqlalchemy import MetaData, Table, inspect

from backend.features.oauth_connections.infrastructure import orm as oauth
from backend.features.session.infrastructure import orm as session
from backend.features.user.infrastructure import orm as user
from backend.platform.database import EntityRow

_OWNERS = {
    oauth.__name__: "oauth_connections",
    session.__name__: "session",
    user.__name__: "user",
}


def main() -> None:
    schema = metadata()
    for table in sorted(schema.tables.values(), key=lambda item: item.name):
        targets = sorted(key.column.table.name for key in table.foreign_keys)
        print(f"{table.info['feature']}: {table.name} -> {', '.join(targets) or '-'}")


# smelt: ignore-next[visibility/prefer-private-symbol] -- Alembic imports this from migrations/env.py.
def metadata() -> MetaData:
    schema = EntityRow.metadata
    owners: dict[Table, str] = {}
    for mapper in inspect(user.UserRow).registry.mappers:
        table = mapper.local_table
        feature = _OWNERS.get(mapper.class_.__module__)
        if not feature or table in owners:
            raise ValueError(f"Expected a single feature to own {table.name}")
        owners[table] = feature
    for table in schema.sorted_tables:
        if table not in owners:
            raise ValueError(f"Unowned table {table.name}")
        table.info["feature"] = owners[table]
    return schema


if __name__ == "__main__":
    main()
