# SPDX-License-Identifier: MIT
"""Original mechanical reference models of the supported PoE HATs and their posts.

Data frame: Pi PCB corner at the origin, length +X, GPIO on +Y, and Z 0 on the
underside of the HAT PCB. Dimensions are in mm. Sources, the seat heights and
the estimates are listed in docs/hats.md. No external CAD is used.
"""
import math

import cadquery as cq

from cad.p33 import box

PCB = 1.6
PI_HEADER_BASE = 2.54  # plastic of the Pi's own GPIO and PoE pin headers
CORNER_HOLES = ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))

BLACK = (0.10, 0.11, 0.12)
CHIP = (0.18, 0.19, 0.21)
FERRITE = (0.33, 0.34, 0.36)
INDUCTOR = (0.50, 0.48, 0.45)
ALUMINIUM = (0.84, 0.85, 0.87)
STEEL = (0.69, 0.71, 0.75)
BRASS = (0.78, 0.60, 0.25)
GOLD = (0.75, 0.58, 0.23)
CERAMIC = (0.70, 0.52, 0.36)
IVORY = (0.82, 0.78, 0.66)
TAPE = (0.88, 0.85, 0.52)
AMBER = (0.62, 0.38, 0.08)

GROUP_COLORS = {
    "fan-frame": BLACK, "fan-rotor": CHIP, "core": FERRITE, "bobbin": BLACK, "winding": TAPE,
    "cans": ALUMINIUM, "can-bases": BLACK, "inductors": INDUCTOR, "ics": CHIP, "passives": CERAMIC,
    "leads": STEEL, "headers": BLACK, "pins": GOLD, "screws": STEEL,
}
# Post length, post axes and hexagon across flats. A stud passes up through the EP-0127 PCB.
POSTS = {
    "p33": (17.0, CORNER_HOLES, 5.0),
    "waveshare": (14.0, ((61.5, 3.5),), 5.5),
    "geeekpi": (8.0, ((3.5, 3.5), (3.5, 52.5), (61.5, 52.5)), 5.0),
}
HAT_COLORS = {
    "hat-p33-pcb": (0.06, 0.06, 0.07),
    "hat-waveshare-pcb": (0.05, 0.25, 0.60),
    "hat-geeekpi-pcb": (0.06, 0.06, 0.07),
    **{f"hat-{hat}-{group}": color for hat in POSTS for group, color in GROUP_COLORS.items()},
    "hat-p33-winding": AMBER,
    "hat-p33-m2-socket": BLACK,
    "hat-p33-ffc-socket": IVORY,
    "hat-p33-ssd-post": STEEL,
    "hat-geeekpi-heatsink": ALUMINIUM,
    **{f"hat-standoff-{i}": BRASS for i in range(1, 5)},
}


def _cyl(x, y, z0, z1, diameter):
    return cq.Solid.makeCylinder(diameter / 2, z1 - z0, cq.Vector(x, y, z0))


def _hex(x, y, z0, z1, flats):
    return cq.Workplane("XY", origin=(x, y, z0)).polygon(
        6, flats / math.cos(math.pi / 6)).extrude(z1 - z0).val()


def _block(x, y, width, depth, z0, z1):
    return box((x - width / 2, y - depth / 2, z0), (x + width / 2, y + depth / 2, z1))


def _parts(rows):
    """Boxes (x, y, width, depth, height) on the PCB. A negative height hangs below it."""
    return [_block(x, y, w, d, PCB, PCB + h) if h > 0 else _block(x, y, w, d, h, 0)
            for x, y, w, d, h in rows]


def _grid(x, y, columns, rows=2, pitch=2.54):
    return [(x + (i - (columns - 1) / 2) * pitch, y + (j - (rows - 1) / 2) * pitch)
            for i in range(columns) for j in range(rows)]


def _socket(axes, z0, z1, depth):
    """Female header around the pin axes, open downward to receive the Pi pins."""
    xs, ys = zip(*axes)
    body = box((min(xs) - 1.27, min(ys) - 1.27, z0), (max(xs) + 1.27, max(ys) + 1.27, z1))
    return body.cut(*(_block(x, y, 0.9, 0.9, z0, z0 + depth) for x, y in axes))


