"""Position the native STEP board models on the enclosure mount datums."""

from functools import lru_cache
from pathlib import Path

import cadquery as cq


MODELS = Path(__file__).resolve().parents[1] / "source" / "boards"


def display_color(node):
    # CadQuery imports the shared color of a compound on its subshapes.
    color = node.color or next(iter(node._subshape_colors.values()), None)
    return color.toTuple() if color else None


@lru_cache(maxsize=None)
def load_reference(board):
    assembly = cq.Assembly.importStep(str(MODELS / f"{board}.step"))
    members = {
        child.name: (
            child.toCompound(),
            display_color(child),
        )
        for child in assembly.children
    }
    pcb = members[f"{board}-pcb"][0].BoundingBox()
    if max(abs(pcb.xlen - 85), abs(pcb.ylen - 56)) > 0.05:
        raise ValueError(f"{board} reference has an invalid PCB footprint")
    return members


def placed_reference(board, seat):
    """Register the STEP assembly to the bottom and side edges of the fit PCB."""
    members = load_reference(board)
    source = members[f"{board}-pcb"][0].BoundingBox()
    target = seat.BoundingBox()
    shift = (target.xmin - source.xmin, target.ymin - source.ymin, target.zmin - source.zmin)
    return {
        name: (shape.translate(shift), color) for name, (shape, color) in members.items()
    }
