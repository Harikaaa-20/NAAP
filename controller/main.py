"""
FastAPI Network Controller Service
Provides centralized network device inventory, health monitoring,
topology graph mapping, and command execution endpoints.
"""

import os
import sys
import time
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [Controller] %(message)s'
)
logger = logging.getLogger("controller")

START_TIME = time.time()

app = FastAPI(
    title="SD-WAN Network Automation Controller",
    description="Centralized REST API for Network Device Inventory, Topology, and Automation Execution",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request Logging Middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    client_host = request.client.host if request.client else "unknown"
    logger.info(f"Incoming {request.method} {request.url.path} from {client_host}")
    try:
        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000
        logger.info(
            f"Completed {request.method} {request.url.path} "
            f"status={response.status_code} duration={process_time:.2f}ms"
        )
        return response
    except Exception as exc:
        process_time = (time.time() - start_time) * 1000
        logger.error(
            f"Failed {request.method} {request.url.path} "
            f"error={str(exc)} duration={process_time:.2f}ms", exc_info=True
        )
        raise exc


# Pydantic Schemas
class DeviceModel(BaseModel):
    id: str
    name: str
    type: str  # router, switch, controller
    vendor: str
    ip: str
    port: int
    protocol: str
    status: str = "active"
    description: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ExecuteRequest(BaseModel):
    device_id: str = Field(..., description="Target device ID (e.g. router-01 or switch-01)")
    action: str = Field(..., description="Action to perform (e.g. show_routes, get_facts, configure_loopback)")
    params: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Action parameters")


class ExecuteResponse(BaseModel):
    success: bool
    device_id: str
    action: str
    status: str
    timestamp: str
    duration_ms: float
    output: Any
    error: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    service: str
    version: str
    uptime_seconds: float


# Device Inventory Database
DEVICES_INVENTORY: Dict[str, Dict[str, Any]] = {
    "router-01": {
        "id": "router-01",
        "name": "FRR-Core-Router-01",
        "type": "router",
        "vendor": "FRRouting",
        "model": "FRR v8.5.2",
        "ip": os.getenv("ROUTER_HOST", "172.20.0.20"),
        "port": int(os.getenv("ROUTER_PORT", "22")),
        "protocol": "SSH (Netmiko)",
        "status": "online",
        "description": "Core BGP/OSPF Router running FRRouting on Alpine Linux",
        "metadata": {
            "os": "Alpine Linux / FRR",
            "asn": 65001,
            "interfaces": ["eth0", "lo", "lo100"],
            "daemons": ["zebra", "bgpd", "ospfd", "staticd"]
        }
    },
    "switch-01": {
        "id": "switch-01",
        "name": "Arista-cEOS-Switch-01",
        "type": "switch",
        "vendor": "Arista Networks",
        "model": "cEOSLab",
        "ip": os.getenv("SWITCH_HOST", "172.20.0.30"),
        "port": int(os.getenv("SWITCH_PORT", "443")),
        "protocol": "eAPI HTTPS (NAPALM)",
        "status": "online",
        "description": "Enterprise Top-of-Rack Switch running Arista EOS eAPI",
        "metadata": {
            "os": "Arista EOS",
            "vlans": [1, 10, 20, 30],
            "interfaces": ["Management0", "Ethernet1", "Ethernet2", "Ethernet3"],
            "api": "eAPI JSON-RPC 2.0"
        }
    },
    "controller-01": {
        "id": "controller-01",
        "name": "FastAPI-Network-Controller",
        "type": "controller",
        "vendor": "Python / FastAPI",
        "model": "v1.0.0",
        "ip": os.getenv("CONTROLLER_HOST", "172.20.0.10"),
        "port": int(os.getenv("CONTROLLER_PORT", "8000")),
        "protocol": "REST API",
        "status": "online",
        "description": "SD-WAN Network Automation Orchestrator & Inventory Controller",
        "metadata": {
            "framework": "FastAPI / Uvicorn",
            "managed_devices": 2
        }
    }
}


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def get_health():
    """Health status and uptime of the FastAPI Controller service."""
    uptime = time.time() - START_TIME
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat() + "Z",
        service="FastAPI Network Controller",
        version="1.0.0",
        uptime_seconds=round(uptime, 2)
    )


