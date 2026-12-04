# llm_gateway: prompts, parsing and the model clients, served over gRPC. No RDKit.
#   docker build -f docker/llm_gateway.Dockerfile -t synthex/llm_gateway .
#   docker run --rm -p 50051:50051 -e GEMINI_API_KEY -v "$PWD:/work:ro" synthex/llm_gateway --config /work/config.yml
# Keys come from the environment; extra prompt sets with --prompt-sets /work/<dir>.
FROM python:3.12.7-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /opt/synthex

COPY pyproject.toml uv.lock ./
COPY schema/pyproject.toml schema/
COPY gateway/pyproject.toml gateway/
RUN uv sync --frozen --no-dev --package llm-gateway --extra all --no-install-workspace

COPY schema schema
COPY gateway gateway
RUN uv sync --frozen --no-dev --package llm-gateway --extra all

ENV PATH=/opt/venv/bin:$PATH
EXPOSE 50051
ENTRYPOINT ["python", "-m", "llm_gateway"]
