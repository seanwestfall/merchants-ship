"""Geometry integrity and actual file generation checks; run with unittest."""

import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import vlcc


class VLCCModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meshes = vlcc.build_ship()

    def test_reference_dimensions_and_underwater_fittings(self):
        points = [p for mesh in self.meshes for p in mesh.vertices]
        self.assertAlmostEqual(max(p[0] for p in points) - min(p[0] for p in points), 333)
        self.assertAlmostEqual(max(p[1] for p in points) - min(p[1] for p in points), 60)
        self.assertEqual(min(p[2] for p in points), 0)
        propeller = next(mesh for mesh in self.meshes if mesh.name == "Propeller")
        self.assertLess(max(p[2] for p in propeller.vertices), vlcc.Vessel().draft)
        self.assertLess(max(p[0] for p in propeller.vertices), -150)

    def test_every_triangle_is_finite_valid_and_has_area(self):
        for mesh in self.meshes:
            with self.subTest(part=mesh.name):
                self.assertTrue(mesh.vertices)
                self.assertTrue(mesh.faces)
                self.assertTrue(all(math.isfinite(c) for point in mesh.vertices for c in point))
                for face in mesh.faces:
                    self.assertTrue(all(0 <= i < len(mesh.vertices) for i in face))
                    a, b, c = (mesh.vertices[i] for i in face)
                    normal = vlcc.cross(vlcc.subtract(b, a), vlcc.subtract(c, a))
                    self.assertGreater(vlcc.dot(normal, normal), 1e-16)

    def test_waterline_remains_inside_boot_topping_when_draft_changes(self):
        vessel = vlcc.Vessel(draft=18)
        boot = next(mesh for mesh in vlcc.build_ship(vessel) if mesh.name.startswith("Boot topping"))
        self.assertLess(min(p[2] for p in boot.vertices), vessel.draft)
        self.assertGreater(max(p[2] for p in boot.vertices), vessel.draft)

    def test_invalid_dimensions_are_rejected(self):
        for vessel in [vlcc.Vessel(length=0), vlcc.Vessel(beam=float("nan")),
                       vlcc.Vessel(draft=31)]:
            with self.subTest(vessel=vessel), self.assertRaises(ValueError):
                vlcc.build_ship(vessel)

    def test_cli_generates_offline_html_and_complete_obj_materials(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "viewer.html"
            obj = Path(directory) / "ship.obj"
            result = subprocess.run(
                [sys.executable, str(Path(vlcc.__file__).resolve()), "--no-open",
                 "--output", str(output), "--export-obj", str(obj)],
                text=True, capture_output=True, check=True,
            )
            self.assertIn("Viewer:", result.stdout)
            html = output.read_text(encoding="utf-8")
            self.assertIn('id="vlcc-scene"', html)
            self.assertIn("Plotly.newPlot", html)
            self.assertNotIn("__PLOT__", html)
            self.assertNotIn("__LABELS__", html)
            self.assertNotIn('<script src="', html)
            lines = obj.read_text(encoding="utf-8").splitlines()
            vertex_count = sum(line.startswith("v ") for line in lines)
            faces = [tuple(int(i) for i in line.split()[1:]) for line in lines if line.startswith("f ")]
            self.assertEqual(vertex_count, sum(len(m.vertices) for m in self.meshes))
            self.assertEqual(len(faces), sum(len(m.faces) for m in self.meshes))
            self.assertTrue(all(1 <= i <= vertex_count for face in faces for i in face))
            self.assertIn("mtllib ship.mtl", lines)
            material = obj.with_suffix(".mtl").read_text(encoding="utf-8")
            self.assertEqual(material.count("newmtl "), len(self.meshes))


if __name__ == "__main__":
    unittest.main()
