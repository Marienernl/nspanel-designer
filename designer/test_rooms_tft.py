import tempfile
import unittest
from pathlib import Path

from server import Designer, ORIGINAL, FIRMWARE, cli, digest
from build_rooms import build_rooms, patch_climate
from nxwright.source.page_source import page_nx_path


class RoomsTFTTest(unittest.TestCase):
    def test_variant(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)/"work"
            d=Designer(work)
            before=d.state("climate")
            originals=[digest(p.read_bytes()) for p in (ORIGINAL,FIRMWARE)]
            files={p.relative_to(d.source):digest(p.read_bytes()) for p in d.source.rglob("*") if p.is_file()}
            out=Path(tmp)/"out"
            result=build_rooms(work,out)
            self.assertTrue(result["sha256"])
            self.assertGreater((out/"nspanel_rooms.tft").stat().st_size,1000000)
            self.assertEqual(originals,[digest(p.read_bytes()) for p in (ORIGINAL,FIRMWARE)])
            self.assertEqual(files,{p.relative_to(d.source):digest(p.read_bytes()) for p in d.source.rglob("*") if p.is_file()})
            rebuilt=Path(tmp)/"extracted"
            cli("extract",out/"nspanel_rooms.HMI",rebuilt)
            d.source=rebuilt
            state=d.state("climate")
            self.assertEqual([(i["id"],i["name"],i["type"]) for i in before["items"]],
                             [(i["id"],i["name"],i["type"]) for i in state["items"][:-2]])
            self.assertEqual([i["name"] for i in state["items"][-2:]],["zz_room","next_room"])
            script=(rebuilt/page_nx_path("climate")).read_text(encoding="utf-8")
            self.assertIn("climate,target_room,",script)
            self.assertIn("climate,room_next,",script)
            self.assertIn("climate,rooms_ready,",script)
            self.assertIn("zz_room.val=0",script)
            self.assertEqual(d.app()["pages"],before["pages"])
            for p in rebuilt.rglob("*.nx"):
                rel=p.relative_to(rebuilt)
                if rel!=Path(page_nx_path("climate")):
                    self.assertEqual(digest(p.read_bytes()),files[rel],str(rel))
            print("Separate room-aware HMI/TFT compiled; original sources, existing IDs and other page events preserved.")


if __name__=="__main__":
    unittest.main()
