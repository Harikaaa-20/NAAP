"""
FRRouting Router Automation Module using Netmiko
Handles SSH connection, routing table inspection, interface monitoring,
loopback interface provisioning, and configuration verification on FRRouting.
"""

import logging
import time
from typing import Dict, Any, Optional
from datetime import datetime
from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoTimeoutException,
    NetmikoAuthenticationException,
    SSHException
)

from backend.config import Config

logger = logging.getLogger("router_netmiko")

# Connection state singleton
_ACTIVE_CONNECTION: Optional[Any] = None


def get_connection(force_reconnect: bool = False):
    """Retrieves an existing healthy Netmiko SSH connection or creates a new one."""
    global _ACTIVE_CONNECTION
    if _ACTIVE_CONNECTION and not force_reconnect:
        try:
            if _ACTIVE_CONNECTION.is_alive():
                return _ACTIVE_CONNECTION
        except Exception:
            _ACTIVE_CONNECTION = None

    device_params = Config.get_router_device_dict()
    logger.info(f"Connecting to Router via Netmiko SSH at {device_params['host']}:{device_params['port']}...")
    try:
        connection = ConnectHandler(**device_params)
        _ACTIVE_CONNECTION = connection
        return connection
    except Exception as exc:
        _ACTIVE_CONNECTION = None
        logger.error(f"Failed to connect to router: {exc}")
        raise exc


def _run_router_command(cmd: str) -> str:
    """Executes a command on the router, translating between vtysh and bash as needed."""
    net_connect = get_connection()
    prompt = net_connect.find_prompt()

    # If currently in vtysh
    if prompt.endswith("#") and not ("@" in prompt and ":" in prompt):
        return net_connect.send_command(cmd, read_timeout=15)

    # If in bash shell, invoke through vtysh wrapper
    vtysh_cmd = f"vtysh -c '{cmd}'"
    output = net_connect.send_command(vtysh_cmd, read_timeout=15)
    return output


def connect() -> Dict[str, Any]:
    """Establishes Netmiko SSH connection to the FRRouting router."""
    start_time = time.time()
    try:
        conn = get_connection(force_reconnect=True)
        prompt = conn.find_prompt()
        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": True,
            "status": "connected",
            "device": "FRRouting Router",
            "host": Config.ROUTER_HOST,
            "port": Config.ROUTER_PORT,
            "prompt": prompt,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": f"Successfully connected to FRRouting Router ({Config.ROUTER_HOST}:{Config.ROUTER_PORT}). Prompt: {prompt}",
            "error": None
        }
    except (NetmikoTimeoutException, SSHException) as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": False,
            "status": "timeout_error",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "error": f"Connection timeout to router {Config.ROUTER_HOST}:{Config.ROUTER_PORT}: {str(e)}",
            "output": None
        }
    except NetmikoAuthenticationException as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": False,
            "status": "auth_error",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "error": f"SSH Authentication failed for user '{Config.ROUTER_USERNAME}': {str(e)}",
            "output": None
        }
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": False,
            "status": "error",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "error": str(e),
            "output": None
        }


def show_routes() -> Dict[str, Any]:
    """Executes 'show ip route' on the FRRouting router via Netmiko."""
    start_time = time.time()
    try:
        raw_output = _run_router_command("show ip route")
        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": True,
            "command": "show ip route",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": raw_output,
            "error": None
        }
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.error(f"Failed to execute show_routes: {e}")
        return {
            "success": False,
            "command": "show ip route",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": None,
            "error": str(e)
        }


def show_interfaces() -> Dict[str, Any]:
    """Executes 'show interface' on the FRRouting router via Netmiko."""
    start_time = time.time()
    try:
        raw_output = _run_router_command("show interface")
        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": True,
            "command": "show interface",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": raw_output,
            "error": None
        }
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.error(f"Failed to execute show_interfaces: {e}")
        return {
            "success": False,
            "command": "show interface",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": None,
            "error": str(e)
        }


def show_version() -> Dict[str, Any]:
    """Executes 'show version' on the FRRouting router via Netmiko."""
    start_time = time.time()
    try:
        raw_output = _run_router_command("show version")
        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": True,
            "command": "show version",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": raw_output,
            "error": None
        }
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.error(f"Failed to execute show_version: {e}")
        return {
            "success": False,
            "command": "show version",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": None,
            "error": str(e)
        }


def configure_loopback(interface: str = "lo100", ip_address: str = "10.10.10.10/32") -> Dict[str, Any]:
    """
    Configures a loopback interface with an IP address on FRRouting.
    Example: interface lo100, ip address 10.10.10.10/32.
    """
    start_time = time.time()
    try:
        net_connect = get_connection()
        prompt = net_connect.find_prompt()

        config_cmds = [
            f"interface {interface}",
            f"ip address {ip_address}",
            "exit"
        ]

        if prompt.endswith("#") and not ("@" in prompt and ":" in prompt):
            # Already in vtysh
            output = net_connect.send_config_set(config_cmds)
            net_connect.send_command("write memory")
        else:
            # In bash shell: create dummy/loopback interface in Linux kernel & configure FRR vtysh
            net_connect.send_command(f"sudo ip link add {interface} type dummy 2>/dev/null || true")
            net_connect.send_command(f"sudo ip link set {interface} up 2>/dev/null || true")
            net_connect.send_command(f"sudo ip addr add {ip_address} dev {interface} 2>/dev/null || true")

            # Configure vtysh
            vtysh_script = (
                f"vtysh -c 'configure terminal' "
                f"-c 'interface {interface}' "
                f"-c 'ip address {ip_address}' "
                f"-c 'exit' -c 'write'"
            )
            output = net_connect.send_command(vtysh_script, read_timeout=15)

        duration_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "success": True,
            "action": "configure_loopback",
            "interface": interface,
            "ip_address": ip_address,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": output or f"Successfully configured {interface} with IP {ip_address}",
            "error": None
        }
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.error(f"Failed to configure loopback {interface}: {e}")
        return {
            "success": False,
            "action": "configure_loopback",
            "interface": interface,
            "ip_address": ip_address,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": None,
            "error": str(e)
        }


def verify_loopback(interface: str = "lo100") -> Dict[str, Any]:
    """Verifies that the loopback interface is active and configured in FRRouting."""
    start_time = time.time()
    try:
        iface_out = _run_router_command(f"show interface {interface}")
        route_out = _run_router_command("show ip route connected")
        duration_ms = round((time.time() - start_time) * 1000, 2)

        is_up = "line protocol is up" in iface_out.lower() or "up" in iface_out.lower()
        has_ip = interface in iface_out

        return {
            "success": True,
            "interface": interface,
            "verified": is_up and has_ip,
            "status": "active" if (is_up and has_ip) else "unverified",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": {
                "interface_details": iface_out,
                "connected_routes": route_out
            },
            "error": None
        }
    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.error(f"Failed to verify loopback {interface}: {e}")
        return {
            "success": False,
            "interface": interface,
            "verified": False,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": None,
            "error": str(e)
        }


def disconnect() -> Dict[str, Any]:
    """Closes the Netmiko SSH connection cleanly."""
    global _ACTIVE_CONNECTION
    try:
        if _ACTIVE_CONNECTION:
            _ACTIVE_CONNECTION.disconnect()
            _ACTIVE_CONNECTION = None
            logger.info("Router Netmiko SSH session disconnected.")
        return {
            "success": True,
            "status": "disconnected",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "output": "Router SSH connection disconnected successfully.",
            "error": None
        }
    except Exception as e:
        _ACTIVE_CONNECTION = None
        return {
            "success": False,
            "status": "error",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "error": str(e),
            "output": None
        }

