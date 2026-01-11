"""
Management Routes
==================
Endpoints for managing AI models and backend services.
Ports are configured via the root .env file.
"""

import asyncio
import logging
import os
import subprocess
import threading
import time
from pathlib import Path
from typing import Optional

import httpx
import psutil
from fastapi import APIRouter, HTTPException

from app.orchestrator import get_orchestrator
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/management", tags=["Management"])


def get_ports() -> dict:
    """Get port configuration from settings."""
    return {
        "backend": settings.PORT_BACKEND,
        "ollama": settings.PORT_OLLAMA,
        "sd_webui": settings.PORT_SD_WEBUI,
        "frontend": settings.PORT_FRONTEND,
    }

# Logs directory (relative to project root)
LOGS_DIR = Path(__file__).parent.parent.parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)


def get_log_path(service: str) -> Path:
    """Get log file path for a service."""
    return LOGS_DIR / f"{service}.log"


def is_process_running(port: int) -> bool:
    """Check if a process is listening on a port."""
    try:
        result = subprocess.run(
            ['lsof', '-ti', f':{port}'],
            capture_output=True,
            text=True,
            timeout=2
        )
        return result.returncode == 0 and bool(result.stdout.strip())
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
        pass
    return False


def get_process_info(port: int) -> Optional[dict]:
    """Get process info for a port."""
    try:
        result = subprocess.run(
            ['lsof', '-ti', f':{port}'],
            capture_output=True,
            text=True,
            timeout=2
        )
        if result.returncode == 0 and result.stdout.strip():
            pid = int(result.stdout.strip().split('\n')[0])
            proc = psutil.Process(pid)
            return {
                "pid": proc.pid,
                "name": proc.name(),
                "status": proc.status(),
                "memory_mb": proc.memory_info().rss / 1024 / 1024,
                "cpu_percent": proc.cpu_percent(interval=0.1),
                "started": proc.create_time()
            }
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError,
            psutil.NoSuchProcess, psutil.AccessDenied, Exception) as e:
        logger.debug(f"Could not get process info for port {port}: {e}")
    return None


def kill_by_port(port: int) -> tuple[bool, str]:
    """Kill ALL processes listening on a port."""
    try:
        result = subprocess.run(
            ['lsof', '-ti', f':{port}'],
            capture_output=True,
            text=True,
            timeout=2
        )
        if result.returncode != 0 or not result.stdout.strip():
            return True, "not running"

        pids = [int(p) for p in result.stdout.strip().split('\n') if p.strip()]
        if not pids:
            return True, "not running"

        # Graceful kill
        for pid in pids:
            subprocess.run(['kill', '-TERM', str(pid)], capture_output=True, timeout=2)

        time.sleep(2)

        # Force kill if needed
        check = subprocess.run(['lsof', '-ti', f':{port}'], capture_output=True, text=True, timeout=2)
        if check.returncode == 0 and check.stdout.strip():
            remaining_pids = [int(p) for p in check.stdout.strip().split('\n') if p.strip()]
            for pid in remaining_pids:
                subprocess.run(['kill', '-9', str(pid)], capture_output=True, timeout=2)
            time.sleep(1)

        # Verify
        final_check = subprocess.run(['lsof', '-ti', f':{port}'], capture_output=True, text=True, timeout=2)
        if final_check.returncode == 0 and final_check.stdout.strip():
            return False, "some processes still running"

        return True, "stopped"
    except Exception as e:
        logger.error(f"Error killing process on port {port}: {e}")
        return False, str(e)


# ===========================================
# Status Endpoints
# ===========================================

@router.get("/status")
async def get_status():
    """Get status of all services."""
    ports = get_ports()
    ollama_running = is_process_running(ports["ollama"])
    sd_running = is_process_running(ports["sd_webui"])
    backend_running = is_process_running(ports["backend"])

    ollama_info = get_process_info(ports["ollama"]) if ollama_running else None
    sd_info = get_process_info(ports["sd_webui"]) if sd_running else None
    backend_info = get_process_info(ports["backend"]) if backend_running else None

    health = {"ollama": False, "stable_diffusion": False}
    try:
        orchestrator = get_orchestrator()
        health = await orchestrator.health_check()
    except Exception as e:
        logger.debug(f"Health check failed: {e}")

    return {
        "backend": {
            "running": backend_running,
            "port": ports["backend"],
            "process": backend_info,
            "health": "healthy" if backend_running else "stopped"
        },
        "ollama": {
            "running": ollama_running,
            "port": ports["ollama"],
            "process": ollama_info,
            "health": health.get("ollama", False) if ollama_running else False,
            "url": f"http://localhost:{ports['ollama']}"
        },
        "stable_diffusion": {
            "running": sd_running,
            "port": ports["sd_webui"],
            "process": sd_info,
            "health": health.get("stable_diffusion", False) if sd_running else False,
            "url": f"http://localhost:{ports['sd_webui']}"
        }
    }


