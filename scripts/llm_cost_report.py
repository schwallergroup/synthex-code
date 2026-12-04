#!/usr/bin/env python3
"""Price a run from its ``calls.jsonl`` logs.

Token counts on their own are not a decision input; this turns them into USD.

Every gateway call is written to ``calls.jsonl`` by ``synthex/services/record.py``
with the task that made it and, per model call, a ``usage`` block holding the
provider's own counts. The billed quantities are

    input   = (prompt - cached) @ input_rate  +  cached @ cache_read_rate
    output  = (completion + thoughts) @ output_rate     # thinking bills as output

OpenRouter prices each call itself and returns ``costUsd``; those calls are
reported at that price and need no rate card. Anything else is priced from
RATES below, and a model missing from it is counted and reported unpriced
rather than dropped.

Context-cache storage ($/1M tokens/hour) is not modelled: the logs record no
cache lifetime. A run that used context caching is therefore costed at a floor.

Usage:
    uv run python scripts/llm_cost_report.py LOG_DIR
    uv run python scripts/llm_cost_report.py LOG_DIR --tier batch
    uv run python scripts/llm_cost_report.py LOG_DIR --csv cost_by_call.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

# USD per 1M tokens. Source: https://ai.google.dev/gemini-api/docs/pricing,
# retrieved 2026-08-19. Output rates include thinking tokens (stated on the page).
# `band` splits a model priced by prompt size: rates at or below, `_over` above.
RATES: dict[str, dict[str, Any]] = {
    "gemini-3.8-flash": {
        "standard": {"input": 0.75, "output": 3.75, "cache_read": 0.075},
        "batch":    {"input": 0.375, "output": 1.875, "cache_read": 0.0375},
        "priority": {"input": 1.35, "output": 6.75, "cache_read": 0.135},
    },
    "gemini-3.7-flash": {
        "standard": {"input": 0.75, "output": 3.75, "cache_read": 0.075},
        "batch":    {"input": 0.375, "output": 1.875, "cache_read": 0.0375},
        "priority": {"input": 1.35, "output": 6.75, "cache_read": 0.135},
    },
    "gemini-3.5-flash": {
        "standard": {"input": 1.50, "output": 9.00, "cache_read": 0.15},
        "batch":    {"input": 0.75, "output": 4.50, "cache_read": 0.075},
        "priority": {"input": 2.70, "output": 16.20, "cache_read": 0.27},
    },
    "gemini-3.1-pro-preview": {
        "band": 200_000,
        "standard":      {"input": 2.00, "output": 12.00, "cache_read": 0.20},
        "standard_over": {"input": 4.00, "output": 18.00, "cache_read": 0.40},
        "batch":         {"input": 1.00, "output": 6.00, "cache_read": 0.20},
        "batch_over":    {"input": 2.00, "output": 9.00, "cache_read": 0.40},
        "priority":      {"input": 3.60, "output": 21.60, "cache_read": 0.36},
        "priority_over": {"input": 7.20, "output": 32.40, "cache_read": 0.72},
    },
}


def rates_for(model: str, tier: str, prompt: int) -> Optional[dict]:
    entry = RATES.get(model)
    if entry is None:
        return None
    band = entry.get("band")
    return entry.get(f"{tier}_over" if band and prompt > band else tier) or entry.get(tier)


def price(usage: dict, model: str, tier: str) -> tuple[Optional[float], int, int]:
    """(USD or None when unpriceable, billed input tokens, billed output tokens)."""
    prompt, cached = int(usage.get("prompt") or 0), int(usage.get("cached") or 0)
    output = int(usage.get("completion") or 0) + int(usage.get("thoughts") or 0)
    cached = min(cached, prompt)                     # cached is a part of prompt, never more
    fresh = prompt - cached
    if usage.get("costUsd") is not None:             # the provider priced it
        return float(usage["costUsd"]), prompt, output
    rate = rates_for(model, tier, prompt)
    if rate is None:
        return None, prompt, output
    return (fresh * rate["input"] + cached * rate["cache_read"] + output * rate["output"]) / 1e6, prompt, output


def records(log_dir: Path):
    """Every model call under ``log_dir``, with the task and target it belongs to."""
    for path in sorted(log_dir.rglob("calls.jsonl")):
        target = path.parent.name
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            for call in entry.get("calls") or []:
                yield target, entry.get("task") or "?", call


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log_dir", type=Path, help="a run's log directory (holds calls.jsonl files)")
    ap.add_argument("--tier", default="standard", choices=("standard", "batch", "priority"))
    ap.add_argument("--csv", type=Path, help="write one row per model call")
    args = ap.parse_args()

    if not args.log_dir.is_dir():
        return print(f"not a directory: {args.log_dir}", file=sys.stderr) or 2

    by_task: dict[str, list] = defaultdict(lambda: [0, 0.0, 0, 0])      # calls, usd, in, out
    by_target: dict[str, list] = defaultdict(lambda: [0, 0.0, 0, 0])
    by_model: dict[str, list] = defaultdict(lambda: [0, 0.0, 0, 0])
    rows, unpriced, no_usage = [], 0, 0

    for target, task, call in records(args.log_dir):
        model = call.get("model") or "?"
        usage = call.get("usage") or {}
        if not usage.get("total"):
            no_usage += 1
        usd, tin, tout = price(usage, model, args.tier)
        if usd is None:
            unpriced += 1
            usd = 0.0
        for bucket, key in ((by_task, task), (by_target, target), (by_model, model)):
            row = bucket[key]
            row[0] += 1; row[1] += usd; row[2] += tin; row[3] += tout
        rows.append({"target": target, "task": task, "model": model, "usd": round(usd, 6),
                     "prompt": tin, "cached": usage.get("cached") or 0, "output": tout,
                     "elapsed_s": call.get("elapsedS")})

    if not rows:
        return print(f"no calls.jsonl records under {args.log_dir}", file=sys.stderr) or 1

    total = sum(r[1] for r in by_model.values())
    calls = sum(r[0] for r in by_model.values())

    def table(title: str, bucket: dict) -> None:
        print(f"\n{title}")
        print(f"  {'':24} {'calls':>7} {'in':>12} {'out':>12} {'USD':>10}")
        for key, (n, usd, tin, tout) in sorted(bucket.items(), key=lambda kv: -kv[1][1]):
            print(f"  {key[:24]:24} {n:>7} {tin:>12,} {tout:>12,} {usd:>10.3f}")

    table("By model", by_model)
    table("By task", by_task)
    table("By target", by_target)
    print(f"\n{calls} model calls, {total:.2f} USD ({args.tier} tier)")
    if unpriced:
        print(f"  {unpriced} calls from a model with no rate card: counted, not priced", file=sys.stderr)
    if no_usage:
        print(f"  {no_usage} calls carry no usage block (written before token counting, or a provider that reports none)",
              file=sys.stderr)

    if args.csv:
        with args.csv.open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"wrote {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
