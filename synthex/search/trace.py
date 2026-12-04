"""ops_trace.jsonl: one line per codegen attempt, as the original writes it (_write_ops_trace).

Keys and their order follow the original per outcome; strategy_tree.json is
enriched from the accepted lines.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Optional

Trace = Callable[[dict[str, Any]], None]


def to_file(path: Path) -> Trace:
    def write(entry: dict[str, Any]) -> None:
        with path.open("a") as fh:
            fh.write(json.dumps(entry) + "\n")
    return write


def entry(product: str, strategy: str, attempt: int, outcome: str, *, error: Optional[str] = None,
          analysis: Any = None, ops: Any = None, exec_error: Optional[str] = None, reactants: Optional[str] = None,
          conditions: Optional[str] = None, verdict: Optional[bool] = None, reason: Any = None,
          critique: Any = None) -> dict[str, Any]:
    line: dict[str, Any] = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "mol_smiles": product,
        "strategy": strategy,
        "attempt": attempt,
        "outcome": outcome,
    }
    if outcome in ("parse_error", "api_error"):
        line.update(error=error, ops=None)
        if outcome == "parse_error":
            line["ops_analysis"] = None
    else:
        line.update(ops_analysis=analysis, ops=ops)
    line.update(exec_error=exec_error, reactants=reactants, reaction_conditions=conditions,
                verdict=verdict, reason=reason, critique=critique)
    return line
