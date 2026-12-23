"""
FastAPI Controller Client Module
Provides Python methods to communicate with the FastAPI Controller service.
"""

import logging
import time
from typing import Dict, Any, Optional
from datetime import datetime
import requests

from backend.config import Config

logger = logging.getLogger("controller_client")


class ControllerClient:
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = (base_url or Config.CONTROLLER_URL).rstrip("/")
        self.timeout = 10

    def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        start_time = time.time()
        logger.info(f"ControllerClient calling {method} {url}")
        try:
            kwargs.setdefault("timeout", self.timeout)
            response = requests.request(method, url, **kwargs)
            duration_ms = round((time.time() - start_time) * 1000, 2)

            if response.status_code >= 400:
                logger.warning(f"Controller responded with HTTP {response.status_code}: {response.text}")
                return {
                    "success": False,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                    "timestamp": datetime.utcnow().isoformat() + "Z",
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "data": None
                }

            data = response.json()
            return {
                "success": True,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "data": data,
                "error": None
            }
        except requests.exceptions.ConnectionError as ce:
            duration_ms = round((time.time() - start_time) * 1000, 2)
            err_msg = f"Failed to connect to Controller at {self.base_url}: Connection refused"
            logger.error(err_msg)
            return {
                "success": False,
                "status_code": 503,
                "duration_ms": duration_ms,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "error": err_msg,
                "data": None
            }
        except Exception as e:
            duration_ms = round((time.time() - start_time) * 1000, 2)
            logger.error(f"Error querying controller: {e}", exc_info=True)
            return {
                "success": False,
                "status_code": 500,
                "duration_ms": duration_ms,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "error": str(e),
                "data": None
            }

    def health(self) -> Dict[str, Any]:
        """Check Controller health status."""
        return self._request("GET", "/health")

    def devices(self) -> Dict[str, Any]:
        """Fetch device inventory from Controller."""
        return self._request("GET", "/devices")

    def status(self) -> Dict[str, Any]:
        """Fetch overall Controller and network operational status."""
        return self._request("GET", "/status")

    def topology(self) -> Dict[str, Any]:
        """Fetch network topology graph from Controller."""
        return self._request("GET", "/topology")

    def execute(self, device_id: str, action: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute action via Controller."""
        payload = {
            "device_id": device_id,
            "action": action,
            "params": params or {}
        }
        return self._request("POST", "/execute", json=payload)


# Module-level convenience functions
_default_client = ControllerClient()

def health() -> Dict[str, Any]:
    return _default_client.health()

def devices() -> Dict[str, Any]:
    return _default_client.devices()

def status() -> Dict[str, Any]:
    return _default_client.status()

def topology() -> Dict[str, Any]:
    return _default_client.topology()

def execute(device_id: str, action: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return _default_client.execute(device_id, action, params)

