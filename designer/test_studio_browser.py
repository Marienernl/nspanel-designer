"""Exercise the actual shared workspace with a synthetic Homey catalog."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

CATALOG = {
    "format": "nspanel-design-catalog", "version": 1, "panelId": "test-panel",
    "slots": [None] * 8, "design": None, "flows": [],
    "devices": [
        {"id": "sensor", "name": "Test thermostat", "zoneName": "Woonkamer",
         "capabilities": ["measure_temperature", "target_temperature"],
         "capabilitiesObj": {
             "measure_temperature": {"title": "Temperatuur", "type": "number", "units": "°C"},
             "target_temperature": {"title": "Doel", "type": "number", "units": "°C",
                                    "setable": True, "min": 5, "max": 30, "step": .5}}}
    ]
}

subprocess.run([sys.executable, str(Path(__file__).with_name("test_homey_connection.py"))], check=True)
subprocess.run([sys.executable, str(Path(__file__).with_name("test_studio_upload.py"))], check=True)
subprocess.run([sys.executable, str(Path(__file__).with_name("test_firmware_setup.py"))], check=True)

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
url = f"http://127.0.0.1:{port}"
with tempfile.TemporaryDirectory() as work:
    server = subprocess.Popen([sys.executable, str(Path(__file__).with_name("server.py")),
                               "--work", work, "--port", str(port)])
    try:
        for attempt in range(120):
            try:
                with urlopen(url, timeout=1) as response:
                    if response.status == 200:
                        assert response.headers["X-Frame-Options"] == "DENY"
                        break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Designer did not start")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            # Personal panel concept is isolated from live Homey and hardware actions.
            concept = browser.new_page(viewport={"width": 1440, "height": 1000})
            concept_errors, concept_writes = [], []
            concept.on("pageerror", lambda e: concept_errors.append(str(e)))
            concept.on("request", lambda r: concept_writes.append(r.url) if r.method != "GET" else None)
            concept.goto(url + "/personal")
            expect(concept.locator("#panel")).to_be_visible()
            assert concept.locator("#panel").evaluate("el => [el.offsetWidth, el.offsetHeight]") == [480, 320]
            concept.locator("#screen").get_by_role("button", name="+", exact=True).click()
            expect(concept.locator("#screen")).to_contain_text("21,5°")
            concept.locator("#screen").get_by_role("button", name="Licht").click()
            expect(concept.locator("#screen")).to_contain_text("Verlichting · Woonkamer")
            concept.locator("#screen").get_by_role("button", name="Keuken").click()
            expect(concept.locator("#screen")).to_contain_text("Verlichting · Keuken")
            concept.locator("#scope").select_option("screen")
            concept.locator("#bg").evaluate("el => { el.value = '#112233'; el.dispatchEvent(new Event('input')); }")
            concept.locator('#nav [data-page="music"]').click()
            assert concept.locator("#panel").evaluate("el => el.style.getPropertyValue('--panel-bg')") == "#101722"
            concept.locator('#nav [data-page="lights"]').click()
            assert concept.locator("#panel").evaluate("el => el.style.getPropertyValue('--panel-bg')") == "#112233"
            concept.locator('#nav [data-page="shutters"]').click()
            concept.locator("#screen").get_by_role("button", name="Woonkamer achter").click()
            expect(concept.locator("#screen")).to_contain_text("Woonkamer achter")
            concept.locator("#screen").get_by_role("button", name="Omhoog").click()
            expect(concept.locator("#status")).to_contain_text("Woonkamer achter: Omhoog")
            concept.locator('#nav [data-page="screensaver"]').click()
            concept.locator("#saver").select_option("dark")
            concept.locator("#screen").click()
            expect(concept.locator("#screen")).to_contain_text("21,5°")
            # A local catalog exposes candidates without any network commands.
            sample = {"format":"nspanel-design-catalog","version":1,"devices":[{"id":"lamp","name":"Test lamp","zoneName":"Keuken","capabilitiesObj":{"onoff":{"type":"boolean","getable":True,"setable":True}}}]}
            concept.locator("#catalog").set_input_files({"name":"catalog.json","mimeType":"application/json","buffer":json.dumps(sample).encode()})
            concept.locator('#nav [data-page="lights"]').click()
            expect(concept.locator("#candidates")).to_contain_text("Test lamp")
            assert not concept_writes, concept_writes
            assert not concept_errors, concept_errors
            concept.close()
            page = browser.new_page(viewport={"width": 1680, "height": 1050})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url + "/studio")
            geom = page.frame_locator("#geometry")
            runtime = page.frame_locator("#runtime")
            expect(page.locator("#screen")).to_be_enabled(timeout=30000)
            expect(page.locator("header .subtitle")).to_contain_text("v" + Path(__file__).with_name("VERSION").read_text(encoding="utf-8").strip())
            expect(page.locator("#artwork")).to_have_attribute("aria-pressed", "true")
            assert geom.locator("#resource-details").evaluate("el => el.open") is False
            expect(geom.locator("#variant")).to_be_hidden()
            expect(page.locator("#runtime-box")).to_be_hidden()
            expect(runtime.locator(".source")).to_be_hidden()
            screenshot = os.getenv("NSPANEL_STUDIO_SCREENSHOT")
            if screenshot:
                output = Path(screenshot)
                output.parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(output.with_name("studio-visual-start.png")), animations="disabled")
            # Firmware wizard uses simulated local discovery and process responses.
            fw_state = {"state":"idle","active":False,"hardwareVerified":False}
            def fw_status(route):
                route.fulfill(json=fw_state)
            configured = {"present":False}
            def fw_configure(route):
                assert route.request.post_data_json == {"route":"new","confirmed":True,"ssid":"Test wifi","password":"testpassword"}
                assert not configured["present"]
                configured["present"] = True
                route.fulfill(json={"created":True,"configurationPresent":True})
            def fw_key(route):
                assert route.request.post_data_json == {"confirmed":True}
                route.fulfill(json={"apiKey":"test-api-key"})
            def fw_discover(route):
                route.fulfill(json={"available":True,"devices":[{"name":"panel-test","address":"192.168.1.24","port":6053}]})
            def fw_probe(route):
                assert route.request.post_data_json == {"address":"192.168.1.24"}
                route.fulfill(json={"address":"192.168.1.24","reachable":True,"identityVerified":False})
            def fw_check(route):
                route.fulfill(json={"esphome":"test","esphomeCommand":True,"serialAvailable":True,"sourcePresent":True,"configurationPresent":configured["present"],"ports":[{"device":"COM7","description":"USB test","usb":True}]})
            def fw_build(route):
                fw_state.update(state="compiled")
                route.fulfill(json=fw_state)
            def fw_install(route):
                data = route.request.post_data_json
                assert data["route"] == "new" and data["target"] == "COM7" and all(data["checks"].values())
                fw_state.update(state="verify_firmware")
                route.fulfill(json=fw_state)
            def fw_ack(route):
                assert route.request.post_data_json["outcome"] == "checked"
                fw_state.update(state="verified")
                route.fulfill(json=fw_state)
            for endpoint, handler in (("check",fw_check),("configure",fw_configure),("api-key",fw_key),("discover",fw_discover),("probe",fw_probe),("build/status",fw_status),("build/start",fw_build),("install",fw_install),("install/acknowledge",fw_ack)):
                page.route("**/api/firmware/"+endpoint,handler)
            page.locator("#open-firmware").click()
            expect(page.locator("#firmware-dialog")).to_be_visible()
            expect(page.locator("#firmware-config-fields")).to_be_visible()
            expect(page.locator("#firmware-build")).to_be_disabled()
            page.locator("#firmware-route").select_option("existing")
            expect(page.locator("#firmware-config-fields")).to_be_hidden()
            expect(page.locator("#firmware-ip")).to_be_visible()
            page.locator("#firmware-discover").click()
            expect(page.locator("#firmware-candidate")).to_be_visible()
            page.locator("#firmware-candidate").select_option("192.168.1.24")
            expect(page.locator("#firmware-ip")).to_have_value("192.168.1.24")
            expect(page.locator("#firmware-use-tft")).to_be_disabled()
            page.locator("#firmware-probe").click()
            expect(page.locator("#firmware-network-status")).to_contain_text("Identiteit van het paneel is niet geverifieerd")
            page.locator("#firmware-use-tft").click()
            expect(page.locator("#firmware-network-status")).to_contain_text("IP-adres ingevuld voor TFT")
            expect(page.frame_locator("#runtime").locator("#upload-panel-ip")).to_have_value("192.168.1.24")
            expect(page.frame_locator("#runtime").locator("#upload-confirm-ip")).to_have_value("")
            page.locator("#firmware-ip").fill("192.168.1.25")
            expect(page.locator("#firmware-use-tft")).to_be_disabled()
            page.locator("#firmware-route").select_option("new")
            page.locator("#firmware-port").select_option("COM7")
            page.locator("#firmware-ssid").fill("Test wifi")
            page.locator("#firmware-wifi-password").fill("testpassword")
            page.once("dialog",lambda d:d.accept())
            page.locator("#firmware-config-save").click()
            expect(page.locator("#firmware-config-fields")).to_be_hidden()
            expect(page.locator("#firmware-wifi-password")).to_have_value("")
            expect(page.locator("#firmware-build")).to_be_enabled()
            page.once("dialog",lambda d:d.accept())
            page.locator("#firmware-key-show").click()
            expect(page.locator("#firmware-api-key")).to_have_value("test-api-key")
            page.locator("#firmware-key-hide").click()
            expect(page.locator("#firmware-api-key")).to_have_value("")
            page.once("dialog",lambda d:d.accept())
            page.locator("#firmware-build").click()
            expect(page.locator("#firmware-build-state")).to_contain_text("Firmware gecompileerd")
            expect(page.locator("#firmware-install")).to_be_disabled()
            page.locator("#firmware-confirm-target").fill("COM7")
            for checkbox in page.locator("[data-fw-check]").all():
                checkbox.check()
            expect(page.locator("#firmware-install")).to_be_enabled()
            page.once("dialog",lambda d:d.accept())
            page.locator("#firmware-install").click()
            expect(page.locator("#firmware-installed")).to_be_visible()
            expect(page.locator("#firmware-close")).to_be_disabled()
            page.once("dialog",lambda d:d.accept())
            page.locator("#firmware-installed").click()
            expect(page.locator("#firmware-build-state")).to_contain_text("Fysieke controle")
            page.locator("#firmware-close").click()
            expect(page.locator("#firmware-dialog")).to_be_hidden()
            page.locator("#open-setup").click()
            expect(page.locator("#setup-dialog")).to_be_visible()
            expect(page.locator("#setup-checks .setup-check").first).to_be_visible(timeout=30000)
            report = page.request.get(url + "/api/setup/check").json()
            assert report["hardwareVerified"] is False and report["homeyConnected"] is False
            assert report["studioPrerequisitesPresent"] is True
            page.locator("#setup-next").click()
            page.locator("#setup-demo").click()
            expect(page.locator("#setup-catalog-state")).to_contain_text("Demo geladen")
            page.locator("#setup-next").click()
            expect(page.locator("#setup-steps button").filter(has_text="Fysieke tests")).to_be_hidden()
            page.locator("#setup-start").click()
            expect(page.locator("#setup-dialog")).to_be_hidden()
            page.locator("#open-manage").click()
            expect(runtime.locator(".source")).to_be_visible()
            expect(runtime.locator("#tile-props")).to_be_hidden()
            assert runtime.locator("#technical-export").evaluate("el => el.open") is False
            expect(runtime.locator("#export")).to_be_hidden()
            expect(runtime.locator("#bundle")).to_be_hidden()
            expect(runtime.locator("#download-manifest")).to_be_visible()
            if screenshot:
                page.screenshot(path=str(output.with_name("studio-homey-projects.png")), animations="disabled")
            # Mock the local Homey connection, not the editor's catalog handling.
            fake = {"panelId": CATALOG["panelId"], "devices": {d["id"]: d for d in CATALOG["devices"]},
                    "flows": [], "moods": [None] * 8, "screen": {"screensaverMinutes": 0, "screensaverBrightness": 10},
                    "design": None, "revision": "a" * 64}
            def panels(route):
                assert route.request.post_data_json["address"] == "192.168.1.20"
                assert route.request.post_data_json["key"] == "test-key"
                route.fulfill(json={"panels": [{"id": "test-panel", "name": "NSPanel test"}]})
            def catalog_response(route):
                assert route.request.post_data_json["panelId"] == "test-panel"
                route.fulfill(json=fake)
            page.route("**/api/homey/panels", panels)
            page.route("**/api/homey/catalog", catalog_response)
            runtime.locator("#homey-ip").fill("192.168.1.20")
            runtime.locator("#homey-key").fill("test-key")
            runtime.locator("#homey-connect-button").click()
            expect(runtime.locator("#homey-connection-status")).to_contain_text("Verbonden")
            expect(runtime.locator("#homey-key")).to_have_value("")
            runtime.locator("#homey-load").click()
            expect(runtime.locator("#homey-connection-status")).to_contain_text("Homey-gegevens geladen")
            expect(runtime.locator("#catalogInfo")).to_contain_text("1 apparaten")
            # The same authenticated source can provide the preflight catalog.
            runtime.locator("#homey-fresh-install").evaluate("el => el.click()")
            expect(runtime.locator("#homey-install-status")).to_contain_text("Actuele catalogus opgehaald")
            assert runtime.locator("#install-catalog").evaluate("el => el.files.length") == 1
            page.locator("#open-design").click()
            expect(runtime.locator(".source")).to_be_hidden()
            page.locator("#editor-options summary").click()
            page.locator("#native").click()
            expect(page.locator("#native")).to_have_attribute("aria-pressed", "true")
            assert geom.locator("#picture-details").evaluate("el => el.open") is False
            page.locator("#open-install").click()
            expect(page.locator("#setup-dialog")).to_be_visible()
            with page.expect_download() as report_download:
                page.get_by_text("Download leeg fysiek testverslag (JSON)", exact=True).click()
            blank = json.loads(Path(report_download.value.path()).read_text())
            assert all(c["result"]=="not_run" for stage in blank["stages"].values() for c in stage["checks"].values())
            page.locator("#setup-next").click()
            expect(page.locator("#setup-install")).to_be_disabled()
            for box in page.locator("#setup-backups input").all():
                box.check()
            expect(page.locator("#setup-install")).to_be_disabled()
            page.locator("#setup-back").click()
            for box in page.locator("#setup-baseline input").all():
                box.check()
            page.locator("#setup-next").click()
            expect(page.locator("#setup-install")).to_be_enabled()
            page.locator("#setup-install").click()
            expect(page.locator("#setup-dialog")).to_be_hidden()
            expect(runtime.locator(".install-panel")).to_be_visible()
            page.locator("#setup-baseline input").first.evaluate("el => { el.checked = false; el.dispatchEvent(new Event('change', {bubbles:true})); }")
            page.locator("#open-install").click()
            expect(page.locator("#setup-dialog")).to_be_visible()
            expect(page.locator("#setup-install")).to_be_disabled()
            page.locator("#setup-baseline input").first.check()
            page.locator("#setup-next").click()
            page.locator("#setup-install").click()
            # All checkboxes above are synthetic; no hardware is connected.
            page.locator("#open-design").click()
            page.locator('#screen-nav button[data-screen="moods"]').click()
            expect(runtime.locator("#moods-section")).to_be_visible(timeout=30000)
            expect(page.locator('#screen-nav button[data-screen="moods"]')).to_have_attribute("aria-current", "page")
            expect(page.locator("#runtime-status")).to_contain_text("catalogus geladen")
            geom.locator("#layer-search").fill("l03")
            expect(geom.locator("#layers button").filter(has_text="l03")).to_be_visible()
            assert all("l03" in text.lower() for text in geom.locator("#layers button").all_text_contents())
            geom.locator("#layers button").filter(has_text="l03").click()
            geom.locator("#layer-search").fill("")
            expect(page.locator("#link")).to_be_enabled()
            expect(runtime.locator("#tiles button").nth(2)).to_have_class("tile active")
            page.locator("#link").click()
            runtime.locator('[data-preset="value"]').click()
            expect(runtime.locator("#display")).to_have_value("value")
            expect(runtime.locator("#action")).to_have_value("none")
            expect(page.locator("#save-guide")).to_contain_text("Pas de gewijzigde instellingen toe")
            assert runtime.locator("#tile-advanced").evaluate("el => el.open") is False
            expect(runtime.locator("#unit")).to_be_hidden()
            if screenshot:
                runtime.locator("#tile-props").screenshot(path=str(output.with_name("studio-tile-settings.png")), animations="disabled")
            runtime.locator("#tile-advanced summary").first.click()
            expect(runtime.locator("#unit")).to_be_visible()
            runtime.get_by_text("Kies een bestaand Homey-icoon", exact=True).click()
            runtime.get_by_role("searchbox", name="Zoek Homey-icoon").fill("thermostat")
            expect(runtime.locator(".icon-results button").first).to_be_visible(timeout=10000)
            runtime.locator(".icon-results button").first.click()
            assert len(runtime.locator("#icon").input_value()) == 1
            runtime.locator("#display-device").select_option("sensor")
            runtime.locator("#capability").select_option("measure_temperature")
            runtime.locator("#label").fill("Kamer")
            page.locator('#screen-nav button[data-screen="climate"]').click()
            expect(page.locator("#screen")).to_have_value("moods")
            expect(page.locator("#notice")).to_contain_text("Homey-instellingen eerst toe")
            runtime.get_by_role("button", name="Tegel toepassen").click()
            expect(geom.locator(".object.selected")).to_contain_text("21,5°C")
            expect(page.locator("#save-guide")).to_contain_text("Open Homey en projecten")
            assert runtime.locator("#tile-advanced").evaluate("el => el.open") is True
            runtime.locator("#label").fill("Niet bewaren")
            runtime.locator("#tile-props").get_by_role("button", name="Annuleren").click()
            expect(runtime.locator("#label")).to_have_value("Kamer")
            runtime.locator("#change-value").click()
            expect(geom.locator(".object.selected")).to_contain_text("22,0°C")
            copy_button = runtime.get_by_role("button", name="Functie kopiëren naar vrije tegel")
            expect(copy_button).to_be_enabled()
            copy_button.click()
            expect(runtime.locator("#tiles button").nth(0)).to_have_class("tile active")
            expect(runtime.locator("#label")).to_have_value("Kamer")
            runtime.get_by_role("button", name="Originele tegel gebruiken").click()
            expect(runtime.locator("#tiles button").nth(0)).to_contain_text("Vrij")
            page.locator("#link").click()
            expect(runtime.locator("#tiles button").nth(2)).to_have_class("tile active")
            # Sample values are never written to the editable source.
            assert geom.locator("#props input[type=text]").first.input_value() != "Kamer\n22,0°C"
            x = geom.locator("#props input[type=number]").first
            old = int(x.input_value())
            x.fill(str(old + 2))
            x.press("Tab")
            expect(page.locator("#save-graphics")).to_be_enabled()
            expect(page.locator("#save-guide")).to_contain_text("Klik Ontwerp opslaan")
            before = page.request.get(url + "/api/state?page=moods").json()["revision"]
            page.locator("#focus-preview").click()
            expect(page.locator("#runtime-box")).to_be_hidden()
            expect(geom.locator("body")).to_have_class("studio clean-preview")
            expect(geom.locator("#safe")).to_be_hidden()
            expect(geom.locator("#canvas")).to_have_attribute("inert", "")
            expect(page.locator("#save-graphics")).to_be_disabled()
            page.locator("#focus-preview").click()
            expect(page.locator("#runtime-box")).to_be_visible()
            expect(page.locator("#save-graphics")).to_be_enabled()
            assert page.request.get(url + "/api/state?page=moods").json()["revision"] == before
            expect(geom.locator("#props input[type=number]").first).to_have_value(str(old + 2))
            page.locator('#screen-nav button[data-screen="climate"]').click()
            expect(page.locator("#screen")).to_have_value("moods")
            expect(page.locator("#notice")).to_contain_text("eerst op")
            page.locator("#open-manage").click()
            runtime.locator("#technical-export summary").first.click()
            runtime.locator("#export").click()
            expect(runtime.locator("#status")).to_contain_text("Sla grafische wijzigingen eerst op")
            page.locator("#open-design").click()
            page.locator("#save-graphics").click()
            expect(geom.locator("#status")).to_contain_text("nxwright check geslaagd", timeout=30000)
            expect(page.locator("#save-guide")).to_contain_text("Open Homey en projecten")
            page.locator("#open-manage").click()
            runtime.locator("#export").click()
            manifest = json.loads(runtime.locator("#output").input_value())
            assert manifest["components"][0]["slot"] == 3
            fake["devices"]["extra"] = {**CATALOG["devices"][0], "id": "extra", "name": "Extra sensor"}
            runtime.locator("#homey-load").click()
            expect(runtime.locator("#homey-connection-status")).to_contain_text("Je lokale ontwerp is behouden")
            expect(runtime.locator("#catalogInfo")).to_contain_text("2 apparaten")
            runtime.locator("#export").click()
            assert json.loads(runtime.locator("#output").input_value()) == manifest
            sent = []
            def publish_response(route):
                body = route.request.post_data_json
                assert body["panelId"] == "test-panel"
                assert body["revision"] == fake["revision"]
                assert body["manifest"] == manifest
                sent.append(body["manifest"])
                fake["revision"] = "b" * 64
                fake["design"] = body["manifest"]
                route.fulfill(json={"revision": fake["revision"], "design": fake["design"]})
            page.route("**/api/homey/publish", publish_response)
            page.once("dialog", lambda d: d.dismiss())
            runtime.locator("#homey-publish").click()
            assert not sent
            page.once("dialog", lambda d: d.accept())
            runtime.locator("#homey-publish").click()
            expect(runtime.locator("#homey-publish-status")).to_contain_text("gepubliceerd en bevestigd")
            assert sent == [manifest]
            fake["design"] = {**manifest, "name": "Gewijzigd in Homey"}
            fake["revision"] = "c" * 64
            runtime.locator("#homey-load").click()
            expect(runtime.locator("#homey-publish-status")).to_contain_text("Publicatie geblokkeerd")
            expect(runtime.locator("#homey-publish")).to_be_disabled()
            page.unroute("**/api/homey/publish", publish_response)
            runtime.locator("#homey-disconnect").click()
            expect(runtime.locator("#homey-connection-status")).to_contain_text("Niet verbonden")
            expect(runtime.locator("#homey-key")).to_have_value("")
            page.unroute("**/api/homey/panels", panels)
            page.unroute("**/api/homey/catalog", catalog_response)
            # Refresh invalidates the exported JSON; regenerate it before checking view switching.
            runtime.locator("#export").click()
            assert json.loads(runtime.locator("#output").input_value()) == manifest
            page.locator("#open-design").click()
            # Switching editing engines preserves the runtime draft and reloads the same saved source.
            page.locator("#editor-options summary").click()
            page.locator("#artwork").click()
            expect(page.locator("#screen")).to_be_enabled(timeout=60000)
            expect(page.locator("#screen")).to_have_value("moods")
            expect(geom.locator("#layers button").first).to_be_visible()
            geom.locator("#layer-search").fill("no-such-layer")
            expect(geom.locator("#layers button")).to_have_count(0)
            geom.locator("#layer-search").fill("")
            geom.locator("#samples").uncheck()
            page.locator("#focus-preview").click()
            expect(geom.locator("body")).to_have_class("studio clean-preview")
            expect(geom.locator("#safe")).to_be_hidden()
            page.locator('#screen-nav button[data-screen="boot"]').click()
            expect(page.locator("#screen")).to_have_value("boot")
            expect(geom.locator(".boot-image")).to_be_visible(timeout=30000)
            expect(page.locator("#artwork")).to_have_attribute("aria-pressed", "true")
            expect(geom.locator("body")).to_have_class("studio clean-preview boot-view")
            page.locator('#screen-nav button[data-screen="moods"]').click()
            expect(page.locator("#screen")).to_have_value("moods")
            expect(geom.locator("#overlays")).to_contain_text("Kamer")
            expect(geom.locator("#overlays .sample").filter(has_text="Kamer")).to_be_visible()
            expect(geom.locator("#rendered-bg")).to_be_visible(timeout=60000)
            assert geom.locator("#rendered-bg").evaluate("el => el.naturalWidth") == 480
            expect(page.locator("#artwork")).to_have_attribute("aria-pressed", "true")
            page.locator("#focus-preview").click()
            assert json.loads(runtime.locator("#output").input_value()) == manifest
            expect(geom.locator("#samples")).not_to_be_checked()
            geom.locator("#samples").check()
            page.locator('#screen-nav button[data-screen="climate"]').click()
            expect(runtime.locator("#climate-section")).to_be_visible(timeout=30000)
            runtime.locator("#add-room").click()
            runtime.locator("#room-label").fill("Woonkamer")
            runtime.get_by_role("button", name="Ruimte toepassen").click()
            expect(geom.locator("#overlays")).to_contain_text("WOONKAMER")
            runtime.locator("#room-plus").click()
            expect(geom.locator("#overlays")).to_contain_text("22,0°")
            page.locator("#editor-options summary").click()
            page.locator("#native").click()
            expect(page.locator("#screen")).to_be_enabled(timeout=30000)
            expect(geom.locator("#objects")).to_contain_text("22,0°")
            page.locator("#open-manage").click()
            runtime.locator("#export").click()
            assert json.loads(runtime.locator("#output").input_value())["version"] == 2
            page.locator("#open-design").click()
            if screenshot:
                page.screenshot(path=str(output), animations="disabled")
                page.locator("#focus-preview").click()
                page.screenshot(path=str(output.with_name("studio-alpha-preview.png")), animations="disabled")
                page.locator("#focus-preview").click()
            # Narrow desktop must remain horizontally usable; both frames retain state.
            page.set_viewport_size({"width": 1000, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
            expect(page.locator('#screen-nav button[data-screen="climate"]')).to_be_visible()
            page.set_viewport_size({"width": 1680, "height": 1050})
            page.locator('#screen-nav button[data-screen="screensaver"]').click()
            expect(runtime.locator("#screen-section")).to_be_visible(timeout=30000)
            runtime.locator("#screen-mode").select_option("black")
            runtime.locator("#screen-minutes").fill("3")
            expect(runtime.locator("#screen-preview")).to_have_attribute("data-mode", "black")
            page.locator('#screen-nav button[data-screen="home"]').click()
            expect(page.locator("#screen")).to_have_value("screensaver")
            runtime.locator("#screen-apply").click()
            page.locator("#open-manage").click()
            runtime.locator("#export").click()
            exported = json.loads(runtime.locator("#output").input_value())
            assert exported["version"] == 4 and exported["screen"] == {"screensaverMinutes": 3, "screensaverBrightness": 0}
            assert len(exported["climate"]["rooms"]) == 1
            runtime.locator("#save-project").click()
            expect(runtime.locator("#status")).to_contain_text("Projectkopie opgeslagen", timeout=60000)
            expect(page.locator("#save-guide")).to_be_hidden()
            saved_project = Path(runtime.locator("#project-path").inner_text())
            assert saved_project.is_relative_to(Path(work))
            assert (saved_project / "source" / "app.toml").is_file()
            assert json.loads((saved_project / "project-manifest.json").read_text(encoding="utf-8"))["version"] == 4
            # The project browser opens an independent saved workspace and revokes old write tokens.
            expect(page.locator("#project-list option").filter(has_text="Mijn dashboard")).to_have_count(1, timeout=30000)
            old_token = page.locator('meta[name="designer-token"]').get_attribute("content")
            page.on("dialog", lambda d: d.accept())
            page.locator("#project-list").select_option(saved_project.name)
            with page.expect_navigation():
                page.locator("#open-project").click()
            expect(page.locator("#screen")).to_be_enabled(timeout=30000)
            expect(page.locator("#active-project")).to_contain_text("Mijn dashboard")
            stale = page.request.post(url + "/api/project/open", headers={"X-Designer-Token": old_token}, data={"id": "base"})
            assert stale.status == 403
            page.locator("#open-manage").click()
            runtime.locator("#manual-catalog summary").first.click()
            runtime.locator("#catalog-file").set_input_files({"name": "homey-catalog.json", "mimeType": "application/json", "buffer": json.dumps(CATALOG).encode()})
            expect(runtime.locator("#catalogInfo")).to_contain_text("1 apparaten")
            runtime.locator("#restore-project").click()
            expect(runtime.locator("#status")).to_contain_text("Projectkoppelingen geladen")
            expect(runtime.locator("main")).not_to_have_attribute("inert", "")
            previous_revision = page.request.get(url + "/api/project/manifest").json()["revision"]
            expect(runtime.locator("#save-project")).to_have_text("Project bijwerken")
            runtime.locator("#name").fill("Bijgewerkt")
            expect(page.locator("#save-guide")).to_contain_text("Bewaar een projectkopie")
            runtime.locator("#save-project").click()
            expect(runtime.locator("#status")).to_contain_text("Project bijgewerkt")
            assert page.request.get(url + "/api/project/manifest").json()["manifest"]["name"] == "Bijgewerkt"
            assert len(page.request.get(url + "/api/projects").json()["projects"]) == 1
            stale_update = page.request.post(url + "/api/project/update", headers={"X-Designer-Token": page.locator('meta[name="designer-token"]').get_attribute("content")}, data={"manifest": exported, "expectedRevision": previous_revision})
            assert stale_update.status == 400
            with page.expect_download() as downloaded_manifest:
                runtime.locator("#download-manifest").click()
            assert json.loads(Path(downloaded_manifest.value.path()).read_text(encoding="utf-8"))["screen"] == {"screensaverMinutes": 3, "screensaverBrightness": 0}
            # Actual server compiles a fresh room TFT and validates against a supplied catalog.
            page.locator("#open-install").click()
            for box in page.locator("#setup-baseline input").all():
                box.check()
            page.locator("#setup-next").click()
            for box in page.locator("#setup-backups input").all():
                box.check()
            page.locator("#setup-install").click()
            expect(runtime.locator("#install-guide")).to_be_visible()
            expect(runtime.locator("#install-next-action")).to_have_text("Homey-gegevens ophalen")
            runtime.locator("#install-catalog").set_input_files({"name": "fresh.json", "mimeType": "application/json", "buffer": json.dumps(CATALOG).encode()})
            expect(runtime.locator("#install-next-action")).to_have_text("Update controleren")
            runtime.locator("#installed-display-options summary").click()
            runtime.locator("#installed-display").set_input_files({"name": "installed.tft", "mimeType": "application/octet-stream", "buffer": b"synthetic installed TFT"})
            expect(runtime.locator("#installed-display-confirm")).not_to_be_checked()
            runtime.locator("#prepare-install").click()
            expect(runtime.locator("#status")).to_contain_text("Bevestig dat de TFT-back-up")
            runtime.locator("#installed-display-confirm").check()
            with page.expect_download(timeout=180000) as downloaded_install:
                runtime.locator("#prepare-install").click()
            with zipfile.ZipFile(downloaded_install.value.path()) as z:
                assert set(z.namelist()) == {"display.tft", "manifest.json", "reference-original.tft", "preflight.json"}
                assert json.loads(z.read("preflight.json"))["variant"] == "rooms"
                report = json.loads(z.read("preflight.json"))
                assert report["hardwareVerified"] is False
                assert report["updatePlan"]["action"] == "display-and-settings"
                assert report["updatePlan"]["hardwareVerified"] is False
            expect(runtime.locator("#update-plan-status")).to_contain_text("TFT-bestand en de instellingen verschillen")
            expect(runtime.locator("#status")).to_contain_text("Nog niets geïnstalleerd")
            expect(runtime.locator("#install-next-action")).to_have_text("Scherm installeren")
            expect(runtime.locator("#install-steps [data-install-step=display]")).to_have_attribute("data-state", "volgende")
            expect(runtime.locator("#upload-controls")).to_be_visible()
            expect(runtime.locator("#upload-start")).to_be_disabled()
            runtime.locator("#upload-panel-ip").fill("192.168.1.152")
            runtime.locator("#upload-host-ip").fill("192.168.1.100")
            runtime.locator("#upload-confirm-ip").fill("192.168.1.152")
            for box in runtime.locator("[data-upload-check]").all():
                box.check()
            expect(runtime.locator("#upload-start")).to_be_enabled()
            simulated = {"state": "transferring", "active": True, "hardwareVerified": False, "requestedOffset": 50, "size": 100}
            def start_upload(route):
                body = route.request.post_data_json
                assert body["stageId"] and body["panelIp"] == "192.168.1.152"
                assert all(body["checks"].values())
                simulated["transferId"]=body["stageId"]
                route.fulfill(json=simulated)
            def upload_status(route):
                route.fulfill(json=simulated)
            def acknowledge(route):
                assert route.request.post_data_json["outcome"] == "display_checked"
                route.fulfill(json={"state": "closed", "active": False, "hardwareVerified": False, "requestedOffset": 0, "transferId": simulated["transferId"], "outcome": "display_checked"})
            page.route("**/api/tft/start", start_upload)
            page.route("**/api/tft/status", upload_status)
            page.route("**/api/tft/acknowledge", acknowledge)
            runtime.locator("#upload-start").click()
            expect(runtime.locator("#upload-dialog")).to_be_visible()
            expect(runtime.locator("#upload-progress-text")).to_contain_text("50%")
            expect(runtime.locator("#upload-close")).to_be_disabled()
            simulated.update(state="verify_display", active=False)
            runtime.locator("#upload-status-refresh").click()
            expect(runtime.locator("#upload-display-checked")).to_be_visible()
            runtime.locator("#upload-display-checked").click()
            expect(runtime.locator("#upload-close")).to_be_enabled()
            runtime.locator("#upload-close").click()
            expect(runtime.locator("#upload-dialog")).to_be_hidden()
            expect(runtime.locator("#install-next-action")).to_have_text("Naar Homey-instellingen")
            expect(runtime.locator("#install-next")).to_contain_text("publiceer de instellingen via Homey en projecten")
            expect(runtime.locator("#install-steps [data-install-step=settings]")).to_have_attribute("data-state", "volgende")
            expect(runtime.locator("#install-steps [data-install-step=display]")).to_have_attribute("data-state", "gereed")
            assert not errors, errors
            browser.close()
        print("Studio: shared navigation, tile selection, sample preview, dirty guards, save, artwork switch and retained room/manifest passed.")
    finally:
        server.terminate()
        server.wait(timeout=10)
