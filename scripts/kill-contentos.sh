#!/bin/bash
# Kill ContentOS Services
# Reads port configuration from .env file

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/.."
ENV_FILE="$PROJECT_ROOT/.env"

# Load ports from .env
if [ -f "$ENV_FILE" ]; then
    source <(grep -E '^PORT_' "$ENV_FILE" | sed 's/ *= */=/g')
fi

# Default ports if not set
PORT_BACKEND=${PORT_BACKEND:-5221}
PORT_OLLAMA=${PORT_OLLAMA:-5222}
PORT_SD_WEBUI=${PORT_SD_WEBUI:-5223}
PORT_FRONTEND=${PORT_FRONTEND:-5224}

echo "Stopping ContentOS services..."
echo ""

kill_by_port() {
    local port=$1
    local name=$2

    local pids
    pids=$(lsof -ti :${port} 2>/dev/null)

    if [ -z "$pids" ]; then
        echo "[OK] $name - Not running (port $port)"
        return 0
    fi

    local pid_count=$(echo "$pids" | wc -l | tr -d ' ')
    echo "[...] Stopping $name ($pid_count process(es) on port $port)..."

    # Graceful kill
    echo "$pids" | xargs kill -TERM 2>/dev/null
    sleep 2

    # Force kill if needed
    if lsof -ti :${port} >/dev/null 2>&1; then
        echo "[WARN] Force killing $name..."
        lsof -ti :${port} 2>/dev/null | xargs kill -9 2>/dev/null
        sleep 1
    fi

    # Verify
    if lsof -ti :${port} >/dev/null 2>&1; then
        echo "[ERROR] $name still running"
        return 1
    else
        echo "[OK] $name stopped"
        return 0
    fi
}

# Kill order: SD WebUI -> Ollama -> Frontend -> Backend
echo "Step 1/4: Stopping SD WebUI..."
kill_by_port $PORT_SD_WEBUI "SD WebUI"

echo ""
echo "Step 2/4: Stopping Ollama..."
kill_by_port $PORT_OLLAMA "Ollama"

echo ""
echo "Step 3/4: Stopping Frontend..."
kill_by_port $PORT_FRONTEND "Frontend"

echo ""
echo "Step 4/4: Stopping Backend..."
kill_by_port $PORT_BACKEND "Backend"

echo ""
echo "All ContentOS services stopped."
echo "Restart: ./scripts/launch.sh"
