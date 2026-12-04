# synthex

Strategy-first retrosynthesis planning. A model writes a strategy for a target,
a search follows it one step at a time, and an edit pass repairs the route it
produced. This is the release that reproduces the paper.

## Install

```bash
git clone --recurse-submodules <this repo>
cd synthex
uv sync                          # synthex, the schema and the gateway
```

Python 3.10 to 3.12. The leaf solver (AiZynthFinder) comes in as a submodule and
runs in its own container; `docker/` builds all three images.

## Stock

The search needs a stock file. Build one from any CSV with an `inchi_key`
column:

```bash
uv run python -m synthex.stock.build data/stocks/eMolecule.csv data/stocks/stock.emolecule.u64
```

## A run

A run is three files in a folder — `runs/` is gitignored, so put it there:

`runs/demo/molecules.csv` — the targets, one per row:

```csv
idx,smiles
aspirin,CC(=O)Oc1ccccc1C(=O)O
```

`runs/demo/run.yml` — what to run:

```yaml
run:
  name: demo
  out_dir: out
  config: config.yml
  molecules: molecules.csv
  jobs: 4
stages:
  - generate_strategies: {n: 3}
  - search
  - edit
  - summary
services:
  llm_gateway: {transport: grpc, address: "llm-gateway:50051"}
```

`runs/demo/config.yml` — how to run it. Every agent gets its own model block:

```yaml
search:
  algorithm_config:
    W: 1                        # the search is one chain
    min_expansion_depth: 3
    prune_cycles_in_search: true
  llm_guidance:
    step_limit: 20
    next_step_generator: {model: "gemini-3.1-pro-preview", temperature: 0.3, thinking_level: "high"}

strategy_generator: {model: "gemini-3.1-pro-preview", temperature: 0.7, thinking_level: "high"}
route_validator:    {model: "gemini-3.1-pro-preview", temperature: 0.1, thinking_level: "medium"}
route_editor:       {model: "gemini-3.1-pro-preview", temperature: 0.3, thinking_level: "high", max_turns: 120}

expansion:
  llm_code_fallback:
    model: "gemini-3.1-pro-preview"
    temperature: 0.3
    thinking_level: "high"
    max_attempts: 3
    skip_strategy_generation: true
  llm_guided:
    cutoff_number: 20
    ignore_stock: true

stock:
  emolecule: ../../data/stocks/eMolecule.csv

post_processing:
  max_routes: 30
```

The strategy generator runs hotter than the other agents on purpose: the
strategies it writes have to differ from each other.

`skip_strategy_generation` decides what the first round of a search proposes
from. Set, as above, the planner's hint goes to the proposal step as written,
and the search leans on the next-step generator's judgement. Left out, the hint
is elaborated into a prose description of the precursor first, which is what the
original does; that costs one more model call per expansion.

## Run it

```bash
# keys: export GEMINI_API_KEY=... (and any others the config's backends need)
scripts/fetch_synthatlas.sh          # optional, private: PDF reports
scripts/compose_run.sh runs/demo/run.yml
docker compose down                  # stop the gateway
```

`compose_run.sh` starts the gateway, runs the pipeline in containers as you, and
takes the config file from the run.yml. To drive it yourself, `compose.yaml`
lists the commands.

## What comes out

One folder per target under `out_dir`. The folder itself holds the results —
`summary.csv`, `route.best.json`, `strategy_tree.edited.json` and the PDF report
when SynthAtlas is installed. Everything the pipeline needed while it worked
sits in `work/`, so a run of 300 targets stays browsable, and `synthex pack`
rolls one target's `work/` into a single archive.

## Reproducing the paper

`paper_replication: true` at the top of the config file reproduces the paper's
runs where synthex has since changed: it numbers atom maps as the original did,
keeps the original prompts, ends a search on a refused child rather than asking
again, and leaves the planner's thinking to the gateway. It refuses any config
that contradicts it.

## Licence

MIT, see `LICENSE`.
