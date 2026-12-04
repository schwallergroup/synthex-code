"""`synthex pack`: one archive in place of a finished run's working files.

A run leaves the report, the strategy trees and the summary in its folder, and
everything it needed on the way in ``work/``. Packing tars that folder and
removes it, so a directory of 300 runs holds a handful of files each.

Not part of the pipeline: Snakemake decides what to redo from the files a stage
declared, and several of those live in ``work/``. Pack a run and Snakemake sees
that stage as undone, so `synthex run` would search again. Unpack first (or keep
the archive beside the results and never rerun).
"""
from __future__ import annotations

import shutil
import tarfile
from pathlib import Path
from typing import Optional

from synthex.run import paths


def pack(run_dir: Path, keep: bool = False) -> Optional[Path]:
    """``work/`` into ``work.tar.gz``; None if there is nothing to pack."""
    folder = run_dir / paths.WORK
    if not folder.is_dir():
        return None
    archive = run_dir / paths.ARCHIVE
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(folder, arcname=paths.WORK)
    if not keep:
        shutil.rmtree(folder)
    return archive


def unpack(run_dir: Path) -> Optional[Path]:
    """``work.tar.gz`` back into ``work/``, so the run can be continued or rerun."""
    archive = run_dir / paths.ARCHIVE
    if not archive.exists():
        return None
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(run_dir, filter="data")
    return run_dir / paths.WORK
