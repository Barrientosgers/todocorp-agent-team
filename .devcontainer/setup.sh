#!/bin/sh
# Runs once when a codespace is created. Versions match the ones used in development.
# Models are not downloaded here: see docs/CODESPACES.md.
set -eu

pip install --user uv==0.13.13
export PATH="$HOME/.local/bin:$PATH"

sudo apt-get update
sudo apt-get install -y zstd # the Ollama installer needs it
curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION=0.40.25 sh

make setup
make sandbox-image
