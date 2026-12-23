"""
Unit and Integration Tests for Flask Dashboard and API Proxy
"""

import pytest
from unittest.mock import patch
from backend.app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_dashboard_index_route(client):
    """Test dashboard index page renders HTML successfully."""
    response = client.get("/")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    assert "Network Automation Platform" in html
    assert "Controller" in html
    assert "Router" in html
    assert "Switch" in html


def test_flask_controller_health(client):
    """Test /controller/health proxy endpoint."""
    mock_health = {
        "success": True,
        "status_code": 200,
        "data": {"status": "healthy", "service": "FastAPI Network Controller"}
    }
    with patch("backend.controller_client.health", return_value=mock_health):
        response = client.get("/controller/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["data"]["status"] == "healthy"


def test_flask_router_routes(client):
    """Test /router/routes proxy endpoint."""
    mock_routes = {
        "success": True,
        "command": "show ip route",
        "output": "C>* 172.20.0.0/16 is directly connected, eth0"
    }
    with patch("backend.router_netmiko.show_routes", return_value=mock_routes):
        response = client.get("/router/routes")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "172.20.0.0/16" in data["output"]


def test_flask_router_configure_loopback(client):
    """Test /router/configure-loopback proxy endpoint."""
    mock_cfg = {
        "success": True,
        "action": "configure_loopback",
        "interface": "lo100",
        "ip_address": "10.10.10.10/32"
    }
    with patch("backend.router_netmiko.configure_loopback", return_value=mock_cfg):
        response = client.post("/router/configure-loopback", json={
            "interface": "lo100",
            "ip_address": "10.10.10.10/32"
        })
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["interface"] == "lo100"


def test_flask_switch_facts(client):
    """Test /switch/facts proxy endpoint."""
    mock_facts = {
        "success": True,
        "action": "get_facts",
        "output": {"model": "cEOSLab", "vendor": "Arista"}
    }
    with patch("backend.switch_napalm.facts", return_value=mock_facts):
        response = client.get("/switch/facts")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["output"]["model"] == "cEOSLab"


def test_flask_switch_configure_description(client):
    """Test /switch/configure-description proxy endpoint."""
    mock_desc = {
        "success": True,
        "action": "configure_description",
        "interface": "Ethernet1",
        "description": "Test Uplink"
    }
    with patch("backend.switch_napalm.configure_description", return_value=mock_desc):
        response = client.post("/switch/configure-description", json={
            "interface": "Ethernet1",
            "description": "Test Uplink"
        })
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["interface"] == "Ethernet1"


def test_flask_analytics_telemetry(client):
    """Test Cisco DNA /analytics/telemetry endpoint."""
    response = client.get("/analytics/telemetry")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "success"
    assert "overall_health_score" in data
    assert "traffic_timeline" in data
    assert "device_health" in data

