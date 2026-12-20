"""Exercise the published CLI and verify the sample's actual data and geometry."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

import ezdxf

SKILL = Path(__file__).resolve().parents[1] / "skills" / "design-garden-cad"
sys.path.insert(0, str(SKILL / "scripts"))
from geometry import solve, union_area

EXAMPLE = SKILL / "assets" / "pavilion.json"


class Garden(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_baseline(self):
        a = solve(self.p)[0]
        self.assertEqual(a["seats"], 28)
        self.assertEqual(a["building_m2"], 200)
        self.assertAlmostEqual(a["green_estimate_m2"], 1353.6)
        self.assertAlmostEqual(a["floor_above_water"], 1.38)
        self.assertEqual(sum(r["seats"] for r in a["rooms"].values()), a["seats"])

    def test_union(self):
        self.assertEqual(union_area([(1, 1, 3, 3), (0, 0, 2, 2), (1, 1, 3, 3)]), 7)

    def test_tree_conflict(self):
        self.p["trees"][0][1:3] = [14, 14]
        with self.assertRaisesRegex(ValueError, "Tree conflict"):
            solve(self.p)

    def test_seat_update(self):
        self.p["tables"][0][2] = 2
        with self.assertRaisesRegex(ValueError, "seats"):
            solve(self.p)
        self.p["targets"]["seats"] = 26
        self.assertEqual(solve(self.p)[0]["seats"], 26)

    def test_off_wall(self):
        self.p["openings"][0][2] = 0.7
        with self.assertRaisesRegex(ValueError, "off wall"):
            solve(self.p)

    def test_isolated_room(self):
        self.p["openings"][9][-1] = "window"
        with self.assertRaisesRegex(ValueError, "Unreachable"):
            solve(self.p)

    def test_table_at_door(self):
        self.p["tables"][0][:2] = [7, 1.35]
        with self.assertRaisesRegex(ValueError, "conflict"):
            solve(self.p)

    def test_room_overlap(self):
        self.p["rooms"][1][2] = 6.2
        with self.assertRaisesRegex(ValueError, "overlap"):
            solve(self.p)

    def test_export(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "concept"
            cmd = [sys.executable, str(SKILL / "scripts" / "build.py"), str(EXAMPLE), str(out)]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertTrue((out / "sheets.pdf").read_bytes().startswith(b"%PDF-"))
            self.assertEqual(
                json.loads((out / "metrics.json").read_text(encoding="utf-8"))["seats"], 28
            )
            for svg in ("01_SITE", "02_PLAN", "03_VIEWS"):
                ElementTree.parse(out / (svg + ".svg"))
            doc = ezdxf.readfile(out / "garden.dxf")
            audit = doc.audit()
            self.assertFalse(audit.errors or audit.fixes)
            self.assertEqual(doc.units, 4)
            for name, scales in zip(("01_SITE", "02_PLAN", "03_VIEWS"), ([250], [100], [100, 100])):
                layout = doc.layout(name)
                self.assertEqual((layout.dxf.paper_width, layout.dxf.paper_height), (420, 297))
                self.assertEqual(
                    [
                        v.dxf.view_height / v.dxf.height
                        for v in layout.query("VIEWPORT")
                        if v.dxf.id != 1
                    ],
                    scales,
                )
            verts = 0
            for line in (out / "garden.obj").read_text(encoding="ascii").splitlines():
                if line.startswith("v "):
                    verts += 1
                elif line.startswith("f "):
                    self.assertTrue(all(0 < int(j) <= verts for j in line.split()[1:]))
            self.assertGreater(verts, 100)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_overflow(self):
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp) / "project.json"
            out = Path(temp) / "result"
            self.p["scales"]["site"] = 50
            src.write_text(json.dumps(self.p))
            result = subprocess.run(
                [sys.executable, str(SKILL / "scripts" / "build.py"), str(src), str(out)],
                capture_output=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
