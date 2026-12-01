"""Headless browser test of the actual local editor and original Nextion data."""
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
url = f"http://127.0.0.1:{port}"
with tempfile.TemporaryDirectory() as work:
    server = subprocess.Popen([sys.executable, str(Path(__file__).with_name("server.py")), "--work", work, "--port", str(port)])
    try:
        for attempt in range(120):
            try:
                with urlopen(url, timeout=1) as r:
                    if r.status == 200:
                        break
            except OSError:
                time.sleep(.25)
        else:
            raise RuntimeError("Designer server did not start")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.locator("#pages button").first.wait_for()
            assert page.locator("#pages button").count() == 9
            page.locator("#pages button").filter(has_text="climate").click()
            page.locator("#layers button").filter(has_text="tgt_txt").click()
            screenshot = os.environ.get("NSPANEL_DESIGNER_SCREENSHOT")
            if screenshot:
                page.wait_for_function("document.querySelector('#background').naturalWidth > 0")
                page.evaluate("document.fonts.ready")
                Path(screenshot).parent.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=screenshot, full_page=True, animations="disabled")
            field = page.locator("#props input[type=number]").first
            old = int(field.input_value())
            field.fill(str(old + 2))
            field.press("Tab")
            page.locator("#undo").click()
            assert int(page.locator("#props input[type=number]").first.input_value()) == old
            page.locator("#redo").click()
            assert int(page.locator("#props input[type=number]").first.input_value()) == old + 2
            page.locator("#snap").uncheck()
            selected = page.locator(".object.selected")
            box = selected.bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] / 2 + 20, box["y"] + box["height"] / 2, steps=5)
            page.mouse.up()
            assert int(page.locator("#props input[type=number]").first.input_value()) != old + 2
            page.locator("#save").click()
            page.wait_for_function("document.querySelector('#status').textContent.includes('nxwright check geslaagd')")
            page.locator("#preview").click()
            page.wait_for_function("document.querySelector('#exact').naturalWidth === 480")
            page.locator("#preview").click()
            page.locator("#build").click()
            page.locator("#downloads a", has_text="Download TFT").wait_for(timeout=120000)
            with page.expect_download() as download:
                page.locator("#downloads a", has_text="Download TFT").click()
            assert download.value.suggested_filename == "nspanel_soft_dark.tft"
            assert not errors, errors
            browser.close()
        print("Browser: 9 pages, property edit, undo/redo, drag, save, native preview, compile and TFT download passed.")
    finally:
        server.terminate()
        server.wait(timeout=10)
