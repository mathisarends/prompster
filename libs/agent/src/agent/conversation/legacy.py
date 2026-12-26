from collections.abc import Iterator, Mapping, Sequence
from itertools import chain
from typing import Any

from harnessed.sessions import SessionState

type _Document = Mapping[str, Any]

_USER_INPUT_RECORDS = frozenset({"inbox.added", "user.message"})


def import_conversation(state: _Document, execution: _Document | None) -> SessionState:
    is_snapshot = "state" in state
    if not is_snapshot:
        return SessionState.from_dict(state)
    journal = execution["journal"] if execution is not None else []
    return _with_unanswered_input(state, journal)


def _with_unanswered_input(
    snapshot: _Document, journal: Sequence[_Document]
) -> SessionState:
    conversation = snapshot["state"]
    records = [*snapshot["seed"], *(entry["record"] for entry in journal)]
    messages = {
        record["message"]["id"]: record["message"]
        for record in records
        if record["type"] in _USER_INPUT_RECORDS
    }
    unanswered = [
        {"position": position, "message": message, "is_input": True}
        for position, message in enumerate(messages.values(), snapshot["sequence"])
    ]
    history = [*conversation["history"], *unanswered]
    stored_images = chain.from_iterable(
        holder["assets"] for holder in (snapshot, *journal, conversation)
    )
    images = {image["ref"]["sha256"]: image for image in stored_images}
    used = set(chain.from_iterable(_images(entry["message"]) for entry in history))
    assets = [images[digest] for digest in sorted(used)]
    return SessionState.from_dict(
        {**conversation, "history": history, "assets": assets}
    )


def _images(message: _Document) -> Iterator[str]:
    if isinstance(message["content"], str):
        return
    for part in message["content"]:
        if part["type"] == "image_reference":
            yield part["asset"]["sha256"]