def _pins(axes, z0, z1):
    return [_block(x, y, 0.64, 0.64, z0, z1) for x, y in axes]


def _pcb(points, radius, holes, windows=(), tabs=()):
    """Outline with rounded corners and tabs, (x, y, diameter) holes and other cutters."""
    plate = cq.Workplane("XY").polyline(points).close().extrude(PCB).edges("|Z").fillet(radius).val()
    if tabs:
        plate = plate.fuse(*tabs).clean()
    return plate.cut(*(_cyl(x, y, 0, PCB, d) for x, y, d in holes), *windows)


def _fan(x, y, z0, depth, throat):
    """A 30 mm axial fan with its spokes at z0. Returns the frame and the rotor."""
    frame = (cq.Workplane("XY", origin=(x, y, z0)).rect(30, 30).extrude(depth).edges("|Z").fillet(2)
             .val().cut(_cyl(x, y, z0, z0 + depth, throat),
                        *(_cyl(u, v, z0, z0 + depth, 3.2) for u, v in _grid(x, y, 2, pitch=24))))
    spokes = [box((x, y - 0.8, z0), (x + throat / 2 + 0.3, y + 0.8, z0 + 1.0))
              .rotate((x, y, 0), (x, y, 1), angle) for angle in (45, 165, 285)]
    frame = frame.fuse(_cyl(x, y, z0, z0 + 1.0, 17), *spokes).clean()
    blade = box((x + 6, y - 4, -0.4), (x + 15, y + 4, 0.4)).rotate((x, y, 0), (x + 1, y, 0), 35)
    blades = [blade.translate((0, 0, z0 + 1.4 + (depth - 1.8) / 2))
              .rotate((x, y, 0), (x, y, 1), i * 360 / 7) for i in range(7)]
    sweep = _cyl(x, y, z0 + 1.4, z0 + depth - 0.4, throat - 1)
    rotor = _cyl(x, y, z0 + 1.4, z0 + depth - 0.2, 17).fuse(
        *(b.intersect(sweep) for b in blades)).clean()
    return frame, rotor


def _bolt(x, y):
    """M2.5 x 4 cross-recess screw through the PCB, with a plain nominal shaft."""
    head = cq.Workplane(obj=_cyl(x, y, PCB, PCB + 1.6, 5)).faces(">Z").edges().fillet(0.6).val()
    recess = [_block(x, y, w, d, PCB + 0.7, PCB + 1.6) for w, d in ((2.8, 0.7), (0.7, 2.8))]
    return head.fuse(_cyl(x, y, PCB - 4, PCB, 2.5)).cut(*recess).clean()


def _cans(rows):
    """Electrolytics (x, y, diameter, height, side) as cans and moulded bases."""
    cans, bases = [], []
    for x, y, d, height, side in rows:
        z = PCB if side > 0 else 0
        bases.append(_block(x, y, d + 0.3, d + 0.3, *sorted((z, z + side))))
        cans.append(_cyl(x, y, *sorted((z + side, z + side * height)), d))
    return {"cans": cans, "can-bases": bases}


