"""
Unit Tests for Arista cEOS Switch Automation Module (NAPALM)
"""

import pytest
from unittest.mock import MagicMock, patch
from backend import switch_napalm


@pytest.fixture
def mock_napalm_device():
    dev = MagicMock()
    dev.is_alive.return_value = True
    dev.get_facts.return_value = {
        "hostname": "ceos-switch-01",
        "vendor": "Arista",
        "model": "cEOSLab",
        "os_version": "4.28.0F",
        "serial_number": "CEOS-LAB-019283",
        "uptime": 3600.0,
        "interface_list": ["Management0", "Ethernet1", "Ethernet2", "Ethernet3"]
    }
    dev.get_interfaces.return_value = {
        "Ethernet1": {
            "description": "Link to FRR Router",
            "is_up": True,
            "is_enabled": True,
            "speed": 10000,
            "mtu": 1500,
            "mac_address": "00:1c:73:a1:b2:01"
        }
    }
    dev.get_interfaces_ip.return_value = {
        "Ethernet1": {"ipv4": {"10.0.1.1": {"prefix_length": 24}}}
    }
    dev.get_vlans.return_value = {
        "10": {"name": "DATA_VLAN", "interfaces": ["Ethernet1"]},
        "20": {"name": "VOICE_VLAN", "interfaces": ["Ethernet2"]}
    }
    dev.compare_config.return_value = "+ description Uplink to Core Router"
    return dev


def test_switch_connect(mock_napalm_device):
    """Test successful NAPALM connection to switch."""
    with patch("backend.switch_napalm.get_device", return_value=mock_napalm_device):
        res = switch_napalm.connect()
        assert res["success"] is True
        assert res["status"] == "connected"
        assert res["vendor"] == "Arista"
        assert res["hostname"] == "ceos-switch-01"


def test_switch_facts(mock_napalm_device):
    """Test switch facts retrieval via NAPALM."""
    with patch("backend.switch_napalm.get_device", return_value=mock_napalm_device):
        res = switch_napalm.facts()
        assert res["success"] is True
        assert res["action"] == "get_facts"
        assert res["output"]["model"] == "cEOSLab"
        assert res["output"]["serial_number"] == "CEOS-LAB-019283"


def test_switch_interfaces(mock_napalm_device):
    """Test switch interfaces retrieval via NAPALM."""
    with patch("backend.switch_napalm.get_device", return_value=mock_napalm_device):
        res = switch_napalm.interfaces()
        assert res["success"] is True
        assert res["action"] == "get_interfaces"
        assert "Ethernet1" in res["output"]
        assert res["output"]["Ethernet1"]["description"] == "Link to FRR Router"


def test_switch_vlans(mock_napalm_device):
    """Test switch VLAN retrieval via NAPALM."""
    with patch("backend.switch_napalm.get_device", return_value=mock_napalm_device):
        res = switch_napalm.vlans()
        assert res["success"] is True
        assert res["action"] == "get_vlans"
        assert "10" in res["output"]
        assert res["output"]["10"]["name"] == "DATA_VLAN"


def test_switch_configure_description(mock_napalm_device):
    """Test configure_description pipeline (load_merge, compare, commit)."""
    with patch("backend.switch_napalm.get_device", return_value=mock_napalm_device):
        res = switch_napalm.configure_description(
            interface="Ethernet1",
            description="Uplink to Core Router"
        )
        assert res["success"] is True
        assert res["interface"] == "Ethernet1"
        mock_napalm_device.load_merge_candidate.assert_called_once()
        mock_napalm_device.compare_config.assert_called_once()
        mock_napalm_device.commit_config.assert_called_once()


def test_switch_verify(mock_napalm_device):
    """Test verify configuration on switch."""
    with patch("backend.switch_napalm.get_device", return_value=mock_napalm_device):
        res = switch_napalm.verify("Ethernet1")
        assert res["success"] is True
        assert res["verified"] is True
        assert res["output"]["interface"] == "Ethernet1"


def test_switch_rollback(mock_napalm_device):
    """Test rollback configuration."""
    with patch("backend.switch_napalm.get_device", return_value=mock_napalm_device):
        res = switch_napalm.rollback()
        assert res["success"] is True
        assert res["action"] == "rollback"
        mock_napalm_device.rollback.assert_called_once()


def test_switch_disconnect(mock_napalm_device):
    """Test disconnect closes NAPALM session."""
    switch_napalm._ACTIVE_DEVICE = mock_napalm_device
    res = switch_napalm.disconnect()
    assert res["success"] is True
    assert res["status"] == "disconnected"
    mock_napalm_device.close.assert_called_once()

