from typing import Any

import pytest
from harnessed.models import AssistantMessage, UserMessage

from agent.conversation.legacy import import_conversation

_IMAGE_BYTES = "cG5n"
_IMAGE_DIGEST = "8f8cbb7dcf46e0bc7d53265749a6c17d116093a6ba95e442764060c76fd4a86c"
_IMAGE_REF = {"sha256": _IMAGE_DIGEST, "media_type": "image/png", "size_bytes": 3}
_IMAGE_ASSET = {"ref": _IMAGE_REF, "data": _IMAGE_BYTES}


def _user(message_id: str, content: Any) -> dict[str, Any]:
    return {"role": "user", "id": message_id, "origin": "user", "content": content}


def _conversation(version: int = 6) -> dict[str, Any]:
    answer = {"role": "assistant", "id": "m2", "content": "Gefunden."}
    return {
        "version": version,
        "history": [
            {"position": 4, "message": _user("m1", "Suche a-ha"), "turn_id": "t1"},
            {"position": 8, "message": answer, "turn_id": "t1"},
        ],
        "plugin_values": {"prompster.deck.known_tracks": {}},
        "turns": [{"id": "t1", "boundary": 11}],
        "steps": [{"turn_id": "t1", "start": 2, "boundary": 10}],
        "assets": [],
    }


def _snapshot(**changes: Any) -> dict[str, Any]:
    return {
        "version": 3,
        "session_id": "s1",
        "sequence": 12,
        "state": _conversation(),
        "seed": [],
        "assets": [],
        **changes,
    }


def _entry(record: dict[str, Any]) -> dict[str, Any]:
    return {"record": record, "assets": []}


def _texts(state: Any) -> list[str]:
    return [entry.message.text for entry in state.history]


def test_finished_conversation_keeps_its_messages_and_plugin_values() -> None:
    state = import_conversation(_snapshot(), {"journal": []})

    first, second = (entry.message for entry in state.history)
    assert isinstance(first, UserMessage)
    assert isinstance(second, AssistantMessage)
    assert _texts(state) == ["Suche a-ha", "Gefunden."]
    assert "prompster.deck.known_tracks" in state.plugin_values


def test_new_export_names_messages_by_type() -> None:
    state = import_conversation(_snapshot(), {"journal": []})

    message = state.to_dict()["history"][0]["message"]
    assert message["type"] == "user"
    assert "role" not in message


@pytest.mark.parametrize("version", [4, 5, 6])
def test_state_without_a_snapshot_is_read_directly(version: int) -> None:
    state = import_conversation(_conversation(version), None)

    assert _texts(state) == ["Suche a-ha", "Gefunden."]


def test_interrupted_turn_keeps_the_question_and_its_image_once() -> None:
    question = _user(
        "m3",
        [
            {"type": "text", "text": "Und das hier?"},
            {"type": "image_reference", "asset": _IMAGE_REF, "detail": "auto"},
        ],
    )
    call = {"id": "c1", "name": "search_tracks", "arguments": {"query": "a-ha"}}
    pending = {
        "role": "assistant",
        "id": "m4",
        "content": "",
        "tool_calls": [call],
    }
    snapshot = _snapshot(
        seed=[{"type": "inbox.added", "message": question}], assets=[_IMAGE_ASSET]
    )
    journal = [
        _entry({"type": "turn.started", "turn_id": "t2"}),
        _entry({"type": "user.message", "message": question}),
        _entry({"type": "assistant.message", "message": pending}),
    ]

    state = import_conversation(snapshot, {"journal": journal})

    assert _texts(state) == ["Suche a-ha", "Gefunden.", "Und das hier?"]
    assert [asset.ref.sha256 for asset in state.assets] == [_IMAGE_DIGEST]
