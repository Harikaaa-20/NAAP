#!/usr/bin/env python3
"""
Arista cEOS eAPI Emulator / HTTPS Server
Implements Arista EOS Command API (eAPI) JSON-RPC 2.0 protocol over HTTPS/HTTP.
Fully compliant with NAPALM EOS driver and pyeapi client.
"""

import os
import sys
import json
import time
import ssl
import base64
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
import socketserver
import threading

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] [cEOS-eAPI] %(message)s'
)
logger = logging.getLogger("ceos_eapi")

# Global Device State
SWITCH_STATE = {
    "hostname": "ceos-switch-01",
    "domain_name": "lab.local",
    "model": "cEOSLab",
    "version": "4.28.0F",
    "serial": "CEOS-LAB-019283",
    "mac": "00:1c:73:a1:b2:c3",
    "boot_time": time.time() - 36000,
    "vlans": {
        "1": {"name": "default", "status": "active", "interfaces": {}},
        "10": {"name": "DATA_VLAN", "status": "active", "interfaces": {"Ethernet1": {}}},
        "20": {"name": "VOICE_VLAN", "status": "active", "interfaces": {"Ethernet2": {}}},
        "30": {"name": "MANAGEMENT_VLAN", "status": "active", "interfaces": {"Ethernet3": {}}}
    },
    "interfaces": {
        "Management0": {
            "description": "Management Interface",
            "enabled": True,
            "status": "connected",
            "lineProtocol": "up",
            "mac": "00:1c:73:a1:b2:c3",
            "mtu": 1500,
            "bandwidth": 1000000000,
            "ipv4": {"address": "172.20.0.30", "maskLen": 16}
        },
        "Ethernet1": {
            "description": "Link to FRR Router",
            "enabled": True,
            "status": "connected",
            "lineProtocol": "up",
            "mac": "00:1c:73:a1:b2:01",
            "mtu": 1500,
            "bandwidth": 10000000000,
            "vlan": 10,
            "ipv4": {"address": "10.0.1.1", "maskLen": 24}
        },
        "Ethernet2": {
            "description": "Server Port 01",
            "enabled": True,
            "status": "connected",
            "lineProtocol": "up",
            "mac": "00:1c:73:a1:b2:02",
            "mtu": 1500,
            "bandwidth": 10000000000,
            "vlan": 20,
            "ipv4": None
        },
        "Ethernet3": {
            "description": "Server Port 02",
            "enabled": True,
            "status": "connected",
            "lineProtocol": "up",
            "mac": "00:1c:73:a1:b2:03",
            "mtu": 1500,
            "bandwidth": 10000000000,
            "vlan": 30,
            "ipv4": None
        }
    },
    "sessions": {},
    "config_history": []
}

AUTH_USERNAME = os.getenv("SWITCH_USERNAME", "admin")
AUTH_PASSWORD = os.getenv("SWITCH_PASSWORD", "admin")


def check_auth(headers):
    auth_header = headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Basic "):
        return False
    try:
        encoded = auth_header.split(" ", 1)[1]
        decoded = base64.b64decode(encoded).decode("utf-8")
        user, pwd = decoded.split(":", 1)
        return user == AUTH_USERNAME and pwd == AUTH_PASSWORD
    except Exception:
        return False


def handle_show_version():
    uptime = time.time() - SWITCH_STATE["boot_time"]
    return {
        "modelName": SWITCH_STATE["model"],
        "internalVersion": SWITCH_STATE["version"],
        "version": SWITCH_STATE["version"],
        "systemMacAddress": SWITCH_STATE["mac"],
        "serialNumber": SWITCH_STATE["serial"],
        "uptime": round(uptime, 2),
        "memTotal": 4194304,
        "memFree": 2097152,
        "bootupTimestamp": SWITCH_STATE["boot_time"],
        "architecture": "x86_64",
        "internalBuildId": f"{SWITCH_STATE['version']}-release",
        "mfgDate": "2023-01-01"
    }


