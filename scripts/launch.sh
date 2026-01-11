#!/bin/bash
# ContentOS Launcher
# Reads port configuration from .env file

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/.."
LOGS_DIR="$PROJECT_ROOT/logs"
ENV_FILE="$PROJECT_ROOT/.env"

# Load ports from .env
if [ -f "$ENV_FILE" ]; then
    source <(grep -E '^PORT_' "$ENV_FILE" | sed 's/ *= */=/g')
else
    echo "[ERROR] .env file not found at $ENV_FILE"
    exit 1
fi

# Default ports if not set
PORT_BACKEND=${PORT_BACKEND:-5221}
PORT_OLLAMA=${PORT_OLLAMA:-5222}
PORT_SD_WEBUI=${PORT_SD_WEBUI:-5223}
PORT_FRONTEND=${PORT_FRONTEND:-5224}

echo "ContentOS Launcher"
echo "=================="
echo ""

# Create logs directory
mkdir -p "$LOGS_DIR"

is_port_in_use() {
    lsof -ti :$1 >/dev/null 2>&1
}

start_background() {
    local cmd="$1"
    local log_file="$2"
    bash -c "$cmd" >> "$log_file" 2>&1 &
}

# Backend
if is_port_in_use $PORT_BACKEND; then
    echo "[SKIP] Backend already running on port $PORT_BACKEND"
else
    cd "$PROJECT_ROOT/backend" || exit 1
    if [ ! -d "venv" ]; then
        echo "[ERROR] Backend venv not found"
        exit 1
    fi

    start_background \
        "./venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT_BACKEND" \
        "$LOGS_DIR/backend.log"

    echo "[OK] Backend started (http://localhost:$PORT_BACKEND)"
    sleep 2
fi

# Frontend
if is_port_in_use $PORT_FRONTEND; then
    echo "[SKIP] Frontend already running on port $PORT_FRONTEND"
else
    cd "$PROJECT_ROOT/frontend" || exit 1
    if [ ! -d "node_modules" ]; then
        echo "[INFO] Installing frontend dependencies..."
        npm install
    fi

    start_background \
        "npm run dev -- --port $PORT_FRONTEND" \
        "$LOGS_DIR/frontend.log"

    echo "[OK] Frontend starting (http://localhost:$PORT_FRONTEND)"
    sleep 3
fi

# Ollama
if is_port_in_use $PORT_OLLAMA; then
    echo "[SKIP] Ollama already running on port $PORT_OLLAMA"
else
    if command -v ollama &>/dev/null; then
        OLLAMA_HOST="0.0.0.0:$PORT_OLLAMA" start_background \
            "ollama serve" \
            "$LOGS_DIR/ollama.log"

        echo "[OK] Ollama started (http://localhost:$PORT_OLLAMA)"
        sleep 2
    else
        echo "[WARN] Ollama not installed - Install with: brew install ollama"
    fi
fi

# SD WebUI
if is_port_in_use $PORT_SD_WEBUI; then
    echo "[SKIP] SD WebUI already running on port $PORT_SD_WEBUI"
else
    if [ -d "$PROJECT_ROOT/stable-diffusion-webui" ]; then
        cd "$PROJECT_ROOT/stable-diffusion-webui" || exit 1

        export COMMANDLINE_ARGS="--api --listen --port $PORT_SD_WEBUI"

        start_background \
            "./webui.sh" \
            "$LOGS_DIR/sd_webui.log"

        echo "[OK] SD WebUI starting (http://localhost:$PORT_SD_WEBUI) - may take 2-3 min"
    else
        echo "[WARN] SD WebUI not installed"
    fi
fi

# Summary
echo ""
echo "ContentOS Started"
echo "================="
echo "Backend:  http://localhost:$PORT_BACKEND"
echo "Frontend: http://localhost:$PORT_FRONTEND"
echo "Ollama:   http://localhost:$PORT_OLLAMA"
echo "SD WebUI: http://localhost:$PORT_SD_WEBUI"
echo ""
echo "Logs: $LOGS_DIR/"
echo "Stop: ./scripts/kill-contentos.sh"