def _p33():
    gpio, poe, power = _grid(32.5, 52.5, 20), _grid(61.8, 9.2, 2), _grid(3.5, 14.2, 1, 6)
    # The 3 mm vent field skips the SSD post holes and the PoE circuit.
    vents = [(40.5 + 3 * i, 47.5 - 3 * j, 2.3) for i in range(9) for j in range(8)
             if (i, j) not in {(2, 3), (2, 4), (8, 3), (8, 4), (6, 7), (7, 7), (8, 7)}]
    holes = [(x, y, 2.7) for x, y in CORNER_HOLES] + [(x, 37, 2.3) for x in (34.7, 46.8, 64.9)]
    holes += [(x, y, 1.0) for x, y in gpio + poe + power]
    pi_header = PI_HEADER_BASE - POSTS["p33"][0]
    m2 = box((0.4, 25.6, PCB), (8.8, 47.9, PCB + 6.7)).cut(
        box((3.5, 26.6, PCB + 5.0), (9, 46.9, PCB + 6.0)))
    return {
        "pcb": [_pcb(((0, 0), (88, 0), (88, 56), (0, 56)), 3, holes + vents,
                     [box((13.8, 25.1, 0), (19.9, 35, PCB))])],
        "m2-socket": [m2],
        "ssd-post": [_cyl(85.4, 37, PCB, PCB + 5, 5).cut(_cyl(85.4, 37, PCB, PCB + 5, 1.7))],
        "ffc-socket": _parts([(24.9, 30.1, 4.6, 13, 2.0)]),
        "bobbin": _parts([(40.9, 17.6, 14.8, 14.6, 2.0)]),
        "winding": [_block(40.9, 17.6, 14.2, 12.4, PCB + 2, PCB + 7.2)],
        "core": [_block(40.9, 17.6, 14.8, 12.9, PCB + 7.2, PCB + 10.8)],
        **_cans([(82.1, 20.4, 8, 10.5, 1), (17.9, 4.2, 6.3, 5.8, 1), (28, 4.2, 6.3, 7.7, 1)]),
        "inductors": _parts([(59.7, 19.1, 6.9, 6.6, 4), (18.9, 18.6, 5.2, 5.4, 3),
                             (8.1, 17.4, 4.9, 4, 2.5), (36.9, 3, 4.5, 4, 3)]),
        "ics": _parts([(69.9, 20.1, 5, 5, 0.9), (54, 9.4, 4, 4.9, 1.5), (70.1, 9.5, 3.9, 4.8, 1.8),
                       (70.1, 3.1, 3.9, 4.6, 1.8), (37.7, 8.4, 5.2, 3.8, 2), (79.7, 3.7, 2.6, 4.3, 2),
                       (20.6, 10.4, 3.4, 3.4, 0.9), (10.6, 22, 2.9, 1.6, 1)]),
        "passives": _parts([(13.8, 10.6, 3.2, 2.5, 2), (51.9, 22, 1.8, 3.2, 1.8), (54.5, 22, 1.8, 3.2, 1.8),
                            (81.8, 13.6, 3.2, 2.5, 2), (47.3, 3.1, 3.2, 2, 1.8), (42, 4.6, 2, 1.4, 1),
                            (42, 1.8, 2, 1.4, 1), (7.9, 2.4, 0.8, 1.6, 0.7), (9.6, 2.4, 0.8, 1.6, 0.7)]),
        "leads": _parts([(40.9 + side * 8.2, 17.6 + 2.5 * i, 1.6, 0.8, 0.4)
                         for side in (-1, 1) for i in range(-2, 3)]),
        # Stacking headers on the Pi pins, then the sockets on the HAT.
        "headers": [_socket(axes, pi_header, pi_header + 8.5, 6.2) for axes in (gpio, poe)]
        + [_socket(axes, PCB, PCB + 5, 5) for axes in (gpio, poe)]
        + _parts([(3.5, 14.2, 2.5, 15.2, 2.5)]),
        "pins": [pin for axes in (gpio, poe) for z in ((pi_header + 8.5, 0), (PCB + 5, PCB + 8.6))
                 for pin in _pins(axes, *z)] + _pins(power, PCB + 2.5, PCB + 8.5),
        "screws": [_bolt(x, y) for x, y in CORNER_HOLES],
    }