@app.get("/devices", tags=["Inventory"])
async def get_devices():
    """Returns the complete network device inventory."""
    return {
        "status": "success",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "count": len(DEVICES_INVENTORY),
        "devices": list(DEVICES_INVENTORY.values())
    }


@app.get("/devices/{device_id}", tags=["Inventory"])
async def get_device(device_id: str):
    """Retrieve details for a specific device in the inventory."""
    device = DEVICES_INVENTORY.get(device_id)
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device '{device_id}' not found in inventory."
        )
    return {
        "status": "success",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "device": device
    }


@app.get("/status", tags=["Monitoring"])
async def get_status():
    """Comprehensive status of the controller and all managed network nodes."""
    uptime = time.time() - START_TIME
    devices_summary = []

    for d_id, d_data in DEVICES_INVENTORY.items():
        devices_summary.append({
            "id": d_id,
            "name": d_data["name"],
            "type": d_data["type"],
            "ip": d_data["ip"],
            "port": d_data["port"],
            "status": d_data["status"],
            "protocol": d_data["protocol"]
        })

    return {
        "status": "operational",
        "controller_uptime_seconds": round(uptime, 2),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "total_devices": len(DEVICES_INVENTORY),
        "online_devices": len([d for d in DEVICES_INVENTORY.values() if d["status"] == "online"]),
        "devices": devices_summary,
        "environment": {
            "python_version": sys.version.split()[0],
            "os": os.name
        }
    }


@app.get("/topology", tags=["Topology"])
async def get_topology():
    """Returns the network topology graph with nodes and edges."""
    nodes = [
        {
            "id": "controller-01",
            "label": "FastAPI Controller",
            "group": "controller",
            "ip": os.getenv("CONTROLLER_HOST", "172.20.0.10"),
            "role": "Management & Orchestration"
        },
        {
            "id": "router-01",
            "label": "FRRouting Router",
            "group": "router",
            "ip": os.getenv("ROUTER_HOST", "172.20.0.20"),
            "role": "BGP / OSPF Core Gateway"
        },
        {
            "id": "switch-01",
            "label": "Arista cEOS Switch",
            "group": "switch",
            "ip": os.getenv("SWITCH_HOST", "172.20.0.30"),
            "role": "ToR VLAN & Access Switch"
        },
        {
            "id": "dashboard-01",
            "label": "Flask Dashboard",
            "group": "dashboard",
            "ip": "172.20.0.40",
            "role": "User Interface & Portal"
        }
    ]

    links = [
        {
            "source": "dashboard-01",
            "target": "controller-01",
            "type": "REST API",
            "port": "8000/TCP",
            "status": "connected"
        },
        {
            "source": "dashboard-01",
            "target": "router-01",
            "type": "Netmiko SSH",
            "port": "22/TCP",
            "status": "connected"
        },
        {
            "source": "dashboard-01",
            "target": "switch-01",
            "type": "NAPALM eAPI",
            "port": "443/TCP",
            "status": "connected"
        },
        {
            "source": "router-01",
            "target": "switch-01",
            "type": "BGP / VLAN Trunk",
            "port": "Ethernet1 <-> eth0",
            "status": "connected",
            "subnet": "172.20.0.0/16"
        }
    ]

    return {
        "status": "success",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "topology": {
            "network_name": "SD-WAN Bridge Fabric",
            "subnet": "172.20.0.0/16",
            "nodes": nodes,
            "links": links
        }
    }


