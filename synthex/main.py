"""synthex: `synthex run run.yml`, and one command per stage for Snakemake.

    synthex run run.yml                    every stage for every target, through Snakemake
    synthex <stage> run.yml <idx>          one stage for one target (what each Snakemake rule calls)
    synthex generate-strategies run.yml    run.molecules -> the run's targets.csv
    synthex pack run.yml [idx ...]         finished runs' work/ -> work.tar.gz
    synthex unpack run.yml [idx ...]       the reverse, so a run can be continued
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Optional

from synthex import stages, strategies
from synthex.run import paths
from synthex.run.config import Run, Settings, load_run, load_settings, logs_for, prompt_set
from synthex.run.pack import pack, unpack
from synthex.run.targets import find, read_targets, single
from synthex.services.connect import connect
from synthex.services.gateway import Gateway
from synthex.services.status_log import StatusGateway
from synthex.status import Status

SNAKEFILE = Path(__file__).with_name("Snakefile")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="synthex")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run every stage for every target through Snakemake")
    run.add_argument("run_file", type=Path)
    run.add_argument("snakemake_args", nargs=argparse.REMAINDER)
    make = commands.add_parser("generate-strategies", help="run.molecules -> the run's targets.csv")
    make.add_argument("run_file", type=Path)
    for name, helptext in (("pack", "a finished run's work/ -> work.tar.gz"),
                           ("unpack", "work.tar.gz -> work/, so a run can be continued")):
        packer = commands.add_parser(name, help=helptext)
        packer.add_argument("run_file", type=Path)
        packer.add_argument("idx", nargs="*", help="which targets; every one by default")
        packer.add_argument("--keep", action="store_true", help="pack: leave work/ in place as well")
    for name in stages.STAGES:
        stage = commands.add_parser(name.replace("_", "-"), help=f"the {name} stage for one target")
        stage.add_argument("run_file", type=Path)
        stage.add_argument("idx")
    args = parser.parse_args(argv)

    if args.command == "run":
        config = load_run(args.run_file)
        # Snakemake's own arguments (targets, flags) before --config, which takes every value after it.
        # Snakemake locks its working directory, so each run works in its own folder:
        # two different runs never collide, the same run twice still does.
        command = ["snakemake", "--snakefile", str(SNAKEFILE), "--directory", str(args.run_file.resolve().parent),
                   "--cores", str(config.jobs), *args.snakemake_args,
                   "--config", f"run={args.run_file.resolve()}"]
        sys.exit(subprocess.call(command))
    if args.command == "generate-strategies":
        sys.exit(generate_strategies(args.run_file))
    if args.command in ("pack", "unpack"):
        sys.exit(repack(args.command, args.run_file, args.idx, getattr(args, "keep", False)))
    run_stage(args.command.replace("-", "_"), args.run_file, args.idx)


def generate_strategies(run_file: Path) -> int:
    """One gateway call per molecule; writes the targets CSV the rest of the run reads."""
    config = load_run(run_file)
    settings = load_settings(config.config)
    if config.molecules is None:
        raise ValueError(f"{run_file}: generate_strategies needs run.molecules")
    options = config.stage("generate_strategies") or {}
    summary = options.get("stock_summary")
    gateway = _gateway(config, settings, "strategies", config.out_dir / "strategies", run_file.parent)
    molecules = strategies.read_molecules(config.molecules)
    failed: list[str] = []

    rows = strategies.run(
        gateway, molecules, config.targets_file, count=int(options.get("n", 5)),
        stock_summary=(run_file.parent / summary).read_text().strip() if summary else None,
        workers=int(options.get("workers", config.jobs)),
        on_error=lambda molecule, error: failed.append(f"{molecule.name}: {type(error).__name__}: {error}"),
    )
    print(f"{len(rows)} strategies for {len(molecules) - len(failed)}/{len(molecules)} molecules "
          f"-> {config.targets_file}", file=sys.stderr)
    for line in failed:
        print(f"  no strategies for {line}", file=sys.stderr)
    return 1 if not rows else 0


def repack(command: str, run_file: Path, which: list[str], keep: bool = False) -> int:
    """Pack or unpack each named target's work/ (every target in the run by default)."""
    config = load_run(run_file)
    names = which or sorted(p.name for p in config.out_dir.iterdir() if p.is_dir()) if config.out_dir.is_dir() else []
    done = 0
    for name in names:
        made = pack(config.out_dir / name) if command == "pack" else unpack(config.out_dir / name)
        if made is not None:
            done += 1
            print(f"{command}ed {name} -> {made.name}", file=sys.stderr)
    print(f"{command}ed {done}/{len(names)} run(s)", file=sys.stderr)
    return 0


def run_stage(stage: str, run_file: Path, idx: str) -> None:
    config = load_run(run_file)
    settings = load_settings(config.config)
    targets = read_targets(config.targets_file) if config.targets_file else [single(config.target)]
    target = find(targets, idx)
    directory = config.out_dir / target.idx
    paths.work(directory)
    gateway = _gateway(config, settings, target.idx, directory, run_file.parent, target.prompts)
    stock = stages.stock_for(settings, target, config.config.parent)
    stages.STAGES[stage](stages.Context(config, settings, target, stock, gateway))


def _gateway(config: Run, settings: Settings, idx: str, directory: Path, base: Path,
             prompts: Optional[str] = None) -> Gateway:
    """The run's gateway, recording every call and logging what each agent does."""
    logs = logs_for(config, idx)
    gateway = connect(config.services.get("llm_gateway", {}), idx, base,
                      (logs / paths.CALLS,),
                      prompt_set=prompt_set(config, settings, prompts), config=config.config)
    return StatusGateway(gateway, Status(logs, idx), settings.max_attempts, settings.fallback_rounds)


if __name__ == "__main__":
    main()
