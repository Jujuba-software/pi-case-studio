"""Supported board, HAT and hub combinations and their shared printed parts."""

from dataclasses import dataclass
from itertools import product


BOARD_HATS = {
    "pi5": ("p33", "none"),
    "pi4b": ("none", "waveshare", "geeekpi"),
    "pi3b-plus": ("none", "waveshare", "geeekpi"),
}
BOARD_LABELS = {"pi5": "Pi 5", "pi4b": "Pi 4B", "pi3b-plus": "Pi 3B+"}
PRINT_BOARDS = {"pi5": "pi5b", "pi4b": "pi4b", "pi3b-plus": "pi3b+"}
HAT_LABELS = {"none": "bare board", "p33": "P33", "waveshare": "Waveshare PoE HAT (D)",
              "geeekpi": "GeeekPi PoE HAT"}


@dataclass(frozen=True)
class Configuration:
    board: str
    hat: str
    mega4: bool

    @property
    def printed_hat(self):
        if self.board != "pi5" and self.hat == "none":
            return "waveshare"
        return self.hat

    @property
    def assembly(self):
        if self.hat == "p33":
            return "p33-mega4-with-hub" if self.mega4 else "p33"
        suffix = "-mega4" if self.mega4 else ""
        return f"{self.board}-{self.hat}{suffix}"

    @property
    def label(self):
        label = f"{BOARD_LABELS[self.board]} · {HAT_LABELS[self.hat]}"
        if self.mega4:
            label += " + Mega4"
            if self.board == "pi3b-plus":
                label += " (USB 2.0)"
        return label

    @property
    def base(self):
        if self.hat == "p33":
            return "p33-mega4-base" if self.mega4 else "p33-base"
        profile = self.board + ("-geeekpi" if self.hat == "geeekpi" else "")
        return profile + ("-mega4-base" if self.mega4 else "-base")

    @property
    def lid(self):
        if self.hat == "p33":
            return "lid-open"
        profile = self.board + ("-geeekpi" if self.hat == "geeekpi" else "")
        return "lid-" + profile

    @property
    def print_profile(self):
        board = PRINT_BOARDS[self.board]
        hat = {"geeekpi": "geekpi"}.get(self.printed_hat, self.printed_hat)
        return board if hat == "none" else f"{board}-{hat}"

    @property
    def print_base(self):
        return self.print_profile + ("-base-mega4" if self.mega4 else "-base")

    @property
    def print_lid(self):
        return self.print_profile + "-lid"


def configurations(board="all", hat="all", hub="all"):
    return [
        Configuration(board_id, hat_id, mega4)
        for board_id, hats in BOARD_HATS.items()
        if board in ("all", board_id)
        for hat_id, mega4 in product(hats, (True, False))
        if hat in ("all", hat_id) and hub in ("all", "mega4" if mega4 else "none")
    ]
