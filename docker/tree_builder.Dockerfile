# tree_builder: synthex, its stages and Snakemake.
#   docker build -f docker/tree_builder.Dockerfile -t synthex/tree_builder .
#   docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/work" synthex/tree_builder run run.yml
# Runs, configs and stock tables are mounted at /work; nothing is baked in.
FROM python:3.12.7-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends git libxrender1 libxext6 \
    && rm -rf /var/lib/apt/lists/*

ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /opt/synthex

# Dependencies first, from the lock alone, so a source change does not refetch them.
COPY pyproject.toml uv.lock ./
COPY schema/pyproject.toml schema/
COPY gateway/pyproject.toml gateway/
RUN uv sync --frozen --no-dev --extra pipeline --no-install-workspace

COPY schema schema
COPY gateway gateway
COPY synthex synthex
RUN uv sync --frozen --no-dev --extra pipeline

# SynthAtlas prints the report, when it has been fetched (scripts/fetch_synthatlas.sh).
# It is private and outside the lock, so the build goes on without it and the run then
# writes no report. Its venv is built here, at the path synthex looks in; Chromium goes
# where every user can read it, as the run is not root.
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
COPY vendor vendor
COPY scripts/fetch_synthatlas.sh scripts/
RUN if [ -f vendor/SynthAtlas/site_build/build.py ]; then scripts/fetch_synthatlas.sh --image \
        && rm -rf /var/lib/apt/lists/*; fi

# Run as the host user (--user) so files in /work stay theirs; Snakemake needs a user name and a HOME.
ENV PATH=/opt/venv/bin:$PATH USER=synthex HOME=/tmp
WORKDIR /work
ENTRYPOINT ["synthex"]
