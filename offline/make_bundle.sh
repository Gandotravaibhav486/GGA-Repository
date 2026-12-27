#!/bin/sh
# Pack the code and its Linux packages for a private Kaggle dataset. This is the only step that needs the internet.
# The packages are for Python 3.13, which Kaggle's image uses.
#   offline/make_bundle.sh <folder> [python]
set -e
OUT=$1; PY=${2:-python3}; REPO=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$OUT/wheels"
"$PY" -m pip download -q --no-cache-dir --no-deps --only-binary=:all: --python-version 313 \
  --platform manylinux2014_x86_64 --platform manylinux_2_17_x86_64 --platform manylinux_2_28_x86_64 -d "$OUT/wheels" \
  gymnasium==1.0.0 ale-py==0.10.1 farama-notifications==0.0.6 hydra-core==1.3.2 omegaconf==2.3.0 dill==0.3.9 \
  termcolor==3.4.0 tiktoken==0.14.0 openai==3.76.1 httpx==0.29.0 jiter==0.21.0 sqlalchemy==2.1.10 pygame==2.6.1 \
  colorlog==6.12.0 pytest==9.2.0 iniconfig==2.3.1 pluggy==1.7.0
"$PY" -m pip wheel -q --no-cache-dir --no-deps -w "$OUT/wheels" antlr4-python3-runtime==4.9.3
git -C "$REPO" archive --format=tar -o "$OUT/gga-parliament-code.tar.000" HEAD
cat > "$OUT/dataset-metadata.json" <<J
{"title": "gga-parliament-bundle", "id": "vaibhav486/gga-parliament-bundle", "licenses": [{"name": "other"}]}
J
