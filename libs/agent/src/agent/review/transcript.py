from collections.abc import Iterable

from harnessed.models import AssistantMessage, Message, UserMessage


def conversation_transcript(
    messages: Iterable[Message],
    *,
    max_chars: int = 16000,
) -> str:
    lines: list[str] = []
    for message in messages:
        text = message.text.strip()
        if not text:
            continue
        match message:
            case UserMessage():
                lines.append(f"User: {text}")
            case AssistantMessage():
                lines.append(f"Assistant: {text}")
    transcript = "\n".join(lines)
    if len(transcript) > max_chars:
        most_recent = transcript[-max_chars:]
        return f"…\n{most_recent}"
    return transcript
