"""One function per pipeline stage, each working on files in runs/<idx>/.

Results stay in the run folder, working files go under work/.

search            work/: search_tree.json (after every node), ops_trace.jsonl,
                  routes.llm_guided.json, search.done; strategy_tree.json
import_strategy   plan.iter_0.yaml from the target's strategy file
handover          plan.iter_0.yaml from the search (version 0)
edit              plan.iter_k.yaml, edit_history.json, versions.json
summary           summary.csv, route.best.json, strategy_tree.edited.json, report.pdf,
                  run_metadata.json and route_analysis.edited.json (what the renderers read)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from synthex.edit.editor import TurnEditor
from synthex.edit.loop import run_edit, validate
from synthex.graph import Graph
from synthex.graph.store import graph_from_dict, versions_to_dict
from synthex.handover.routes import gather_routes, write_routes
from synthex.handover.strategy_tree import enriched_route, strategy_tree, write as write_tree
from synthex.handover.version0 import tree_to_op_plan
from synthex.plan.io import load_plan, save_plan
from synthex.plan.render import render_plan
from synthex import report
from synthex.run import paths
from synthex.run.config import Run, Settings
from synthex.run.targets import Target
from synthex.search import orchestrator, tree_file
from synthex.search.trace import to_file
from synthex.services.gateway import Gateway
from synthex.stock.stock import Stock, load as load_stock
from synthex.summary.write import edited_strategy_tree, summarize


@dataclass
class Context:
    run: Run
    settings: Settings
    target: Target
    stock: Stock
    gateway: Gateway

    @property
    def directory(self) -> Path:
        out = self.run.out_dir / self.target.idx
        paths.work(out)  # makes the run folder and its work/ in one go
        return out


def stock_for(settings: Settings, target: Target, base: Path) -> Stock:
    """The configured stocks, as their built tables stock.<name>.u64 beside each CSV.

    ``base`` is the config file's folder: its paths are relative to it, as
    run.yml's are to run.yml, so a run does not depend on where it is started."""
    files = [(base / csv).parent / f"stock.{name}.u64" for name, csv in settings.stocks.items()]
    return load_stock(files, target.smiles, settings.exclude_target_from_stock)


def search(ctx: Context) -> None:
    d, s = ctx.directory, ctx.settings
    in_stock = ctx.stock.molecule_check()
    tree, resume = d / paths.SEARCH_TREE, bool((ctx.run.stage("search") or {}).get("resume"))
    if resume and tree.exists():
        graph, chain = tree_file.load(tree, in_stock)
    else:
        graph, chain = Graph.new(ctx.target.smiles, ctx.target.effective_steer_query, s.map_numbering), None
        (d / paths.OPS_TRACE).unlink(missing_ok=True)
    settings = orchestrator.Settings(elaborate_strategy=s.elaborate_strategy,
                                     step_limit=s.step_limit, ignore_stock=s.ignore_stock, min_expansion_depth=s.min_expansion_depth,
                                     max_attempts=s.max_attempts, fallback_rounds=s.fallback_rounds, prune_cycles=s.prune_cycles,
                                     max_proposals=s.max_proposals)
    chain = orchestrator.run(ctx.gateway, graph, in_stock, settings, search=chain,
                             saved=lambda g, c: tree_file.save(tree, g, c), trace=to_file(d / paths.OPS_TRACE))

    root_plan = chain.plans[0] if chain.plans else None
    routes = gather_routes(graph, [chain.instances], in_stock, s.max_routes, str(tree),
                           root_plan.strategy_overview if root_plan else None)
    write_routes(routes, d / paths.ROUTES)
    write_tree(strategy_tree(graph, [chain.instances], in_stock, _trace(d)), d / paths.STRATEGY_TREE)
    (d / paths.SEARCH_DONE).write_text("")


def handover(ctx: Context) -> None:
    d = ctx.directory
    graph, chain = tree_file.load(d / paths.SEARCH_TREE, ctx.stock.molecule_check())
    route = enriched_route(graph, [chain.instances], ctx.stock.molecule_check(), _trace(d))
    save_plan(tree_to_op_plan(route, match_maps=graph.numbering == "v2"), paths.plan(d, 0))


def import_strategy(ctx: Context) -> None:
    """D8: the target's route must render before it becomes version 0."""
    plan = load_plan(ctx.target.strategy)
    render_plan(plan, ctx.stock.smiles_check())
    save_plan(plan, paths.plan(ctx.directory, 0))


def edit(ctx: Context) -> None:
    d, s = ctx.directory, ctx.settings
    graph = (graph_from_dict(json.loads((d / paths.SEARCH_TREE).read_text())["graph"]) if (d / paths.SEARCH_TREE).exists()
             else Graph.new(ctx.target.smiles, ctx.target.effective_steer_query))
    check = ctx.stock.smiles_check()
    max_iterations = int((ctx.run.stage("edit") or {}).get("max_edit_iterations", 6))
    run_edit(d, graph, load_plan(paths.plan(d, 0)), ctx.gateway, TurnEditor(ctx.gateway, check, s.max_turns), check, max_iterations)
    (d / paths.VERSIONS).write_text(json.dumps(versions_to_dict(graph.versions)))


def summary(ctx: Context) -> None:
    d = ctx.directory
    if not (d / paths.EDIT_HISTORY).exists():
        return
    check = ctx.stock.smiles_check()
    graph = Graph.new(ctx.target.smiles, ctx.target.effective_steer_query)
    summarize(d, check, validate=lambda plan, index: validate(ctx.gateway, graph, plan, check))
    write_tree(edited_strategy_tree(d, check), d / paths.STRATEGY_TREE_EDITED)
    report.write(d, ctx.target.idx, ctx.target.smiles, ctx.target.effective_steer_query, ctx.run.config)


def _trace(d: Path) -> list[dict]:
    trace = d / paths.OPS_TRACE
    return [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []


STAGES = {"search": search, "import_strategy": import_strategy, "handover": handover, "edit": edit, "summary": summary}
