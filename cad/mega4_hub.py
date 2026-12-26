"""Mechanical model of the UUGear Mega4 board, built from original analytic solids.

Hub frame: origin at the PCB's -X/-Y corner, Z 0 on the PCB top face, USB-IN toward +X.
Sources, tolerances and estimates are listed in docs/mega4.md. Tags used below:
[D] UUGear's MEGA4.dwg, [M] operator measurement, [P] rectified UUGear photos (about ±0.6 mm),
[E] typical part size.
"""
from __future__ import annotations

import cadquery as cq

PCB_LENGTH, PCB_WIDTH, PCB_CORNER_RADIUS = 85.0, 56.0, 3.0  # [D]
PCB_THICKNESS = 1.56  # [M]
HOLES = ((3.5, 3.5), (23.5, 3.5), (61.5, 3.5), (81.5, 3.5), (3.5, 52.5), (61.5, 52.5))  # [D]
HOLE_DIAMETER = 2.7  # [D]
# The +X edge steps back around USB-IN, then a slot takes the plug shell. [D]
RECESS_X, RECESS_Y = 82.5, (17.0, 37.0)
SLOT_X, SLOT_WIDTH = 76.5, 12.2

# USB-IN male plug. The operator measured 2.0 mm above the PCB top and 0.6 mm below its underside.
# With the 1.56 mm PCB that is 4.16 mm, against 4.5 mm on the plug itself. The shell keeps the
# 4.5 mm thickness about the midpoint of the two edges, so each edge sits 0.17 mm further out.
PLUG_Y = 27.0  # [D]
PLUG_WIDTH, PLUG_THICKNESS = 12.0, 4.5  # [D], [M]
PLUG_AXIS_Z = (2.0 - (PCB_THICKNESS + 0.6)) / 2  # [M] -0.08
PLUG_TIP_X = 91.4  # [D] 6.4 past the edge; the manual's specification says 7
PLUG_ROOT_X = 72.6  # [P] the upper half of the shell runs back over the PCB

USB_A_X = (14.6, 43.6, 72.6)  # [D] ports 1-3, facing +Y
USB_A4_Y = 29.0  # [D] port 4, facing -X
USB_A_WIDTH, USB_A_HEIGHT, USB_A_LENGTH = 13.2, 7.0, 14.0  # [E], [E], [P]
USB_A_FACE = 1.9  # [P] shell face past the +Y edge; the flared lips add USB_A_LIP
USB_A4_FACE = 2.9  # [P]; [D] places port 4 exactly 1.0 mm further out than ports 1-3
USB_A_LIP = 0.7  # [P]
USB_C_X = 11.2  # [D]
USB_C_WIDTH, USB_C_HEIGHT, USB_C_LENGTH = 9.0, 3.2, 7.2  # [E], [E], [D]
USB_C_FACE = 1.0  # [P] past the -Y edge

COMPONENT_HEIGHT = 8.2  # [P] upper bound of the 680 µF can; the manual's 9 mm total is nominal

STEEL = (0.76, 0.75, 0.72, 1.0)
BLUE = (0.10, 0.38, 0.78, 1.0)
COLORS: dict[str, tuple[float, float, float, float]] = {
    "mega4-pcb": (0.08, 0.08, 0.08, 1.0),
    **{f"mega4-usb-a-{i}": STEEL for i in range(1, 5)},
    "mega4-usb-a-cores": BLUE,
    "mega4-usb-c": STEEL,
    "mega4-usb-c-core": (0.15, 0.15, 0.16, 1.0),
    "mega4-upstream-plug": STEEL,
    "mega4-upstream-core": BLUE,
    "mega4-contacts": (0.82, 0.74, 0.50, 1.0),
    "mega4-ics": (0.17, 0.17, 0.19, 1.0),
    "mega4-capacitors": (0.85, 0.86, 0.88, 1.0),
    "mega4-passives": (0.55, 0.44, 0.33, 1.0),
    "mega4-leds": (0.96, 0.94, 0.78, 1.0),
}

