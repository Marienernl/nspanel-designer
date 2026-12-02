import tempfile
import unittest
from pathlib import Path

from nxwright.source.page_source import page_nx_path

from build_personal_home import NEW_FIELDS, build_personal_home, style_values
from server import Designer, ORIGINAL, FIRMWARE, cli, digest


class PersonalHomeTest(unittest.TestCase):
    def test_style(self):
        raw={"format":"nspanel-personal-style-concept","version":1,"baseStyle":{"bg":"#112233"},
             "pageStyle":{"home":{"accent":"#ff4400","round":"8"}}}
        self.assertEqual(style_values(raw),{"bg":"#112233","tile":"#202c3b","accent":"#ff4400","round":8})
        with self.assertRaises(ValueError):
            style_values({**raw,"baseStyle":{"bg":"url()"}})

    def test_native_variant(self):
        originals=[digest(p.read_bytes()) for p in (ORIGINAL,FIRMWARE)]
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)/"work"
            d=Designer(work)
            before=d.state("home")
            files={p.relative_to(d.source):digest(p.read_bytes()) for p in d.source.rglob("*.nx")}
            out=Path(tmp)/"out"
            result=build_personal_home(out)
            tft=out/"nspanel_personal_home.tft"
            self.assertGreater(tft.stat().st_size,1000000)
            self.assertEqual(result["sha256"],digest(tft.read_bytes()))
            self.assertEqual(originals,[digest(p.read_bytes()) for p in (ORIGINAL,FIRMWARE)])
            rebuilt=Path(tmp)/"extracted"
            cli("extract",out/"nspanel_personal_home.HMI",rebuilt)
            d.source=rebuilt
            state=d.state("home")
            self.assertEqual(d.app()["pages"],before["pages"])
            self.assertEqual([(i["id"],i["name"],i["type"]) for i in before["items"]],
                             [(i["id"],i["name"],i["type"]) for i in state["items"][:-len(NEW_FIELDS)]])
            self.assertEqual([i["name"] for i in state["items"][-len(NEW_FIELDS):]],list(NEW_FIELDS))
            for i in state["items"][-len(NEW_FIELDS):]:
                a=i["attrs"]
                if all(k in a for k in ("x","y","w","h")):
                    self.assertLessEqual(a["x"]+a["w"],454)
                    self.assertLessEqual(a["y"]+a["h"],320)
            script=(rebuilt/page_nx_path("home")).read_text(encoding="utf-8")
            for marker in ("home,personal_ready,","home,personal_plus,","home,personal_minus,","zz_pkey.val=0",
                           "tsw nav_timer,0","vis tmr,0","page media","page climate"):
                self.assertIn(marker,script)
            for p in rebuilt.rglob("*.nx"):
                rel=p.relative_to(rebuilt)
                if rel!=Path(page_nx_path("home")):
                    self.assertEqual(digest(p.read_bytes()),files[rel],str(rel))
            print("Native personal home compiled, old page/component IDs and unrelated events retained.")


if __name__=="__main__":
    unittest.main()
