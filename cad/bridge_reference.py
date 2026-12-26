"""Photo-based reference for the stock UUGear Mega4 USB bridge."""

import cadquery as cq

from cad.mega4_hub import BLUE, PLUG_THICKNESS, PLUG_WIDTH, STEEL
from cad.p33 import box


def build_bridge(housing: cq.Shape, plug: cq.Shape, wall_x: float):
    """Seat the female end on the hub datum and retain the stock Pi 4 spacing."""
    b = plug.BoundingBox()
    y, lower = (b.ymin + b.ymax) / 2, (b.zmin + b.zmax) / 2
    upper = lower + 15.1
    board_x = max(wall_x + 1, b.xmax + 2.5)
    female_face = housing.BoundingBox().xmin
    male_face = board_x - 11.8

    def rounded(x0, x1, z, width, height, radius):
        blank = box((x0, y - width / 2, z - height / 2), (x1, y + width / 2, z + height / 2))
        return cq.Workplane(obj=blank).edges("|X").fillet(radius).val()

    def sleeve(face, z, width, height, opening_w, opening_h, radius):
        outer = rounded(face, board_x, z, width, height, radius)
        bore = rounded(face - 0.1, board_x + 0.1, z, opening_w, opening_h, radius - 0.25)
        return outer.cut(bore)

    pcb = rounded(board_x, board_x + 1.6, (lower + upper) / 2, 18.6, 22.5, 2)
    male = sleeve(male_face, upper, PLUG_WIDTH, PLUG_THICKNESS, 11.4, 3.9, 0.55)
    # Retention windows through the upper and lower sheets of the male plug.
    male = male.cut(*[
        box((male_face + 3.9, y + offset - 1.05, upper - 3),
            (male_face + 6.3, y + offset + 1.05, upper + 3))
        for offset in (-2.8, 2.8)
    ])

    female = sleeve(female_face, lower, 13.45, 6.9, 12.3, 5.6, 0.65)
    # Stamped lead-ins splay outward at the face. They cover the centre of
    # each broad wall and the sidewalls without widening the mating bore.
    lips = []
    for sign in (-1, 1):
        profile = [(female_face + x, lower + sign * z)
                   for x, z in ((0.3, 3.16), (0.3, 3.43), (0, 3.45), (-0.65, 3.78), (-0.65, 3.52))]
        lips.append(cq.Workplane("XZ", origin=(0, y + 5.3, 0)).polyline(profile).close().extrude(10.6).val())
        outline = [(female_face + x, y + sign * dy)
                   for x, dy in ((0.3, 6.45), (0.3, 6.71), (0, 6.72), (-0.55, 7.06), (-0.55, 6.80))]
        lips.append(cq.Workplane("XY", origin=(0, 0, lower - 1.4)).polyline(outline).close().extrude(2.8).val())
    female = female.fuse(*lips).clean()

    # The plug tongue faces up and the receptacle tongue faces down.
    cores = cq.Compound.makeCompound([
        rounded(male_face + 0.45, board_x, upper - 1.0, 11.05, 1.5, 0.25),
        rounded(female_face + 1.35, board_x, lower + 1.35, 10.8, 1.65, 0.3),
    ])
    contacts = []
    for face, z, facing in ((male_face, upper - 0.25, 1), (female_face, lower + 0.525, -1)):
        za, zb = sorted((z, z + facing * 0.14))
        for start, length, width, positions in (
            (2.2, 2.6, 0.76, (-3.6, -1.2, 1.2, 3.6)),
            (5.1, 1.6, 0.48, (-3.2, -1.6, 0, 1.6, 3.2)),
        ):
            contacts += [box((face + start, y + offset - width / 2, za),
                             (min(face + start + length, board_x - 0.15), y + offset + width / 2, zb))
                         for offset in positions]
    solder = cq.Compound.makeCompound([
        box((board_x + 1.6, y + i * 1.04 - 0.32, z - 0.63),
            (board_x + 1.8, y + i * 1.04 + 0.32, z + 0.63))
        for z in (lower, upper) for i in range(-4, 5)
    ])
    return {
        "mega4-bridge-pcb": (pcb, (0.11, 0.13, 0.17)),
        "mega4-bridge-male": (male, STEEL),
        "mega4-bridge-female": (female, STEEL),
        "mega4-bridge-inserts": (cores, BLUE),
        "mega4-bridge-contacts": (cq.Compound.makeCompound(contacts), (0.79, 0.65, 0.32)),
        "mega4-bridge-solder": (solder, (0.64, 0.66, 0.65)),
    }