def handle_show_hostname():
    return {
        "hostname": SWITCH_STATE["hostname"],
        "fqdn": f"{SWITCH_STATE['hostname']}.{SWITCH_STATE['domain_name']}"
    }


def handle_show_interfaces_status():
    statuses = {}
    for ifname, ifinfo in SWITCH_STATE["interfaces"].items():
        statuses[ifname] = {
            "autoNegotiate": False,
            "bandwidth": ifinfo["bandwidth"],
            "description": ifinfo["description"],
            "duplex": "duplexFull",
            "interfaceType": "10GBASE-SR" if "Ethernet" in ifname else "1000BASE-T",
            "lineProtocolStatus": ifinfo["lineProtocol"],
            "linkStatus": ifinfo["status"],
            "vlanInformation": {
                "interfaceMode": "bridged",
                "vlanId": ifinfo.get("vlan", 1)
            }
        }
    return {"interfaceStatuses": statuses}


def handle_show_interfaces():
    res = {}
    for ifname, ifinfo in SWITCH_STATE["interfaces"].items():
        res[ifname] = {
            "name": ifname,
            "description": ifinfo["description"],
            "lineProtocolStatus": ifinfo["lineProtocol"],
            "interfaceStatus": ifinfo["status"],
            "enabled": ifinfo["enabled"],
            "bandwidth": ifinfo["bandwidth"],
            "mtu": ifinfo["mtu"],
            "physicalAddress": ifinfo["mac"],
            "burnedInAddress": ifinfo["mac"],
            "lastStatusChangeTimestamp": SWITCH_STATE["boot_time"],
            "interfaceCounters": {
                "inOctets": 102400,
                "outOctets": 204800,
                "inPkts": 1200,
                "outPkts": 1400,
                "inErrors": 0,
                "outErrors": 0
            }
        }
    return {"interfaces": res}


def handle_show_ip_interface():
    res = {}
    for ifname, ifinfo in SWITCH_STATE["interfaces"].items():
        if ifinfo.get("ipv4"):
            res[ifname] = {
                "interfaceAddress": {
                    "ipAddr": {
                        "address": ifinfo["ipv4"]["address"],
                        "maskLen": ifinfo["ipv4"]["maskLen"]
                    }
                },
                "secondaryIpsOrderedList": []
            }
    return {"interfaces": res}


def handle_show_ipv6_interface():
    return {"interfaces": {}}


def handle_show_vlan():
    res = {}
    for vid, vinfo in SWITCH_STATE["vlans"].items():
        res[str(vid)] = {
            "name": vinfo["name"],
            "status": vinfo["status"],
            "dynamic": False,
            "interfaces": {k: {"privateVlanType": "normal"} for k in vinfo.get("interfaces", {})}
        }
    return {"vlans": res}


def handle_show_running_config():
    lines = [
        f"! Command: show running-config",
        f"hostname {SWITCH_STATE['hostname']}",
        "!",
        "management api http-commands",
        "   no shutdown",
        "   protocol https",
        "   protocol http",
        "!"
    ]
    for vid, vinfo in SWITCH_STATE["vlans"].items():
        lines.append(f"vlan {vid}")
        lines.append(f"   name {vinfo['name']}")
        lines.append("!")
    for ifname, ifinfo in SWITCH_STATE["interfaces"].items():
        lines.append(f"interface {ifname}")
        lines.append(f"   description {ifinfo['description']}")
        if ifinfo.get("vlan"):
            lines.append(f"   switchport access vlan {ifinfo['vlan']}")
        if ifinfo.get("ipv4"):
            lines.append(f"   ip address {ifinfo['ipv4']['address']}/{ifinfo['ipv4']['maskLen']}")
        lines.append("!")
    return {"output": "\n".join(lines)}


