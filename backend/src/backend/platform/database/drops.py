from collections.abc import Collection, Iterator

from alembic.operations.ops import (
    DropColumnOp,
    DropTableOp,
    MigrateOperation,
    OpContainer,
    UpgradeOps,
)
from alembic.util import CommandError


# smelt: ignore-next[visibility/prefer-private-symbol] -- migrations/env.py calls it
def reject_unapproved_drops(upgrade: UpgradeOps, *, approved: Collection[str]) -> None:
    unapproved = sorted(set(_dropped_names(upgrade)).difference(approved))
    if unapproved:
        names = ",".join(unapproved)
        raise CommandError(
            f"The models no longer declare {names}, which the database still has. "
            "Restore the models, or confirm the data loss with "
            f"alembic -x allow-drop={names} revision --autogenerate."
        )


def _dropped_names(operation: MigrateOperation) -> Iterator[str]:
    match operation:
        case DropTableOp(table_name=table):
            yield table
        case DropColumnOp(table_name=table, column_name=column):
            yield f"{table}.{column}"
        case OpContainer(ops=operations):
            for nested in operations:
                yield from _dropped_names(nested)
