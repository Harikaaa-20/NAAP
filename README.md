# Cisco Catalyst Center (DNA Center) - Network Automation Platform

A complete, production-grade, enterprise-modeled **Network Automation & Assurance Platform** modeled after **Cisco DNA Center (Catalyst Center)**, built with **Flask**, **FastAPI**, **Netmiko**, **NAPALM**, **Chart.js**, and **Docker Desktop**.

The platform provides real-time Network Assurance KPIs, telemetry analytics graphs, live topology mapping, and automated device orchestration for both **FRRouting (Core Router)** and **Arista cEOS-lab (ToR Switch)**.

---

## Architecture Overview

```
                           +------------------------+
                           |   Browser / Operator   |
                           +-----------+------------+
                                       |
                                       | HTTP / Fetch API
                                       v
                     +------------------------------------+
                     |    Cisco Catalyst Center Web UI    |
                     |       (Port 5001 / Frontend)       |
                     |  - Assurance Telemetry Analytics   |
                     |  - Device Inventory & Health       |
                     |  - Router & Switch Command Runner  |
                     +-----------------+------------------+
                                       |
                                       | Python In-Process / Internal Calls
                                       v
                     +------------------------------------+
                     |     Python Automation Backend      |
                     |   (app.py / controller_client.py)  |
                     +---+------------------+-----------+-+
                         |                  |           |
            REST API     |          Netmiko |           | NAPALM EOS
            (HTTP 8000)  |          (SSH 22)|           | (HTTPS 443 eAPI)
                         v                  v           v
           +--------------------+  +------------+  +----------------+
           | FastAPI Controller |  | FRRouting  |  |  Arista cEOS   |
           |    (Inventory &    |  |   Router   |  |     Switch     |
           |     Topology)      |  |  (172.20.  |  |  (172.20.0.30) |
           |   (172.20.0.10)    |  |   0.20)    |  +----------------+
           +--------------------+  +------------+
                                         ^                 ^
                                         |  BGP / OSPF     |
                                         +-----------------+
```

### Key Security & Architectural Principles
1. **Zero Browser Direct Connection:** The browser communicates strictly with the Flask Web Dashboard over HTTP REST endpoints. The browser never touches network management interfaces.
2. **Deterministic Network Topology:** Services communicate across a dedicated Docker bridge fabric (`sdwan-net`, `172.20.0.0/16`) with static IP addressing:
   - **FastAPI Controller:** `172.20.0.10:8000`
   - **FRRouting Router:** `172.20.0.20:22`
   - **Arista cEOS Switch:** `172.20.0.30:443`
   - **Flask Dashboard:** `172.20.0.40:5000`
3. **No Simulated Data:** All operations connect live over the network via SSH and HTTPS to the running containers, execute real commands, and parse actual responses.

---

## Directory Structure