def _waveshare():
    gpio, poe = _grid(12.18, 52.5, 2), _grid(61.5, 46.43, 2)
    fan, bolts = (22.08, 28.92), _grid(22.08, 28.92, 2, pitch=24)
    outline = ((5.85, 12.9), (12.6, 12.9), (12.6, 5.35), (64.75, 5.35), (64.75, 49.25), (5.85, 49.25))
    tabs = [_cyl(61.5, 3.5, 0, PCB, 6.5), box((6.85, 47, 0), (14.98, 55.15, PCB))]
    # The isolation slot, the transformer window and the notch beside the power circuit.
    windows = [box((44.05, 5, 0), (46, 19.3, PCB)), _cyl(45.02, 19.3, 0, PCB, 1.95),
               box((42.4, 23.4, 0), (56.4, 39, PCB)), box((62.24, 25.85, 0), (65, 29.85, PCB)),
               _cyl(62.24, 27.85, 0, PCB, 4)]
    holes = [(*fan, 28.36), (61.5, 3.5, 3.0)] + [(x, y, 3.4) for x, y in bolts]
    frame, rotor = _fan(*fan, -7.7, 7.7, 28)
    small = [(x, y, 1.3, 2.3, 0.5) for x, y in ((54.3, 18.5), (56.5, 18.4), (52.2, 18.5), (47.5, 12.5))]
    small += [(x, y, 0.8, 1.5, 0.5) for x, y in ((51.7, 7.9), (53.2, 7.9), (50.1, 7.9), (39, 45.4),
                                                  (39, 42.2), (44, 45.4))]
    socket_z = PI_HEADER_BASE - POSTS["waveshare"][0] + 0.46
    return {
        "pcb": [_pcb(outline, 1.0, holes, windows, tabs)],
        "fan-frame": [frame],
        "fan-rotor": [rotor],
        "core": [_block(49.4, 31.15, 13.3, 13.5, -10.1, -7.1)],
        "winding": [_block(49.4, 31.15, 12.2, 9.4, -7.1, 1.4)],
        "bobbin": [_block(49.4, 31.15 + side * 5.75, 13.3, 2, -7.1, 1.75) for side in (-1, 1)],
        "leads": _parts([(49.4 + 2.5 * i, y, 0.7, 1.6, 0.3) for i in range(-2, 3) for y in (22.5, 39.9)]),
        **_cans([(52.95, 44.7, 8, 10.5, -1), (42.35, 44.7, 8, 10.5, -1), (60.2, 17.3, 8, 10.7, -1)]),
        "ics": _parts([(51.6, 12.45, 4.1, 4.1, 0.8), (50.1, 45.95, 6.45, 3.8, 1.4), (61.8, 39.2, 4.95, 3.8, 1.4),
                       (60.5, 39.2, 4.95, 3.8, -1.4), (60.15, 17.8, 2.62, 5.8, 2.49), (49.9, 18.4, 1.8, 4.1, 1.5),
                       (39.87, 31.0, 4, 5.7, -3.8), (41.5, 46, 2.9, 1.3, 0.55), (28.5, 9.7, 11, 3.4, -3)]),
        "passives": _parts([(56.65, 11.1, 2.7, 4.9, 1.8), (60.16, 11.1, 2.7, 4.9, 1.8), (51.6, 7.9, 4.9, 2.7, -1.8),
                            (58.15, 31.25, 2, 4.5, 0.9), (40.55, 31.25, 2, 4.5, 0.9), *small]),
        "headers": [_socket(axes, socket_z, 0, 6.5) for axes in (gpio, poe)],
        "pins": _pins(gpio + poe, PCB, PCB + 1.4),
        # The mounting screw, and the fan screws with their nuts.
        "screws": [_cyl(61.5, 3.5, PCB, PCB + 1.1, 5.3)] + [_cyl(x, y, PCB, PCB + 0.95, 4) for x, y in bolts]
        + [_hex(x, y, -10.2, -7.7, 4.8) for x, y in bolts],
    }


