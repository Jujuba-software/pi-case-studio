"""Roof selection and HAT clearance envelopes in the common case frame."""

from dataclasses import dataclass

from cad.configurations import BOARD_HATS
from cad.p33 import box, build_p33


USB_STACK_TOP = 26.1
ROOF_CLEARANCE = 2.0


@dataclass(frozen=True)
class HatProfile:
    top: float
    bounds: tuple[float, float, float, float]


# Waveshare XY is measured on the vendor STEP. GeeekPi XY is estimated
# from the supplied mounting-hole photograph. Vertical offsets are fitted
# from the measured height over the USB stack.
HAT_PROFILES = {
    "waveshare": HatProfile(USB_STACK_TOP + 2.0, (9.34, 3.73, 68.26, 58.65)),
    "geeekpi": HatProfile(USB_STACK_TOP + 6.0, (3.9, 4.0, 68.5, 59.0)),
}


def _validate(board: str, hat: str) -> None:
    if hat not in BOARD_HATS.get(board, ()):
        raise ValueError(f"{hat} is not supported on {board}")


def build_case_height(params: dict, board: str, hat: str):
    """Apply the roof height for the selected hardware while reusing the vented lid."""
    _validate(board, hat)
    if hat == "p33":
        return build_p33(params)
    if hat == "none" and board != "pi5":
        hat = "waveshare"
    # Keep the full USB ceiling and its surrounding roof band on the bare Pi 5.
    height = HAT_PROFILES[hat].top if hat != "none" else USB_STACK_TOP + 2.0
    underside = height + ROOF_CLEARANCE
    return build_p33(params, roof_underside=underside)


def hat_envelopes(board: str, hat: str):
    """Conservative fitted volumes above the board, for shell and lid clearance checks."""
    _validate(board, hat)
    # P33 retains the existing raised enclosure without an unmeasured envelope.
    if hat in ("none", "p33"):
        return {}
    profile = HAT_PROFILES[hat]
    x0, y0, x1, y1 = profile.bounds
    if hat == "waveshare":
        # The full PCB outline ends below the lid clips. Measurement of the
        # mounted STEP puts only the tall inboard component in the top band.
        return {
            "clearance-hat-waveshare": box((x0, y0, 16.0), (x1, y1, 25.65)),
            "clearance-hat-waveshare-components": box((11.5, 4.3, 25.65), (67.9, 57.7, 27.2)),
            "clearance-hat-waveshare-high-point": box((62.3, 18.3, 27.2), (65.1, 24.3, profile.top)),
        }
    # The EP-0127 top band contains the inboard fan and power components.
    # The PCB outline, side connectors and mounting hardware lie lower.
    return {
        "clearance-hat-geeekpi": box((x0, y0, 16.0), (x1, y1, 30.5)),
        "clearance-hat-geeekpi-components": box((8.5, 6.0, 30.5), (65.0, 57.0, profile.top)),
    }
