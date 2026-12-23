"""
Unit and Integration Tests for FastAPI Network Controller
"""

import pytest
from fastapi.testclient import TestClient
from controller.main import app

client = TestClient(app)


def test_controller_health():
    """Verify /health endpoint returns 200 and healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "FastAPI Network Controller"
    assert "uptime_seconds" in data
    assert "timestamp" in data


def test_controller_devices():
    """Verify /devices endpoint returns complete device inventory."""
    response = client.get("/devices")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["count"] >= 3
    device_ids = [d["id"] for d in data["devices"]]
    assert "router-01" in device_ids
    assert "switch-01" in device_ids
    assert "controller-01" in device_ids


def test_controller_get_single_device():
    """Verify /devices/{device_id} retrieves specific device details."""
    response = client.get("/devices/router-01")
    assert response.status_code == 200
    data = response.json()
    assert data["device"]["id"] == "router-01"
    assert data["device"]["type"] == "router"
    assert data["device"]["vendor"] == "FRRouting"


def test_controller_get_invalid_device():
    """Verify /devices/{invalid} returns 404."""
    response = client.get("/devices/non-existent-device")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_controller_status():
    """Verify /status endpoint returns operational status and summary."""
    response = client.get("/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "operational"
    assert data["total_devices"] >= 3
    assert len(data["devices"]) >= 3


def test_controller_topology():
    """Verify /topology endpoint returns nodes and links."""
    response = client.get("/topology")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    topo = data["topology"]
    assert "nodes" in topo
    assert "links" in topo
    assert len(topo["nodes"]) >= 3
    assert len(topo["links"]) >= 3


def test_controller_execute_validation():
    """Verify input validation for /execute endpoint."""
    # Missing action and device_id
    response = client.post("/execute", json={})
    assert response.status_code == 422  # Unprocessable Entity (Pydantic validation)


def test_controller_execute_local():
    """Verify /execute endpoint with controller local action."""
    payload = {
        "device_id": "controller-01",
        "action": "self_test",
        "params": {"test_param": "value123"}
    }
    response = client.post("/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["device_id"] == "controller-01"
    assert data["action"] == "self_test"

