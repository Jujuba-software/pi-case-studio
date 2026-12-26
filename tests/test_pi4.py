"""Pi 3B+ and 4B fit in the shared shell."""
from math import cos, hypot, radians, sin
from pathlib import Path
import tomllib
import unittest

import cadquery as cq

from cad.mega4 import _rounded_rect, build_mega4, hub_envelopes, layout
from cad.p33 import box, build_p33, open_microsd
from cad.boards import adapt_board


class Pi4FitTests(unittest.TestCase):
    board = "pi4b"
    end_ports = ((12.5, 14, 16), (30.5, 14, 16), (49.25, 16, 13.5))
    side_ports = ((14.7, 9, 11.7, 3.2), (29.5, 7, 11.6, 3), (43, 7, 11.6, 3))
    audio_x = 57.5

    @classmethod
    def setUpClass(cls):
        params = tomllib.loads((Path(__file__).resolve().parents[1] / "params.toml").read_text())
        p33 = build_p33(params["p33"])
        params["mega4"].pop("led_windows", None)
        cls.layout = layout(p33["p33-base"], params["mega4"])
        mega, cls.stack = build_mega4(p33["p33-base"], params["mega4"])
        cls.shell, cls.lid, cls.ports = adapt_board(mega["p33-mega4-base"], p33["lid-open"], cls.board)
        cls.original = mega["p33-mega4-base"]
        cls.stock = open_microsd(p33["p33-base"])
        cls.standalone, _, _ = adapt_board(cls.stock, p33["lid-open"], cls.board)
        cls.floor = mega["mega4-floor"]

    def test_stack(self):
        # Reuse the service floor, PCB and snap fit without trapping a connector.
        for part in (self.shell, self.lid):
            self.assertTrue(part.isValid())
            self.assertEqual(len(part.Solids()), 1)
            for name, shape in (self.ports | {"pcb": self.stack["pi5-pcb"], "floor": self.floor}).items():
                self.assertLess(part.intersect(shape).Volume(), 0.01, name)
        self.assertLess(self.shell.intersect(self.lid).Volume(), 0.01)

    def test_pi_first_insertion(self):
        # Bound the whole roll in docs/pi4-fit.md, including the vertical drop
        # at 24 degrees. A straight drop onto installed studs traps the jacks.
        pcb = self.stack["pi5-pcb"]
        b = pcb.BoundingBox()
        dx, dy, tilt = 0.35, 0.5, 24
        c, s = cos(radians(tilt)), sin(radians(tilt))
        ceiling = self.shell.BoundingBox().zmax + 1
        # Projection contracts the 3 mm corner radii in Y. A smaller circular
        # fillet and the full thickness shift enclose every projected outline.
        board = _rounded_rect(b.xmin - dx, b.ymin - b.zlen * s, b.xmax, b.ymax + dy,
                              self.layout["p"]["pcb_corner_radius"] * c, b.zmin, ceiling)
        self.assertLess(self.shell.intersect(board).Volume(), 1e-5)
        for name, port in self.ports.items():
            p = port.BoundingBox()
            # The high edge stays at fixed Y while the low edge stays at
            # fixed Z. Use the corner radius about the high edge to bound Y.
            ymin = b.ymax + dy - hypot(b.ymax - p.ymin, p.zmax - b.zmin)
            ymax = b.ymax + dy - (b.ymax - p.ymax) * c
            zmin = b.zmin + (p.zmin - b.zmin) * c + min(0, p.ymin - b.ymin) * s
            path = box((p.xmin - dx, max(2.5, ymin), zmin), (p.xmax - dx, ymax, ceiling))
            self.assertLess(self.shell.intersect(path).Volume(), 1e-5, name)
            if min(p.ymin, ymin) < 2.5:
                # At the wall the tilted jack is below its projected height
                # at the low PCB edge. It must clear the wall on the initial drop.
                tilted = port.rotate((0, b.ymin, b.zmin), (1, b.ymin, b.zmin), tilt)
                self.assertGreater(tilted.BoundingBox().ymin + dy + b.ylen * (1 - c), 2.5)
                if name.endswith("-audio"):
                    # A box around the collar cannot pass a round hole. Bound
                    # motion between half-degree poses of the actual jack.
                    self.check_audio_roll(port, b, dx, dy, tilt)
                    continue
                zmax = b.zmin + (p.zmax - b.zmin) / c
                throat = box((p.xmin - dx, min(p.ymin, ymin), zmin), (p.xmax, 2.5, zmax))
                self.assertLess(self.shell.intersect(throat).Volume(), 1e-5, name)
            slide = box((p.xmin - dx, p.ymin, p.zmin), (p.xmax, p.ymax + dy, p.zmax))
            self.assertLess(self.shell.intersect(slide).Volume(), 1e-5, name)

        # Studs enter the seated board from below. Contact at the seat is OK.
        for name, swept in hub_envelopes(self.layout, drop=25).items():
            self.assertLess(self.shell.intersect(swept).Volume(), 1e-5, name)
            self.assertLess(pcb.intersect(swept).Volume(), 1e-5, name)
            for key, port in self.ports.items():
                self.assertLess(port.intersect(swept).Volume(), 1e-5, key)

    def check_audio_roll(self, jack, board, dx, dy, tilt):
        # For each point (u,h) relative to the low board edge, derivatives
        # per radian are (width-u) sin(a) - h cos(a), u cos(a) - h sin(a).
        # Bound travel to the nearest sample by speed times a quarter degree.
        p = jack.BoundingBox()
        s = sin(radians(tilt))
        height = p.zmax - board.zmin
        speed_y = max((board.ymax - p.ymin) * s, height)
        speed_z = max(p.ymax - board.ymin, board.ymin - p.ymin + height * s)
        margin = hypot(speed_y, speed_z) * radians(0.25)
        for step in range(2 * tilt + 1):
            angle = step / 2
            shift = dy + board.ylen * (1 - cos(radians(angle)))
            pose = jack.rotate((0, board.ymin, board.zmin), (1, board.ymin, board.zmin), angle)
            gap = self.shell.distance(pose.translate((-dx, shift, 0)))
            self.assertGreater(gap, margin, angle)
            if angle == 0:
                # Every position on the final slide is within this displacement.
                mid = jack.translate((-dx / 2, dy / 2, 0))
                self.assertGreater(self.shell.distance(mid), hypot(dx, dy) / 2)

    def test_front_access(self):
        # A recessed face can clear its socket but block the plug. Probe through
        # the wall at both 16 mm USB stacks and Ethernet.
        for y, width, height in self.end_ports:
            path = box((90, y - width / 2, 10.1), (96, y + width / 2, 10.1 + height))
            for part in (self.shell, self.lid):
                self.assertLess(part.intersect(path).Volume(), 0.01)

    def test_lid_step_is_over_ethernet(self):
        # In the port-end view Ethernet is on opposite sides for Pi 3B+ and Pi 4B.
        for y, _, height in self.end_ports:
            self.assertEqual(self.lid.isInside((93, y, 25)), height == 13.5, y)

    def test_lower_shell(self):
        # Preserve the full upstream web and the standalone floor and screw seats.
        region = box((-1, -1, -20), (96, 65, 9.2))
        for before, after in ((self.original, self.shell), (self.stock, self.standalone)):
            low = before.intersect(region)
            self.assertAlmostEqual(after.intersect(region).Volume(), low.Volume(), delta=0.01)

    def test_round_audio_opening(self):
        # A compact 7.5 mm barrel must reach the collar. The exterior must
        # retain material all around it, including the old square corners.
        axis = (self.audio_x, -1, 13.1)
        plug = cq.Solid.makeCylinder(3.75, 2, axis, (0, 1, 0))
        self.assertLess(self.shell.intersect(plug).Volume(), 1e-5)
        rims = [edge for edge in self.shell.Edges() if edge.geomType() == "CIRCLE"
                and edge.arcCenter().sub(cq.Vector(self.audio_x, 0, 13.1)).Length < 1e-5]
        self.assertEqual(len(rims), 1)
        self.assertTrue(rims[0].IsClosed())
        self.assertLessEqual(rims[0].radius(), 4.00001)

    def test_side_access(self):
        # Check plug access through the recessed side panel at power and HDMI.
        for x, width, z, height in self.side_ports:
            path = box((x - width / 2, -2, z - height / 2), (x + width / 2, 3, z + height / 2))
            self.assertLess(self.shell.intersect(path).Volume(), 0.01)


class Pi3FitTests(Pi4FitTests):
    board = "pi3b-plus"
    end_ports = ((13.75, 16, 13.5), (32.5, 14, 16), (50.5, 14, 16))
    side_ports = ((14.1, 8, 11.6, 3), (35.5, 14.5, 13.35, 6.5))
    audio_x = 57

    def test_unused_windows(self):
        # Close the old pair of micro-HDMI holes beside the full-size socket.
        for x in (26.5, 45):
            self.assertTrue(self.shell.isInside((x, 2, 12)))
