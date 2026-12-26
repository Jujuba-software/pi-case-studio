"""Rear microSD path: broad standalone mouth, and one centred Mega4 opening with USB-A 4.

A 15.0 × 1.0 mm card has to cross the rear wall. On the stacked shells one
rectangle centred on the case serves the card and USB-A 4. The card ceiling,
button frame and the wall beside the opening stay.
"""
from pathlib import Path
import tomllib
import unittest

import cadquery as cq

from cad.mega4 import build_mega4
from cad.p33 import build_p33, open_microsd

ROOT = Path(__file__).resolve().parents[1]
CENTER_Y = 31.5
CARD_WIDTH = 15.0
CARD_THICK = 1.0
# Inside the rear card opening and under the Pi board (bottom Z=8.5).
CARD_Z = 7.40


def card():
    """15 × 1 mm card crossing the rear wall into the case."""
    return cq.Solid.makeBox(
        6.0, CARD_WIDTH, CARD_THICK, cq.Vector(-1.5, CENTER_Y - CARD_WIDTH / 2, CARD_Z))


class SdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        params = tomllib.loads((ROOT / "params.toml").read_text())["p33"]
        cls.uncut = build_p33(params)["p33-base"]
        cls.standalone, = open_microsd(cls.uncut).Solids()
        mega, cls.stack = build_mega4(cls.uncut, {})
        cls.slotted, = mega["p33-mega4-base"].Solids()
        cls.floor = mega["mega4-floor"]

    def test_standalone_card_path_and_broad_grip(self):
        self.assertTrue(self.standalone.isValid())
        self.assertLess(self.standalone.intersect(card()).Volume(), 0.05)
        self.assertTrue(self.uncut.isInside((1.2, CENTER_Y, CARD_Z + 0.5)))
        # Broad source mouth removes the rear wall below the card, including the floor grip.
        grip = cq.Solid.makeBox(2.2, 12.0, 1.8, cq.Vector(2.7, CENTER_Y - 6.0, 0.3))
        self.assertLess(self.standalone.intersect(grip).Volume(), 0.05)
        self.assertFalse(self.standalone.isInside((1.2, CENTER_Y, 6.7)))
        self.assertTrue(self.standalone.isInside((1.2, 50.0, CARD_Z + 0.5)))
        # Rectangular button frame stays. The round button from the variant STEP is not applied.
        self.assertTrue(self.standalone.isInside((1.5, 19.2, 12.0)))
        self.assertTrue(self.standalone.isInside((1.4, 22.0, 8.0)))

    def test_mega4_card_and_usb_a4_share_one_centred_rectangle(self):
        self.assertTrue(self.slotted.isValid())
        self.assertLess(self.slotted.intersect(card()).Volume(), 0.05)
        # One continuous void through the wall, from the floor lip to the card ceiling, symmetric
        # about the case centre and covering both the USB-A 4 window and the card mouth.
        hub_top = self.stack["mega4-pcb"].BoundingBox().zmax
        plug = self.stack["clearance-plug-usb-a-4"].BoundingBox()
        half = 9.8  # approved opening, kept when the port moved to its drawing position
        self.assertGreater(half, max(plug.ymax - CENTER_Y, CENTER_Y - plug.ymin, CARD_WIDTH / 2) + 0.5)
        rear = cq.Solid.makeBox(2.0, 2 * half, 9.1 - (hub_top - 0.5),
                                cq.Vector(0.2, CENTER_Y - half, hub_top - 0.5))
        self.assertLess(self.slotted.intersect(rear).Volume(), 0.05)
        self.assertLess(self.floor.intersect(rear).Volume(), 0.05)
        # Equal side walls just outside the opening, the Z=9.20 ceiling and the button frame stay.
        for y in (CENTER_Y - half - 0.6, CENTER_Y + half + 0.6):
            self.assertTrue(self.slotted.isInside((1.2, y, 5.0)), y)
        self.assertTrue(self.slotted.isInside((1.2, CENTER_Y, 9.40)))
        self.assertTrue(self.slotted.isInside((1.5, 19.2, 12.0)))
        # A centred floor lip fills the slot below the plug.
        self.assertTrue(self.floor.isInside((1.2, CENTER_Y, hub_top - 1.0)))
        self.assertTrue(self.floor.isInside((1.2, CENTER_Y - half + 0.5, hub_top - 1.0)))
        self.assertTrue(self.floor.isInside((1.2, CENTER_Y + half - 0.5, hub_top - 1.0)))


if __name__ == "__main__":
    unittest.main()
