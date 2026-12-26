"""Board models take part in the fit audit and reach the assembly STEP files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib
import unittest

import cadquery as cq

from cad.configurations import configurations
from scripts.generate import audit_hardware, build_cases, export_assembly, shown_hardware

ROOT = Path(__file__).resolve().parents[1]
PCB_COLOR = {"pi5-pcb": (0.1, 0.45, 0.2, 1.0)}


class BoardModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        params = tomllib.loads((ROOT / "params.toml").read_text())
        cases = [case for case in configurations(hub="none") if case.hat == "none"]
        assemblies = build_cases(cases, params, {}, False)[2]
        cls.built = {case.board: assemblies[case.assembly] for case in cases}

    def test_audit_rejects_a_board_in_another_boards_case(self):
        # The Pi 3B+ side wall is solid where the Pi 5 USB-C and micro HDMI
        # bodies extend past its windows. Without port bodies the audit passes.
        with self.assertRaisesRegex(ValueError, "pi5-(usb-c|hdmi)"):
            audit_hardware(self.built["pi3b-plus"][0], self.built["pi5"][1])

    def test_standalone_step_contains_the_board(self):
        # Case Studio reads the boards from the STEP by these names.
        for board, (parts, hardware) in self.built.items():
            with self.subTest(board), TemporaryDirectory() as temp:
                path = Path(temp) / "case.step"
                export_assembly(path, parts, shown_hardware(hardware, PCB_COLOR))
                names = set(cq.Assembly.importStep(str(path)).objects)
                self.assertLessEqual({f"{board}-pcb", f"{board[:3]}-ethernet"} | set(parts), names)


if __name__ == "__main__":
    unittest.main()
