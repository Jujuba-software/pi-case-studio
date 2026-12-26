"""Check co-printed LED partitions and the slicer's component assembly."""
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import cadquery as cq

from cad.export import write_mmu_3mf
from cad.led import rear_controls, split_led_windows
from cad.p33 import load_case, open_microsd

NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}


class LedTests(unittest.TestCase):
    def test_pi_windows_follow_the_board_and_fill_the_wall(self):
        source = open_microsd(load_case()[0])
        pcb = cq.Solid.makeBox(85, 56, 1.6, cq.Vector(3.5, 3.5, 8.5))
        # Window axes from the board drawings after adding the 3.5 mm case datum.
        for board, centres in (("pi3b-plus", (11.4, 15)), ("pi4b", (11.35, 14.95)), ("pi5", (16.8,))):
            with self.subTest(board=board):
                wall = rear_controls(source.copy(), board)
                opaque, windows = split_led_windows(wall, board=board, pcb=pcb)
                self.assertEqual(len(windows), len(centres))
                self.assertAlmostEqual(opaque.Volume() + sum(w.Volume() for w in windows), wall.Volume(), places=2)
                for window, y in zip(windows, centres):
                    for x in (0.05, 2.45):
                        axis = cq.Vector(x, y, 10.6)
                        self.assertTrue(window.isInside(axis))
                        self.assertFalse(opaque.isInside(axis))
                self.assertEqual(wall.isInside(cq.Vector(0.5, 21.899365, 11.795901)), board != "pi5")

    def test_pi5_button_keeps_a_round_mouth_and_slants_the_inner_roof(self):
        wall = rear_controls(open_microsd(load_case()[0]), "pi5")
        y, z = 21.899365, 11.795901
        # The mouth stays circular, while the roof rises farther into the wall.
        self.assertTrue(wall.isInside(cq.Vector(0.01, y, z + 1.85)))
        self.assertTrue(wall.isInside(cq.Vector(0.25, y, z + 2.35)))
        self.assertFalse(wall.isInside(cq.Vector(0.8, y, z + 2.35)))
        self.assertFalse(wall.isInside(cq.Vector(1.5, y, z + 4.8)))
        self.assertTrue(wall.isInside(cq.Vector(0.5, y, z + 2.6)))
        self.assertTrue(wall.isInside(cq.Vector(1.5, y + 2.35, z + 3.0)))
        bore = cq.Solid.makeCylinder(1.79, 2.48, cq.Vector(0.01, y, z), cq.Vector(1, 0, 0))
        self.assertLess(wall.intersect(bore).Volume(), 1e-5)

    def test_indicators_replace_wall_without_open_holes(self):
        outer = cq.Solid.makeBox(94, 63, 24, cq.Vector(0, 0, -6))
        inner = cq.Solid.makeBox(89, 58, 24, cq.Vector(2.5, 2.5, -6))
        wall = outer.cut(inner)
        shell, windows = split_led_windows(wall, -1.5)
        self.assertEqual(len(windows), 4)
        lenses = cq.Compound.makeCompound(windows)
        self.assertLess(shell.intersect(lenses).Volume(), 1e-5)
        self.assertAlmostEqual(shell.Volume() + lenses.Volume(), wall.Volume(), places=5)
        # Observe the sleeved window from the outside. The opaque wall grants
        # access to the face, while the clear part fills the entire thickness.
        for lens in windows:
            self.assertGreater(lens.Volume(), 5)
            self.assertFalse(shell.Solids()[0].isInside(lens.Center()))
            self.assertTrue(lens.Solids()[0].isInside(lens.Center()))

    def test_mmu_is_one_build_item_with_registered_material_components(self):
        origin = cq.Vector(10, 20, -5)
        wall = cq.Solid.makeBox(9, 4, 5, origin)
        windows = [cq.Solid.makeBox(1, 4, 2, cq.Vector(x, origin.y, origin.z + 2))
                   for x in (12, 16)]
        shell = wall.cut(*windows)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "case-mmu.3mf"
            write_mmu_3mf(shell, windows, path, 0.04, 0.12)
            with ZipFile(path) as archive:
                model = ET.fromstring(archive.read("3D/3dmodel.model"))
                slicer = ET.fromstring(archive.read("Metadata/Slic3r_PE_model.config"))

        obj, = model.findall("m:resources/m:object", NS)
        build, = model.findall("m:build/m:item", NS)
        self.assertEqual(build.get("objectid"), obj.get("id"))
        config, = slicer.findall("object")
        self.assertEqual(config.get("id"), obj.get("id"))
        opaque, clear = config.findall("volume")
        self.assertEqual([v.find("metadata[@key='extruder']").get("value") for v in (opaque, clear)], ["1", "2"])
        self.assertIn("Clear", clear.find("metadata[@key='name']").get("value"))

        vertices = [tuple(float(v.get(axis)) for axis in "xyz") for v in obj.findall(".//m:vertex", NS)]
        triangles = obj.findall(".//m:triangle", NS)
        self.assertEqual(int(opaque.get("lastid")) + 1, int(clear.get("firstid")))
        self.assertEqual(int(clear.get("lastid")), len(triangles) - 1)
        light_faces = triangles[int(clear.get("firstid")):]
        self.assertTrue(all(face.get("p1") == "1" for face in light_faces))
        clear_xyz = [vertices[int(face.get(index))] for face in light_faces for index in ("v1", "v2", "v3")]
        # Independent centering or automatic bed drops of the clear islands
        # would move them out of their matching apertures.
        self.assertEqual({p[0] for p in clear_xyz}, {2, 3, 6, 7})
        self.assertEqual({p[1] for p in clear_xyz}, {0, 4})
        self.assertEqual({p[2] for p in clear_xyz}, {2, 4})
