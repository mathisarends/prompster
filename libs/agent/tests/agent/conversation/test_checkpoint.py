import pytest
from harnessed.errors import SessionFormatError
from harnessed.events import Model
from harnessed.sessions import SessionRecovery

from agent import AgentCheckpoint

_SPLIT_CONVERSATION_STATE = {
    "version": 4,
    "history": [],
    "plugin_values": {},
    "turns": [],
    "steps": [],
    "turns_since_compaction": 0,
    "compacted_through": 0,
    "preserved_turns": [],
    "observation_limit": None,
    "assets": [],
    "files": [],
    "children": [],
    "parent": None,
}
_SPLIT_OPEN_TURN = {
    "version": 6,
    "session_id": "s1",
    "state_sequence": 0,
    "state_sha256": "7a3a0b03b2f69117fcb8705df8558a90fbd36026f521ea29f61483f1c9513980",
    "offset": 1,
    "control": {"type": "session.control.changed", "state": "active"},
    "seed": [],
    "assets": [],
    "files": [],
    "events": [
        {"type": "turn.started", "turn_id": "turn"},
        {"type": "step.started", "turn_id": "turn", "step": 1},
        {
            "type": "checkpoint.request",
            "event": {
                "type": "model.requested",
                "request_id": "request",
                "model": {"name": "scripted"},
                "request": {"messages": []},
            },
            "messages": [{"role": "user", "id": "m1", "content": "Find a-ha"}],
        },
    ],
}


def test_split_checkpoint_preserves_an_interrupted_model_request() -> None:
    recovery = AgentCheckpoint(_SPLIT_CONVERSATION_STATE, _SPLIT_OPEN_TURN).restore()

    assert isinstance(recovery, SessionRecovery)
    assert recovery.session_id == "s1"
    assert [entry.sequence for entry in recovery.journal] == [1, 2, 3]
    request = recovery.events[-1]
    assert isinstance(request, Model.RequestedEvent)
    assert request.request.messages[0].text == "Find a-ha"


def test_split_checkpoint_rejects_the_open_turn_of_another_conversation() -> None:
    with pytest.raises(SessionFormatError, match="another conversation"):
        AgentCheckpoint(
            {**_SPLIT_CONVERSATION_STATE, "plugin_values": {"other": 1}},
            _SPLIT_OPEN_TURN,
        ).restore()
