"""run.yml (what to run) and today's config file (how to run it).

Logs go to ``run.log_dir``, else ``$SYNTHEX_LOG_DIR``, else ``<out_dir>/logs``;
each strategy gets ``<log_dir>/<run name>/<idx>/``, so runs never share a file.

``paper_replication: true`` (top level of the config file) reproduces the
the recorded runs: map numbering v1 and no prompt set here, the
planner's thinking in the gateway.

The config file keeps the original's format; only the keys synthex uses are read,
with the original's defaults. ${VAR} is expanded from the environment, and an
unset one is an error, as today.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml

STAGES = ("generate_strategies", "search", "complete_leaves", "edit", "summary")


@dataclass(frozen=True)
class Settings:
    step_limit: int = 25
    min_expansion_depth: int = 0
    prune_cycles: bool = True
    ignore_stock: bool = False
    exclude_target_from_stock: bool = True
    max_attempts: int = 3
    fallback_rounds: int = 3
    max_routes: int = 25
    max_turns: int = 60
    max_proposals: int = 3  # disconnections asked for at one node before giving up
    elaborate_strategy: bool = False  # round 0 elaborates the planner's hint; off = skip_strategy_generation
    map_numbering: str = "v2"  # v1: the original's, for paper replication
    paper_replication: bool = False  # behave as the original where synthex fixes it (map numbering, planner thinking)
    stocks: dict[str, Path] = field(default_factory=dict)  # name -> stock CSV, as configured


@dataclass(frozen=True)
class Run:
    name: str
    out_dir: Path
    config: Path
    targets: Optional[Path] = None
    target: Optional[str] = None
    molecules: Optional[Path] = None  # generate_strategies turns this into targets.csv
    jobs: int = 1
    log_dir: Path = Path("logs")  # full LLM I/O and the status log
    prompts: str = "base"  # the prompt set every target uses unless its row names one
    stages: tuple[tuple[str, dict[str, Any]], ...] = ()
    services: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def targets_file(self) -> Optional[Path]:
        """The targets CSV: the configured one, or the one generate_strategies writes."""
        return self.targets if self.targets else (self.out_dir / "targets.csv" if self.molecules else None)

    def stage(self, name: str) -> Optional[dict[str, Any]]:
        return next((options for stage, options in self.stages if stage == name), None)


def load_run(path: Path) -> Run:
    data = yaml.safe_load(_expand(path.read_text()))
    run, base = data["run"], path.parent
    given = [key for key in ("targets", "target", "molecules") if run.get(key)]
    if len(given) != 1:
        raise ValueError(f"run.yml: give exactly one of run.targets, run.target and run.molecules (got {given})")
    stages = tuple(_stage(entry) for entry in data.get("stages") or [])
    _check_order([name for name, _ in stages], molecules=bool(run.get("molecules")))
    return Run(
        name=run["name"],
        out_dir=base / run["out_dir"],
        config=base / run["config"],
        targets=base / run["targets"] if run.get("targets") else None,
        target=run.get("target"),
        molecules=base / run["molecules"] if run.get("molecules") else None,
        jobs=int(run.get("jobs", 1)),
        log_dir=_log_dir(run.get("log_dir") or os.environ.get("SYNTHEX_LOG_DIR"), base, run["out_dir"]),
        prompts=str(run.get("prompts") or "base"),
        stages=stages,
        services=data.get("services") or {},
    )


def load_settings(path: Path) -> Settings:
    data = yaml.safe_load(_expand(path.read_text())) or {}
    search = data.get("search") or {}
    algorithm = search.get("algorithm_config") or {}
    guidance = search.get("llm_guidance") or {}
    expansion = data.get("expansion") or {}
    guided, codegen = expansion.get("llm_guided") or {}, expansion.get("llm_code_fallback") or {}
    if int(algorithm.get("W", 1)) != 1:
        raise ValueError(f"{path}: the search is one chain; W must be 1")
    replication = bool(data.get("paper_replication", False))
    numbering = str(search.get("map_numbering", "v1" if replication else "v2"))
    if replication and numbering != "v1":
        raise ValueError(f"{path}: paper_replication numbers maps as the original did (map_numbering v1)")
    editor = data.get("route_editor") or {}
    return Settings(
        step_limit=int(guidance.get("step_limit", 25)),
        min_expansion_depth=int(algorithm.get("min_expansion_depth", 0)),
        prune_cycles=bool(algorithm.get("prune_cycles_in_search", True)),
        ignore_stock=bool(guided.get("ignore_stock", False)),
        exclude_target_from_stock=bool(search.get("exclude_target_from_stock", True)),
        max_attempts=int(codegen.get("max_attempts", 3)),
        fallback_rounds=_fallback_rounds(codegen, replication),
        max_routes=int((data.get("post_processing") or {}).get("max_routes", 25)),
        max_turns=int(editor.get("max_turns", 60)),
        map_numbering=numbering,
        paper_replication=replication,
        # The original elaborates unless the config opts out, so absence means on.
        elaborate_strategy=not bool(codegen.get("skip_strategy_generation", False)),
        # The original ended the search on a refused child; it never asked again.
        max_proposals=1 if replication else int(guidance.get("max_proposals", 3)),
        stocks={name: Path(p) for name, p in (data.get("stock") or {}).items()},
    )


def _fallback_rounds(codegen: dict[str, Any], replication: bool) -> int:
    """How many strategies codegen rewrites for itself before the node gives up.

    Replication keeps the original's rounds (3): a failed strategy was reworded there,
    because there was nowhere else to go. Otherwise none by default — a strategy that
    codegen cannot instantiate goes back to the planner with the reasons, which can
    change the molecule, not just the wording. `fallback_reactions` still turns the
    old loop back on for a run that wants it.
    """
    asked = codegen.get("fallback_reactions")
    if asked is not None:
        return int(asked)
    return 3 if replication else 0


def _log_dir(configured: Optional[str], base: Path, out_dir: str) -> Path:
    """An absolute path as given; a relative one from run.yml's folder, as its other paths are."""
    if not configured:
        return base / out_dir / "logs"
    path = Path(configured)
    return path if path.is_absolute() else base / path


