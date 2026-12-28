import pytest
from alembic.operations.ops import (
    AddColumnOp,
    DropColumnOp,
    DropTableOp,
    ModifyTableOps,
    UpgradeOps,
)
from alembic.util import CommandError
from sqlalchemy import Column, Text

from backend.platform.database.drops import reject_unapproved_drops

_LOSSY_UPGRADE = UpgradeOps(
    [
        DropTableOp("notes"),
        ModifyTableOps("users", [DropColumnOp("users", "nickname")]),
    ]
)


@pytest.mark.parametrize(
    ("approved", "missing"),
    [
        pytest.param([], "notes,users.nickname", id="nothing-approved"),
        pytest.param(["notes"], "users.nickname", id="column-missing"),
        pytest.param(["users.nickname"], "notes", id="table-missing"),
        pytest.param(["notes", "users"], "users.nickname", id="table-is-not-column"),
    ],
)
def test_error_offers_the_command_that_approves_the_missing_drops(
    approved: list[str], missing: str
) -> None:
    with pytest.raises(CommandError) as raised:
        reject_unapproved_drops(_LOSSY_UPGRADE, approved=approved)

    assert f" -x allow-drop={missing} revision" in str(raised.value)


@pytest.mark.parametrize(
    ("approved", "upgrade"),
    [
        pytest.param(["notes", "users.nickname"], _LOSSY_UPGRADE, id="approved-drops"),
        pytest.param(
            [],
            UpgradeOps([AddColumnOp("users", Column("nickname", Text))]),
            id="additions",
        ),
    ],
)
def test_approved_drops_and_additions_pass(
    approved: list[str], upgrade: UpgradeOps
) -> None:
    before = list(upgrade.ops)

    reject_unapproved_drops(upgrade, approved=approved)

    assert upgrade.ops == before
