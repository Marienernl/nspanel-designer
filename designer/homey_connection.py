"""Read-only local Homey connection. Credentials never leave the request/session."""
import http.client
import ipaddress
import json
import socket
import ssl
from urllib.parse import quote

PREFIX = "/api/app/be.titansofindustry.nspanel"
MAX_RESPONSE = 8 * 1024 * 1024
NETWORKS = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


class HomeyClient:
    def __init__(self, address, key):
        try:
            ip = ipaddress.IPv4Address(address) if isinstance(address, str) else None
        except ValueError:
            ip = None
        if ip is None or not any(ip in n for n in NETWORKS):
            raise ValueError("Vul het lokale IPv4-adres van Homey in (bijvoorbeeld 192.168.1.20).")
        if not isinstance(key, str) or not 1 <= len(key) <= 4096 or any(not 33 <= ord(c) <= 126 for c in key):
            raise ValueError("Vul een geldige Homey API-sleutel in.")
        self.ip = str(ip)
        self.host = self.ip.replace(".", "-") + ".homey.homeylocal.com"
        self.key = key

    def _get(self, path):
        # Connect to the explicitly selected LAN IP, with Athom's documented
        # certificate hostname. No redirects, proxies, DNS lookup or TLS bypass.
        conn = http.client.HTTPSConnection(self.host, timeout=5)
        try:
            with socket.create_connection((self.ip, 443), timeout=5) as raw:
                with ssl.create_default_context().wrap_socket(raw, server_hostname=self.host) as secured:
                    conn.sock = secured
                    conn.request("GET", PREFIX + path, headers={"Authorization": "Bearer " + self.key, "Accept": "application/json"})
                    response = conn.getresponse()
                    if response.status in (401, 403):
                        raise ValueError("Homey weigert toegang. Controleer de API-sleutel en de app-rechten.")
                    if response.status == 404:
                        raise ValueError("NSPanel-app of paneel niet gevonden. Controleer de installatie in Homey.")
                    if response.status != 200:
                        raise ValueError("Homey geeft geen bruikbaar antwoord.")
                    data = response.read(MAX_RESPONSE + 1)
                    if len(data) > MAX_RESPONSE:
                        raise ValueError("Homey-antwoord te groot.")
                    try:
                        return json.loads(data)
                    except (ValueError, UnicodeError):
                        raise ValueError("Homey geeft geen geldige JSON.") from None
        except (OSError, http.client.HTTPException):
            raise ValueError("Homey niet bereikbaar via beveiligde lokale verbinding. Controleer IP, netwerk en HTTPS.") from None
        finally:
            conn.close()

    def devices(self):
        devices = self._get("/devices")
        if not isinstance(devices, dict) or len(devices) > 10000:
            raise ValueError("Ongeldige apparatenlijst van Homey.")
        return devices

    @staticmethod
    def panels(devices):
        return [{"id": d["id"], "name": d.get("name", d["id"])}
                for d in devices.values() if isinstance(d, dict)
                and isinstance(d.get("id"), str) and 0 < len(d["id"]) <= 200
                and d.get("driverId") == "nspanel"]

    def catalog(self, panel):
        devices = self.devices()
        if not isinstance(panel, str) or panel not in {p["id"] for p in self.panels(devices)}:
            raise ValueError("Kies een NSPanel uit de opgehaalde lijst.")
        config = self._get("/config/" + quote(panel, safe=""))
        flows = self._get("/flows")
        if not isinstance(config, dict) or not isinstance(config.get("moods"), list) or not isinstance(flows, list):
            raise ValueError("Ongeldige NSPanel-instellingen.")
        # Do not expose calendar URLs or other unrelated config to Studio.
        return {"panelId": panel, "devices": devices, "flows": flows,
                "moods": config["moods"], "screen": config.get("screen"), "design": config.get("design")}
