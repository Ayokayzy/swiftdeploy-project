# SwiftDeploy

A declarative deployment CLI that generates Nginx and Docker Compose configurations from a single `manifest.yaml` file and manages the full container lifecycle.

## How It Works

```
manifest.yaml (single source of truth)
      │
      ▼
swiftdeploy init → generates nginx.conf + docker-compose.yml
      │
      ▼
swiftdeploy deploy → brings up the full stack
      │
      ▼
Browser → Nginx (8080) → API (3000, internal only)
```

## Prerequisites

- Docker 20+ with Docker Compose v2
- Python 3.8+
- pip

## Setup

```bash
# Clone the repo
git clone <your-repo-url>
cd swiftdeploy-project

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install CLI dependencies
pip install -r requirements-cli.txt

# Build the API image
docker build -t swift-deploy-1-node:latest ./app

# Make the CLI executable
chmod +x swiftdeploy
```

## Manifest

`manifest.yaml` is the only file you edit. Everything else is generated from it.

```yaml
services:
  image: swift-deploy-1-node:latest
  port: 3000
  mode: stable
  version: "1.0.0"
  restart_policy: unless-stopped
  log_volume: app-logs

nginx:
  image: nginx:latest
  port: 8080
  proxy_timeout: 30

network:
  name: swiftdeploy-net
  driver_type: bridge
```

## CLI Subcommands

### `./swiftdeploy init`
Parses `manifest.yaml` and generates `generated/nginx.conf` and `generated/docker-compose.yml` from templates.

```bash
./swiftdeploy init
```

### `./swiftdeploy validate`
Runs 5 pre-flight checks before deployment:
- `manifest.yaml` exists and is valid YAML
- All required fields are present and non-empty
- The Docker image exists locally
- The Nginx port is not already bound on the host
- The generated `nginx.conf` is syntactically valid

```bash
./swiftdeploy validate
```

### `./swiftdeploy deploy`
Runs `init`, brings up the full stack, and blocks until health checks pass or 60s timeout.

```bash
./swiftdeploy deploy
```

### `./swiftdeploy promote [canary|stable]`
Switches deployment mode with a rolling service restart — no downtime.

```bash
./swiftdeploy promote canary
./swiftdeploy promote stable
```

What it does:
- Updates `mode` in `manifest.yaml` in-place
- Regenerates `docker-compose.yml` with the new `MODE` env var
- Restarts only the API container
- Confirms the new mode is active via `/healthz`

### `./swiftdeploy teardown`
Removes all containers, networks, and volumes.

```bash
./swiftdeploy teardown           # stops and removes stack
./swiftdeploy teardown --clean   # also deletes generated config files
```

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Welcome message with mode, version, timestamp |
| GET | `/healthz` | Liveness check with process uptime |
| POST | `/chaos` | Simulate degraded behaviour (canary mode only) |

### Chaos Modes (canary only)

```bash
# Slow — sleep N seconds before responding
curl -X POST http://localhost:8080/chaos \
  -H "Content-Type: application/json" \
  -d '{"mode": "slow", "duration": 3}'

# Error — return 500 on ~50% of requests
curl -X POST http://localhost:8080/chaos \
  -H "Content-Type: application/json" \
  -d '{"mode": "error", "rate": 0.5}'

# Recover — cancel active chaos
curl -X POST http://localhost:8080/chaos \
  -H "Content-Type: application/json" \
  -d '{"mode": "recover"}'
```

## Nginx

- Listens on port `8080` (configurable via manifest)
- Proxies all traffic to the API container internally
- Returns JSON error bodies on 502/503/504
- Adds `X-Deployed-By: swiftdeploy` header to every response
- Forwards `X-Mode` header from upstream in canary mode
- Access log format: `$time_iso8601 | $status | ${request_time}s | $upstream_addr | $request`

## Security

- API container runs as non-root user (`appuser`)
- Both containers run with `cap_drop: ALL`
- API port (3000) is never exposed to the host — all traffic routes through Nginx
- Named volume for log persistence

## Project Structure

```
swiftdeploy-project/
├── manifest.yaml        ← only file you edit
├── swiftdeploy          ← the CLI tool
├── app/
│   ├── main.py          ← FastAPI service
│   ├── Dockerfile       ← builds swift-deploy-1-node:latest
│   └── requirements.txt
├── templates/
│   ├── nginx.conf.j2
│   └── docker-compose.yml.j2
├── requirements-cli.txt
└── README.md
```