@router.get("/models")
async def get_models():
    """Get available models from all providers."""
    orchestrator = get_orchestrator()
    return await orchestrator.get_available_models()


@router.get("/usage")
async def get_usage():
    """Get resource usage statistics."""
    ports = get_ports()
    ollama_info = get_process_info(ports["ollama"])
    sd_info = get_process_info(ports["sd_webui"])

    return {
        "ollama": {
            "memory_mb": ollama_info.get("memory_mb", 0) if ollama_info else 0,
            "cpu_percent": ollama_info.get("cpu_percent", 0) if ollama_info else 0,
        },
        "stable_diffusion": {
            "memory_mb": sd_info.get("memory_mb", 0) if sd_info else 0,
            "cpu_percent": sd_info.get("cpu_percent", 0) if sd_info else 0,
        }
    }


# ===========================================
# Backend Service Control
# ===========================================

@router.post("/backend/start")
async def start_backend():
    """Start Backend API server."""
    ports = get_ports()
    if is_process_running(ports["backend"]):
        return {"status": "already_running", "message": "Backend is already running"}

    return {
        "status": "error",
        "message": "Cannot start backend from this endpoint. Use: ./scripts/launch.sh"
    }


@router.post("/backend/stop")
async def stop_backend():
    """Stop Backend API server."""
    ports = get_ports()
    if not is_process_running(ports["backend"]):
        return {"status": "not_running", "message": "Backend is not running"}

    def shutdown_backend():
        time.sleep(1)
        os._exit(0)

    threading.Thread(target=shutdown_backend, daemon=True).start()
    return {"status": "stopped", "message": "Backend stopping..."}


# ===========================================
# Ollama Service Control
# ===========================================

@router.post("/ollama/start")
async def start_ollama():
    """Start Ollama server."""
    ports = get_ports()
    if is_process_running(ports["ollama"]):
        return {"status": "already_running", "message": "Ollama is already running"}

    try:
        log_file = get_log_path("ollama")
        env = os.environ.copy()
        env["OLLAMA_HOST"] = f"0.0.0.0:{ports['ollama']}"

        subprocess.Popen(
            ["ollama", "serve"],
            stdout=open(log_file, "a"),
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=env
        )
        logger.info(f"Ollama server started on port {ports['ollama']}")
        return {"status": "started", "message": f"Ollama starting on port {ports['ollama']}..."}
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Ollama not found. Install with: brew install ollama"
        )
    except Exception as e:
        logger.error(f"Failed to start Ollama: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start Ollama: {str(e)}")


@router.post("/ollama/stop")
async def stop_ollama():
    """Stop Ollama server."""
    ports = get_ports()
    if not is_process_running(ports["ollama"]):
        return {"status": "not_running", "message": "Ollama is not running"}

    success, msg = kill_by_port(ports["ollama"])
    if success:
        logger.info("Ollama server stopped")
        return {"status": "stopped", "message": "Ollama server stopped"}
    else:
        raise HTTPException(status_code=500, detail=f"Failed to stop Ollama: {msg}")


# ===========================================
# Stable Diffusion WebUI Service Control
# ===========================================

_sd_start_lock = False


@router.post("/sd/start")
async def start_sd_webui():
    """Start Stable Diffusion WebUI."""
    global _sd_start_lock
    ports = get_ports()

    if is_process_running(ports["sd_webui"]):
        return {"status": "already_running", "message": "SD WebUI is already running"}

    if _sd_start_lock:
        return {"status": "in_progress", "message": "SD WebUI is already starting..."}

    sd_dir = Path(__file__).parent.parent.parent.parent / "stable-diffusion-webui"
    if not sd_dir.exists():
        raise HTTPException(
            status_code=404,
            detail="SD WebUI directory not found"
        )

    try:
        _sd_start_lock = True

        home_dir = str(Path.home())
        pyenv_root = f"{home_dir}/.pyenv"
        env = {
            "HOME": home_dir,
            "PATH": f"{pyenv_root}/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            "PYENV_ROOT": pyenv_root,
            "COMMANDLINE_ARGS": f"--api --listen --port {ports['sd_webui']}",
        }

        log_file = get_log_path("sd_webui")

        process = subprocess.Popen(
            ["./webui.sh"],
            cwd=str(sd_dir),
            env=env,
            stdout=open(log_file, "a"),
            stderr=subprocess.STDOUT,
            start_new_session=True
        )

        async def release_lock():
            await asyncio.sleep(5)
            global _sd_start_lock
            _sd_start_lock = False

        try:
            loop = asyncio.get_event_loop()
            loop.create_task(release_lock())
        except RuntimeError:
            asyncio.run(release_lock())

        logger.info(f"SD WebUI started on port {ports['sd_webui']}")
        return {
            "status": "started",
            "message": f"SD WebUI starting on port {ports['sd_webui']}. Logs: {log_file}",
            "pid": process.pid
        }
    except Exception as e:
        _sd_start_lock = False
        logger.error(f"Failed to start SD WebUI: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start SD WebUI: {str(e)}")


