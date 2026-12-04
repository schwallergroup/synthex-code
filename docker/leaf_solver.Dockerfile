# leaf_solver: AiZynthFinder from the submodule (leaf_solver/aizynthfinder), with synthex's stock.
#   git submodule update --init
#   docker build -f docker/leaf_solver.Dockerfile -t synthex/leaf_solver .
#   docker run --rm -v "$PWD:/work" -v "$PWD/data:/data:ro" synthex/leaf_solver \
#       --smiles /work/leaves.smi --output /work/leaves.json.gz
# The entry point is aizynthcli with leaf_solver/azf.yml; any of its flags may follow.
FROM python:3.12.7-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends curl libxrender1 libxext6 \
    && rm -rf /var/lib/apt/lists/*

# AiZynthFinder's public USPTO models (zenodo), pinned by checksum.
WORKDIR /opt/azf
RUN curl -sSLf -O https://zenodo.org/record/7797465/files/uspto_model.onnx \
 && curl -sSLf -O https://zenodo.org/record/7341155/files/uspto_unique_templates.csv.gz \
 && curl -sSLf -O https://zenodo.org/record/7797465/files/uspto_ringbreaker_model.onnx \
 && curl -sSLf -O https://zenodo.org/record/7341155/files/uspto_ringbreaker_unique_templates.csv.gz \
 && curl -sSLf -O https://zenodo.org/record/7797465/files/uspto_filter_model.onnx \
 && printf '%s\n' \
    "bd0a3cb74cd7068de474c8fb789a00a66bc42c75636d66510ccac585ebe928f8  uspto_model.onnx" \
    "a4f1945e90cfa195538320833d68aed38f14e2fcc2f8afb5d958bc920edcafbe  uspto_unique_templates.csv.gz" \
    "1bf0690352d9e9212d7dbe8b35649caf74f73ef0b30edefdfdac37fce38085be  uspto_ringbreaker_model.onnx" \
    "5616a056454b10a2f044e69e027422128986856ebd958541a3bf9f837e3a0d14  uspto_ringbreaker_unique_templates.csv.gz" \
    "ad29aa32bdfcbe37065045546493806cf04899c55386c438905d83fb14bb6320  uspto_filter_model.onnx" \
    | sha256sum -c -

# AiZynthFinder's main dependencies at the versions in its own poetry.lock, then the package itself.
RUN pip install --no-cache-dir poetry==2.1.3 poetry-plugin-export==1.9.0
WORKDIR /opt/leaf_solver
COPY leaf_solver/aizynthfinder/pyproject.toml leaf_solver/aizynthfinder/poetry.lock aizynthfinder/
RUN cd aizynthfinder && poetry export --only main --without-hashes -o /tmp/requirements.txt \
 && pip install --no-cache-dir -r /tmp/requirements.txt
COPY leaf_solver leaf_solver
RUN pip install --no-cache-dir --no-deps ./leaf_solver/aizynthfinder ./leaf_solver

ENV USER=synthex HOME=/tmp
WORKDIR /work
ENTRYPOINT ["aizynthcli", "--config", "/opt/leaf_solver/leaf_solver/azf.yml"]
