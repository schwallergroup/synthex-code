"""Status log: which agent is doing what, one line per exchange with llm_gateway.

Per strategy, under the log directory:

    status.log    one human line per event, for a person or a Slack bot to read
    status.jsonl  the same events with their fields, for a bot to filter or format
    calls.jsonl   every model call in full: prompts and raw replies

Lines also go to stderr, so `docker logs` and the Snakemake log show progress.
Writing is append-only and flushed per line: a killed run keeps what it logged.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Optional, TextIO


def short(text: Optional[str], limit: int = 90) -> str:
    """One line, cut at a word boundary: prose prompts run to paragraphs."""
    line = " ".join((text or "").split())
    if len(line) <= limit:
        return line
    return line[:line.rfind(" ", 0, limit) if " " in line[:limit] else limit].rstrip(" ,.;:") + "..."


class Status:
    def __init__(self, directory: Path, idx: str, echo: Optional[TextIO] = sys.stderr) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.idx = idx
        self.text = directory / "status.log"
        self.json = directory / "status.jsonl"
        self.echo = echo

    def event(self, agent: str, message: str, **fields: Any) -> None:
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        line = f"{now} [{self.idx}] {agent}: {message}"
        record = {"time": now, "idx": self.idx, "agent": agent, "message": message, **fields}
        for path, written in ((self.text, line), (self.json, json.dumps(record))):
            with path.open("a") as fh:
                fh.write(written + "\n")
        if self.echo is not None:
            print(line, file=self.echo, flush=True)


class NoStatus:
    """Logs nothing: the default where no log directory is configured, and in tests."""

    def event(self, agent: str, message: str, **fields: Any) -> None:
        return None
