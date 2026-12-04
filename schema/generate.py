"""Regenerate the Python code from proto/: run with `uv run python schema/generate.py`.

The generated files are committed, so regenerate them whenever a .proto changes.
"""
from __future__ import annotations

import sys
from pathlib import Path

from grpc_tools import protoc

HERE = Path(__file__).resolve().parent
PROTO = HERE / "proto"
OUT = HERE / "src"


def generate(out: Path = OUT) -> None:
    files = sorted(str(p.relative_to(PROTO)) for p in (PROTO / "synthex_schema").glob("*.proto"))
    include = [f"-I{PROTO}", f"-I{Path(protoc.__file__).parent / '_proto'}"]
    _run([*include, f"--python_out={out}", f"--pyi_out={out}", *files])
    _run([*include, f"--grpc_python_out={out}", "synthex_schema/gateway.proto"])  # the one service


def _run(args: list[str]) -> None:
    if protoc.main(["protoc", *args]) != 0:
        sys.exit("protoc failed")


if __name__ == "__main__":
    generate()
