"""The run's PDF, printed by SynthAtlas.

SynthAtlas draws a route as a page of its site: the whole route in one figure,
then one card per step. synthex runs SynthAtlas's own build and print scripts on
one run, in a scratch folder, and keeps only the PDF, so a report looks the same
as the route on the site and no SynthAtlas code is copied here.

SynthAtlas lives in a clone (`scripts/fetch_synthatlas.sh`) with its own venv,
since it draws with newer RDKit and numpy than synthex pins. Without that venv
a run writes no report, silently; if the build or print fails, it writes none
and says why on stderr. Neither stops the run.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

from synthex.report.synthatlas import ANALYSIS, METADATA
from synthex.run import paths

PDF = "report.pdf"
SYNTHATLAS = Path(os.environ.get("SYNTHEX_SYNTHATLAS", Path(__file__).resolve().parents[2] / "vendor" / "SynthAtlas"))
INPUTS = (METADATA, paths.STRATEGY_TREE_EDITED, ANALYSIS)                  # what SynthAtlas reads per route
PAGE = ("index.html", "app.js", "styles.css", "config.js", "data-access.js", "vendor")  # the site, less its data
TIMEOUT = 600  # seconds, per SynthAtlas script


def python(synthatlas: Path) -> Path:
    return synthatlas / ".venv" / "bin" / "python"


def write_pdf(run_dir: Path, idx: str, synthatlas: Path = SYNTHATLAS) -> Optional[Path]:
    """report.pdf for the run; None when SynthAtlas is missing or could not print it."""
    if not python(synthatlas).exists() or not all((run_dir / name).exists() for name in INPUTS):
        return None
    with tempfile.TemporaryDirectory(prefix="synthex-report-") as tmp:
        scratch = Path(tmp)
        route = scratch / "routes" / idx
        route.mkdir(parents=True)
        for name in INPUTS:
            shutil.copy2(run_dir / name, route / name)
        # The build writes a cache beside its script: run a copy, so the clone is only read.
        shutil.copytree(synthatlas / "site_build", scratch / "site_build",
                        ignore=shutil.ignore_patterns("_cache", "__pycache__"))
        for name in PAGE:
            source, target = synthatlas / "site" / name, scratch / "site" / name
            if source.is_dir():
                shutil.copytree(source, target)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)

        env = {**os.environ, "SA_ROUTES": str(scratch / "routes"), "SA_SITE": str(scratch / "site"),
               "SA_EDITED_ONLY": "1", "SA_RMC_WRITE": "0"}
        printed = scratch / "pdf" / f"{idx}.pdf"
        if not (_run(synthatlas, [scratch / "site_build" / "build.py"], env, scratch, idx)
                and _run(synthatlas, [scratch / "site_build" / "export_route_pdfs.py", idx,
                                      "--site", scratch / "site", "--out", scratch / "pdf",
                                      "--channel", "chromium"], env, scratch, idx)):
            return None
        if not printed.exists():
            print(f"[{idx}] report: SynthAtlas printed no PDF", file=sys.stderr)
            return None
        # Copy beside the run first, then rename: a reader never sees half a PDF.
        temporary = run_dir / f"{PDF}.{os.getpid()}"
        shutil.copyfile(printed, temporary)
        os.replace(temporary, run_dir / PDF)
    return run_dir / PDF


def _run(synthatlas: Path, args: list, env: dict, cwd: Path, idx: str) -> bool:
    script = Path(args[0]).name
    try:
        done = subprocess.run([str(python(synthatlas)), *map(str, args)], env=env, cwd=cwd,
                              capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        print(f"[{idx}] report: SynthAtlas {script} took over {TIMEOUT} s; no report", file=sys.stderr)
        return False
    if done.returncode != 0:
        tail = "\n".join((done.stdout + done.stderr).strip().splitlines()[-15:])
        print(f"[{idx}] report: SynthAtlas {script} failed ({done.returncode}); no report\n{tail}",
              file=sys.stderr)
        return False
    return True