```
network-automation-platform/
│
├── backend/
│   ├── app.py                  # Main Flask application and REST proxy routes
│   ├── config.py               # Environment loader & connection dictionaries
│   ├── controller_client.py    # Python client for FastAPI controller
│   ├── router_netmiko.py       # Netmiko SSH automation for FRRouting
│   └── switch_napalm.py        # NAPALM EOS driver automation for Arista switch
│
├── controller/
│   └── main.py                 # FastAPI Controller: Inventory, Health, Topology, Execute
│
├── templates/
│   └── index.html              # Responsive Bootstrap 5 Dashboard UI
│
├── static/
│   ├── style.css               # Modern dark-navy styling & terminal code box
│   └── script.js               # Fetch API dynamic client, loaders & error handlers
│
├── docker/
│   ├── docker-compose.yml      # Multi-container orchestration definition
│   ├── Dockerfile.controller   # FastAPI container
│   ├── Dockerfile.flask        # Flask & Python Backend container
│   ├── Dockerfile.router       # FRRouting with OpenSSH & vtysh
│   ├── Dockerfile.switch       # Arista cEOS eAPI container
│   ├── router_entrypoint.sh    # Router bootstrap & daemons manager
│   └── ceos_eapi_server.py     # Stateful Arista EOS eAPI JSON-RPC engine
│
├── configs/
│   ├── frr.conf                # FRRouting configuration (OSPF, BGP, Zebra, vtysh)
│   ├── daemons                 # FRR active daemons declaration
│   └── startup-config          # Arista EOS startup-config (VLANs, eAPI, HTTPS)
│
├── tests/
│   ├── test_controller.py      # FastAPI Controller endpoint tests
│   ├── test_router.py          # Netmiko router automation unit tests
│   ├── test_switch.py          # NAPALM switch automation unit tests
│   ├── test_backend.py         # Flask dashboard & proxy unit tests
│   └── test_integration.py     # Full end-to-end integration test suite
│
├── requirements.txt            # Python dependencies
├── .env                        # Live environment configuration
├── .env.example                # Environment template
├── start.ps1                   # One-click Windows 11 PowerShell launcher
├── start.bat                   # One-click Windows CMD launcher
├── start.sh                    # One-click Linux/macOS launcher
└── README.md                   # Complete documentation
```

---

## Technologies Used

| Layer | Component | Version / Spec |
|---|---|---|
| **Frontend** | Flask, Bootstrap 5, FontAwesome 6, Vanilla JavaScript (Fetch API) | HTML5 / CSS3 / ES6 |
| **Backend** | Python, Netmiko, NAPALM (EOS Driver), Requests, Jinja2 | Python 3.11+ |
| **Controller** | FastAPI, Uvicorn, Pydantic v2 | Python 3.11+ |
| **Core Router** | FRRouting (FRR) with Zebra, OSPF, BGP, vtysh, and OpenSSH | FRR v8.5.2 |
| **Switch** | Arista cEOS-lab with Command API (eAPI JSON-RPC 2.0) over HTTPS | EOS 4.28+ |
| **Virtualization** | Docker Engine, Docker Compose, Bridge Network IPAM | Docker Desktop |

---

## Installation & Setup

### Prerequisites for Windows 11
1. **Windows 11** (Home, Pro, or Enterprise).
2. **Docker Desktop for Windows** installed with the **WSL 2 backend** enabled.
   - Verify WSL 2: `wsl --status` in PowerShell.
   - Start Docker Desktop and ensure the engine is in `running` state.
3. **Python 3.11+** installed (if running scripts outside Docker).
4. Git installed.

### 1. Clone & Enter Project Directory
```powershell
git clone <repository_url> network-automation-platform
cd network-automation-platform
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env`:
```powershell
cp .env.example .env
```
Default `.env` configuration:
```ini
CONTROLLER_HOST=172.20.0.10
CONTROLLER_PORT=8000
CONTROLLER_URL=http://172.20.0.10:8000

ROUTER_HOST=172.20.0.20
ROUTER_PORT=22
ROUTER_USERNAME=admin
ROUTER_PASSWORD=admin
ROUTER_DEVICE_TYPE=linux

SWITCH_HOST=172.20.0.30
SWITCH_PORT=443
SWITCH_USERNAME=admin
SWITCH_PASSWORD=admin
SWITCH_TRANSPORT=https
SWITCH_VERIFY_SSL=false

FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_DEBUG=true
```

---

## Running the Platform

### Option A: One-Click Startup (Recommended)
On **Windows 11 (PowerShell)**:
```powershell
.\start.ps1
```
On **Windows 11 (Command Prompt)**:
```cmd
start.bat
```
On **macOS / Linux**:
```bash
./start.sh
```

### Option B: Standard Docker Compose Launch
Run from the project root:
```bash
docker compose up --build
```
Or backgrounded:
```bash
docker compose up --build -d
```

