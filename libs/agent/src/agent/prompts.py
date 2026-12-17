from functools import cache
from pathlib import Path


@cache
def read_prompt(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()
