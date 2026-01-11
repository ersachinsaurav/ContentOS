# ContentOS Scripts

Utility scripts to manage ContentOS services. All scripts read port configuration from the root `.env` file.

## Scripts

| Script | Description |
|--------|-------------|
| `launch.sh` | Start all services |
| `kill-contentos.sh` | Stop all services |
| `start_ollama.sh` | Start Ollama only |
| `start_sd_webui.sh` | Start SD WebUI only |

## Usage

```bash
# Start everything
./scripts/launch.sh

# Stop everything
./scripts/kill-contentos.sh

# Start individual services
./scripts/start_ollama.sh
./scripts/start_sd_webui.sh
```

## Logs

All logs are stored in `logs/` directory:
- `logs/backend.log`
- `logs/frontend.log`
- `logs/ollama.log`
- `logs/sd_webui.log`

## Troubleshooting

```bash
# Check if port is in use
lsof -i :5221

# View logs
tail -f logs/backend.log

# Kill specific port
lsof -ti :5221 | xargs kill -9
```