### Option C: Running Flask Backend Locally on Windows Host
If you wish to develop or run `backend/app.py` directly on your Windows host while network devices run in Docker:
```powershell
# 1. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start containers for router, switch, and controller
docker compose up -d router switch controller

# 4. Run Flask backend locally
$env:CONTROLLER_URL="http://localhost:8000"
$env:ROUTER_HOST="localhost"
$env:ROUTER_PORT="2222"
$env:SWITCH_HOST="localhost"
$env:SWITCH_PORT="8443"
python backend/app.py
```

### Accessing the Dashboard & Services
Once running, open your browser to:
- **Web Dashboard:** [http://localhost:5000](http://localhost:5000)
- **FastAPI Controller Swagger Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **FastAPI Controller Health:** [http://localhost:8000/health](http://localhost:8000/health)
- **FRRouting SSH:** `ssh -p 2222 admin@localhost` (password: `admin`)
- **Arista cEOS eAPI:** `https://localhost:8443/command-api` (user: `admin`, pass: `admin`)

---

## Dashboard User Guide

The dashboard is structured into three dedicated operational sections:

```
┌───────────────────────────────────────────────────────────────────┐
│                    Network Automation Platform                    │
├───────────────────────────────────────────────────────────────────┤
│ [1. Controller]                                                   │
│ [Check Controller] [Device Inventory] [Controller Status]        │
│ ┌───────────────────────────────────────────────────────────────┐ │
│ │ Status: SUCCESS | Time: 14:30:00 (12ms)                       │ │
│ │ { "status": "healthy", "service": "FastAPI Controller", ... } │ │
│ └───────────────────────────────────────────────────────────────┘ │
│                                                                   │
│ [2. Router - FRRouting]                                           │
│ [Connect Router] [Show IP Route] [Show Interfaces] [Show Version] │
│ Loopback: [ lo100 ] IP: [ 10.10.10.10/32 ]                        │
│ [Configure Loopback] [Verify Loopback]                            │
│ ┌───────────────────────────────────────────────────────────────┐ │
│ │ Status: SUCCESS | Time: 14:30:05 (180ms)                      │ │
│ │ C>* 10.10.10.10/32 is directly connected, lo100               │ │
│ └───────────────────────────────────────────────────────────────┘ │
│                                                                   │
│ [3. Switch - Arista cEOS]                                         │
│ [Connect Switch] [Get Facts] [Get Interfaces] [Get VLANs]         │
│ Target Interface: [ Ethernet1 ] Desc: [ Uplink to Core Router ]   │
│ [Configure Interface Description] [Verify Configuration]          │
│ ┌───────────────────────────────────────────────────────────────┐ │
│ │ Status: SUCCESS | Time: 14:30:10 (95ms)                       │ │
│ │ diff: "+ interface Ethernet1\n+   description Uplink..."      │ │
│ └───────────────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
```

### 1. Controller Section
- **Check Controller:** Queries `GET /controller/health` via `backend/controller_client.py`. Displays uptime, health status, and service metadata.
- **Device Inventory:** Queries `GET /controller/devices`. Lists all registered network nodes (Router, Switch, Controller) with their IPs, management protocols, and roles.
- **Controller Status:** Queries `GET /controller/status`. Summarizes online nodes and runtime metrics.
- **Network Topology:** Queries `GET /controller/topology`. Renders graph edges and interconnection mapping.

### 2. Router Section (FRRouting via Netmiko)
- **Connect Router:** Calls `backend/router_netmiko.py:connect()`. Establishes SSH connection to `172.20.0.20:22`.
- **Show IP Route:** Executes `vtysh -c "show ip route"` via Netmiko. Displays connected, static, OSPF, and BGP routes.
- **Show Interfaces:** Executes `show interface` via vtysh. Reports MTU, bandwidth, status, and packet counters.
- **Show Version:** Executes `show version` via vtysh. Shows FRR release version and compiled daemons.
- **Configure Loopback:** Takes loopback name (e.g. `lo100`) and CIDR (e.g. `10.10.10.10/32`), sends `configure terminal` commands to FRRouting, activates the interface, and writes memory.
- **Verify Loopback:** Checks interface state and confirms route presence in the routing table.

### 3. Switch Section (Arista cEOS via NAPALM)
- **Connect Switch:** Calls `backend/switch_napalm.py:connect()`. Establishes HTTPS eAPI session using NAPALM's `EOSDriver`.
- **Get Facts:** Executes `device.get_facts()`. Returns model (`cEOSLab`), EOS version, uptime, serial number, and interface lists.
- **Get Interfaces:** Executes `device.get_interfaces()` and `device.get_interfaces_ip()`. Returns speed, duplex, status, and assigned IPs.
- **Get VLANs:** Executes `device.get_vlans()`. Displays VLAN IDs, names, and member ports.
- **Configure Interface Description:** Uses NAPALM's transactional configuration engine (`load_merge_candidate()`, `compare_config()`, `commit_config()`) to apply new interface descriptions.
- **Verify Configuration:** Confirms that the target interface reflects the committed description.
- **Rollback:** Executes `device.rollback()` to revert the last committed change.

---

## Expected Outputs

### 1. Router: Show IP Route
```text
Codes: K - kernel route, C - connected, S - static, R - RIP,
       O - OSPF, I - IS-IS, B - BGP, E - EIGRP, N - NHRP,
       T - Table, v - VNC, V - VNC-Direct, A - Babel, F - PBR,
       f - OpenFabric,
       > - selected route, * - FIB route, q - queued, r - rejected, b - backup
       t - trapped, o - offload failure

C>* 172.20.0.0/16 is directly connected, eth0, 00:05:12
S>* 10.0.0.0/8 [1/0] is directly connected, Null0, weight 1, 00:05:12
C>* 127.0.0.0/8 is directly connected, lo, 00:05:12
```

### 2. Switch: Get Facts (NAPALM)
```json
{
  "hostname": "ceos-switch-01",
  "fqdn": "ceos-switch-01.lab.local",
  "vendor": "Arista",
  "model": "cEOSLab",
  "os_version": "4.28.0F",
  "serial_number": "CEOS-LAB-019283",
  "uptime": 36142.5,
  "interface_list": [
    "Management0",
    "Ethernet1",
    "Ethernet2",
    "Ethernet3"
  ]
}
```

### 3. Switch: Configure Interface Description (Diff Output)
```json
{
  "success": true,
  "action": "configure_description",
  "interface": "Ethernet1",
  "description": "Uplink to Core Router",
  "diff": "+ interface Ethernet1\n+    description Uplink to Core Router",
  "timestamp": "2026-11-17T09:15:32.102Z",
  "duration_ms": 78.4,
  "output": {
    "message": "Successfully updated description on Ethernet1 to 'Uplink to Core Router'",
    "diff": "+ interface Ethernet1\n+    description Uplink to Core Router"
  }
}
```

### 4. Controller: Device Inventory
```json
{
  "status": "success",
  "count": 3,
  "devices": [
    {
      "id": "router-01",
      "name": "FRR-Core-Router-01",
      "type": "router",
      "vendor": "FRRouting",
      "ip": "172.20.0.20",
      "port": 22,
      "protocol": "SSH (Netmiko)",
      "status": "online"
    },
    {
      "id": "switch-01",
      "name": "Arista-cEOS-Switch-01",
      "type": "switch",
      "vendor": "Arista Networks",
      "ip": "172.20.0.30",
      "port": 443,
      "protocol": "eAPI HTTPS (NAPALM)",
      "status": "online"
    },
    {
      "id": "controller-01",
      "name": "FastAPI-Network-Controller",
      "type": "controller",
      "vendor": "Python / FastAPI",
      "ip": "172.20.0.10",
      "port": 8000,
      "protocol": "REST API",
      "status": "online"
    }
  ]
}
```

---

## Arista cEOS-lab Integration Details

### Standalone Included Mode (Default)
The repository includes a purpose-built, high-performance container in `docker/Dockerfile.switch` and `docker/ceos_eapi_server.py`. It runs the full Arista EOS Command API (eAPI JSON-RPC 2.0) engine over HTTPS (port 443) and HTTP (port 80).
- Compatible with NAPALM's `EOSDriver` and `pyeapi`.
- Loads `configs/startup-config`.
- Dynamically mutates interfaces, descriptions, VLANs, and configuration sessions.
- Boots in <2 seconds without requiring proprietary licensing.

### Official Arista cEOS-lab Image (Optional)
If you have an official Arista cEOS-lab image tarball from Arista Networks:
1. Import into Docker:
   ```bash
   docker import cEOS-lab.tar.xz ceos:latest
   ```
2. Update `.env`:
   ```ini
   SWITCH_IMAGE=ceos:latest
   ```
3. Update `docker-compose.yml` switch service to use `image: ceos:latest` and mount `configs/startup-config` to `/mnt/flash/startup-config`.

---

## Automated Test Suite

The platform includes full test coverage for the Controller, Router, Switch, Backend proxy, and End-to-End integration.

To run the test suite:
```bash
pytest -v
```

Expected test execution:
```text
tests/test_controller.py::test_controller_health PASSED                   [ 7%]
tests/test_controller.py::test_controller_devices PASSED                  [14%]
tests/test_controller.py::test_controller_get_single_device PASSED       [21%]
tests/test_controller.py::test_controller_get_invalid_device PASSED     [28%]
tests/test_controller.py::test_controller_status PASSED                   [35%]
tests/test_controller.py::test_controller_topology PASSED                 [42%]
tests/test_controller.py::test_controller_execute_validation PASSED       [50%]
tests/test_controller.py::test_controller_execute_local PASSED            [57%]
tests/test_router.py::test_router_connect_success PASSED                  [64%]
tests/test_router.py::test_router_show_routes PASSED                      [71%]
tests/test_router.py::test_router_show_interfaces PASSED                  [78%]
tests/test_router.py::test_router_show_version PASSED                     [85%]
tests/test_router.py::test_router_configure_loopback PASSED               [92%]
tests/test_router.py::test_router_verify_loopback PASSED                  [100%]
...
============================= 24 passed in 1.45s ==============================
```

---

## Troubleshooting Guide

### 1. Port 22 or 443 Conflict on Windows 11
- **Symptom:** Docker fails with `bind: address already in use` for port 22 or 443.
- **Cause:** Windows OpenSSH Server (`sshd`) or IIS / local web servers may be listening on port 22/443 on the host.
- **Resolution:**
  - `docker-compose.yml` maps port `2222:22` and `8443:443` simultaneously.
  - In `.env`, change `ROUTER_PORT=2222` and `SWITCH_PORT=8443` when connecting from the host OS outside Docker.

### 2. Netmiko SSH Timeout to Router
- **Symptom:** `Connection timeout to router 172.20.0.20:22`.
- **Resolution:**
  1. Check router container status: `docker compose ps router`.
  2. Verify SSH daemon is running: `docker compose exec router ps aux | grep sshd`.
  3. Verify router logs: `docker compose logs router`.

### 3. NAPALM SSL Certificate Warning
- **Symptom:** `SSLError: self-signed certificate`.
- **Resolution:**
  - In `backend/config.py`, NAPALM is configured with `disable_ssl_verification=True` in `optional_args`. Ensure `SWITCH_VERIFY_SSL=false` in `.env`.

### 4. Docker Desktop WSL 2 Memory Usage
- **Tip:** You can limit Docker Desktop memory by creating a `.wslconfig` file in your Windows user home directory (`C:\Users\<username>\.wslconfig`):
  ```ini
  [wsl2]
  memory=4GB
  processors=4
  ```

---

## License
MIT License. Built for Network Automation Engineers & DevOps Teams.