@app.post("/execute", response_model=ExecuteResponse, tags=["Automation"])
async def execute_operation(payload: ExecuteRequest):
    """
    Execute network operations through the Controller.
    Dispatches to router or switch drivers or returns execution receipt.
    """
    start_t = time.time()
    device_id = payload.device_id
    action = payload.action
    params = payload.params or {}

    if device_id not in DEVICES_INVENTORY:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device '{device_id}' does not exist in inventory."
        )

    device = DEVICES_INVENTORY[device_id]
    logger.info(f"Executing action '{action}' on device '{device_id}' with params: {params}")

    try:
        # Dynamically dispatch based on device and action
        if device["type"] == "router":
            # Router execution dispatch
            from backend import router_netmiko
            if action == "show_routes":
                res = router_netmiko.show_routes()
            elif action == "show_interfaces":
                res = router_netmiko.show_interfaces()
            elif action == "show_version":
                res = router_netmiko.show_version()
            elif action == "configure_loopback":
                iface = params.get("interface", "lo100")
                ip_addr = params.get("ip_address", "10.10.10.10/32")
                res = router_netmiko.configure_loopback(iface, ip_addr)
            elif action == "verify_loopback":
                iface = params.get("interface", "lo100")
                res = router_netmiko.verify_loopback(iface)
            elif action == "connect":
                res = router_netmiko.connect()
            else:
                raise ValueError(f"Unsupported router action: '{action}'")

            duration = (time.time() - start_t) * 1000
            return ExecuteResponse(
                success=res.get("success", False),
                device_id=device_id,
                action=action,
                status="success" if res.get("success", False) else "error",
                timestamp=datetime.utcnow().isoformat() + "Z",
                duration_ms=round(duration, 2),
                output=res.get("data") or res.get("output"),
                error=res.get("error")
            )

        elif device["type"] == "switch":
            # Switch execution dispatch
            from backend import switch_napalm
            if action == "get_facts":
                res = switch_napalm.facts()
            elif action == "get_interfaces":
                res = switch_napalm.interfaces()
            elif action == "get_vlans":
                res = switch_napalm.vlans()
            elif action == "configure_description":
                iface = params.get("interface", "Ethernet1")
                desc = params.get("description", "Uplink to Core Router")
                res = switch_napalm.configure_description(iface, desc)
            elif action == "verify":
                iface = params.get("interface", "Ethernet1")
                res = switch_napalm.verify(iface)
            elif action == "connect":
                res = switch_napalm.connect()
            elif action == "rollback":
                res = switch_napalm.rollback()
            else:
                raise ValueError(f"Unsupported switch action: '{action}'")

            duration = (time.time() - start_t) * 1000
            return ExecuteResponse(
                success=res.get("success", False),
                device_id=device_id,
                action=action,
                status="success" if res.get("success", False) else "error",
                timestamp=datetime.utcnow().isoformat() + "Z",
                duration_ms=round(duration, 2),
                output=res.get("data") or res.get("output"),
                error=res.get("error")
            )

        elif device["type"] == "controller":
            # Controller local actions
            duration = (time.time() - start_t) * 1000
            return ExecuteResponse(
                success=True,
                device_id=device_id,
                action=action,
                status="success",
                timestamp=datetime.utcnow().isoformat() + "Z",
                duration_ms=round(duration, 2),
                output={"message": f"Controller executed local task: {action}", "params": params},
                error=None
            )

        else:
            raise ValueError(f"Unknown device type: {device['type']}")

    except Exception as exc:
        duration = (time.time() - start_t) * 1000
        logger.error(f"Execution error on {device_id} ({action}): {exc}", exc_info=True)
        return ExecuteResponse(
            success=False,
            device_id=device_id,
            action=action,
            status="error",
            timestamp=datetime.utcnow().isoformat() + "Z",
            duration_ms=round(duration, 2),
            output=None,
            error=str(exc)
        )


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("CONTROLLER_HOST", "0.0.0.0")
    port = int(os.getenv("CONTROLLER_PORT", "8000"))
    uvicorn.run("controller.main:app", host=host, port=port, reload=True)

