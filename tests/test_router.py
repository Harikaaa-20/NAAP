"""
Unit Tests for FRRouting Router Automation Module (Netmiko)
"""

import pytest
from unittest.mock import MagicMock, patch
from backend import router_netmiko


@pytest.fixture
def mock_netmiko_conn():
    mock_conn = MagicMock()
    mock_conn.find_prompt.return_value = "frr-router-01#"
    mock_conn.is_alive.return_value = True
    mock_conn.send_command.return_value = "mock command output"
    mock_conn.send_config_set.return_value = "mock config output"
    return mock_conn


def test_router_connect_success(mock_netmiko_conn):
    """Test successful Netmiko connection to router."""
    with patch("backend.router_netmiko.ConnectHandler", return_value=mock_netmiko_conn):
        res = router_netmiko.connect()
        assert res["success"] is True
        assert res["status"] == "connected"
        assert "frr-router-01" in res["prompt"]


def test_router_show_routes(mock_netmiko_conn):
    """Test show_routes executes 'show ip route'."""
    route_output = """
Codes: K - kernel route, C - connected, S - static, O - OSPF, B - BGP
C>* 172.20.0.0/16 is directly connected, eth0
S>* 10.0.0.0/8 [1/0] is directly connected, Null0
"""
    mock_netmiko_conn.send_command.return_value = route_output
    with patch("backend.router_netmiko.get_connection", return_value=mock_netmiko_conn):
        res = router_netmiko.show_routes()
        assert res["success"] is True
        assert res["command"] == "show ip route"
        assert "172.20.0.0/16" in res["output"]


def test_router_show_interfaces(mock_netmiko_conn):
    """Test show_interfaces executes 'show interface'."""
    iface_output = """
Interface eth0 is up, line protocol is up
  inet 172.20.0.20/16
Interface lo is up, line protocol is up
  inet 127.0.0.1/8
"""
    mock_netmiko_conn.send_command.return_value = iface_output
    with patch("backend.router_netmiko.get_connection", return_value=mock_netmiko_conn):
        res = router_netmiko.show_interfaces()
        assert res["success"] is True
        assert "eth0" in res["output"]


def test_router_show_version(mock_netmiko_conn):
    """Test show_version executes 'show version'."""
    ver_output = "FRRouting 8.5.2 (frr-router-01) on Linux"
    mock_netmiko_conn.send_command.return_value = ver_output
    with patch("backend.router_netmiko.get_connection", return_value=mock_netmiko_conn):
        res = router_netmiko.show_version()
        assert res["success"] is True
        assert "FRRouting" in res["output"]


def test_router_configure_loopback(mock_netmiko_conn):
    """Test configure_loopback sends interface and ip commands."""
    with patch("backend.router_netmiko.get_connection", return_value=mock_netmiko_conn):
        res = router_netmiko.configure_loopback(interface="lo100", ip_address="10.10.10.10/32")
        assert res["success"] is True
        assert res["interface"] == "lo100"
        assert res["ip_address"] == "10.10.10.10/32"


def test_router_verify_loopback(mock_netmiko_conn):
    """Test verify_loopback checks interface status."""
    mock_netmiko_conn.send_command.return_value = "Interface lo100 is up, line protocol is up\n inet 10.10.10.10/32"
    with patch("backend.router_netmiko.get_connection", return_value=mock_netmiko_conn):
        res = router_netmiko.verify_loopback("lo100")
        assert res["success"] is True
        assert res["verified"] is True
        assert res["status"] == "active"


def test_router_disconnect(mock_netmiko_conn):
    """Test disconnect closes Netmiko connection cleanly."""
    router_netmiko._ACTIVE_CONNECTION = mock_netmiko_conn
    res = router_netmiko.disconnect()
    assert res["success"] is True
    assert res["status"] == "disconnected"
    mock_netmiko_conn.disconnect.assert_called_once()

