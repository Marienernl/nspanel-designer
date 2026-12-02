"""Artwork roundtrip tests on the actual upstream HMI and a real browser."""
import copy
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.request import urlopen

from PIL import Image
from playwright.sync_api import sync_playwright
from server import Designer, ORIGINAL, FIRMWARE, digest
from artwork import Artwork


def edit(state, layer_id, **values):
    return {"action": "edit", "id": layer_id, "values": values}


def item(state, name):
    return next(i["attrs"] for i in state["items"] if i["name"] == name)


class ArtworkTest(unittest.TestCase):
    def test_artwork_roundtrip(self):
        with tempfile.TemporaryDirectory() as work:
            d = Designer(work)
            art = Artwork(d)
            original = [digest(p.read_bytes()) for p in (ORIGINAL, FIRMWARE)]
            events = {p.relative_to(d.source): p.read_bytes() for p in d.source.rglob("*.nx")}
            app = (d.source / "app.toml").read_bytes()
            # Verify every base picture mapping, and all explicit links.
            for page in [p["name"] for p in art.layout["pages"] if p["name"] != "boot"]:
                s = art.state(page)
                names = {i["name"] for i in s["items"]}
                for bound in s["links"].values():
                    self.assertTrue(set(bound) <= names, (page, bound, names))
                for name in s["pictures"].values():
                    with Image.open(d.picture_path(name)) as im:
                        self.assertEqual(im.size, (480,320), (page, name))
            s = art.state("climate")
            plus = next(l for l in s["layers"] if l["id"] == "button:2")
            x = item(s,"plus")["x"]
            draft = art.preview("climate",s["revision"],[edit(s,"button:2",x=plus["x"]+5)],"climate")
            import io
            with Image.open(io.BytesIO(draft)) as image:
                self.assertEqual(image.size,(480,320))
            self.assertEqual(art.state("climate")["revision"],s["revision"])
            self.assertEqual(art.state("climate")["hashes"],s["hashes"])
            result = art.save("climate",s["revision"],[edit(s,"button:2",x=plus["x"]+5)])
            self.assertEqual(item(result,"plus")["x"],x+5)
            self.assertNotEqual(s["hashes"],result["hashes"])
            self.assertFalse(result["externalChange"])
            with self.assertRaises(ValueError):
                art.save("climate",s["revision"],[edit(s,"button:2",x=plus["x"]+6)])
            with self.assertRaises(ValueError):
                art.save("climate",result["revision"],[edit(result,"button:2",x=999)])
            self.assertEqual(result["revision"],art.state("climate")["revision"])
            # Normal + active backgrounds are both regenerated, while
            # navigation keeps its original identity.
            home = art.state("home")
            music = next(l for l in home["layers"] if l["id"]=="button:2")
            moved = art.save("home",home["revision"],[edit(home,"button:2",y=music["y"]-6)])
            self.assertEqual(set(moved["hashes"]),{"home","home-on"})
            self.assertTrue(all(home["hashes"][k]!=moved["hashes"][k] for k in home["hashes"]))
            self.assertEqual(item(moved,"nav_med")["y"],item(home,"nav_med")["y"]-6)
            # Regenerate normal/bare artwork for media without moving firmware cover.
            media = art.state("media")
            btn = next(l for l in media["layers"] if l["id"]=="button:1")
            moved_media = art.save("media",media["revision"],[edit(media,"button:1",y=btn["y"]-3)])
            self.assertEqual(set(moved_media["hashes"]),{"media","media-bare"})
            self.assertNotEqual(media["hashes"]["media"],moved_media["hashes"]["media"])
            self.assertEqual(item(moved_media,"cover_ic"),item(media,"cover_ic"))
            # Nested static label must follow the timer preset card.
            timer = art.state("timer")
            card = next(l for l in timer["layers"] if l["id"]=="card:0")
            label = next(l for l in timer["layers"] if l["id"]=="label:0")
            moved_timer = art.save("timer",timer["revision"],[edit(timer,"card:0",y=card["y"]-4)])
            self.assertEqual(next(l for l in moved_timer["layers"] if l["id"]=="label:0")["y"],label["y"]-4)
            self.assertEqual(item(moved_timer,"add1")["y"],item(timer,"add1")["y"]-4)
            # Persist across process restarts.
            self.assertEqual(Artwork(Designer(work)).state("home")["layers"],moved["layers"])
            self.assertEqual(events,{p.relative_to(d.source):p.read_bytes() for p in d.source.rglob("*.nx")})
            self.assertEqual(app,(d.source/"app.toml").read_bytes())
            self.assertEqual(original,[digest(p.read_bytes()) for p in (ORIGINAL,FIRMWARE)])
            self.assertTrue(d.build()["sha256"])
            print("Artwork: mappings, linked touches, timer labels, normal/on/bare resources, restart, original code/IDs and TFT build passed.")

    def test_reversible_mood_visibility(self):
        from nxwright.source.page_source import page_nx_path
        from nxwright.source.nx_files import event_blocks
        with tempfile.TemporaryDirectory() as work:
            d = Designer(work)
            art = Artwork(d)
            state = art.state("moods")
            event_path = d.source / page_nx_path("moods")
            original = event_path.read_text(encoding="utf-8")
            original_blocks = event_blocks(original, str(event_path))
            hide = {"action": "visibility", "id": "card:2", "hidden": True}
            for invalid in ({**hide, "id": "button:0"}, {**hide, "hidden": 1}):
                with self.assertRaises(ValueError):
                    art.operations(state, [invalid])
            with self.assertRaises(ValueError):
                art.operations(art.state("climate"), [hide])
            draft = art.preview("moods", state["revision"], [hide], "moods")
            self.assertTrue(draft)
            self.assertEqual(art.state("moods")["revision"], state["revision"])
            hidden = art.save("moods", state["revision"], [hide])
            self.assertTrue(next(l for l in hidden["layers"] if l["id"] == "card:2")["hidden"])
            self.assertNotEqual(hidden["hashes"], state["hashes"])
            self.assertEqual(hidden["items"], state["items"])
            modified = event_path.read_text(encoding="utf-8")
            for name in ("i03", "l03"):
                self.assertIn(f"tsw {name},0", modified)
                self.assertIn(f"vis {name},0", modified)
            modified_blocks = event_blocks(modified, str(event_path))
            self.assertEqual(set(modified_blocks), set(original_blocks))
            for key, block in original_blocks.items():
                if key[0] != "moods":
                    self.assertEqual([line for _, line in block.code_lines()], [line for _, line in modified_blocks[key].code_lines()])
            self.assertTrue(d.build()["sha256"])
            reopened = Artwork(Designer(work))
            self.assertTrue(next(l for l in reopened.state("moods")["layers"] if l["id"] == "card:2")["hidden"])
            restored = reopened.save("moods", hidden["revision"], [{**hide, "hidden": False}])
            self.assertEqual(restored["layers"], state["layers"])
            restored_blocks = event_blocks(event_path.read_text(encoding="utf-8"), str(event_path))
            for key, block in original_blocks.items():
                self.assertEqual([line for _, line in block.code_lines()],
                                 [line for _, line in restored_blocks[key].code_lines()])
            self.assertTrue(reopened.designer.build()["sha256"])

    def test_extra_native_tiles(self):
        from extra_tiles import append_tiles
        from nxwright.source.page_source import page_nx_path
        from nxwright.source.nx_files import event_blocks
        with tempfile.TemporaryDirectory() as work:
            d = Designer(work)
            state = d.state("moods")
            event_path = d.source / page_nx_path("moods")
            before = event_path.read_bytes()
            # Make room in a disposable snapshot by shrinking and moving
            # the original native control pair (not the upstream source).
            edits = []
            for item in state["items"]:
                if item["name"] in ("i01", "l01"):
                    edits.append({"id": item["id"], "name": item["name"],
                                  "attrs": {"x": 18, "y": 64 if item["name"] == "i01" else 80,
                                            "w": 32, "h": 16}})
            d.save("moods", state["revision"], edits)
            tile = {"slot": 9, "x": 60, "y": 68, "w": 40, "h": 80}
            for invalid in ({**tile, "slot": 1}, {**tile, "x": 450}, {**tile, "x": 18}):
                with self.assertRaises(ValueError):
                    append_tiles(d, [invalid])
                self.assertEqual(event_path.read_bytes(), before)
            original_items = d.state("moods")["items"]
            append_tiles(d, [tile])
            updated = d.state("moods")
            self.assertEqual(updated["items"][:-2], original_items)
            self.assertEqual([i["name"] for i in updated["items"][-2:]], ["i09", "l09"])
            events = event_blocks(event_path.read_text(encoding="utf-8"), str(event_path))
            original = event_blocks(before.decode("utf-8"), str(event_path))
            for key, block in original.items():
                self.assertEqual([s for _,s in block.code_lines()], [s for _,s in events[key].code_lines()])
            self.assertTrue(d.build()["sha256"])

    def test_browser(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        url=f"http://127.0.0.1:{port}"
        with tempfile.TemporaryDirectory() as work:
            server=subprocess.Popen([sys.executable,str(Path(__file__).with_name("server.py")),"--work",work,"--port",str(port)])
            try:
                for _ in range(120):
                    try:
                        with urlopen(url,timeout=1) as r:
                            if r.status==200: break
                    except OSError:
                        time.sleep(.25)
                else:
                    self.fail("Server failed to start")
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    tab=browser.new_page(viewport={"width":1440,"height":900})
                    errors=[]
                    tab.on("pageerror",lambda e: errors.append(str(e)))
                    tab.on("dialog",lambda d:d.accept())
                    tab.goto(url+"/artwork")
                    tab.locator("#pages button").first.wait_for()
                    self.assertEqual(tab.locator("#pages button").count(),8)
                    tab.locator("#layers button",has_text="Knop · plus").click()
                    self.assertIn("plus",tab.locator("#linked").inner_text())
                    field=tab.locator("#props input[type=number]").first
                    old=int(field.input_value())
                    field.fill(str(old-5));field.press("Tab")
                    tab.locator("#undo").click()
                    self.assertEqual(int(tab.locator("#props input[type=number]").first.input_value()),old)
                    tab.locator("#redo").click()
                    self.assertEqual(int(tab.locator("#props input[type=number]").first.input_value()),old-5)
                    with tab.expect_response(lambda response: response.url.endswith("/api/artwork/save"), timeout=60000) as saving:
                        tab.locator("#save").click()
                    response = saving.value
                    self.assertTrue(response.ok, response.text())
                    tab.wait_for_function("document.querySelector('#status').textContent.includes('nxwright check geslaagd')",timeout=10000)
                    tab.locator("#preview").click()
                    tab.wait_for_function("document.querySelector('#exact').naturalWidth===480")
                    tab.locator("#preview").click()
                    tab.locator("#addLabel").click()
                    self.assertEqual(tab.locator(".shape.selected").inner_text(),"Text")
                    own = tab.locator(".shape.selected").get_attribute("data-id")
                    tab.locator("#duplicate").click()
                    duplicate = tab.locator(".shape.selected").get_attribute("data-id")
                    self.assertNotEqual(own, duplicate)
                    tab.locator("#remove").click()
                    self.assertFalse(tab.locator(".shape.selected").count())
                    self.assertEqual(tab.locator(f'[data-id="{own}"]').count(), 1)
                    self.assertEqual(tab.locator(f'[data-id="{duplicate}"]').count(), 0)
                    tab.locator("#undo").click()
                    self.assertEqual(tab.locator(f'[data-id="{duplicate}"]').count(), 1)
                    tab.locator(f'[data-layer-id="{duplicate}"]').click()
                    tab.keyboard.press("Delete")
                    self.assertEqual(tab.locator(f'[data-id="{duplicate}"]').count(), 0)
                    with tab.expect_response(lambda response: response.url.endswith("/api/artwork/save"), timeout=60000) as saving:
                        tab.locator("#save").click()
                    self.assertTrue(saving.value.ok, saving.value.text())
                    tab.reload()
                    tab.locator("#pages button").first.wait_for()
                    self.assertEqual(tab.locator(f'[data-id="{own}"]').count(), 1)
                    tab.locator(f'[data-layer-id="{own}"]').click()
                    tab.locator("#remove").click()
                    with tab.expect_response(lambda response: response.url.endswith("/api/artwork/save"), timeout=60000) as saving:
                        tab.locator("#save").click()
                    self.assertTrue(saving.value.ok, saving.value.text())
                    tab.reload()
                    tab.locator("#pages button").first.wait_for()
                    self.assertEqual(tab.locator(f'[data-id="{own}"]').count(), 0)
                    tab.locator("#pages button", has_text="moods").click()
                    tab.locator('[data-layer-id="card:2"]').click()
                    tab.locator("#toggle-tile-visibility").click()
                    self.assertEqual(tab.locator('[data-id="card:2"]').count(), 0)
                    self.assertIn("Verborgen", tab.locator('[data-layer-id="card:2"]').inner_text())
                    tab.locator("#undo").click()
                    self.assertEqual(tab.locator('[data-id="card:2"]').count(), 1)
                    tab.locator("#redo").click()
                    self.assertEqual(tab.locator('[data-id="card:2"]').count(), 0)
                    tab.locator('[data-layer-id="card:2"]').click()
                    tab.locator("#toggle-tile-visibility").click()
                    self.assertEqual(tab.locator('[data-id="card:2"]').count(), 1)
                    self.assertFalse(errors,errors)
                    browser.close()
            finally:
                server.terminate()
                server.wait(timeout=10)
        print("Artwork browser: navigation, layer properties, undo/redo, save, native preview and decorative layer editing passed.")

if __name__=="__main__":
    unittest.main()
