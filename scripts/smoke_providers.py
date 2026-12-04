"""One live round per provider: a plain call, then an editor tool turn and its reply.

Costs a few cents. Keys from the environment, e.g. from the ignored secrets/ folder:

    (source secrets/gemini.sh; source secrets/api_keys.sh; source secrets/open_router.sh;
     uv run python scripts/smoke_providers.py [backend ...])
"""
from __future__ import annotations

import sys

from llm_gateway.client import ModelTurn, ToolResults, UserText
from llm_gateway.config import make_client
from llm_gateway.tasks.editor import TOOLS

MODELS = {
    "googlegenai": {"model": "gemini-3.8-flash", "temperature": 0.3},
    "anthropic": {"model": "claude-haiku-5-5", "temperature": 0.3},
    "openai": {"model": "gpt-5-mini"},
    "openrouter": {"model": "google/gemini-3-flash-preview"},
}
SYSTEM = "You are testing a tool loop. Follow the user's instruction exactly."


def smoke(backend: str) -> None:
    client = make_client({"backend": backend, "thinking_level": "low", **MODELS[backend]}, {})
    reply = client.generate("", "Reply with exactly the word: ok")
    print(f"{backend}: generate -> {reply.text.strip()!r} (thoughts: {len(reply.thoughts)} chars)")

    first = client.turn(SYSTEM, [UserText("Call read_plan, with no arguments, once.")], TOOLS)
    assert first.calls and first.calls[0][0] == "read_plan", first
    conversation = [UserText("Call read_plan, with no arguments, once."), ModelTurn(first.content),
                    ToolResults(((first.calls[0][0], {"result": "target: CCO\nsteps: []"}),)),
                    UserText("Now call submit with edit_log set to the target SMILES you just read.")]
    second = client.turn(SYSTEM, conversation, TOOLS)
    print(f"{backend}: turn 1 -> {first.calls}; turn 2 -> {second.calls}")
    assert second.calls and second.calls[0] == ("submit", {"edit_log": "CCO"}), second


if __name__ == "__main__":
    failed = []
    for backend in sys.argv[1:] or list(MODELS):
        try:
            smoke(backend)
        except Exception as exc:
            failed.append(backend)
            print(f"{backend}: FAILED {type(exc).__name__}: {str(exc)[:400]}")
    sys.exit(1 if failed else 0)
