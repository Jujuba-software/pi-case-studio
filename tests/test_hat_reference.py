"""HAT references seat on the Pi, clear its ports and stay closed solids."""
import unittest

import cadquery as cq

from cad.boards import PCB_TOP, board_ports
from cad.configurations import BOARD_HATS
from cad.export import tessellate_closed
from cad.hat_reference import POSTS, build_hat_reference
from cad.legacy_pi_reference import build_reference


class HatReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The HATs mount on the hole pattern shared by all supported boards.
        pcb = build_reference("pi4b")["pi4b-pcb"][0]
        cls.pcb = pcb.translate((3.5, 3.5, PCB_TOP - pcb.BoundingBox().zmax))
        cls.models = {hat: build_hat_reference(hat, cls.pcb) for hat in POSTS}

    def test_posts_fill_the_gap_over_the_pi_mounting_holes(self):
        # A custom Mega4 board offset moves the Pi, and the HAT has to follow it.
        shift = (1.0, -0.5, 2.0)
        moved_pcb = self.pcb.translate(shift)
        meshed_pcb = moved_pcb.copy()
        meshed_pcb.tessellate(0.05, 0.2)
        for hat in POSTS:
            moved = build_hat_reference(hat, meshed_pcb)
            for model, pcb in ((self.models[hat], self.pcb), (moved, moved_pcb)):
                underside = model[f"hat-{hat}-pcb"][0].BoundingBox().zmin
                posts = [shape for name, (shape, _) in model.items() if name.startswith("hat-standoff-")]
                self.assertTrue(posts)
                for post in posts:
                    bounds, seat = post.BoundingBox(), pcb.BoundingBox()
                    self.assertAlmostEqual(bounds.zmin, seat.zmax, places=4)
                    self.assertGreaterEqual(bounds.zmax, underside - 1e-4)
                    screw = cq.Solid.makeCylinder(1.25, 4, (bounds.center.x, bounds.center.y, seat.zmin - 1))
                    self.assertLess(screw.intersect(pcb).Volume(), 1e-6)

    def test_p33_bolts_pass_through_the_hat_into_each_post(self):
        # The viewer shows how the HAT is fastened, so a head alone is not enough.
        model = self.models["p33"]
        board = model["hat-p33-pcb"][0].BoundingBox()
        posts = [shape for name, (shape, _) in model.items() if name.startswith("hat-standoff-")]
        bolts = model["hat-p33-screws"][0].Solids()
        self.assertEqual(len(bolts), len(posts))
        for post in posts:
            axis = post.BoundingBox().center
            bolt = min(bolts, key=lambda b: (b.Center() - axis).Length)
            bounds = bolt.BoundingBox()
            self.assertLess((bounds.center - axis).cross(cq.Vector(0, 0, 1)).Length, 1e-3)
            self.assertLess(bounds.zmin, board.zmin - 1)
            self.assertGreater(bounds.zmax, board.zmax + 1)
        for name, (shape, _) in model.items():
            if name != "hat-p33-screws":
                self.assertLess(shape.intersect(model["hat-p33-screws"][0]).Volume(), 0.01, name)

    def test_hats_clear_the_board_connectors(self):
        # The generator checks hardware against printed parts, not against other hardware.
        for board, hats in BOARD_HATS.items():
            hardware = cq.Compound.makeCompound(list(board_ports(board).values()))
            for hat in set(hats) & set(self.models):
                for name, (shape, _) in self.models[hat].items():
                    with self.subTest(board=board, part=name):
                        self.assertLess(shape.intersect(hardware).Volume(), 0.01)

    def test_groups_are_valid_closed_solids(self):
        # The STEP assemblies export these bodies. An open or empty one shows gaps when meshed.
        for model in self.models.values():
            for name, (shape, _) in model.items():
                with self.subTest(name):
                    self.assertTrue(shape.isValid())
                    # Mesh a copy: a cached mesh loosens the bounds the other tests read.
                    tessellate_closed(shape.copy(), name, 0.1, 0.3)


if __name__ == "__main__":
    unittest.main()