def logs_for(run: Run, idx: str) -> Path:
    return run.log_dir / run.name / idx


def prompt_set(run: Run, settings: Settings, target_prompts: Optional[str]) -> str:
    """The target's prompt set, else the run's. Paper replication keeps the original's prompts."""
    name = target_prompts or run.prompts
    if settings.paper_replication and name != "base":
        raise ValueError(f"paper_replication uses the original's prompts; prompt set {name!r} is not allowed")
    return name


def _expand(text: str) -> str:
    for item in re.findall(r"\$\{.+?\}", text):
        name = item[2:-1]
        if name not in os.environ:
            raise ValueError(f"'{name}' not in environment variables")
        text = text.replace(item, os.environ[name])
    return text


def _stage(entry: Any) -> tuple[str, dict[str, Any]]:
    name, options = (entry, {}) if isinstance(entry, str) else next(iter(entry.items()))
    if name not in STAGES:
        raise ValueError(f"run.yml: unknown stage {name!r}")
    return name, dict(options or {})


def _check_order(names: list[str], molecules: bool = False) -> None:
    """Strategies then search (import_strategy stands in for it per target); summary after edit."""
    if molecules != ("generate_strategies" in names):
        raise ValueError("run.yml: run.molecules and the generate_strategies stage go together")
    rest = names[1:] if names[:1] == ["generate_strategies"] else names
    if "generate_strategies" in rest:
        raise ValueError("run.yml: generate_strategies makes the targets, so it must come first")
    if not rest or rest[0] != "search":
        raise ValueError("run.yml: the first stage must be search")
    if "summary" in names and ("edit" not in names or names.index("edit") > names.index("summary")):
        raise ValueError("run.yml: summary ranks edit versions, so edit must come before it")
    if "complete_leaves" in names:
        raise ValueError("run.yml: complete_leaves is not built yet")
