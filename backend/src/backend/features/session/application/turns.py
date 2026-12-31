from collections.abc import AsyncGenerator, Sequence
from uuid import UUID

from backend.features.session.application.attachments import ImageReference
from backend.features.session.application.conversation import (
    Conversation,
    MessageAttachment,
)
from backend.features.session.application.errors import (
    RunFailedError,
    RunInterruptedError,
)
from backend.features.session.application.runs import (
    RunCommand,
    RunFailure,
    RunFeed,
    RunKey,
    RunQueue,
    RunSignal,
)
from backend.features.session.domain import (
    NoCurrentAssistantMessageError,
    NoPendingToolCallSequenceError,
    PlaylistTrackLimitExceededError,
    PlaylistTrackNotFoundError,
    ToolCallAlreadyResolvedError,
    ToolCallNotFoundError,
)
from backend.shared.scopes import UnitOfWork

_WAIT_FOR_UPDATES_SECONDS = 15.0
_TURN_FAILED = "The turn failed."


class Turns:
    def __init__(
        self,
        conversations: UnitOfWork[Conversation],
        runs: UnitOfWork[RunQueue],
        feed: RunFeed,
        signal: RunSignal,
    ) -> None:
        self._conversations = conversations
        self._runs = runs
        self._feed = feed
        self._signal = signal

    async def send_message(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        content: str,
        attachments: Sequence[MessageAttachment] = (),
        image_attachments: Sequence[ImageReference] = (),
        model_id: str | None = None,
    ) -> AsyncGenerator[str]:
        async with self._conversations.open() as conversation:
            run = await conversation.send_message(
                session_id=session_id,
                user_id=user_id,
                content=content,
                attachments=attachments,
                image_attachments=image_attachments,
                model_id=model_id,
            )
        await self._signal.notify()
        async for update in self._follow(run.key):
            yield update

    async def complete_onboarding(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        model_id: str | None = None,
    ) -> AsyncGenerator[str]:
        async with self._conversations.open() as conversation:
            run = await conversation.complete_onboarding(
                session_id=session_id, user_id=user_id, model_id=model_id
            )
        await self._signal.notify()
        async for update in self._follow(run.key):
            yield update

    async def watch(
        self, *, session_id: UUID, user_id: UUID, run_id: UUID
    ) -> AsyncGenerator[str]:
        async with self._conversations.open() as conversation:
            await conversation.find_run(session_id=session_id, user_id=user_id)
        key = RunKey(session_id=session_id, run_id=run_id)
        async for update in self._follow(key):
            yield update

    async def control(
        self, *, session_id: UUID, user_id: UUID, command: RunCommand
    ) -> bool:
        async with self._conversations.open() as conversation:
            return await conversation.control_run(
                session_id=session_id, user_id=user_id, command=command
            )

    async def _follow(self, key: RunKey) -> AsyncGenerator[str]:
        cursor: str | None = None
        run_is_gone = False
        while True:
            updates = await self._feed.read(
                key, after=cursor, wait_seconds=_WAIT_FOR_UPDATES_SECONDS
            )
            for update in updates:
                cursor = update.cursor
                if update.failure is not None:
                    raise _error_of(update.failure)
                if update.closed:
                    return
                if update.payload is not None:
                    yield update.payload
            if updates:
                continue
            if run_is_gone:
                return
            run_is_gone = not await self._is_queued_or_running(key)

    async def _is_queued_or_running(self, key: RunKey) -> bool:
        async with self._runs.open() as runs:
            run = await runs.find_for_session(key.session_id)
        return run is not None and run.id == key.run_id


def _error_of(
    failure: RunFailure,
) -> (
    NoCurrentAssistantMessageError
    | NoPendingToolCallSequenceError
    | PlaylistTrackLimitExceededError
    | PlaylistTrackNotFoundError
    | RunFailedError
    | RunInterruptedError
    | ToolCallAlreadyResolvedError
    | ToolCallNotFoundError
):
    if failure.error == RunInterruptedError.__name__:
        return RunInterruptedError(failure.message)
    return (
        _transcript_error_of(failure)
        or _playlist_error_of(failure)
        or RunFailedError(_TURN_FAILED)
    )


def _transcript_error_of(
    failure: RunFailure,
) -> (
    NoCurrentAssistantMessageError
    | NoPendingToolCallSequenceError
    | ToolCallAlreadyResolvedError
    | ToolCallNotFoundError
    | None
):
    match failure.error:
        case NoCurrentAssistantMessageError.__name__:
            return NoCurrentAssistantMessageError(failure.message)
        case NoPendingToolCallSequenceError.__name__:
            return NoPendingToolCallSequenceError(failure.message)
        case ToolCallAlreadyResolvedError.__name__:
            return ToolCallAlreadyResolvedError(failure.message)
        case ToolCallNotFoundError.__name__:
            return ToolCallNotFoundError(failure.message)
        case _:
            return None


def _playlist_error_of(
    failure: RunFailure,
) -> PlaylistTrackLimitExceededError | PlaylistTrackNotFoundError | None:
    match failure.error:
        case PlaylistTrackLimitExceededError.__name__:
            return PlaylistTrackLimitExceededError(failure.message)
        case PlaylistTrackNotFoundError.__name__:
            return PlaylistTrackNotFoundError(failure.message)
        case _:
            return None
