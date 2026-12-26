"""The CLI can select each supported assembly and shares identical printed parts."""

import unittest

from cad.configurations import configurations

# The operator agreed these file names for the released print pack. People match
# their download to them, so they are spelled out here, not derived from the code.
PACK = {
    "mega4-floor",
    "pi3b+-geekpi-base-mega4", "pi3b+-geekpi-base", "pi3b+-geekpi-lid",
    "pi3b+-waveshare-base-mega4", "pi3b+-waveshare-base", "pi3b+-waveshare-lid",
    "pi4b-geekpi-base-mega4", "pi4b-geekpi-base", "pi4b-geekpi-lid",
    "pi4b-waveshare-base-mega4", "pi4b-waveshare-base", "pi4b-waveshare-lid",
    "pi5b-base-mega4", "pi5b-base", "pi5b-lid",
    "pi5b-p33-base-mega4", "pi5b-p33-base", "pi5b-p33-lid",
}


class ConfigurationTests(unittest.TestCase):
    def test_every_supported_board_hat_pair_accepts_either_hub_choice(self):
        expected = {
            ("pi3b-plus", "none"), ("pi3b-plus", "waveshare"), ("pi3b-plus", "geeekpi"),
            ("pi4b", "none"), ("pi4b", "waveshare"), ("pi4b", "geeekpi"),
            ("pi5", "none"), ("pi5", "p33"),
        }
        cases = configurations()
        for hub in (False, True):
            self.assertEqual({(case.board, case.hat) for case in cases if case.mega4 == hub}, expected)
        self.assertEqual(len({case.assembly for case in cases}), 16)
        self.assertEqual(configurations(board="pi5", hat="geeekpi"), [])

    def test_bare_and_waveshare_configurations_print_the_same_parts(self):
        for board in ("pi3b-plus", "pi4b"):
            for hub in ("none", "mega4"):
                bare, = configurations(board, "none", hub)
                waveshare, = configurations(board, "waveshare", hub)
                geeekpi, = configurations(board, "geeekpi", hub)
                self.assertEqual((bare.base, bare.lid), (waveshare.base, waveshare.lid))
                self.assertNotEqual(geeekpi.base, bare.base)
                self.assertNotEqual(geeekpi.lid, bare.lid)

    def test_print_names_match_the_released_pack(self):
        cases = configurations()
        names = {case.print_base for case in cases} | {case.print_lid for case in cases}
        # The generator adds the floor, which has one name for every board.
        self.assertEqual(names, PACK - {"mega4-floor"})

        for board, hat, hub, base, lid in (
            ("pi5", "none", "mega4", "pi5b-base-mega4", "pi5b-lid"),
            ("pi5", "p33", "none", "pi5b-p33-base", "pi5b-p33-lid"),
            ("pi4b", "none", "none", "pi4b-waveshare-base", "pi4b-waveshare-lid"),
            ("pi4b", "waveshare", "none", "pi4b-waveshare-base", "pi4b-waveshare-lid"),
            ("pi3b-plus", "none", "mega4", "pi3b+-waveshare-base-mega4", "pi3b+-waveshare-lid"),
            ("pi3b-plus", "geeekpi", "mega4", "pi3b+-geekpi-base-mega4", "pi3b+-geekpi-lid"),
        ):
            with self.subTest(board=board, hat=hat, hub=hub):
                case, = configurations(board, hat, hub)
                self.assertEqual((case.print_base, case.print_lid), (base, lid))
