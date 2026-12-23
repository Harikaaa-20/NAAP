"""
Configuration Module for Network Automation Platform
Loads settings from environment variables and provides unified connection parameters.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base Directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file
ENV_PATH = BASE_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)
else:
    load_dotenv()


class Config:
    # Flask Settings
    FLASK_HOST = os.getenv("FLASK_HOST", "0.0.0.0")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "t")
    SECRET_KEY = os.getenv("SECRET_KEY", "network-automation-secret-key-2026")

    # FastAPI Controller Settings
    CONTROLLER_HOST = os.getenv("CONTROLLER_HOST", "172.20.0.10")
    CONTROLLER_PORT = int(os.getenv("CONTROLLER_PORT", "8000"))
    CONTROLLER_URL = os.getenv("CONTROLLER_URL", f"http://{CONTROLLER_HOST}:{CONTROLLER_PORT}")

    # Router Settings (FRRouting via Netmiko)
    ROUTER_HOST = os.getenv("ROUTER_HOST", "172.20.0.20")
    ROUTER_PORT = int(os.getenv("ROUTER_PORT", "22"))
    ROUTER_USERNAME = os.getenv("ROUTER_USERNAME", "admin")
    ROUTER_PASSWORD = os.getenv("ROUTER_PASSWORD", "admin")
    ROUTER_SECRET = os.getenv("ROUTER_SECRET", "admin")
    ROUTER_DEVICE_TYPE = os.getenv("ROUTER_DEVICE_TYPE", "linux")

    # Switch Settings (Arista cEOS via NAPALM)
    SWITCH_HOST = os.getenv("SWITCH_HOST", "172.20.0.30")
    SWITCH_PORT = int(os.getenv("SWITCH_PORT", "443"))
    SWITCH_USERNAME = os.getenv("SWITCH_USERNAME", "admin")
    SWITCH_PASSWORD = os.getenv("SWITCH_PASSWORD", "admin")
    SWITCH_TRANSPORT = os.getenv("SWITCH_TRANSPORT", "https")
    SWITCH_VERIFY_SSL = os.getenv("SWITCH_VERIFY_SSL", "false").lower() in ("true", "1", "t")

    @classmethod
    def get_router_device_dict(cls) -> dict:
        """Netmiko connection dictionary for FRRouting router."""
        return {
            "device_type": cls.ROUTER_DEVICE_TYPE,
            "host": cls.ROUTER_HOST,
            "port": cls.ROUTER_PORT,
            "username": cls.ROUTER_USERNAME,
            "password": cls.ROUTER_PASSWORD,
            "secret": cls.ROUTER_SECRET,
            "timeout": 15,
            "session_timeout": 30,
            "conn_timeout": 15,
            "fast_cli": False,
        }

    @classmethod
    def get_switch_device_dict(cls) -> dict:
        """NAPALM connection dictionary for Arista cEOS switch."""
        return {
            "hostname": cls.SWITCH_HOST,
            "username": cls.SWITCH_USERNAME,
            "password": cls.SWITCH_PASSWORD,
            "optional_args": {
                "port": cls.SWITCH_PORT,
                "transport": cls.SWITCH_TRANSPORT,
                "disable_ssl_verification": not cls.SWITCH_VERIFY_SSL,
            }
        }

