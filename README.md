# Network Automation & Assurance Platform (NAAP)

A containerized, web-based network automation dashboard built with **Flask**, **FastAPI**, **Netmiko**, **NAPALM**, **Chart.js**, and **Docker Compose**. It lets you inspect, configure, and verify a virtual **FRRouting** router, an **Arista cEOS eAPI** switch service, and a **FastAPI** controller from one browser UI without exposing device management ports directly to the browser.

## Architecture

```
                           +------------------------+
                           |   Browser / Operator   |
                           +-----------+------------+
                                       |
                                       | HTTP / Fetch API (:5001)
                                       v
                     +------------------------------------+
                     |        NAAP Web UI (Flask)         |
                     |    (Container 172.20.0.40:5000)    |
                     |  - Assurance Telemetry Analytics   |
                     |  - Device Inventory & Health       |
                     |  - Router & Switch Command Runner  |
                     +-----------------+------------------+
                                       |
                                       | Direct Python Imports
                                       v
                     +------------------------------------+
                     |     Python Automation Backend      |
                     |  (controller_client / netmiko /    |
                     |             napalm)                |
                     +---+------------------+-----------+-+
                         |                  |           |
            REST API     |          Netmiko |           | NAPALM EOS
            (HTTP 8000)  |          (SSH 22)|           | (HTTPS 443 eAPI)
                         v                  v           v
           +--------------------+  +------------+  +----------------+
           | FastAPI Controller |  | FRRouting  |  |  Arista cEOS   |
           |    (Inventory &    |  |   Router   |  |     Switch     |
           |     Topology)      |  | (172.20.   |  | (172.20.0.30)  |
           |   (172.20.0.10)    |  |   0.20)    |  +----------------+
           +--------------------+  +------------+
                                         ^                 ^
                                         |  BGP / OSPF     |
                                         +-----------------+
                                      sdwan-net (172.20.0.0/16)
```

- **Flask** directly imports `router_netmiko` and `switch_napalm` for device operations, and calls the **FastAPI Controller** over HTTP via `controller_client.py`.
- All four containers run on the isolated `sdwan-net` Docker bridge (`172.20.0.0/16`).
- Device operations execute live against the containers. The switch container runs a lightweight stateful eAPI JSON-RPC 2.0 server (`docker/ceos_eapi_server.py`) by default so it works without a proprietary cEOS tarball; dashboard assurance charts use sample baseline series from `/api/analytics/telemetry`.

## Features

- **Assurance & Analytics:** Health summary cards, Chart.js throughput/latency/distribution charts, and an issues overview table.
- **Controller (FastAPI):** `GET /health`, `/devices`, `/devices/{id}`, `/status`, `/topology`, and `POST /execute` with Pydantic validation and Swagger docs.
- **Router (FRRouting + Netmiko):** SSH connect/disconnect, `show ip route`, `show interface`, `show version`, loopback provisioning (e.g., `lo100` / `10.10.10.10/32`), and verification.
- **Switch (Arista eAPI + NAPALM):** HTTPS eAPI connect/disconnect, `get_facts()`, `get_interfaces()`, `get_vlans()`, interface description staging/diff/commit, verification, and rollback.

## Quick Start

**Prerequisites:** Docker Desktop (with WSL 2 on Windows 11) and Docker Compose.

```bash
git clone https://github.com/Harikaaa-20/NAAP.git
cd NAAP
cp .env.example .env
docker compose up --build -d
```

Or use the helper script for your OS:
- **Windows (PowerShell):** `.\start.ps1`
- **Windows (CMD):** `start.bat`
- **macOS / Linux:** `./start.sh`

### Service URLs & Ports

| Service | Host Access | Container IP |
|---|---|---|
| NAAP Dashboard | http://localhost:5001 | `172.20.0.40:5000` |
| FastAPI Controller (Docs) | http://localhost:8000/docs | `172.20.0.10:8000` |
| FRRouting Router (SSH) | `ssh -p 2222 admin@localhost` | `172.20.0.20:22` |
| Arista eAPI Switch (HTTPS) | https://localhost:8443/health | `172.20.0.30:443` |

Default lab credentials: `admin` / `admin` (configured via `.env`). Override the dashboard host port with `HOST_FLASK_PORT` in `.env` (for example, `5000`).

> **Note:** This lab setup uses self-signed HTTPS (`SWITCH_VERIFY_SSL=false`) and has no login gate on the dashboard or controller. Do not expose it directly to untrusted networks.

## Project Structure

```
├── backend/       # Flask app, config, controller client, Netmiko & NAPALM modules
├── controller/    # FastAPI controller service (inventory, topology, execute)
├── configs/       # frr.conf, daemons, Arista startup-config
├── docker/        # Dockerfiles, router entrypoint, cEOS eAPI server, compose file
├── static/        # CSS theme & Fetch/Chart.js frontend logic
├── templates/     # Dashboard HTML (Bootstrap 5)
├── tests/         # Pytest unit, API, and integration tests
├── .env.example   # Environment variable template
├── docker-compose.yml
├── requirements.txt
└── start.{bat,ps1,sh}
```

## Tests

The test suite contains 34 mocked unit, API, and pipeline tests (no live devices required):

```bash
pytest -v tests/
```

## Troubleshooting

- **Port conflicts:** Ports `2222`, `8443`, and `5001` are mapped by default to avoid host collisions on SSH (`22`), HTTPS (`443`), and macOS AirPlay (`5000`).
- **Router SSH errors:** Check `docker compose ps router` and `docker compose logs router`.
- **Self-signed cert errors on switch:** Ensure `SWITCH_VERIFY_SSL=false` in `.env`.
- **Official Arista cEOS-lab image (optional):** Import with `docker import cEOS-lab.tar.xz ceos:latest`, replace the `switch` build config in `docker-compose.yml` with `image: ceos:latest`, and mount `configs/startup-config` to `/mnt/flash/startup-config`.

## License

MIT
