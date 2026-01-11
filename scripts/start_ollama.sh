#!/bin/bash
# Start Ollama Server (reads port from .env)

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/.."
ENV_FILE="$PROJECT_ROOT/.env"
LOGS_DIR="$PROJECT_ROOT/logs"

# Load port from .env
if [ -f "$ENV_FILE" ]; then
    source <(grep -E '^PORT_OLLAMA' "$ENV_FILE" | sed 's/ *= */=/g')
fi
PORT_OLLAMA=${PORT_OLLAMA:-5222}

if lsof -ti :$PORT_OLLAMA >/dev/null 2>&1; then
    echo "[OK] Ollama already running on port $PORT_OLLAMA"
    exit 0
fi

mkdir -p "$LOGS_DIR"

OLLAMA_HOST="0.0.0.0:$PORT_OLLAMA" ollama serve >> "$LOGS_DIR/ollama.log" 2>&1 &
echo "[OK] Ollama started (http://localhost:$PORT_OLLAMA)"
echo "     Logs: $LOGS_DIR/ollama.log"
