#!/usr/bin/env bash
# Run a pipeline in containers, as compose.yaml describes, with nothing to export first.
#
#   scripts/compose_run.sh runs/demo/run.yml [snakemake args ...]
#
# Takes the config file from the run.yml, runs as you, sources any keys in
# secrets/*.sh, and logs to /data/$USER/synthex_llm_logs when that exists (else
# ./logs). The run.yml must lie inside the repo (mounted at /work).
set -euo pipefail
cd "$(dirname "$0")/.."
run=$(realpath --relative-to=. "$1"); shift

for keys in secrets/*.sh; do [ -f "$keys" ] && source "$keys"; done
export HOST_UID=$(id -u) HOST_GID=$(id -g)

# Everything in and out of a model goes here, off the repo volume when there is room for it.
if [ -z "${SYNTHEX_LOG_HOST:-}" ]; then
  if [ -d "/data/${USER:-nobody}" ]; then
    SYNTHEX_LOG_HOST="/data/${USER}/synthex_llm_logs"
  else
    SYNTHEX_LOG_HOST="$PWD/logs"
    echo "no /data/${USER:-nobody}: logging to $SYNTHEX_LOG_HOST" >&2
  fi
fi
mkdir -p "$SYNTHEX_LOG_HOST"
export SYNTHEX_LOG_HOST
echo "LLM logs: $SYNTHEX_LOG_HOST" >&2
# The gateway needs a thread per target running at once; run.jobs is read below.
export WORKERS=${WORKERS:-16}
# The tree_builder image reads the run.yml, so the host needs no Python packages.
export CONFIG=$(CONFIG=unused docker compose run --rm --no-deps -T --entrypoint python tree-builder -c "
import os, sys, yaml
run = sys.argv[1]
print(os.path.normpath(os.path.join(os.path.dirname(run), yaml.safe_load(open(run))['run']['config'])))" "$run")

# Build first: a stale image silently runs old code against a new run.yml.
docker compose build --quiet tree-builder llm-gateway
# Start the gateway only if it is not already serving, and never recreate it:
# a recreate would close the sockets of runs already talking to it.
docker compose up -d --no-recreate llm-gateway
# --no-deps for the same reason; the gateway is left up for other runs.
docker compose run --rm --no-deps tree-builder run "$run" "$@"
echo "The gateway is still running; stop it with: docker compose down" >&2