# Component centres in the hub frame. LEDs and U5 are from [D], the rest from [P].
# (x, y, body x, body y, height, lead rows along "x"/"y", leads per row, pitch); heights are [E].
_ICS = (
    (42.5, 28.0, 9.0, 9.0, 0.9, "", 0, 0),  # U5 VL817 hub controller
    (9.3, 39.2, 3.0, 3.0, 1.0, "y", 4, 0.65),  # U1-U4 AP2511 port switches
    (32.0, 49.5, 3.0, 3.0, 1.0, "x", 4, 0.65),
    (61.2, 48.2, 3.0, 3.0, 1.0, "x", 4, 0.65),
    (7.7, 15.1, 3.0, 3.0, 1.0, "y", 4, 0.65),
    (39.1, 15.1, 1.3, 2.9, 1.0, "x", 2, 1.9),  # U6
    (18.9, 14.9, 2.9, 1.6, 1.1, "y", 3, 0.95),  # U7
    (19.1, 9.0, 3.9, 4.9, 1.5, "x", 4, 1.27),  # U8 AO4447
    (59.6, 21.9, 4.9, 3.9, 1.5, "y", 4, 1.27),  # U9 flash
    (50.3, 21.7, 2.5, 2.3, 1.2, "", 0, 0),  # L1
    (47.6, 20.2, 1.6, 2.8, 1.1, "", 0, 0),  # D5
)
_CANS = (  # Electrolytics: x, y, diameter, height
    (24.2, 40.6, 5.0, 5.4), (52.4, 40.4, 5.0, 5.4), (81.4, 40.4, 5.0, 5.4), (14.7, 20.6, 5.0, 5.4),
    (31.4, 12.1, 6.3, 7.7),  # C67, 680 µF
)
_CRYSTAL = (53.4, 33.1, 3.2, 2.5, 0.8)
_LEDS = ((22.8, 53.0, "y"), (24.6, 53.0, "y"), (51.7, 53.0, "y"), (53.5, 53.0, "y"), (80.8, 53.0, "y"),
         (82.6, 53.0, "y"), (3.0, 39.0, "x"), (3.0, 37.2, "x"), (76.3, 3.0, "y"))
_CHIPS_X = (  # 0603 parts lying along X
    (32.2, 46.8), (61.5, 45.4), (12.7, 39.3), (12.6, 37.9), (12.6, 36.6), (14.0, 32.5), (14.0, 31.4),
    (30.0, 33.8), (30.0, 32.7), (30.0, 31.4), (30.0, 30.3), (35.0, 31.8), (35.0, 29.9), (35.0, 28.7),
    (35.0, 26.8), (35.0, 25.1), (35.0, 23.6), (13.9, 26.5), (13.9, 25.3), (22.1, 19.2), (22.1, 16.3),
    (22.1, 13.5), (11.0, 16.6), (11.2, 15.2), (11.0, 13.9), (11.0, 12.4), (17.9, 3.8), (17.9, 2.4),
    (53.3, 30.8), (49.9, 30.2), (49.9, 28.3), (49.9, 26.4), (49.9, 25.3), (49.9, 24.1), (67.7, 30.7),
    (67.7, 29.4), (67.7, 24.7), (67.7, 23.5), (48.5, 15.5), (48.5, 13.8), (48.5, 12.3),
)
_CHIPS_Y = (  # 0603 parts lying along Y
    (6.6, 40.8), (22.6, 46.2), (24.4, 46.2), (20.1, 41.9), (28.5, 46.2), (30.1, 46.2), (34.5, 46.2),
    (37.7, 35.4), (39.1, 35.4), (40.9, 35.4), (42.7, 35.4), (44.1, 35.4), (45.7, 35.4), (51.8, 45.0),
    (53.5, 45.0), (57.6, 45.0), (59.1, 45.0), (63.6, 45.0), (40.0, 41.1), (41.4, 41.1), (46.1, 40.9),
    (47.4, 40.9), (81.0, 45.1), (82.7, 45.1), (69.0, 40.9), (70.4, 40.9), (75.0, 40.9), (76.4, 40.9),
    (48.4, 33.1), (49.9, 33.1), (56.2, 33.1), (5.6, 19.2), (35.6, 20.4), (36.9, 20.4), (38.3, 20.4),
    (39.6, 20.4), (40.9, 20.4), (42.3, 20.4), (36.9, 12.9), (41.7, 14.9), (54.4, 25.2), (63.1, 23.1),
    (63.1, 20.6), (52.8, 21.9), (54.4, 21.9),
)
_CHIPS_1206_Y = ((33.7, 20.2), (45.4, 20.1))


