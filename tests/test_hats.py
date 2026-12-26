"""Roof heights, HAT keepouts and the preserved grille."""
from pathlib import Path
import tomllib
import unittest

import cadquery as cq

from cad.hats import build_case_height, hat_envelopes
from cad.p33 import ROOF_THICKNESS, box

ROOT = Path(__file__).resolve().parents[1]
# Tall USB top is Z 26.1. The HAT adds 2 mm or 6 mm and the roof adds 2 mm.
WAVESHARE_ROOF = 30.1
GEEEK_ROOF = 34.1
WAVESHARE_FAN = (25.56, 32.42)
GEEEK_FAN = (31.5, 34.8)
FAN_RADIUS = 15.0


def _open_fraction(lid: cq.Shape, center, z0: float) -> float:
    """Share of a Ø30 disk through the roof slab that is not lid material."""
    disk = cq.Solid.makeCylinder(FAN_RADIUS, ROOF_THICKNESS, cq.Vector(*center, z0))
    return 1.0 - lid.intersect(disk).Volume() / disk.Volume()


class HatRoofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        params = tomllib.loads((ROOT / "params.toml").read_text())["p33"]
        cls.params = params
        cls.shells = {
            ("pi5", "p33"): build_case_height(params, "pi5", "p33"),
            ("pi5", "none"): build_case_height(params, "pi5", "none"),
            ("pi4b", "waveshare"): build_case_height(params, "pi4b", "waveshare"),
            ("pi4b", "none"): build_case_height(params, "pi4b", "none"),
            ("pi4b", "geeekpi"): build_case_height(params, "pi4b", "geeekpi"),
            ("pi3b-plus", "none"): build_case_height(params, "pi3b-plus", "none"),
        }

    def _shell(self, board, hat):
        return self.shells[(board, hat)]

    def test_roofs_and_shared_bare_shells(self):
        p33 = self._shell("pi5", "p33")["p33-base"]
        bare = self._shell("pi5", "none")["p33-base"]
        wave = self._shell("pi4b", "waveshare")["p33-base"]
        geeek = self._shell("pi4b", "geeekpi")["p33-base"]
        self.assertAlmostEqual(bare.BoundingBox().zmax, WAVESHARE_ROOF, places=3)
        self.assertAlmostEqual(wave.BoundingBox().zmax, WAVESHARE_ROOF, places=3)
        self.assertAlmostEqual(geeek.BoundingBox().zmax, GEEEK_ROOF, places=3)
        self.assertAlmostEqual(p33.BoundingBox().zmax, 34.98 + self.params["rise"], places=3)
        # Pi 3B+ and Pi 4B with no HAT print the Waveshare shell. A bare Pi 5
        # uses that same shorter roof. The hardware list stays empty.
        for board, hat in (("pi4b", "none"), ("pi3b-plus", "none"), ("pi5", "none")):
            other = self._shell(board, hat)
            reference = self._shell("pi4b", "waveshare")
            self.assertAlmostEqual(other["p33-base"].Volume(), reference["p33-base"].Volume(), delta=0.05)
            self.assertAlmostEqual(other["lid-open"].Volume(), reference["lid-open"].Volume(), delta=0.05)
            self.assertEqual(hat_envelopes(board, "none"), {})

    def test_hats_clear_shell_and_lid(self):
        for board, hat, roof in (("pi4b", "waveshare", WAVESHARE_ROOF), ("pi4b", "geeekpi", GEEEK_ROOF)):
            parts = self._shell(board, hat)
            envelopes = hat_envelopes(board, hat)
            self.assertTrue(envelopes)
            highest = max(shape.BoundingBox().zmax for shape in envelopes.values())
            self.assertAlmostEqual(roof - highest, 2.0, places=3)
            for name, shape in envelopes.items():
                self.assertLess(shape.intersect(parts["p33-base"]).Volume(), 0.01, name)
                self.assertLess(shape.intersect(parts["lid-open"]).Volume(), 0.01, name)
        # Above Z 27.2 the mounted Waveshare STEP leaves only the inboard footprint.
        wave = hat_envelopes("pi4b", "waveshare")
        high = wave["clearance-hat-waveshare-high-point"].BoundingBox()
        self.assertAlmostEqual(high.zmin, 27.2, places=2)
        self.assertGreaterEqual(high.xmin, 62.2)
        self.assertLessEqual(high.xmax, 65.2)
        self.assertGreaterEqual(high.ymin, 18.2)
        self.assertLessEqual(high.ymax, 24.4)
        for name, shape in wave.items():
            if name.endswith("high-point"):
                continue
            self.assertLessEqual(shape.BoundingBox().zmax, 27.21, name)

    def test_grille_stays_open_over_both_fans(self):
        # The stock grille already leaves a direct path over both footprints.
        # The raised and shortened lids keep that pattern.
        for board, hat in (("pi5", "p33"), ("pi4b", "waveshare"), ("pi4b", "geeekpi")):
            parts = self._shell(board, hat)
            self.assertEqual(len(parts["lid-open"].Solids()), 1)
            self.assertLess(parts["p33-base"].intersect(parts["lid-open"]).Volume(), 0.01)
            z0 = parts["p33-base"].BoundingBox().zmax
            for center in (WAVESHARE_FAN, GEEEK_FAN):
                fraction = _open_fraction(parts["lid-open"], center, z0)
                self.assertGreater(fraction, 0.25, (hat, center, round(fraction, 3)))

    def test_port_plate_has_no_separator_and_matches_the_short_roof(self):
        lid = self._shell("pi4b", "waveshare")["lid-open"]
        ethernet, usb = self.params["ethernet_ceiling"], self.params["usb_ceiling"]
        for y, ceiling in ((14, ethernet), (32, usb), (50, usb)):
            self.assertFalse(lid.isInside((93, y, ceiling - 0.05)))
            self.assertTrue(lid.isInside((93, y, ceiling + 0.05)))
        # The low Ethernet ceiling is solid across its window. The old separator
        # stations inside the USB opening are not.
        gap = (ethernet + usb) / 2
        self.assertTrue(lid.isInside((93, 14, gap)))
        self.assertFalse(lid.isInside((93, 41.5, gap)))

    def test_short_base_keeps_the_mega4_outline(self):
        tall = self._shell("pi5", "p33")["p33-base"]
        short = self._shell("pi4b", "waveshare")["p33-base"]

        def section(shape):
            bb = shape.BoundingBox()
            slab = shape.intersect(box((bb.xmin - 1, bb.ymin - 1, 1.5), (bb.xmax + 1, bb.ymax + 1, 1.52)))
            return slab.Volume()

        self.assertAlmostEqual(section(tall), section(short), delta=0.02)

if __name__ == "__main__":
    unittest.main()
