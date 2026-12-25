import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

from agent import InputImage, UserCurationEventType, UserEvent
from backend.features.session.application import MessageAttachmentStore
from backend.features.session.domain import (
    AssistantMessage,
    Session,
    UserCurationEvent,
    UserMessage,
    UserMessageAttachment,
)


@dataclass(frozen=True, slots=True)
class AgentInput:
    text: str
    images: tuple[InputImage, ...] = ()
    curation_events: tuple[UserEvent, ...] = ()
    fallback_transcript: str | None = None


class BuildAgentInput:
    def __init__(self, message_attachment_store: MessageAttachmentStore) -> None:
        self._message_attachment_store = message_attachment_store

    async def __call__(self, *, session: Session) -> AgentInput:
        entries = session.entries
        latest_entry = entries[-1] if entries else None
        if not isinstance(latest_entry, UserMessage):
            return AgentInput(
                text="",
                curation_events=self._curation_events_without_a_message(session),
                fallback_transcript=_transcript(entries),
            )
        images = await self._images(latest_entry)
        return AgentInput(
            text=_text(latest_entry),
            images=images,
            curation_events=(
                *(_user_event(event) for event in latest_entry.user_curation_events),
                *self._curation_events_without_a_message(session),
            ),
            fallback_transcript=_transcript(entries[:-1]),
        )

    async def _images(self, message: UserMessage) -> tuple[InputImage, ...]:
        images = []
        for attachment in message.image_attachments:
            data = await self._message_attachment_store.load_bytes(
                storage_key=attachment.storage_key
            )
            images.append(InputImage(media_type=attachment.content_type, data=data))
        return tuple(images)

    def _curation_events_without_a_message(
        self, session: Session
    ) -> tuple[UserEvent, ...]:
        carried_by_a_message: set[UUID] = set()
        for entry in session.entries:
            if isinstance(entry, UserMessage):
                carried_by_a_message.update(
                    event.id for event in entry.user_curation_events
                )
        return tuple(
            _user_event(event)
            for event in session.unconsumed_user_curation_events
            if event.id not in carried_by_a_message
        )


class _AttachmentReference(TypedDict):
    kind: str
    external_id: str
    title: str
    subtitle: str | None
    image_url: str | None
    spotify_id: str | None


def _text(message: UserMessage) -> str:
    if not message.attachments:
        return message.content
    references = json.dumps(
        {"attachment_references": [_reference(item) for item in message.attachments]},
        ensure_ascii=False,
    )
    if message.content.strip():
        return f"{message.content}\n\n{references}"
    return references


def _reference(attachment: UserMessageAttachment) -> _AttachmentReference:
    return {
        "kind": attachment.kind.value,
        "external_id": attachment.external_id,
        "title": attachment.title,
        "subtitle": attachment.subtitle,
        "image_url": attachment.image_url,
        "spotify_id": attachment.spotify_id,
    }


def _user_event(event: UserCurationEvent) -> UserEvent:
    return UserEvent(
        type=UserCurationEventType(event.event_type.value),
        occurred_at=event.occurred_at,
        track_title=event.track_title,
        track_artist=event.track_artist,
    )


def _transcript(entries: Sequence[object]) -> str | None:
    lines: list[str] = []
    for entry in entries:
        match entry:
            case UserMessage(content=content) if content.strip():
                lines.append(f"User: {content}")
            case AssistantMessage(content=content) if content.strip():
                lines.append(f"Assistant: {content}")
    if not lines:
        return None
    return "\n".join(
        [
            "<earlier_conversation>",
            "The conversation so far, before you kept its full history:",
            *lines,
            "</earlier_conversation>",
        ]
    )
