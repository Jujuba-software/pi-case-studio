"""Adapt the common Pi 5 enclosure to earlier boards. See docs/pi4-fit.md."""
import cadquery as cq

from cad import pi3, pi4, pi5
from cad.led import rear_controls
from cad.mega4 import _board, _single_solid, _tidy, layout
from cad.p33 import box

PROFILES = {"pi3b-plus": pi3, "pi4b": pi4, "pi5": pi5}
PCB_TOP = 10.1


def standalone_pcb(base: cq.Shape) -> cq.Shape:
    """Return the common Pi PCB on the fixed bosses of the uncut P33 base."""
    L = layout(base)
    bottom = L["p"]["pi_bottom_z"]
    return _board(L, bottom, bottom + L["p"]["pi_thickness"], L["holes"])


def board_ports(board: str) -> dict[str, cq.Shape]:
    """Return the nominal connector envelopes at the common 8.5 mm board seat."""
    profile, prefix, top = PROFILES[board], board[:3] + "-", PCB_TOP
    ports = {}
    for name, offset, width, depth, height in profile.END:
        x, y = profile.END_X, 3.5 + offset
        ports[prefix + name] = box((x - depth, y - width / 2, top),
                                   (x, y + width / 2, top + height))
    if profile.AUDIO_X is not None:
        x = profile.AUDIO_X
        body = box((x - 3.5, 3.5, top), (x + 3.5, 16, top + 6))
        collar = cq.Solid.makeCylinder(3, 2.5, (x, 1, top + 3), (0, 1, 0))
        ports[prefix + "audio"] = _single_solid(body.fuse(collar), prefix + "audio")
    for name, offset, width, depth, projection, height in profile.SIDE:
        x, face = 3.5 + offset, 3.5 - projection
        ports[prefix + name] = box((x - width / 2, face, top),
                                   (x + width / 2, face + depth, top + height))
    return ports


def seat_ports(ports: dict[str, cq.Shape], pcb: cq.Shape) -> dict[str, cq.Shape]:
    """Move nominal connector envelopes with a PCB at a custom offset or height."""
    b = pcb.BoundingBox()
    shift = tuple(round(v, 6) for v in (b.xmin - 3.5, b.ymin - 3.5, b.zmax - PCB_TOP))
    return {name: shape.translate(shift) for name, shape in ports.items()}


def adapt_board(base: cq.Shape, lid: cq.Shape, board: str) -> tuple[cq.Shape, cq.Shape, dict[str, cq.Shape]]:
    """Return shell, lid and connector bodies at the common 8.5 mm board seat."""
    if board not in PROFILES:
        raise ValueError(f"Unsupported board {board}")
    ports = board_ports(board)
    if board == "pi5":
        return rear_controls(base, board), lid, ports
    profile, prefix, top = PROFILES[board], board[:3] + "-", PCB_TOP

    # Restore the 1 mm recessed panel before cutting the new socket outlines.
    # Close the vent tips around the jack, keeping all changes above the hub.
    shell = base.copy().fuse(box((9, 1.5, 9.2), (48, 2.5, 15)),
                             box((51, 0, 9.2), (64, 2.5, 19)))
    cuts = [cq.Solid.makeCylinder(3.9, 4, (profile.AUDIO_X, -1, top + 3), (0, 1, 0))]
    for _, offset, width, _, _, height in profile.SIDE:
        x = 3.5 + offset
        window = box((x - width / 2 - 0.9, -1, 9.2),
                     (x + width / 2 + 0.9, 3, top + height + 0.9))
        cuts.append(cq.Workplane(obj=window).edges("|Y").fillet(1).val())

    end = lid.BoundingBox().xmax
    # Clear the front sill and the inside corner for the tilted insertion.
    cuts.extend([
        box((89.5, 2.5, 9.5), (end - 2.5, 4.6, 29)),
        box((89, 4.7, 9.5), (96, 58.5, 26.75)),
    ])
    shell = _single_solid(_tidy(rear_controls(shell.cut(*cuts), board)), prefix + "base")

    if profile is pi4:
        # Move the low Ethernet ceiling to +Y without changing the grille or clips.
        lid = lid.copy().cut(box((end - 3, 4.6, 20), (end + 1, 59, 26.75)))
        step = box((end - 2, 39.5, 24.25), (end, 58.9, 26.75))
        lid = _single_solid(_tidy(lid.fuse(step)), "lid-pi4")
    return shell, lid, ports
