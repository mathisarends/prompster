from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.features.session.application.access import get_authorized_session
from backend.features.session.application.attachments import (
    ALLOWED_IMAGE_CONTENT_TYPES,
    MAX_IMAGE_ATTACHMENT_SIZE_BYTES,
    MAX_IMAGE_ATTACHMENTS_PER_MESSAGE,
    ImageReference,
    normalize_content_type,
)
from backend.features.session.application.errors import (
    InvalidImageAttachmentError,
    RunInProgressError,
)
from backend.features.session.application.ports import MessageAttachmentStore
from backend.features.session.application.runs import (
    Run,
    RunCommand,
    RunInbox,
    RunKind,
    RunQueue,
)
from backend.features.session.domain import (
    ImageAttachment,
    Session,
    SessionRepository,
    UserMessageAttachment,
    UserMessageAttachmentKind,
)


@dataclass(frozen=True, slots=True)
class MessageAttachment:
    kind: str
    external_id: str
    title: str
    subtitle: str | None = None
    image_url: str | None = None
    spotify_id: str | None = None


class Conversation:
    def __init__(
        self,
        sessions: SessionRepository,
        runs: RunQueue,
        inbox: RunInbox,
        message_attachment_store: MessageAttachmentStore,
    ) -> None:
        self._sessions = sessions
        self._runs = runs
        self._inbox = inbox
        self._message_attachment_store = message_attachment_store

    async def send_message(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        content: str,
        attachments: Sequence[MessageAttachment] = (),
        image_attachments: Sequence[ImageReference] = (),
        model_id: str | None = None,
    ) -> Run:
        session = await self._load_idle_session(session_id=session_id, user_id=user_id)
        referenced_images = await self._promote_image_attachment_references(
            user_id=user_id,
            session_id=session.id,
            image_attachments=image_attachments,
        )
        session.add_user_message(
            content=content,
            attachments=self._to_user_message_attachments(attachments),
            image_attachments=referenced_images,
        )
        return await self._queue(session, kind=RunKind.MESSAGE, model_id=model_id)

    async def submit_onboarding_answer(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        question_id: UUID,
        answer: str | None = None,
        answers: list[str] | None = None,
    ) -> Session:
        session = await get_authorized_session(
            self._sessions, session_id=session_id, user_id=user_id
        )
        session.answer_onboarding_question(
            question_id=question_id,
            answer=answer,
            answers=answers,
        )
        return await self._sessions.save(session=session)

    async def complete_onboarding(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        model_id: str | None = None,
    ) -> Run:
        session = await self._load_idle_session(session_id=session_id, user_id=user_id)
        session.advance_to_building_phase()
        return await self._queue(session, kind=RunKind.ONBOARDING, model_id=model_id)

    async def control_run(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        command: RunCommand,
    ) -> bool:
        run = await self.find_run(session_id=session_id, user_id=user_id)
        if run is None:
            return False
        await self._inbox.send(run.key, command)
        return True

    async def find_run(self, *, session_id: UUID, user_id: UUID) -> Run | None:
        await get_authorized_session(
            self._sessions, session_id=session_id, user_id=user_id
        )
        return await self._runs.find_for_session(session_id)

    async def _load_idle_session(self, *, session_id: UUID, user_id: UUID) -> Session:
        session = await get_authorized_session(
            self._sessions, session_id=session_id, user_id=user_id
        )
        if await self._runs.find_for_session(session_id) is not None:
            raise RunInProgressError(f"Session {session_id} is already running.")
        return session

    async def _queue(
        self, session: Session, *, kind: RunKind, model_id: str | None
    ) -> Run:
        await self._sessions.save(session=session)
        run = Run(id=uuid4(), session_id=session.id, kind=kind, model_id=model_id)
        await self._runs.add(run)
        return run

    def _to_user_message_attachments(
        self,
        attachments: Sequence[MessageAttachment],
    ) -> list[UserMessageAttachment]:
        return [
            UserMessageAttachment(
                kind=UserMessageAttachmentKind(attachment.kind),
                external_id=attachment.external_id,
                title=attachment.title,
                subtitle=attachment.subtitle,
                image_url=attachment.image_url,
                spotify_id=attachment.spotify_id,
            )
            for attachment in attachments
        ]

    async def _promote_image_attachment_references(
        self,
        *,
        user_id: UUID,
        session_id: UUID,
        image_attachments: Sequence[ImageReference],
    ) -> list[ImageAttachment]:
        await self._validate_image_attachment_references(
            user_id=user_id,
            image_attachments=image_attachments,
        )
        created_at = datetime.now(UTC)
        promoted: list[ImageAttachment] = []
        for image in image_attachments:
            storage_key = (
                await self._message_attachment_store.promote_stashed_image_attachment(
                    user_id=user_id,
                    session_id=session_id,
                    stash_storage_key=image.storage_key,
                )
            )
            promoted.append(
                ImageAttachment.restore(
                    id=image.id,
                    created_at=created_at,
                    storage_key=storage_key,
                    content_type=normalize_content_type(image.content_type),
                    file_name=image.file_name,
                    size_bytes=image.size_bytes,
                )
            )
        return promoted

    async def _validate_image_attachment_references(
        self,
        *,
        user_id: UUID,
        image_attachments: Sequence[ImageReference],
    ) -> None:
        if len(image_attachments) > MAX_IMAGE_ATTACHMENTS_PER_MESSAGE:
            raise InvalidImageAttachmentError(
                f"A maximum of {MAX_IMAGE_ATTACHMENTS_PER_MESSAGE} images is "
                "allowed per message."
            )

        seen_ids: set[UUID] = set()
        seen_storage_keys: set[str] = set()
        prefix = f"users/{user_id}/stash/"
        for image in image_attachments:
            if image.id in seen_ids or image.storage_key in seen_storage_keys:
                raise InvalidImageAttachmentError(
                    "Duplicate image attachments are not allowed."
                )
            seen_ids.add(image.id)
            seen_storage_keys.add(image.storage_key)

            content_type = normalize_content_type(image.content_type)
            if content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
                raise InvalidImageAttachmentError(
                    f"Unsupported image content type: {content_type}."
                )
            if image.size_bytes <= 0:
                raise InvalidImageAttachmentError(
                    f"Image '{image.file_name}' is empty."
                )
            if image.size_bytes > MAX_IMAGE_ATTACHMENT_SIZE_BYTES:
                raise InvalidImageAttachmentError(
                    f"Image '{image.file_name}' exceeds the maximum allowed size of "
                    f"{MAX_IMAGE_ATTACHMENT_SIZE_BYTES // (1024 * 1024)} MB."
                )
            if not image.storage_key.startswith(prefix):
                raise InvalidImageAttachmentError(
                    "Image attachment does not belong to this user."
                )
            if f"/{image.id}." not in image.storage_key:
                raise InvalidImageAttachmentError(
                    "Image attachment id does not match its storage key."
                )
            if not await self._message_attachment_store.exists(
                storage_key=image.storage_key,
            ):
                raise InvalidImageAttachmentError("Image attachment was not found.")
