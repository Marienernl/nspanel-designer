"""Read-only local ESPHome discovery; advertisements are not proof of identity."""
import socket
import time
from tft_upload import local_ip

SERVICE = "_esphomelib._tcp.local."
MAX_RESULTS = 32


def candidates(records):
    """Filter untrusted multicast advertisements to supported LAN API endpoints."""
    found = {}
    for info in records:
        if info is None or info.port != 6053:
            continue
        name = info.name.removesuffix("." + SERVICE)[:120]
        if not name or any(ord(c) < 32 or ord(c) == 127 for c in name):
            continue
        for address in info.addresses:
            if len(address) != 4:
                continue
            try:
                ip = local_ip(socket.inet_ntoa(address))
            except (ValueError, OSError):
                continue
            found.setdefault(ip, {"name": name, "address": ip, "port": 6053})
            if len(found) >= MAX_RESULTS:
                return sorted(found.values(), key=lambda item: (item["name"].casefold(), item["address"]))
    return sorted(found.values(), key=lambda item: (item["name"].casefold(), item["address"]))


def discover():
    try:
        from zeroconf import Zeroconf, ServiceBrowser, IPVersion
    except ImportError:
        return {"available": False, "devices": []}
    import threading
    names = set()
    lock = threading.Lock()

    class Listener:
        def add_service(self, zc, service_type, name):
            with lock:
                if len(names) < MAX_RESULTS:
                    names.add(name)
        update_service = add_service
        def remove_service(self, zc, service_type, name):
            with lock:
                names.discard(name)

    zc = None
    browser = None
    try:
        zc = Zeroconf(ip_version=IPVersion.V4Only)
        browser = ServiceBrowser(zc, SERVICE, Listener())
        time.sleep(1.5)
        with lock:
            selected = sorted(names)
        deadline = time.monotonic() + 2.0
        records = []
        for name in selected:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            records.append(zc.get_service_info(SERVICE, name, timeout=max(1, min(300, int(remaining * 1000)))))
        return {"available": True, "devices": candidates(records)}
    except OSError:
        return {"available": False, "devices": []}
    finally:
        if browser is not None:
            browser.cancel()
        if zc is not None:
            zc.close()


def probe(address):
    """Check TCP reachability only, without authenticating or issuing commands."""
    if not isinstance(address, str):
        raise ValueError("Vul een lokaal IPv4-adres in.")
    address = local_ip(address)
    try:
        with socket.create_connection((address, 6053), timeout=1.5):
            reachable = True
    except OSError:
        reachable = False
    return {"address": address, "reachable": reachable, "identityVerified": False}
