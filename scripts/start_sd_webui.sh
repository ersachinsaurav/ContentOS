#!/bin/bash
# Start Stable Diffusion WebUI (reads port from .env)

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/.."
SD_DIR="$PROJECT_ROOT/stable-diffusion-webui"
LOGS_DIR="$PROJECT_ROOT/logs"
ENV_FILE="$PROJECT_ROOT/.env"

# Load port from .env
if [ -f "$ENV_FILE" ]; then
    source <(grep -E '^PORT_SD_WEBUI' "$ENV_FILE" | sed 's/ *= */=/g')
fi
PORT_SD_WEBUI=${PORT_SD_WEBUI:-5223}

if lsof -ti :$PORT_SD_WEBUI >/dev/null 2>&1; then
    echo "[OK] SD WebUI already running on port $PORT_SD_WEBUI"
    exit 0
fi

mkdir -p "$LOGS_DIR"

[ ! -d "$SD_DIR" ] && { echo "[ERROR] SD WebUI directory not found"; exit 1; }

echo "[...] Starting SD WebUI on port $PORT_SD_WEBUI..."

cd "$SD_DIR"
export COMMANDLINE_ARGS="--api --listen --port $PORT_SD_WEBUI"

./webui.sh >> "$LOGS_DIR/sd_webui.log" 2>&1 &

echo "[OK] SD WebUI starting (http://localhost:$PORT_SD_WEBUI)"
echo "     Logs: $LOGS_DIR/sd_webui.log"
