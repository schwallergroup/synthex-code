"""A model that answers with recorded replies, in order, checking each prompt.

For re-running a recorded run without a provider (peer review, tests). Each call
must send the prompt that was recorded for it; lines starting with one of
``ignore_prefixes`` are left out of the comparison (the random SMILES, which are
random by design).
"""
from __future__ import annotations

from dataclasses import dataclass


class PlaybackMismatch(AssertionError):
    pass


@dataclass
class Recorded:
    system: str
    user: str
    text: str


class PlaybackClient:
    def __init__(self, recorded: list[Recorded], model: str, ignore_prefixes: tuple[str, ...] = ("Random #",)) -> None:
        self.recorded = list(recorded)
        self.model = model
        self.ignore_prefixes = ignore_prefixes
        self.used = 0

    def generate(self, system: str, user: str) -> str:
        if self.used == len(self.recorded):
            raise PlaybackMismatch(f"call {self.used + 1}: no recorded reply left")
        call = self.recorded[self.used]
        if system != call.system or self._compared(user) != self._compared(call.user):
            raise PlaybackMismatch(f"call {self.used + 1}: prompt differs from the recorded one")
        self.used += 1
        return call.text

    def left(self) -> int:
        return len(self.recorded) - self.used

    def _compared(self, prompt: str) -> str:
        return "\n".join(line for line in prompt.splitlines() if not line.startswith(self.ignore_prefixes))
