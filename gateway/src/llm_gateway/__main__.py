"""The gateway server: python -m llm_gateway --config config.yml [--address 0.0.0.0:50051] [--prompt-sets DIR ...]"""
from __future__ import annotations

import argparse
from pathlib import Path

from llm_gateway.config import clients, load
from llm_gateway.gateway import Gateway
from llm_gateway.prompt_sets import PromptSets
from llm_gateway.server import serve


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="llm_gateway")
    parser.add_argument("--config", type=Path, required=True, help="the run's config file (model blocks per task)")
    parser.add_argument("--address", default="0.0.0.0:50051")
    parser.add_argument("--prompt-sets", type=Path, action="append", default=[], help="a folder of extra prompt sets")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args(argv)
    server, port = serve(Gateway(clients(load(args.config)), prompt_sets=PromptSets(args.prompt_sets)), args.address, args.workers)
    print(f"llm_gateway serving on port {port}", flush=True)
    server.wait_for_termination()


if __name__ == "__main__":
    main()
