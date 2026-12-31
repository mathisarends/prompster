from uuid import UUID

from backend.features.session.domain import (
    DECIDE_FOR_ME_OPTION,
    ImageAttachment,
    PendingCall,
    Session,
    ToolCallSequence,
    ToolFunction,
)
from backend.features.session.presentation.mappers.session import (
    to_session_response,
    to_tool_call_sequence_response,
)


def test_to_session_response_maps_references() -> None:
    owner_id = UUID(int=1)
    session = Session.create(title="Roadtrip", owner_id=owner_id)
    playlist_reference = session.add_playlist_reference(
        spotify_playlist_id="37i9dQZF1DX4dyzvuaRJ0n",
        name="Lo-Fi Beats",
        owner="Spotify",
        cover_url="https://example.com/playlist.jpg",
        total_tracks=100,
    )
    artist_reference = session.add_artist_reference(
        spotify_artist_id="1dfeR4HaWDbWqFHLkxsg1d",
        name="Queen",
        image_url="https://example.com/queen.jpg",
        genres=("rock", "glam rock"),
        followers=50_000_000,
        popularity=81,
    )

    response = to_session_response(session)

    assert len(response.playlist_references) == 1
    assert response.playlist_references[0].id == playlist_reference.id
    assert response.playlist_references[0].spotify_playlist_id == (
        "37i9dQZF1DX4dyzvuaRJ0n"
    )
    assert response.playlist_references[0].total_tracks == 100
    assert len(response.artist_references) == 1
    assert response.artist_references[0].id == artist_reference.id
    assert response.artist_references[0].genres == ["rock", "glam rock"]


def test_to_session_response_maps_image_attachments_with_signed_urls() -> None:
    owner_id = UUID(int=2)
    session = Session.create(title="Roadtrip", owner_id=owner_id)
    message = session.add_user_message("check this")
    message.image_attachments = (
        ImageAttachment.create(
            storage_key="sessions/a/messages/b/attachments/c.png",
            content_type="image/png",
            file_name="screen.png",
            size_bytes=128,
        ),
    )

    response = to_session_response(
        session,
        image_urls_by_storage_key={
            "sessions/a/messages/b/attachments/c.png": "https://signed.example/c.png"
        },
    )

    first_entry = response.entries[0]
    assert first_entry.kind == "user_message"
    assert first_entry.image_attachments == ["https://signed.example/c.png"]


def test_to_session_response_maps_all_onboarding_questions_with_answers() -> None:
    session = Session.create(title="Roadtrip", owner_id=UUID(int=3))
    answered_question = session.add_onboarding_question(
        question_text="Who is joining?",
        options=("Friends", "Family"),
    )
    open_question = session.add_onboarding_question(
        question_text="Which mood?",
        hint="A focused mood makes the deck easier to tune.",
        options=("Relaxed", "Energetic"),
        is_last_question=True,
    )
    session.answer_onboarding_question(
        question_id=answered_question.id,
        answer="Friends",
    )

    response = to_session_response(session)

    assert len(response.onboarding_questions) == 2

    answered = response.onboarding_questions[0]
    assert answered.id == answered_question.id
    assert answered.sequence_number == 1
    assert answered.is_answered is True
    assert answered.answers == ["Friends"]

    still_open = response.onboarding_questions[1]
    assert still_open.id == open_question.id
    assert still_open.sequence_number == 2
    assert still_open.question_text == "Which mood?"
    assert still_open.hint == "A focused mood makes the deck easier to tune."
    assert still_open.options == [
        "Relaxed",
        "Energetic",
        DECIDE_FOR_ME_OPTION,
    ]
    assert still_open.is_last_question is True
    assert still_open.is_answered is False
    assert still_open.answers == []


def test_tool_arguments_keep_nested_json_values_in_the_response() -> None:
    function = ToolFunction(
        name="search_tracks",
        arguments={"query": "abba", "filters": {"years": [1975, None], "live": False}},
    )
    sequence = ToolCallSequence.create(
        calls=[PendingCall(id="call-1", function=function)]
    )

    payload = to_tool_call_sequence_response(sequence).model_dump(mode="json")

    assert payload["calls"][0]["function"]["arguments"] == {
        "query": "abba",
        "filters": {"years": [1975, None], "live": False},
    }
