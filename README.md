# LiveU iPerf3 Tester

LiveU iPerf3 Tester is a Docker-first internal FastAPI application that runs `iperf3` client tests from a local web UI, streams live interval output over WebSockets, plots real-time charts with Plotly.js, and persists results to SQLite.

Important packaging note:

- `iperf3` is installed in the Docker image as a system package through the container OS package manager.
- `iperf3` is intentionally **not** listed in `requirements.txt`, because it is not a Python package.
- Python dependencies are installed from `requirements.txt`.

## Architecture overview

- FastAPI serves the UI, REST API, WebSocket endpoint, and health endpoint.
- `IperfRunner` executes the local `iperf3` executable via `asyncio.create_subprocess_exec`, never `shell=True`.
- `RealtimeOutputParser` parses interval lines from plain text stdout for live updates.
- `ResultNormalizer` derives a final summary from captured interval data.
- SQLite stores saved test runs, while JSON/CSV export artifacts are written to the mounted data directory.
- Docker Compose is the primary runtime and mounts `./data` for persistent state.

## Project structure

```text
app/
  config.py
  main.py
  db/
    repository.py
  models/
    schemas.py
  parsers/
    realtime_output.py
    result_normalizer.py
  routes/
    web.py
  services/
    command_builder.py
    executable_resolver.py
    iperf_runner.py
    test_manager.py
    websocket_manager.py
  static/
    app.js
    styles.css
  templates/
    index.html
tests/
  test_command_builder.py
  test_executable_resolver.py
  test_realtime_parser.py
  test_result_normalizer.py
data/
requirements.txt
Dockerfile
docker-compose.yml
.dockerignore
README.md
```

## Prerequisites

Install one of the following on the host:

- Docker Desktop on macOS or Windows: <https://www.docker.com/products/docker-desktop/>
- Docker Engine on Linux: <https://docs.docker.com/engine/install/>

## Run with Docker Compose

Build and start:

```bash
docker compose up --build
```

Run detached:

```bash
docker compose up --build -d
```

Open the app in a browser:

```text
http://localhost:8000
```

Stop the stack:

```bash
docker compose down
```

Rebuild after code changes:

```bash
docker compose up --build
```

## Persistent data

- SQLite database: `./data/liveu_iperf.db`
- Saved JSON/CSV results: `./data/results/`
- The `./data` host directory is mounted into the container at `/app/data`

## Environment variables

- `APP_HOST`: bind host inside the container. Default `0.0.0.0`
- `APP_PORT`: published host port via Compose. Default `8000`
- `IPERF3_PATH`: optional explicit path to the `iperf3` executable
- `DATA_DIR`: persistent data directory inside the container. Default `/app/data`
- `SQLITE_PATH`: SQLite database path. Default `/app/data/liveu_iperf.db`
- `LOG_LEVEL`: logging level. Default `INFO`

## Docker networking notes

- The container initiates outbound TCP or UDP connections to the remote customer-side `iperf3` server.
- On Docker Desktop for macOS and Windows, bridge networking is usually sufficient for outbound client tests.
- On Linux, bridge networking is also usually sufficient. Host networking is not required for typical outbound `iperf3` client use.
- If a customer firewall only allows traffic from a specific host IP, remember the source IP seen remotely may differ depending on VPN, NAT, corporate proxying, or local routing.
- If you need to bind to a specific local interface, use the `Bind address (-B)` field.

## Run outside Docker

Docker is the primary supported path, but native execution is still possible.

1. Install Python 3.11+.
2. Install `iperf3` natively on your host.
3. Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

If `iperf3` is not on `PATH`, set `IPERF3_PATH` explicitly.

## How executable discovery works

Resolution order:

1. `IPERF3_PATH`
2. `iperf3` found in `PATH`
3. optional platform-neutral fallback lookup through `shutil.which`
4. clear error if nothing is found

## Features in this MVP

- Dockerized FastAPI app with mounted persistent storage
- Live stdout/stderr streaming over WebSocket
- Real-time throughput and jitter charts with Plotly.js
- Command preview
- Start and stop test controls
- Final summary cards
- Raw console output, normalized JSON result view, and exact command view
- SQLite-backed history with reopen and rerun actions
- JSON and CSV artifacts saved automatically after each run

## Known limitations

- The MVP uses text-mode interval parsing for live updates. Raw native `iperf3` JSON is not captured in the same run because that would conflict with plain-text live parsing in many `iperf3` versions.
- `--bidir` support depends on the installed `iperf3` version.
- The parser is designed to be tolerant, but `iperf3` output formats vary by version and platform.
- Only one running test is supported at a time in this version.
- The UI prefers CDN-delivered Bootstrap and Plotly assets.

## Troubleshooting

- If startup fails with an executable error, confirm you are running inside Docker or that native `iperf3` is installed and reachable.
- If the browser loads but tests cannot connect, verify DNS resolution, routing, VPN status, firewall rules, and whether the customer server is listening on the expected port.
- For UDP tests, specify a sensible bitrate such as `50M` or `100M`; otherwise the default may not reflect the desired test load.
- If stop does not interrupt immediately, the process may be waiting on network or process cleanup. The app sends a terminate signal first and escalates to kill if needed.
- If macOS or Windows Docker Desktop networking behaves unexpectedly, compare the same target from a native host-side `iperf3` client to isolate host routing versus container routing issues.
