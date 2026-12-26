"""Verify the P33 enclosure in assembly coordinates."""
from pathlib import Path
import tomllib
import unittest

import cadquery as cq

from cad.p33 import ROOF_THICKNESS, box, build_p33, open_microsd

ROOT = Path(__file__).resolve().parents[1]


class P33Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        params = tomllib.loads((ROOT / "params.toml").read_text())
        cls.params = params["p33"]
        cls.parts = build_p33(cls.params)
        cls.parts["p33-base"] = open_microsd(cls.parts["p33-base"])

    def test_heights_and_lid_seating(self):
        base = self.parts["p33-base"]
        self.assertAlmostEqual(base.BoundingBox().zmin, 0, places=5)
        rim_z = base.BoundingBox().zmax
        self.assertAlmostEqual(rim_z, 34.98 + self.params["rise"], places=4)
        lid = self.parts["lid-open"]
        self.assertAlmostEqual(lid.BoundingBox().zmax, rim_z + ROOF_THICKNESS, places=4)
        self.assertLess(base.intersect(lid).Volume(), 0.01)

    def test_measured_heads_reach_the_standalone_shoulders(self):
        # The user's M2.5 heads measure Ø4.6 (flat-bottom hex socket) and Ø4.4 (tapered). The
        # original-geometry comparison below checks that the bore entries stay straight.
        base = self.parts["p33-base"]
        for x in (7, 65):
            for y in (7, 56):
                head = cq.Solid.makeCylinder(2.3, 3.0, cq.Vector(x, y, 0))
                self.assertLess(base.intersect(head).Volume(), 0.005)
                self.assertGreater(base.intersect(head.translate((0, 0, 0.05))).Volume(), 0.02)

    def test_original_mounts_side_ports_and_lid_seat_survive_height_addition(self):
        original = cq.importers.importStep(str(ROOT / "source/Waveshare_Case_No_SD_v28.step")).val()
        # Fixed assembly datum measured from the original base faces.
        original = original.rotate((0, 0, 0), (1, 0, 0), 90)
        original = original.translate((48.39068593, 30.08598047, -9.11304962))
        mounts_and_ports = [(x, y, z) for x, y in ((7, 7), (8.8, 7), (65, 56), (66.8, 56),
                                                   (11, 1.5), (15, 1.5), (55, 1.5), (62, 1.5))
                            for z in (1.0, 4.2, 7.2, 12.2)]
        rise = self.params["rise"]
        rim = [(x, y, z + rise) for x, y in ((1, 31.5), (2.2, 31.5), (47, 1), (47, 61.2), (93, 15))
               for z in (31.5, 33.5)]
        for low, height, raise_by, probes in ((-1, 29, 0, mounts_and_ports), (30.2 + rise, 6, rise, rim)):
            region = cq.Solid.makeBox(100, 70, height, cq.Vector(-1, -1, low))
            if raise_by == 0:
                # Exclude the microSD access.
                region = region.cut(box((-2, 23, -2), (5.2, 40, 11.5)))
            before = original.translate((0, 0, raise_by)).intersect(region)
            after = self.parts["p33-base"].intersect(region)
            # Coincident STEP faces can make OCCT's difference operation indeterminate.
            self.assertAlmostEqual(before.Volume(), after.Volume(), delta=0.01)
            before_solids, after_solids = before.Solids(), after.Solids()
            for point in probes:
                self.assertEqual(any(solid.isInside(point) for solid in before_solids),
                                 any(solid.isInside(point) for solid in after_solids), point)

    def test_open_port_row_keeps_stepped_ceilings(self):
        opened, = self.parts["lid-open"].Solids()
        ethernet = self.params["ethernet_ceiling"]
        usb = self.params["usb_ceiling"]
        for y, ceiling in ((14, ethernet), (32, usb), (50, usb)):
            self.assertFalse(opened.isInside((93, y, ceiling - 0.05)))
            self.assertTrue(opened.isInside((93, y, ceiling + 0.05)))
        # A sweep below both ceilings must have no projecting, breakable strips.
        openings = box((91, 5.1, 11), (95, 58.8, ethernet - 0.1))
        self.assertLess(opened.intersect(openings).Volume(), 0.01)


if __name__ == "__main__":
    unittest.main()