def _box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> cq.Solid:
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def _block(x: float, y: float, dx: float, dy: float, z0: float, z1: float) -> cq.Solid:
    return _box(x - dx / 2, y - dy / 2, z0, x + dx / 2, y + dy / 2, z1)


def _tube(dx: float, dz: float, radius: float, y0: float, y1: float) -> cq.Shape:
    """Rounded rectangle about the Y axis, from y0 to y1."""
    return (cq.Workplane("XZ", origin=(0, y1, 0)).rect(dx, dz).extrude(y1 - y0)
            .edges("|Y").fillet(radius).val())


def _bent(plane: str, points: list[tuple[float, float]], start: float, length: float) -> cq.Shape:
    """Extrude a sheet-metal profile; `start` is the offset along the plane's normal."""
    return cq.Workplane(plane).workplane(offset=start).polyline(points).close().extrude(length).val()


def pcb_outline(z0: float, z1: float) -> cq.Shape:
    """The board outline of [D] with the stepped USB-IN recess, without drilled holes."""
    r, e = PCB_CORNER_RADIUS, 0.5  # e: recess corner radius
    k = 1 - 2 ** -0.5
    x1, y1, rx, (ya, yb) = PCB_LENGTH, PCB_WIDTH, RECESS_X, RECESS_Y
    sa, sb = PLUG_Y - SLOT_WIDTH / 2, PLUG_Y + SLOT_WIDTH / 2
    return (cq.Workplane("XY", origin=(0, 0, z0)).moveTo(r, 0).lineTo(x1 - r, 0)
            .threePointArc((x1 - k * r, k * r), (x1, r)).lineTo(x1, ya - e)
            .threePointArc((x1 - k * e, ya - k * e), (x1 - e, ya)).lineTo(rx + e, ya)
            .threePointArc((rx + k * e, ya + k * e), (rx, ya + e)).lineTo(rx, sa)
            .lineTo(SLOT_X, sa).lineTo(SLOT_X, sb).lineTo(rx, sb).lineTo(rx, yb - e)
            .threePointArc((rx + k * e, yb - k * e), (rx + e, yb)).lineTo(x1 - e, yb)
            .threePointArc((x1 - k * e, yb + k * e), (x1, yb + e)).lineTo(x1, y1 - r)
            .threePointArc((x1 - k * r, y1 - k * r), (x1 - r, y1)).lineTo(r, y1)
            .threePointArc((k * r, y1 - k * r), (0, y1 - r)).lineTo(0, r)
            .threePointArc((k * r, k * r), (r, 0)).close().extrude(z1 - z0).val())


def _receptacle_a() -> tuple[cq.Shape, cq.Shape, list[cq.Shape]]:
    """USB-A receptacle centred on X 0 with its shell face at Y 0, opening toward +Y, base at Z 0."""
    w, h, n, t = USB_A_WIDTH / 2, USB_A_HEIGHT, USB_A_LENGTH, 0.3
    lip, rise = USB_A_LIP, 0.4
    cuts = [_box(-w + t, -n - 1, t, w - t, 1, h - t)]
    for side in (-1, 1):
        x = side * 2.8
        slot = _bent("XY", [(x - 1.0, -0.9), (x + 1.0, -0.9), (x + 1.45, -6.0), (x - 1.45, -6.0)], h - 1, 2)
        cuts.append(slot.cut(_box(x - 0.55, -7, 0, x + 0.55, -2, h + 2)))  # latch spring finger
        cuts.append(_block(side * 4.5, -10.4, 2.0, 1.4, h - 1, h + 1))
    adds = [_box(s * 6.4 - 0.15, -12.9, -1.9, s * 6.4 + 0.15, -10.9, 1.0) for s in (-1, 1)]  # solder tabs
    for x0 in (-5.2, 1.2):
        adds.append(_bent("YZ", [(-0.3, h - t), (-0.3, h), (0, h), (lip, h + rise), (lip, h + rise - t), (0, h - t)],
                          x0, 4.0))
        adds.append(_bent("YZ", [(-0.3, t), (-0.3, 0), (0, 0), (lip, -rise), (lip, t - rise), (0, t)], x0, 4.0))
    for s in (-1, 1):
        adds.append(_bent("XY", [(s * (w - t), -0.3), (s * w, -0.3), (s * w, 0), (s * (w + rise), lip),
                                 (s * (w + rise - t), lip), (s * (w - t), 0)], 2.0, 3.0))
    shell = _box(-w, -n, 0, w, 0, h).cut(*cuts).fuse(*adds)
    # The insulator leaves the 5.12 mm plug opening, with the tongue in the plug's upper half.
    i = w - t - 0.05
    core = _box(-i, -n - 0.8, 0.35, i, -0.3, h - 0.35).cut(_box(-w, -9.5, 0.94, w, 0, 6.06)).fuse(
        _box(-5.4, -9.6, 3.6, 5.4, -1.0, 5.4))
    pins = [_block(x, -n - 1.45, 0.45, 1.1, 0.0, 0.25) for x in range(-4, 5)]
    return shell, core, pins


