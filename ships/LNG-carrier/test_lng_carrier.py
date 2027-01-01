"""Verify LNG-specific geometry and generated offline/export artifacts."""

import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import lng_carrier


class LNGCarrierModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meshes = lng_carrier.build_ship()

    def test_reference_dimensions_and_underwater_fittings(self):
        vessel = lng_carrier.Vessel()
        points = [point for mesh in self.meshes for point in mesh.vertices]
        self.assertEqual((vessel.length, vessel.beam, vessel.depth, vessel.draft),
                         (289.5, 49, 27, 11.6))
        self.assertAlmostEqual(max(p[0] for p in points) - min(p[0] for p in points), vessel.length)
        self.assertAlmostEqual(max(p[1] for p in points) - min(p[1] for p in points), vessel.beam)
        self.assertEqual(min(p[2] for p in points), 0)
        propeller = next(mesh for mesh in self.meshes if mesh.name == "Propeller")
        self.assertGreater(min(p[2] for p in propeller.vertices), 0)
        self.assertLess(max(p[2] for p in propeller.vertices), vessel.draft)
        self.assertLess(max(p[0] for p in propeller.vertices), -0.4 * vessel.length)

    def test_four_distinct_moss_tank_covers(self):
        vessel = lng_carrier.Vessel()
        covers = sorted((mesh for mesh in self.meshes if mesh.category == "tanks"),
                        key=lambda mesh: min(p[0] for p in mesh.vertices))
        self.assertEqual(len(covers), 4)
        self.assertEqual({mesh.name for mesh in covers},
                         {f"Moss tank cover {number}" for number in range(1, 5)})
        previous_end = -math.inf
        for cover in covers:
            with self.subTest(cover=cover.name):
                start = min(p[0] for p in cover.vertices)
                end = max(p[0] for p in cover.vertices)
                self.assertGreater(start, previous_end)
                self.assertGreater(end - start, 35)
                self.assertLess(end - start, 45)
                self.assertGreaterEqual(min(p[2] for p in cover.vertices), vessel.depth - 0.01)
                self.assertGreater(max(p[2] for p in cover.vertices), vessel.depth + 15)
                previous_end = end

    def test_every_triangle_is_finite_valid_and_has_area(self):
        for mesh in self.meshes:
            with self.subTest(part=mesh.name):
                self.assertTrue(mesh.vertices)
                self.assertTrue(mesh.faces)
                self.assertTrue(all(math.isfinite(c) for point in mesh.vertices for c in point))
                for face in mesh.faces:
                    self.assertTrue(all(0 <= index < len(mesh.vertices) for index in face))
                    a, b, c = (mesh.vertices[index] for index in face)
                    normal = lng_carrier.cross(lng_carrier.subtract(b, a), lng_carrier.subtract(c, a))
                    self.assertGreater(lng_carrier.dot(normal, normal), 1e-16)

    def test_waterline_and_equal_physical_scale(self):
        vessel = lng_carrier.Vessel()
        figure = lng_carrier.make_figure(self.meshes, vessel)
        water = next(trace for trace in figure.data
                     if trace.meta and trace.meta.get("category") == "water")
        self.assertEqual(set(water.z), {vessel.draft})
        self.assertFalse(water.visible)
        self.assertEqual(figure.layout.scene.aspectmode, "data")
        boot = next(mesh for mesh in self.meshes if mesh.name.startswith("Boot topping"))
        self.assertLess(min(p[2] for p in boot.vertices), vessel.draft)
        self.assertGreater(max(p[2] for p in boot.vertices), vessel.draft)

    def test_changed_draft_remains_inside_boot_topping(self):
        vessel = lng_carrier.Vessel(draft=10)
        boot = next(mesh for mesh in lng_carrier.build_ship(vessel)
                    if mesh.name.startswith("Boot topping"))
        self.assertLess(min(p[2] for p in boot.vertices), vessel.draft)
        self.assertGreater(max(p[2] for p in boot.vertices), vessel.draft)

    def test_callouts_describe_lng_equipment(self):
        text = " ".join(label["text"] for label in lng_carrier.annotations(lng_carrier.Vessel())).lower()
        self.assertIn("moss", text)
        self.assertIn("manifold", text)
        self.assertIn("vent", text)

    def test_invalid_dimensions_are_rejected(self):
        for vessel in [lng_carrier.Vessel(length=0), lng_carrier.Vessel(beam=float("nan")),
                       lng_carrier.Vessel(draft=lng_carrier.Vessel().depth)]:
            with self.subTest(vessel=vessel), self.assertRaises(ValueError):
                lng_carrier.build_ship(vessel)

    def test_cli_generates_offline_lng_html_and_complete_obj_materials(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "viewer.html"
            obj = Path(directory) / "ship.obj"
            result = subprocess.run(
                [sys.executable, str(Path(lng_carrier.__file__).resolve()), "--no-open",
                 "--output", str(output), "--export-obj", str(obj)],
                text=True, capture_output=True, check=True,
            )
            self.assertIn("Viewer:", result.stdout)
            html = output.read_text(encoding="utf-8")
            self.assertIn('id="lng-scene"', html)
            self.assertIn("Moss", html)
            self.assertIn("147,000", html)
            self.assertNotIn("160,000 DWT", html)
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
            self.assertTrue(all(1 <= index <= vertex_count for face in faces for index in face))
            self.assertIn("mtllib ship.mtl", lines)
            self.assertIn("LNG", lines[0])
            material = obj.with_suffix(".mtl").read_text(encoding="utf-8")
            self.assertEqual(material.count("newmtl "), len(self.meshes))


if __name__ == "__main__":
    unittest.main()
