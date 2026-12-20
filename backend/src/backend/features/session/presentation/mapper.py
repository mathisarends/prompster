from collections.abc import Mapping

from backend.features.session.domain import (
    ArtistReference,
    AssistantMessage,
    CompletedCall,
    Entry,
    FailedCall,
    OnboardingQuestion,
    PendingCall,
    PlaylistReference,
    Session,
    ToolCall,
    ToolCallSequence,
    ToolResultItem,
    UserMessage,
)
from backend.features.session.presentation.attachments.mapper import (
    to_image_attachment_urls,
    to_user_message_attachment_response,
)
from backend.features.session.presentation.playlist.mapper import (
    to_playlist_response,
    to_user_curation_event_response,
)
from backend.features.session.presentation.schema import (
    ArtistReferenceResponse,
    AssistantMessageEntryResponse,
    OnboardingQuestionResponse,
    PlaylistReferenceResponse,
    SessionEntryResponse,
    SessionResponse,
    ToolCallResponse,
    ToolCallResultItemResponse,
    ToolCallSequenceEntryResponse,
    ToolCallState,
    ToolFunctionResponse,
    UserMessageEntryResponse,
)


def to_session_response(
    session: Session,
    *,
    image_urls_by_storage_key: Mapping[str, str] | None = None,
) -> SessionResponse:
    entries = [
        to_entry_response(
            entry,
            image_urls_by_storage_key=image_urls_by_storage_key,
        )
        for entry in session.entries
    ]
    playlist_references = [
        _to_playlist_reference_response(reference)
        for reference in session.playlist_references
    ]
    artist_references = [
        _to_artist_reference_response(reference)
        for reference in session.artist_references
    ]
    unconsumed_user_curation_events = [
        to_user_curation_event_response(event)
        for event in session.unconsumed_user_curation_events
    ]
    onboarding_questions = [
        _to_onboarding_question_response(question)
        for question in session.onboarding_questions
    ]
    return SessionResponse(
        id=session.id,
        title=session.title,
        is_starred=session.is_starred,
        phase=session.phase,
        created_at=session.created_at,
        entries=entries,
        playlist=to_playlist_response(session.playlist),
        playlist_references=playlist_references,
        artist_references=artist_references,
        unconsumed_user_curation_events=unconsumed_user_curation_events,
        onboarding_questions=onboarding_questions,
    )


def to_entry_response(
    entry: Entry,
    *,
    image_urls_by_storage_key: Mapping[str, str] | None = None,
) -> SessionEntryResponse:
    match entry:
        case UserMessage():
            attachments = [
                to_user_message_attachment_response(attachment)
                for attachment in entry.attachments
            ]
            user_curation_events = [
                to_user_curation_event_response(event)
                for event in entry.user_curation_events
            ]
            return UserMessageEntryResponse(
                id=entry.id,
                content=entry.content,
                attachments=attachments,
                image_attachments=to_image_attachment_urls(
                    entry.image_attachments,
                    image_urls_by_storage_key=image_urls_by_storage_key,
                ),
                user_curation_events=user_curation_events,
                created_at=entry.created_at,
            )
        case AssistantMessage():
            return AssistantMessageEntryResponse(
                id=entry.id,
                content=entry.content,
                created_at=entry.created_at,
            )
        case ToolCallSequence():
            return to_tool_call_sequence_response(entry)
        case _:
            raise TypeError(f"Unsupported session entry: {type(entry).__name__}")


def to_tool_call_sequence_response(
    sequence: ToolCallSequence,
) -> ToolCallSequenceEntryResponse:
    calls = [_to_tool_call_response(call) for call in sequence.calls]
    return ToolCallSequenceEntryResponse(
        id=sequence.id,
        created_at=sequence.created_at,
        label=sequence.label,
        calls=calls,
    )


def to_tool_call_result_item_response(
    item: ToolResultItem,
) -> ToolCallResultItemResponse:
    return ToolCallResultItemResponse(
        title=item.title,
        cover_url=item.cover_url,
        artist=item.artist,
        track_uri=item.track_uri,
    )


def _to_tool_call_response(call: ToolCall) -> ToolCallResponse:
    result_items: tuple[ToolResultItem, ...] = ()
    match call:
        case CompletedCall():
            state, result, error = ToolCallState.COMPLETED, call.result, None
            result_items = call.items
        case FailedCall():
            state, result, error = ToolCallState.FAILED, None, call.error
        case PendingCall():
            state, result, error = ToolCallState.PENDING, None, None
        case _:
            raise TypeError(f"Unsupported tool call: {type(call).__name__}")
    result_item_responses = [
        to_tool_call_result_item_response(item) for item in result_items
    ]
    return ToolCallResponse(
        id=call.id,
        function=ToolFunctionResponse(
            name=call.function.name,
            arguments=dict(call.function.arguments),
            status_label=call.function.status_label,
            action_type=(
                call.function.action_type.value
                if call.function.action_type is not None
                else None
            ),
        ),
        state=state,
        result=result,
        error=error,
        result_items=result_item_responses,
    )


def _to_playlist_reference_response(
    reference: PlaylistReference,
) -> PlaylistReferenceResponse:
    return PlaylistReferenceResponse(
        id=reference.id,
        spotify_playlist_id=reference.spotify_playlist_id,
        name=reference.name,
        owner=reference.owner,
        cover_url=reference.cover_url,
        total_tracks=reference.total_tracks,
    )


def _to_artist_reference_response(
    reference: ArtistReference,
) -> ArtistReferenceResponse:
    return ArtistReferenceResponse(
        id=reference.id,
        spotify_artist_id=reference.spotify_artist_id,
        name=reference.name,
        image_url=reference.image_url,
        genres=list(reference.genres),
        followers=reference.followers,
        popularity=reference.popularity,
    )


def _to_onboarding_question_response(
    question: OnboardingQuestion,
) -> OnboardingQuestionResponse:
    return OnboardingQuestionResponse(
        id=question.id,
        sequence_number=question.sequence_number,
        question_text=question.question_text,
        hint=question.hint,
        options=list(question.options),
        recommended_option=question.recommended_option,
        selection_mode=question.selection_mode,
        is_last_question=question.is_last_question,
        answers=list(question.answers),
        is_answered=question.is_answered,
    )
