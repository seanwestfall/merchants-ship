"""Geometry integrity and actual file generation checks; run with unittest."""

import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import suezmax


class SuezmaxModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meshes = suezmax.build_ship()

    def test_reference_dimensions_and_underwater_fittings(self):
        vessel = suezmax.Vessel()
        points = [point for mesh in self.meshes for point in mesh.vertices]
        self.assertEqual((vessel.length, vessel.beam, vessel.depth, vessel.draft),
                         (274, 48, 23.2, 16))
        self.assertAlmostEqual(max(p[0] for p in points) - min(p[0] for p in points), 274)
        self.assertAlmostEqual(max(p[1] for p in points) - min(p[1] for p in points), 48)
        self.assertEqual(min(p[2] for p in points), 0)
        propeller = next(mesh for mesh in self.meshes if mesh.name == "Propeller")
        self.assertGreater(min(p[2] for p in propeller.vertices), 0)
        self.assertLess(max(p[2] for p in propeller.vertices), vessel.draft)
        self.assertLess(max(p[0] for p in propeller.vertices), -0.4 * vessel.length)

    def test_every_triangle_is_finite_valid_and_has_area(self):
        for mesh in self.meshes:
            with self.subTest(part=mesh.name):
                self.assertTrue(mesh.vertices)
                self.assertTrue(mesh.faces)
                self.assertTrue(all(math.isfinite(c) for point in mesh.vertices for c in point))
                for face in mesh.faces:
                    self.assertTrue(all(0 <= i < len(mesh.vertices) for i in face))
                    a, b, c = (mesh.vertices[i] for i in face)
                    normal = suezmax.cross(suezmax.subtract(b, a), suezmax.subtract(c, a))
                    self.assertGreater(suezmax.dot(normal, normal), 1e-16)

    def test_waterline_and_equal_physical_scale(self):
        vessel = suezmax.Vessel()
        figure = suezmax.make_figure(self.meshes, vessel)
        water = next(trace for trace in figure.data
                     if trace.meta and trace.meta.get("category") == "water")
        self.assertEqual(set(water.z), {16})
        self.assertFalse(water.visible)
        self.assertEqual(figure.layout.scene.aspectmode, "data")
        boot = next(mesh for mesh in self.meshes if mesh.name.startswith("Boot topping"))
        self.assertLess(min(p[2] for p in boot.vertices), vessel.draft)
        self.assertGreater(max(p[2] for p in boot.vertices), vessel.draft)

    def test_waterline_remains_inside_boot_topping_when_draft_changes(self):
        vessel = suezmax.Vessel(draft=14)
        boot = next(mesh for mesh in suezmax.build_ship(vessel)
                    if mesh.name.startswith("Boot topping"))
        self.assertLess(min(p[2] for p in boot.vertices), vessel.draft)
        self.assertGreater(max(p[2] for p in boot.vertices), vessel.draft)

    def test_invalid_dimensions_are_rejected(self):
        for vessel in [suezmax.Vessel(length=0), suezmax.Vessel(beam=float("nan")),
                       suezmax.Vessel(draft=suezmax.Vessel().depth)]:
            with self.subTest(vessel=vessel), self.assertRaises(ValueError):
                suezmax.build_ship(vessel)

    def test_cli_generates_offline_suezmax_html_and_complete_obj_materials(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "viewer.html"
            obj = Path(directory) / "ship.obj"
            result = subprocess.run(
                [sys.executable, str(Path(suezmax.__file__).resolve()), "--no-open",
                 "--output", str(output), "--export-obj", str(obj)],
                text=True, capture_output=True, check=True,
            )
            self.assertIn("Viewer:", result.stdout)
            html = output.read_text(encoding="utf-8")
            self.assertIn('id="suezmax-scene"', html)
            self.assertIn("Suezmax", html)
            self.assertIn("160,000 DWT", html)
            self.assertNotIn("300,000 DWT", html)
            self.assertIn("Plotly.newPlot", html)
            self.assertNotIn("__PLOT__", html)
            self.assertNotIn("__LABELS__", html)
            self.assertNotIn('<script src="', html)
            lines = obj.read_text(encoding="utf-8").splitlines()
            vertex_count = sum(line.startswith("v ") for line in lines)
            faces = [tuple(int(i) for i in line.split()[1:]) for line in lines if line.startswith("f ")]
            self.assertEqual(vertex_count, sum(len(mesh.vertices) for mesh in self.meshes))
            self.assertEqual(len(faces), sum(len(mesh.faces) for mesh in self.meshes))
            self.assertTrue(all(1 <= i <= vertex_count for face in faces for i in face))
            self.assertIn("mtllib ship.mtl", lines)
            self.assertIn("Suezmax", lines[0])
            material = obj.with_suffix(".mtl").read_text(encoding="utf-8")
            self.assertEqual(material.count("newmtl "), len(self.meshes))


if __name__ == "__main__":
    unittest.main()
