"""Local Homey connection. Credentials never leave the request/session."""
import http.client
import ipaddress
import json
import socket
import ssl
from urllib.parse import quote

PREFIX = "/api/app/be.titansofindustry.nspanel"
MAX_RESPONSE = 8 * 1024 * 1024
NETWORKS = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


class HomeyNotFound(ValueError):
    pass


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

    def _request(self, method, path, body=None):
        # Connect to the explicitly selected LAN IP, with Athom's documented
        # certificate hostname. No redirects, proxies, DNS lookup or TLS bypass.
        conn = http.client.HTTPSConnection(self.host, timeout=5)
        try:
            with socket.create_connection((self.ip, 443), timeout=5) as raw:
                with ssl.create_default_context().wrap_socket(raw, server_hostname=self.host) as secured:
                    conn.sock = secured
                    headers = {"Authorization": "Bearer " + self.key, "Accept": "application/json"}
                    if body is not None:
                        headers["Content-Type"] = "application/json"
                    conn.request(method, PREFIX + path, body=json.dumps(body).encode() if body is not None else None, headers=headers)
                    response = conn.getresponse()
                    if response.status in (401, 403):
                        raise ValueError("Homey weigert toegang. Controleer de API-sleutel en de app-rechten.")
                    if response.status == 404:
                        raise HomeyNotFound("NSPanel-app of paneel niet gevonden. Controleer de installatie in Homey.")
                    if response.status != 200:
                        raise ValueError("Homey weigert deze bewerking. Controleer de instellingen, vernieuw de gegevens of gebruik handmatige installatie.")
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

    def _get(self, path):
        return self._request("GET", path)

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
        suffix = quote(panel, safe="")
        try:
            config = self._get("/design/" + suffix)
        except HomeyNotFound:
            # Older app releases still support catalog loading but not publishing.
            config = self._get("/config/" + suffix)
        flows = self._get("/flows")
        if not isinstance(config, dict) or not isinstance(config.get("moods"), list) or not isinstance(flows, list):
            raise ValueError("Ongeldige NSPanel-instellingen.")
        # Do not expose calendar URLs or other unrelated config to Studio.
        return {"panelId": panel, "devices": devices, "flows": flows,
                "moods": config["moods"], "screen": config.get("screen"), "design": config.get("design"),
                "personal": config.get("personal"),
                "revision": config.get("revision")}

    def publish(self, panel, manifest, revision, confirmed_display=None):
        if not isinstance(panel, str) or not panel or len(panel) > 200 or not isinstance(manifest, dict) or manifest.get("panelId") != panel:
            raise ValueError("Ongeldig ontwerp of onjuist NSPanel.")
        if not isinstance(revision, str) or len(revision) != 64 or any(c not in "0123456789abcdef" for c in revision):
            raise ValueError("Vernieuw eerst de Homey-gegevens met de bijgewerkte app.")
        payload = {"design": manifest, "expectedRevision": revision}
        if confirmed_display is not None:
            payload["confirmedDisplay"] = confirmed_display
        result = self._request("PUT", "/design/" + quote(panel, safe=""), payload)
        if not isinstance(result, dict) or not isinstance(result.get("revision"), str) or result.get("design") != manifest:
            raise ValueError("Homey bevestigt het ontwerp niet. Vernieuw de gegevens voordat je opnieuw publiceert.")
        return {"revision": result["revision"], "design": result["design"]}
