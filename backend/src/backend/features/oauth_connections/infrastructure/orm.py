from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    Index,
    LargeBinary,
)
from sqlmodel import Field, text

from backend.platform.database import EntityRow


class OAuthConnectionRow(EntityRow, table=True):
    __tablename__ = "oauth_connections"
    __table_args__ = (
        Index("ix_oauth_connections_user_provider", "user_id", "provider", unique=True),
    )

    user_id: UUID = Field(foreign_key="users.id", ondelete="CASCADE")
    provider: str
    provider_user_id: str = Field(index=True)
    refresh_token_encrypted: bytes = Field(sa_type=LargeBinary())
    scope: str
    connected_at: datetime = Field(sa_type=DateTime(timezone=True))
    is_premium: bool = Field(
        default=False,
        sa_type=Boolean(),
        sa_column_kwargs={"server_default": text("false")},
    )