def _receptacle_c() -> tuple[cq.Shape, cq.Shape]:
    """USB-C receptacle centred on X 0 with its face at Y 0, opening toward -Y, base at Z 0."""
    w, h, n, t = USB_C_WIDTH, USB_C_HEIGHT, USB_C_LENGTH, 0.25
    up = cq.Vector(0, 0, h / 2)
    shell = _tube(w, h, 1.25, 0, n).cut(_tube(w - 2 * t, h - 2 * t, 1.0, -1, n + 1)).translate(up)
    tabs = [_block(s * 4.35, y, 0.25, 1.1, -1.8, 1.6) for s in (-1, 1) for y in (2.6, 6.35)]
    core = _tube(w - 2 * t - 0.1, h - 2 * t - 0.1, 0.95, 5.2, n - 0.05).fuse(
        _box(-3.3, 0.8, -0.35, 3.3, 5.3, 0.35)).translate(up)
    return shell.fuse(*tabs), core


def _upstream() -> tuple[cq.Shape, cq.Shape, list[cq.Shape]]:
    """The male plug straddling the PCB: lower half in the slot, upper half running back over the board."""
    t, w, th = 0.3, PLUG_WIDTH, PLUG_THICKNESS
    root, tip, lower = PLUG_ROOT_X, PLUG_TIP_X, SLOT_X + 0.1

    def along_x(dy: float, dz: float, r: float, x0: float, x1: float) -> cq.Shape:
        return _tube(dy, dz, r, x0, x1).rotate((0, 0, 0), (0, 0, 1), -90)

    # Local frame: Y 0 and Z 0 on the plug axis. `board` is just above the PCB top face.
    board = 0.02 - PLUG_AXIS_Z
    over_pcb = _box(root - 1, -w, -th, lower, w, board)
    cuts = [along_x(w - 2 * t, th - 2 * t, 0.35, root - 1, tip + 1), over_pcb, _block(78.2, 0, 0.8, 0.8, 1, th)]
    cuts += [_block(85.05, y, 2.2, 2.8, -th, th) for y in (-2.9, 2.9)]  # latch windows [D]
    shell = along_x(w, th, 0.55, root, tip).cut(*cuts).fuse(
        *[_block(73.6, s * (w / 2 - t / 2), 2.0, t, -1.9 - PLUG_AXIS_Z, 1.0) for s in (-1, 1)])
    # The tongue fills the lower half of the opening; its contacts face up into the void.
    inner = th / 2 - t - 0.05
    core = along_x(w - 2 * t - 0.1, 2 * inner, 0.3, root + 0.3, tip - 0.4).cut(
        _box(root, -w, -th, lower + 0.05, w, board + t), _box(79.0, -w, -0.05, tip + 1, w, th))
    contacts = [_block(86.0, y, 8.0, 1.0, -0.05, 0.02) for y in (-3.5, -1.0, 1.0, 3.5)]
    contacts += [_block(root - 1.35, y, 2.5, 0.65, board, board + 0.25) for y in range(-4, 5)]
    place = cq.Vector(0, PLUG_Y, PLUG_AXIS_Z)
    return shell.translate(place), core.translate(place), [c.translate(place) for c in contacts]


