"""The run's report: the PDF SynthAtlas prints, and the files it reads."""
from pathlib import Path
from typing import Optional

from synthex.report.render import write_pdf
from synthex.report.synthatlas import ANALYSIS, METADATA, route_analysis, run_metadata
from synthex.report.synthatlas import write as write_synthatlas

__all__ = ["ANALYSIS", "METADATA", "route_analysis", "run_metadata", "write_pdf", "write_synthatlas", "write"]


def write(run_dir: Path, idx: str, target_smiles: str, steer_query: str, config: Path) -> Optional[Path]:
    """The files SynthAtlas reads, then the report itself; the report's path, or None."""
    write_synthatlas(run_dir, idx, target_smiles, steer_query, config)
    return write_pdf(run_dir, idx)