def _geeekpi():
    gpio, poe = _grid(10.91, 52.5, 3), _grid(61.5, 46.35, 2)
    fan = (28.0, 31.3)
    outline = ((0.5, 0.5), (7, 0.5), (7, 11.2), (43.3, 11.2), (43.3, 23), (50.9, 23), (50.9, 13.6),
               (65, 13.6), (65, 55.5), (58, 55.5), (58, 48.7), (15.4, 48.7), (15.4, 55.5), (0.5, 55.5),
               (0.5, 40), (6.4, 40), (6.4, 16), (0.5, 16))
    holes = [(*fan, 27)] + [(x, y, 2.7) for x, y in POSTS["geeekpi"][1]]
    holes += [(x, y, 1.1) for x, y in gpio + poe]
    frame, rotor = _fan(*fan, PCB, 7, 28)
    bolts = [(fan[0] - 12, fan[1] - 12), (fan[0] + 12, fan[1] + 12)]
    fins = box((54, 31.5, -1.5), (61.2, 38.6, -1)).fuse(
        *(box((54 + 1.6 * i, 31.5, -5), (54.8 + 1.6 * i, 38.6, -1.5)) for i in range(5))).clean()
    socket_z = PI_HEADER_BASE - POSTS["geeekpi"][0] + 0.06
    posts = POSTS["geeekpi"][1]
    return {
        "pcb": [_pcb(outline, 0.9, holes)],
        "fan-frame": [frame],
        "fan-rotor": [rotor],
        "bobbin": _parts([(57.9, 23.25, 13.3, 14, 1.8)]),
        "winding": [_block(57.9, 23.25, 12.8, 12.4, PCB + 1.8, PCB + 8.4)],
        "core": [_block(57.9, 23.25, 13.3, 13, PCB + 8.4, PCB + 12.4)],
        "leads": _parts([(57.9 + 2.5 * i, y, 0.8, 1.6, 0.4) for i in range(-2, 3) for y in (15.3, 31.2)]),
        **_cans([(48.4, 38, 8, 11, 1)]),
        "ics": _parts([(47.4, 28, 3.4, 5.5, 1.5), (47.2, 40, 2.6, 5.4, -2.1), (52.4, 41.2, 3.2, 4.6, -1.6),
                       (52.4, 46.1, 3.2, 4.6, -1.6), (53.9, 22.4, 3.7, 6.6, -2.2), (57.6, 35.05, 5, 5, -1)]),
        "passives": _parts([(10.8, 35.8, 4, 2.8, -1.9), (10.8, 32, 3.2, 1.6, -0.6), (47.6, 30, 1.6, 3.2, -1.2),
                            (47.6, 25.9, 1.4, 2, -1), (49.9, 25.9, 1.4, 2, -1), (46.8, 45.8, 1.6, 3.2, -1.2),
                            (63.1, 34, 2.6, 2.4, -1.6), (57, 20.5, 1.3, 2, -0.9), (59.4, 20.7, 1.3, 2, -0.9),
                            (57.4, 27, 1.7, 3.6, -1.1), (1.8, 9.8, 1.3, 2, -0.9), (20.9, 12.9, 2, 1.3, -0.9),
                            (40.4, 12.9, 2, 1.3, -0.9), (1.9, 46.3, 1.3, 2, -0.9)]),
        "heatsink": [fins],
        "headers": [_socket(axes, socket_z, 0, -socket_z) for axes in (gpio, poe)]
        + _parts([(9.6, 30.2, 4.8, 14, 5)]),
        "pins": _pins(_grid(9.6, 38.6, 2, 1), PCB, PCB + 4),
        "screws": [_hex(x, y, PCB, PCB + 2, 5).cut(_cyl(x, y, PCB, PCB + 2, 2.5)) for x, y in posts]
        + [_cyl(x, y, PCB + 7, PCB + 7.6, 4) for x, y in bolts] + [_hex(x, y, -2, 0, 5) for x, y in bolts],
    }


def _posts(hat):
    length, axes, flats = POSTS[hat]
    for index, (x, y) in enumerate(axes, 1):
        post = _hex(x, y, -length, 0, flats)
        if hat == "geeekpi":
            post = post.cut(_cyl(x, y, -length, -length + 6, 2.5)).fuse(_cyl(x, y, 0, 6, 2.5))
        else:
            post = post.cut(_cyl(x, y, -length, 0, 2.5))
        yield f"hat-standoff-{index}", [post]


def build_hat_reference(hat: str, pi_pcb: cq.Shape) -> dict[str, tuple[cq.Shape, tuple[float, float, float]]]:
    """Return {name: (shape, RGB)} with the posts standing on the placed Pi PCB."""
    if hat == "none":
        return {}
    if hat not in POSTS:
        raise ValueError(f"No reference model for HAT {hat}")
    groups = {"p33": _p33, "waveshare": _waveshare, "geeekpi": _geeekpi}[hat]()
    named = {f"hat-{hat}-{group}": solids for group, solids in groups.items()} | dict(_posts(hat))
    seat = pi_pcb.copy().BoundingBox()  # Use the solid bounds even if the caller has tessellated it.
    offset = (seat.xmin, seat.ymin, seat.zmax + POSTS[hat][0])
    result = {}
    for name, solids in named.items():
        shape = solids[0] if len(solids) == 1 else cq.Compound.makeCompound(solids)
        result[name] = (shape.translate(offset), HAT_COLORS[name])
    return result
