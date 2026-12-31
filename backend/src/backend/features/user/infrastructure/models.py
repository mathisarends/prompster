from uuid import UUID

from sqlalchemy import (
    Index,
    Text,
)
from sqlmodel import Field

from backend.platform.database import EntityRow


class UserRow(EntityRow, table=True):
    __tablename__ = "users"

    name: str
    profile_image_url: str | None = Field(default=None, sa_type=Text())


class AuthIdentityRow(EntityRow, table=True):
    __tablename__ = "auth_identities"
    __table_args__ = (
        Index(
            "ix_auth_identities_provider_subject",
            "provider",
            "subject",
            unique=True,
        ),
        Index("ix_auth_identities_user_provider", "user_id", "provider", unique=True),
    )

    user_id: UUID = Field(foreign_key="users.id", ondelete="CASCADE", index=True)
    provider: str
    subject: str
