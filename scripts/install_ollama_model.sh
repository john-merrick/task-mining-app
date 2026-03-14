#!/usr/bin/env bash
set -euo pipefail

MODEL="${1:-llama3.2}"

echo "Task Mining — Ollama Model Setup"
echo "================================"

if ! command -v ollama &>/dev/null; then
    echo "Error: Ollama is not installed."
    echo "Install it from: https://ollama.com/download"
    exit 1
fi

echo "Checking if Ollama is running..."
if ! curl -s http://localhost:11434/api/tags &>/dev/null; then
    echo "Starting Ollama..."
    open -a Ollama 2>/dev/null || ollama serve &
    sleep 3
fi

echo "Pulling model: $MODEL"
ollama pull "$MODEL"

echo ""
echo "Model '$MODEL' is ready."
echo "Task Mining will use this model for generating task descriptions."