def execute_eapi_commands(cmds, req_format="json"):
    results = []
    active_session = None

    for cmd in cmds:
        cmd_clean = cmd.strip()
        cmd_lower = cmd_clean.lower()

        logger.info(f"Executing switch command: '{cmd_clean}'")

        if cmd_lower.startswith("show configuration sessions"):
            sessions_dict = {}
            for s_name in SWITCH_STATE["sessions"]:
                sessions_dict[s_name] = {"name": s_name, "state": "pending", "description": ""}
            results.append({"sessions": sessions_dict})

        elif cmd_lower.startswith("configure session"):
            parts = cmd_clean.split()
            session_name = parts[2] if len(parts) > 2 else "default"
            if "abort" in cmd_lower:
                SWITCH_STATE["sessions"].pop(session_name, None)
                active_session = None
                results.append({})
            else:
                active_session = session_name
                if session_name not in SWITCH_STATE["sessions"]:
                    SWITCH_STATE["sessions"][session_name] = {"commands": [], "pending_diff": ""}
                results.append({})

        elif active_session and cmd_lower == "show session-config diff":
            session_cmds = SWITCH_STATE["sessions"].get(active_session, {}).get("commands", [])
            diff_lines = []
            for sc in session_cmds:
                diff_lines.append(f"+ {sc}")
            diff_text = "\n".join(diff_lines) if diff_lines else "No changes."
            results.append({"diff": diff_text, "output": diff_text})

        elif active_session and cmd_lower == "commit":
            # Apply session commands to live state
            session_cmds = SWITCH_STATE["sessions"].get(active_session, {}).get("commands", [])
            current_interface = None
            current_vlan = None

            for sc in session_cmds:
                sc_lower = sc.strip().lower()
                if sc_lower.startswith("interface "):
                    current_interface = sc.strip().split()[1]
                elif current_interface and sc_lower.startswith("description "):
                    desc = sc.strip()[len("description "):].strip()
                    if current_interface in SWITCH_STATE["interfaces"]:
                        SWITCH_STATE["interfaces"][current_interface]["description"] = desc
                    else:
                        SWITCH_STATE["interfaces"][current_interface] = {
                            "description": desc,
                            "enabled": True,
                            "status": "connected",
                            "lineProtocol": "up",
                            "mac": "00:1c:73:a1:b2:99",
                            "mtu": 1500,
                            "bandwidth": 10000000000,
                            "ipv4": None
                        }
                    logger.info(f"Updated interface {current_interface} description to: {desc}")
                elif current_interface and sc_lower.startswith("switchport access vlan "):
                    vid = sc.strip().split()[-1]
                    if current_interface in SWITCH_STATE["interfaces"]:
                        SWITCH_STATE["interfaces"][current_interface]["vlan"] = int(vid)
                elif sc_lower.startswith("vlan "):
                    current_vlan = sc.strip().split()[1]
                    if current_vlan not in SWITCH_STATE["vlans"]:
                        SWITCH_STATE["vlans"][current_vlan] = {"name": f"VLAN_{current_vlan}", "status": "active", "interfaces": {}}
                elif current_vlan and sc_lower.startswith("name "):
                    vname = sc.strip()[len("name "):].strip()
                    if current_vlan in SWITCH_STATE["vlans"]:
                        SWITCH_STATE["vlans"][current_vlan]["name"] = vname

            SWITCH_STATE["config_history"].append({
                "session": active_session,
                "commands": session_cmds,
                "timestamp": time.time()
            })
            SWITCH_STATE["sessions"].pop(active_session, None)
            active_session = None
            results.append({})

        elif active_session and (cmd_lower == "abort" or cmd_lower == "rollback"):
            SWITCH_STATE["sessions"].pop(active_session, None)
            active_session = None
            results.append({})

        elif active_session:
            # Accumulate commands in the session
            SWITCH_STATE["sessions"][active_session]["commands"].append(cmd_clean)
            results.append({})

        elif cmd_lower.startswith("show version"):
            results.append(handle_show_version())
        elif cmd_lower.startswith("show hostname"):
            results.append(handle_show_hostname())
        elif cmd_lower.startswith("show interfaces status"):
            results.append(handle_show_interfaces_status())
        elif cmd_lower.startswith("show interfaces") and "status" not in cmd_lower:
            results.append(handle_show_interfaces())
        elif cmd_lower.startswith("show ip interface"):
            results.append(handle_show_ip_interface())
        elif cmd_lower.startswith("show ipv6 interface"):
            results.append(handle_show_ipv6_interface())
        elif cmd_lower.startswith("show vlan"):
            results.append(handle_show_vlan())
        elif cmd_lower.startswith("show running-config"):
            results.append(handle_show_running_config())
        elif cmd_lower == "enable":
            results.append({})
        else:
            # Fallback for generic command
            results.append({"output": f"Executed: {cmd_clean}"})

    return results


class EapiHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path not in ["/command-api", "/command-api/"]:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'{"error": "Not Found"}')
            return

        if not check_auth(self.headers):
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="Arista cEOS eAPI"')
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"error": "Unauthorized"}')
            return

        content_len = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_len)

        try:
            req_json = json.loads(post_data.decode("utf-8"))
            req_id = req_json.get("id", "1")
            params = req_json.get("params", {})
            cmds = params.get("cmds", [])
            req_format = params.get("format", "json")

            res_list = execute_eapi_commands(cmds, req_format)

            response = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": res_list
            }

            resp_bytes = json.dumps(response).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_bytes)))
            self.end_headers()
            self.wfile.write(resp_bytes)

        except Exception as e:
            logger.error(f"Error handling eAPI request: {e}", exc_info=True)
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32603, "message": str(e)}
            }
            resp_bytes = json.dumps(err_resp).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_bytes)))
            self.end_headers()
            self.wfile.write(resp_bytes)

    def do_GET(self):
        if self.path in ["/", "/health", "/status"]:
            status_data = {
                "status": "healthy",
                "device": SWITCH_STATE["model"],
                "hostname": SWITCH_STATE["hostname"],
                "version": SWITCH_STATE["version"],
                "uptime": time.time() - SWITCH_STATE["boot_time"]
            }
            resp_bytes = json.dumps(status_data).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp_bytes)))
            self.end_headers()
            self.wfile.write(resp_bytes)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        logger.info(f"{self.address_string()} - {format % args}")


def generate_self_signed_cert(cert_path="/etc/ssl/certs/cert.pem", key_path="/etc/ssl/private/key.pem"):
    os.makedirs(os.path.dirname(cert_path), exist_ok=True)
    os.makedirs(os.path.dirname(key_path), exist_ok=True)
    if not (os.path.exists(cert_path) and os.path.exists(key_path)):
        logger.info("Generating self-signed SSL certificate for HTTPS eAPI...")
        os.system(
            f"openssl req -new -newkey rsa:2048 -days 365 -nodes -x509 "
            f"-subj '/C=US/ST=CA/L=SantaClara/O=Arista/CN=ceos-switch-01' "
            f"-keyout {key_path} -out {cert_path} >/dev/null 2>&1"
        )


def run_server(port, use_ssl=False):
    server_address = ('0.0.0.0', port)
    httpd = socketserver.TCPServer(server_address, EapiHandler, bind_and_activate=False)
    httpd.allow_reuse_address = True
    httpd.server_bind()
    httpd.server_activate()

    if use_ssl:
        cert_path = "/etc/ssl/certs/ceos_cert.pem"
        key_path = "/etc/ssl/private/ceos_key.pem"
        generate_self_signed_cert(cert_path, key_path)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=cert_path, keyfile=key_path)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        logger.info(f"Arista cEOS HTTPS eAPI Server listening on port {port}...")
    else:
        logger.info(f"Arista cEOS HTTP eAPI Server listening on port {port}...")

    httpd.serve_forever()


if __name__ == "__main__":
    logger.info("Initializing Arista cEOS Management API...")

    # Start HTTP on port 80 in a background thread
    http_thread = threading.Thread(target=run_server, args=(80, False), daemon=True)
    http_thread.start()

    # Run HTTPS on port 443 as primary
    run_server(443, use_ssl=True)

