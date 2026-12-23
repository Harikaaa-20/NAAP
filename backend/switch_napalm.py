        try:
            if dev is not None:
                dev.discard_config()
        except Exception:
            logger.exception("Failed to discard candidate configuration.")

        return {
            "success": False,
            "action": "configure_description",
            "interface": interface,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "error": str(e),
            "output": None,
        }


def verify(interface: str = "Ethernet1") -> Dict[str, Any]:
    """Verifies interface presence and returns its details."""
    start_time = time.time()

    try:
        dev = get_device()
        ifaces = dev.get_interfaces()
        duration_ms = round((time.time() - start_time) * 1000, 2)

        if interface in ifaces:
            iface_info = ifaces[interface]

            return {
                "success": True,
                "interface": interface,
                "verified": True,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "duration_ms": duration_ms,
                "output": {
                    "interface": interface,
                    "description": iface_info.get("description"),
                    "is_up": iface_info.get("is_up"),
                    "is_enabled": iface_info.get("is_enabled"),
                    "speed": iface_info.get("speed"),
                    "mtu": iface_info.get("mtu"),
                    "mac_address": iface_info.get("mac_address"),
                },
                "error": None,
            }

        return {
            "success": False,
            "interface": interface,
            "verified": False,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "error": f"Interface '{interface}' not found on switch.",
            "output": None,
        }

    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.error(f"Failed to verify interface {interface}: {e}")
        return {
            "success": False,
            "interface": interface,
            "verified": False,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": None,
            "error": str(e),
        }


def rollback() -> Dict[str, Any]:
    """Rolls back the last committed configuration using NAPALM rollback()."""
    start_time = time.time()

    try:
        dev = get_device()
        dev.rollback()
        duration_ms = round((time.time() - start_time) * 1000, 2)

        return {
            "success": True,
            "action": "rollback",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": "Configuration rollback completed successfully.",
            "error": None,
        }

    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.error(f"Rollback failed: {e}")
        return {
            "success": False,
            "action": "rollback",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "duration_ms": duration_ms,
            "output": None,
            "error": str(e),
        }


def disconnect() -> Dict[str, Any]:
    """Closes the NAPALM EOS connection."""
    global _ACTIVE_DEVICE

    try:
        if _ACTIVE_DEVICE:
            _ACTIVE_DEVICE.close()
            _ACTIVE_DEVICE = None
            logger.info("Switch NAPALM session closed.")

        return {
            "success": True,
            "status": "disconnected",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "output": "Switch NAPALM connection closed successfully.",
            "error": None,
        }

    except Exception as e:
        _ACTIVE_DEVICE = None
        return {
            "success": False,
            "status": "error",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "error": str(e),
            "output": None,
