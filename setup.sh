#!/bin/bash
# One-time setup for CareerPilot on your Mac.  Usage:  bash setup.sh
cd "$(dirname "$0")"

echo "== 1/5  Python environment"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate

echo "== 2/5  Installing libraries (first time takes 3-5 minutes)"
pip install -q --upgrade pip
pip install -q -r requirements.txt || { echo "Install failed. Send a screenshot."; exit 1; }

echo "== 3/5  Settings file"
[ -f .env ] || cp .env.example .env
grep -E "^(LLM_PROVIDER|OLLAMA_MODEL)=" .env

echo "== 4/5  AI model (Ollama)"
if grep -q "^LLM_PROVIDER=ollama" .env; then
  if command -v ollama >/dev/null 2>&1; then
    ollama pull "$(grep ^OLLAMA_MODEL= .env | cut -d= -f2)"
  else
    echo "Ollama not found. Install it from https://ollama.com, open it, then run: bash setup.sh"
  fi
fi

echo "== 5/5  Health check"
python check_setup.py

echo "To start the app:  source .venv/bin/activate && python -m streamlit run app.py"
