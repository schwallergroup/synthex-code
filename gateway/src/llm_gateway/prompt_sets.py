"""Prompt sets: guidance for one kind of chemistry, added to a task's system prompt.

Sets are folders of <task>.md files: the packaged ones (prompts/sets/) and any
extra folders given, which win on a name clash. "base" (or no set) adds nothing,
so the prompts stay the original's byte for byte.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

PACKAGED = Path(__file__).parent / "prompts" / "sets"
BASE = "base"


class UnknownPromptSet(ValueError):
    pass


class PromptSets:
    def __init__(self, extra: Iterable[Path] = ()) -> None:
        self.dirs = [*map(Path, extra), PACKAGED]

    def guidance(self, name: str, task: str) -> Optional[str]:
        if not name or name == BASE:
            return None
        folder = next((d / name for d in self.dirs if (d / name).is_dir()), None)
        if folder is None:
            raise UnknownPromptSet(f"no prompt set {name!r} in {[str(d) for d in self.dirs]}")
        file = folder / f"{task}.md"
        return file.read_text(encoding="utf-8").strip() if file.exists() else None


def with_guidance(system: str, guidance: Optional[str]) -> str:
    if not guidance:
        return system
    return f"{system}\n\n{guidance}" if system else guidance
