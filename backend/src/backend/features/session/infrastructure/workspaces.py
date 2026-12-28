from agent import Workspace, docker_workspace
from backend.features.session.domain import Session
from backend.shared.storage import ObjectStorage

_ARCHIVE_CONTENT_TYPE = "application/gzip"


class AgentWorkspaces:
    def __init__(self, storage: ObjectStorage, image: str | None) -> None:
        self._storage = storage
        self._image = image

    async def of(self, session: Session) -> Workspace | None:
        if self._image is None:
            return None
        key = _deleted_with_the_attachments_of(session)

        async def keep(archive: bytes | None) -> None:
            if archive is not None:
                await self._storage.upload_bytes(key, archive, _ARCHIVE_CONTENT_TYPE)
            elif await self._storage.exists(key):
                await self._storage.delete(key)

        archive = (
            await self._storage.download_bytes(key)
            if await self._storage.exists(key)
            else None
        )
        return docker_workspace(self._image, archive=archive, on_archive=keep)


def _deleted_with_the_attachments_of(session: Session) -> str:
    return f"users/{session.owner_id}/chat/{session.id}/workspace.tgz"
