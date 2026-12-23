"""
End-to-End Integration Tests
Validates the complete chain:
- FastAPI Controller REST API
- Netmiko SSH Router Automation
- NAPALM EOS Switch Automation
- Flask Dashboard Orchestration
"""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from controller.main import app as fastapi_app
from backend.app import app as flask_app
from backend import controller_client, router_netmiko, switch_napalm

fastapi_client = TestClient(fastapi_app)


class TestFullSystemIntegration:
    """End-to-end integration test suite."""

    def test_e2e_controller_inventory_to_execution(self):
        """1. Verify inventory query, then execute automation action through Controller."""
        # Query devices
        dev_resp = fastapi_client.get("/devices")
        assert dev_resp.status_code == 200
        devices = dev_resp.json()["devices"]
        assert len(devices) >= 3

        # Execute router command via controller dispatch
        mock_router_routes = {
            "success": True,
            "command": "show ip route",
            "output": "C>* 172.20.0.0/16 is directly connected, eth0"
        }
        with patch("backend.router_netmiko.show_routes", return_value=mock_router_routes):
            exec_resp = fastapi_client.post("/execute", json={
                "device_id": "router-01",
                "action": "show_routes",
                "params": {}
            })
            assert exec_resp.status_code == 200
            data = exec_resp.json()
            assert data["success"] is True
            assert data["device_id"] == "router-01"
            assert "172.20.0.0/16" in data["output"]

    def test_e2e_router_provision_and_verify_pipeline(self):
        """2. Verify Router configuration lifecycle: Configure Loopback -> Verify Loopback."""
        mock_conn = MagicMock()
        mock_conn.find_prompt.return_value = "frr-router-01#"
        mock_conn.is_alive.return_value = True
        mock_conn.send_config_set.return_value = "Configured"
        mock_conn.send_command.side_effect = [
            "Configuration saved",                                                 # write memory
            "Interface lo100 is up, line protocol is up\n  inet 10.10.10.10/32",  # show interface
            "C>* 10.10.10.10/32 is directly connected, lo100"                      # show ip route connected
        ]

        with patch("backend.router_netmiko.get_connection", return_value=mock_conn):
            # Step A: Provision loopback
            cfg_res = router_netmiko.configure_loopback(interface="lo100", ip_address="10.10.10.10/32")
            assert cfg_res["success"] is True
            assert cfg_res["interface"] == "lo100"

            # Step B: Verify loopback
            vfy_res = router_netmiko.verify_loopback(interface="lo100")
            assert vfy_res["success"] is True
            assert vfy_res["verified"] is True
            assert vfy_res["status"] == "active"

    def test_e2e_switch_napalm_provision_and_verify_pipeline(self):
        """3. Verify Switch configuration lifecycle: Load Merge -> Compare -> Commit -> Verify."""
        mock_device = MagicMock()
        mock_device.is_alive.return_value = True
        mock_device.compare_config.return_value = "+ interface Ethernet1\n+    description Production Core Uplink"
        mock_device.get_interfaces.return_value = {
            "Ethernet1": {
                "description": "Production Core Uplink",
                "is_up": True,
                "is_enabled": True,
                "speed": 10000,
                "mtu": 1500,
                "mac_address": "00:1c:73:a1:b2:01"
            }
        }

        with patch("backend.switch_napalm.get_device", return_value=mock_device):
            # Step A: Configure description
            cfg_res = switch_napalm.configure_description(
                interface="Ethernet1",
                description="Production Core Uplink"
            )
            assert cfg_res["success"] is True
            assert cfg_res["interface"] == "Ethernet1"
            mock_device.load_merge_candidate.assert_called_once()
            mock_device.commit_config.assert_called_once()

            # Step B: Verify configuration
            vfy_res = switch_napalm.verify(interface="Ethernet1")
            assert vfy_res["success"] is True
            assert vfy_res["verified"] is True
            assert vfy_res["output"]["description"] == "Production Core Uplink"

    def test_e2e_dashboard_to_backend_dispatch(self):
        """4. Verify Flask dashboard API dispatching requests to controller, router, and switch."""
        flask_app.config["TESTING"] = True
        with flask_app.test_client() as client:
            # Query Controller via Flask
            with patch("backend.controller_client.status", return_value={"success": True, "data": {"status": "operational"}}):
                res = client.get("/controller/status")
                assert res.status_code == 200
                assert res.get_json()["success"] is True

            # Query Router via Flask
            with patch("backend.router_netmiko.show_version", return_value={"success": True, "output": "FRR 8.5.2"}):
                res = client.get("/router/version")
                assert res.status_code == 200
                assert res.get_json()["success"] is True

            # Query Switch via Flask
            with patch("backend.switch_napalm.facts", return_value={"success": True, "output": {"vendor": "Arista"}}):
                res = client.get("/switch/facts")
                assert res.status_code == 200
                assert res.get_json()["success"] is True

