#!/usr/bin/env bash
# Put SynthAtlas in vendor/ so synthex can print the report.
#
#   scripts/fetch_synthatlas.sh [full commit hash]
#
# The repo is private and uv cannot carry a git source without fetching it on every
# `uv run`, so a pinned commit is cloned here instead, gitignored. It gets a venv of
# its own: SynthAtlas draws with newer RDKit and numpy than synthex pins. Uses your
# own git credentials; nothing is stored here. SYNTHATLAS_REPO fetches from elsewhere,
# e.g. a local checkout.
#
# --image builds the venv in an existing clone and installs Chromium's system
# libraries too; the tree_builder Dockerfile runs it as root.
set -euo pipefail
cd "$(dirname "$0")/.."
dest=vendor/SynthAtlas
deps=(rdkit==2026.3.5 numpy==2.5.2 playwright==1.62.0)

if [ "${1:-}" = "--image" ]; then
  with_deps=--with-deps
else
  with_deps=
  ref=${1:-0d9ad658ebb8a99c97bb81c40b1148cb927cd13d}
  mkdir -p "$dest"
  [ -d "$dest/.git" ] || git -C "$dest" init --quiet
  git -C "$dest" fetch --quiet --depth 1 "${SYNTHATLAS_REPO:-https://github.com/schwallergroup/SynthAtlas}" "$ref"
  git -C "$dest" checkout --quiet --force FETCH_HEAD
  echo "vendor/SynthAtlas at $(git -C "$dest" rev-parse --short HEAD)"
fi

uv venv --quiet --allow-existing --python 3.12 "$dest/.venv"
uv pip install --quiet --python "$dest/.venv/bin/python" "${deps[@]}"
"$dest/.venv/bin/playwright" install $with_deps chromium
[ -n "$with_deps" ] || echo "Rebuild the image to use it: docker compose build tree-builder" >&2
