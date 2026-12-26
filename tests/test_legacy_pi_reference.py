"""Reference boards keep the frame, open sockets and meshes their consumers use."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import cadquery as cq

from cad.boards import board_ports
from cad.export import tessellate_closed, write_step
from cad.legacy_pi_reference import BOARDS, build_assembly, build_reference

# Case position of the PCB corner in the nominal port envelopes.
SEAT = (3.5, 3.5, 8.5)


class LegacyPiReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {board: build_reference(board) for board in BOARDS}

    def test_sockets_sit_in_the_fit_envelopes_and_open_outward(self):
        # The case openings are cut for these envelopes. A mirrored board or a
        # turned connector would show ports behind solid walls in the viewer.
        for board, model in self.models.items():
            for name, envelope in board_ports(board).items():
                with self.subTest(name):
                    shell = model[name][0]
                    self.assertTrue(shell.isValid())
                    a, b = shell.translate(SEAT).BoundingBox(), envelope.BoundingBox()
                    for axis in "xyz":
                        self.assertGreater(getattr(a, axis + "min"), getattr(b, axis + "min") - 0.1)
                        self.assertLess(getattr(a, axis + "max"), getattr(b, axis + "max") + 0.1)
                    # Look 4 mm into the mouth from outside, at each socket axis.
                    box, center = shell.BoundingBox(), shell.BoundingBox().center
                    heights = (3.5, 12.0) if "-usb2" in name or "-usb3" in name else (center.z - 1.6,)
                    for z in heights:
                        if box.xmax > 85:
                            start, along = (box.xmax + 1, center.y, 1.6 + z), (-1, 0, 0)
                        else:
                            start, along = (center.x, box.ymin - 1, 1.6 + z), (0, 1, 0)
                        probe = cq.Solid.makeCylinder(0.2, 5, start, along)
                        self.assertLess(shell.intersect(probe).Volume(), 1e-6)

    def test_groups_tessellate_for_the_viewer(self):
        # The Case Studio builder rejects any group without a closed mesh.
        for model in self.models.values():
            for name, (shape, _) in model.items():
                with self.subTest(name):
                    tessellate_closed(shape, name, 0.1, 0.3)

    def test_step_keeps_names_and_pcb_frame(self):
        # The generator and viewer select children by name and place the PCB corner.
        for board, model in self.models.items():
            with self.subTest(board), TemporaryDirectory() as temp:
                path = Path(temp) / "board.step"
                write_step(build_assembly(board), path)
                objects = cq.Assembly.importStep(str(path)).objects
                self.assertLessEqual(set(model), set(objects))
                pcb = objects[f"{board}-pcb"]
                bounds = pcb.obj.moved(pcb.loc).BoundingBox()
                for value, expected in zip(
                        (bounds.xmin, bounds.ymin, bounds.zmin, bounds.xmax, bounds.ymax), (0, 0, 0, 85, 56)):
                    self.assertAlmostEqual(value, expected, places=4)


if __name__ == "__main__":
    unittest.main()