def build_hub() -> dict[str, cq.Shape]:
    """Named visible parts of the Mega4 in the hub frame. Multi-solid parts never touch themselves."""
    compound = cq.Compound.makeCompound
    contacts, cores = [], []
    out: dict[str, cq.Shape] = {}
    slots = []  # plated solder-tab slots: x, y, dx, dy

    shell, core, pins = _receptacle_a()
    places = [(cq.Location(cq.Vector(x, PCB_WIDTH + USB_A_FACE, 0)), x, None) for x in USB_A_X]
    places.append((cq.Location(cq.Vector(-USB_A4_FACE, USB_A4_Y, 0), cq.Vector(0, 0, 1), 90), None, USB_A4_Y))
    for i, (place, x, y) in enumerate(places, 1):
        out[f"mega4-usb-a-{i}"] = shell.moved(place)
        cores.append(core.moved(place))
        contacts += [pin.moved(place) for pin in pins]
        for s in (-6.4, 6.4):
            slots.append((x + s, PCB_WIDTH + USB_A_FACE - 11.9, 0.9, 2.6) if y is None
                         else (11.9 - USB_A4_FACE, y + s, 2.6, 0.9))
    out["mega4-usb-a-cores"] = compound(cores)

    shell, core = _receptacle_c()
    place = cq.Vector(USB_C_X, -USB_C_FACE, 0)
    out["mega4-usb-c"], out["mega4-usb-c-core"] = shell.translate(place), core.translate(place)
    slots += [(USB_C_X + s * 4.35, y - USB_C_FACE, 0.7, 1.6) for s in (-1, 1) for y in (2.6, 6.35)]

    out["mega4-upstream-plug"], out["mega4-upstream-core"], plug_contacts = _upstream()
    contacts += plug_contacts
    slots += [(73.6, PLUG_Y + s * 5.85, 2.6, 0.9) for s in (-1, 1)]

    pads = [(37.42 + 2.54 * i, 1.655) for i in range(5)] + [(67.575, 2.45), (67.575, 4.99)]  # P1, P2 [D]
    bottom = -PCB_THICKNESS
    drills = [cq.Solid.makeCylinder(d / 2, 4, cq.Vector(x, y, -3))
              for holes, d in ((HOLES, HOLE_DIAMETER), (pads, 1.0)) for x, y in holes]
    out["mega4-pcb"] = pcb_outline(bottom, 0).cut(*drills, *[_block(*s, -3, 1) for s in slots])

    ics = [_block(x, y, d + 0.3, d + 0.3, 0.0, 0.8) for x, y, d, _ in _CANS]  # black capacitor bases
    for x, y, dx, dy, height, rows, count, pitch in _ICS:
        ics.append(_block(x, y, dx, dy, 0.1, height))
        for side in (-1, 1) if rows else ():
            for i in range(count):
                along = (i - (count - 1) / 2) * pitch
                reach = side * ((dx if rows == "x" else dy) / 2 + 0.55)
                lx, ly = (reach, along) if rows == "x" else (along, reach)
                size = (1.0, 0.35) if rows == "x" else (0.35, 1.0)
                contacts.append(_block(x + lx, y + ly, *size, 0.0, 0.3))
    out["mega4-ics"] = compound(ics)
    out["mega4-contacts"] = compound(contacts)

    cans = [cq.Solid.makeCylinder(d / 2, h - 0.8, cq.Vector(x, y, 0.8)) for x, y, d, h in _CANS]
    x, y, dx, dy, height = _CRYSTAL
    out["mega4-capacitors"] = compound([*cans, _block(x, y, dx, dy, 0.0, height)])
    chips = [_block(x, y, 1.6, 0.8, 0.0, 0.6) for x, y in _CHIPS_X]
    chips += [_block(x, y, 0.8, 1.6, 0.0, 0.6) for x, y in _CHIPS_Y]
    chips += [_block(x, y, 1.6, 3.2, 0.0, 1.2) for x, y in _CHIPS_1206_Y]
    out["mega4-passives"] = compound(chips)
    out["mega4-leds"] = compound([_block(x, y, *((2.0, 1.2) if axis == "x" else (1.2, 2.0)), 0.0, 0.8)
                                  for x, y, axis in _LEDS])
    return out
