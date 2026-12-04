"""Re-run a recorded search with the model played back, and write its routes file.

    uv run python scripts/replay_search.py <recording>/routes/<idx> <out_dir>

Runs the synthex search through the real gateway; the model is the recorded
replies (<recording>/gateway/<idx>.json). Fails if any prompt differs from
the recorded one or a recorded reply is left over. Writes
<out_dir>/<idx>/routes.llm_guided.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from llm_gateway.clients.playback import PlaybackClient, Recorded
from llm_gateway.gateway import Gateway

from synthex.graph import Graph
from synthex.handover.routes import gather_routes, write_routes
from synthex.search.orchestrator import Settings, run

def main(run_dir: Path, out_dir: Path) -> Path:
    meta = json.loads((run_dir / "meta.json").read_text())
    tree = json.loads((run_dir / "tree.0.llm_guided.json").read_text())
    calls = json.loads((run_dir.parents[1] / "gateway" / f"{run_dir.name}.json").read_text())
    model = tree["tree"]["children_actions"][0]["metadata"]["llm_model"]
    stock = set(meta["stock_keys"])
    in_stock = lambda m: m.inchi_key in stock  # noqa: E731

    client = PlaybackClient(
        [Recorded(calls["systems"][a["system"]], a["user"], a["text"]) for c in calls["calls"] for a in c["llm_calls"]],
        model,
    )
    graph = Graph.new(meta["target_smiles"], meta["steer_query"], numbering="v1")
    search = run(Gateway(client, sleep=lambda s: None), graph, in_stock, Settings(step_limit=meta["step_limit"], max_proposals=1))
    if client.left():
        raise SystemExit(f"{run_dir.name}: {client.left()} recorded replies not used")

    root_plan = search.plans[0]
    routes = gather_routes(graph, [search.instances], in_stock, meta["max_routes"], meta["tree_path"],
                           root_plan.strategy_overview if root_plan else None)
    out = out_dir / run_dir.name / "routes.llm_guided.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_routes(routes, out)
    print(f"{run_dir.name}: {client.used} model calls, {len(search.instances)} steps -> {out}")
    return out


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
