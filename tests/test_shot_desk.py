import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from shot_lab import ARMS, generate


CANVAS = Path(__file__).resolve().parents[1] / "workflows" / "H3-Shot-Desk.json"


class TestShotDesk(unittest.TestCase):
    def test_every_link_is_backed_by_both_ports(self):
        graph = json.loads(CANVAS.read_bytes())
        nodes = {n["id"]: n for n in graph["nodes"]}
        self.assertEqual(len(nodes), len(graph["nodes"]))
        seen = set()
        for link, src, slot, dst, port, _ in graph["links"]:
            self.assertNotIn(link, seen)
            seen.add(link)
            self.assertIn(link, nodes[src]["outputs"][slot]["links"])
            self.assertEqual(link, nodes[dst]["inputs"][port]["link"])
        self.assertTrue((CANVAS.parent / nodes[1]["widgets_values"][0]).is_file())

    def test_two_stages_and_four_arms_use_one_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            for stage in ("preview", "full"):
                out = Path(tmp) / stage
                generate(CANVAS, out, "armor", 77, stage)
                manifest = json.loads((out / "manifest.json").read_bytes())
                self.assertEqual(len(manifest["variants"]), 4)
                for row in manifest["variants"]:
                    raw = (out / row["workflow"]).read_bytes()
                    self.assertEqual(row["canvas_sha256"], hashlib.sha256(raw).hexdigest())
                    nodes = {n["id"]: n for n in json.loads(raw)["nodes"]}
                    style, action = ARMS[row["arm"]]
                    self.assertEqual(nodes[3]["widgets_values"], [77, "fixed"])
                    self.assertEqual(nodes[4]["widgets_values"], [0.5 if style else 0.0])
                    self.assertEqual(nodes[5]["widgets_values"], [0.3 if action else 0.0])
                    self.assertEqual(nodes[6]["widgets_values"], [stage == "full"])
                    self.assertEqual(nodes[44]["widgets_values"][0], row["prefix"] + "-" + stage)