@router.post("/sd/stop")
async def stop_sd_webui():
    """Stop Stable Diffusion WebUI."""
    ports = get_ports()
    if not is_process_running(ports["sd_webui"]):
        return {"status": "not_running", "message": "SD WebUI is not running"}

    success, msg = kill_by_port(ports["sd_webui"])
    if success:
        logger.info("SD WebUI stopped")
        return {"status": "stopped", "message": "SD WebUI stopped"}
    else:
        raise HTTPException(status_code=500, detail=f"Failed to stop SD WebUI: {msg}")


# ===========================================
# Ollama Model Management
# ===========================================

@router.get("/models/status/{model_name:path}")
async def get_model_status(model_name: str):
    """Check if a model is available."""
    ports = get_ports()
    if not is_process_running(ports["ollama"]):
        return {"available": False, "reason": "Ollama not running"}

    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{settings.OLLAMA_URL}/api/tags")
            if response.status_code == 200:
                data = response.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                is_available = model_name in models or any(
                    m.startswith(model_name.split(":")[0]) for m in models
                )
                return {"available": is_available, "models": models}
    except Exception as e:
        return {"available": False, "reason": str(e)}


@router.post("/models/{model_name:path}/start")
async def start_model(model_name: str):
    """Preload a model into memory."""
    ports = get_ports()
    if not is_process_running(ports["ollama"]):
        raise HTTPException(status_code=503, detail="Ollama is not running")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{settings.OLLAMA_URL}/api/generate",
                json={"model": model_name, "prompt": "test", "stream": False, "keep_alive": "5m"}
            )

            if response.status_code == 200:
                await asyncio.sleep(0.5)
                return {"status": "started", "message": f"Model {model_name} loaded", "model": model_name}
            else:
                raise HTTPException(status_code=response.status_code, detail="Failed to load model")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail=f"Timeout loading {model_name}")
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Cannot connect to Ollama: {str(e)}")


@router.post("/models/{model_name:path}/stop")
async def stop_model(model_name: str):
    """Unload a model from memory."""
    ports = get_ports()
    if not is_process_running(ports["ollama"]):
        raise HTTPException(status_code=503, detail="Ollama is not running")

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                f"{settings.OLLAMA_URL}/api/generate",
                json={"model": model_name, "prompt": "", "stream": False, "keep_alive": "0"}
            )
            return {"status": "stopped", "message": f"Model {model_name} unloaded", "model": model_name}
    except Exception:
        return {"status": "stopped", "message": f"Model {model_name} unloaded", "model": model_name}


@router.get("/models/{model_name:path}/status")
async def get_model_running_status(model_name: str):
    """Check if a model is loaded in memory."""
    ports = get_ports()
    if not is_process_running(ports["ollama"]):
        return {"loaded": False, "reason": "Ollama not running"}

    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{settings.OLLAMA_URL}/api/ps")
            if response.status_code == 200:
                data = response.json()
                running_models = [m.get("name", "") for m in data.get("models", [])]
                model_base = model_name.split(":")[0].lower()
                is_loaded = any(
                    m.lower().startswith(model_base) for m in running_models
                )
                return {"loaded": is_loaded, "model": model_name, "running_models": running_models}
    except Exception as e:
        return {"loaded": False, "reason": str(e)}


# ===========================================
# Bulk Actions
# ===========================================

@router.post("/kill-all")
async def kill_all():
    """Stop ALL ContentOS services."""
    ports = get_ports()
    killed = []
    errors = []

    services = [
        (ports["sd_webui"], "SD WebUI"),
        (ports["ollama"], "Ollama"),
        (ports["frontend"], "Frontend"),
    ]

    for port, name in services:
        success, msg = kill_by_port(port)
        if success and msg != "not running":
            killed.append(name)
        elif not success:
            errors.append(f"{name}: {msg}")

    def shutdown_backend():
        time.sleep(1)
        os._exit(0)

    threading.Thread(target=shutdown_backend, daemon=True).start()
    killed.append("Backend")

    return {
        "status": "success" if not errors else "partial",
        "killed": killed,
        "errors": errors,
        "message": "All services stopping..."
    }


@router.post("/stop-all-models")
async def stop_all_models():
    """Stop Ollama and SD WebUI only."""
    ports = get_ports()
    killed = []
    errors = []

    for port, name in [(ports["sd_webui"], "SD WebUI"), (ports["ollama"], "Ollama")]:
        if is_process_running(port):
            success, msg = kill_by_port(port)
            if success and msg != "not running":
                killed.append(name)
            elif not success:
                errors.append(f"{name}: {msg}")

    return {
        "status": "success" if not errors else "partial",
        "killed": killed,
        "errors": errors,
        "message": "AI models stopped" if not errors else "Some services failed"
    }
