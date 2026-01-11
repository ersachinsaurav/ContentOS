# ContentOS Frontend

React-based management dashboard for ContentOS services.

## Port

Frontend runs on **port 5224** by default (configurable via root `.env`).

## Quick Start

```bash
cd frontend
npm install
npm run dev
```

## Features

- Service status monitoring (Backend, Ollama, SD WebUI)
- Start/stop services from UI
- Ollama model management
- Resource usage display

## Tech Stack

- React 18
- Vite
- CSS (no framework)

## Configuration

Frontend reads ports from root `.env` file. API calls are proxied to the backend.

## API Documentation

Backend API docs: http://localhost:5221/docs

## Build

```bash
npm run build    # Output in dist/
npm run preview  # Preview production build
```

## License

MIT
