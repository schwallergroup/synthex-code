"""Build stock.<name>.u64 from a stock CSV's InChI-key column.

    uv run python -m synthex.stock.build data/stocks/eMolecule.csv data/stocks/stock.emolecule.u64
"""
from __future__ import annotations

import csv
import sys
from array import array
from pathlib import Path

import numpy as np

from synthex.stock.stock import key_hash


def build(csv_path: Path, out: Path, column: str = "inchi_key") -> int:
    """Hash every key, sort, drop repeats, write big-endian uint64; the number of keys written."""
    hashes = array("Q")
    with csv_path.open(newline="") as fh:
        reader = csv.reader(fh)
        index = next(reader).index(column)
        for row in reader:
            if row[index]:
                hashes.append(key_hash(row[index]))
    table = np.unique(np.frombuffer(hashes, dtype=np.uint64)).astype(">u8")
    out.parent.mkdir(parents=True, exist_ok=True)
    table.tofile(out)
    return len(table)


if __name__ == "__main__":
    print(build(Path(sys.argv[1]), Path(sys.argv[2])), "keys")
