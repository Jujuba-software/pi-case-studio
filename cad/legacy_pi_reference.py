# SPDX-License-Identifier: MIT
"""Original mechanical reference models of the Raspberry Pi 3B+ and 4B.

Frame: PCB lower-left bottom corner at the origin, length +X, USB and Ethernet
on +X, HDMI on -Y, GPIO on +Y. Dimensions are in mm. No external CAD is used.

Dimensioned in the Raspberry Pi drawings RP-008337-DS-2 (3B+) and
RP-008343-DS-1 (4B): the PCB outline, corner radius, mounting holes, connector
axes, and the USB, Ethernet, HDMI, USB-C, A/V, GPIO, FFC and Pi 4 SoC heights.

Read from the outlines in those vector PDFs, rounded to 0.05: connector and
chip footprints, port projections, USB flange widths and the FFC latch shape.

Estimates, good to about 0.5 unless noted:
- PCB thickness, 1.6, the value used by the case fit.
- Socket apertures, tongues, contacts and depths, from nominal plug sizes and
  scaled photographs. Do not derive a plug fit from them.
- Micro-USB, shield and chip heights, and the Pi 3B+ SoC height.
- The Pi 3B+ LAN7515 and PMIC, absent from the drawing. Photo position, to 1.
- The microSD socket. Its axis is the centre of the case's card slot.

Omitted: solder tails under the PCB, components under 3 mm, underside chips,
USB spring fingers, the USB bottom lip beyond the PCB edge, and logos.

Usage: ./scripts/run_cq.sh -m cad.legacy_pi_reference OUTPUT_DIR
"""
from pathlib import Path
import sys

import cadquery as cq

from cad import pi3, pi4
from cad.export import write_step
from cad.p33 import box

PCB_THICKNESS = 1.6
PCB_ORIGIN_X = 3.5  # PCB corner in the case frame used by the port profiles

GREEN = (0.02, 0.45, 0.22)
SUBSTRATE = (0.10, 0.28, 0.16)
STEEL = (0.69, 0.71, 0.75)
GOLD = (0.75, 0.58, 0.23)
BLACK = (0.10, 0.11, 0.12)
CHIP = (0.18, 0.19, 0.21)
IVORY = (0.82, 0.78, 0.66)
USB3_BLUE = (0.05, 0.45, 0.85)
LED = (0.45, 0.65, 0.20)

# Footprints are (x0, x1, y0, y1), with an estimated height for chips.
BOARDS = {
    "pi3b-plus": {
        "profile": pi3,
        "hole": 2.75,
        "usb_flange": {"usb2-0": 0.5, "usb2-1": 0.5},
        "soc": (20.0, 34.0, 24.5, 38.5, 2.0),
        "shield": (6.6, 17.1, 36.15, 49.35),
        "camera_x": 43.55,
        "poe": (61.5, 46.35, 4.95, 4.55),
        "j2": ((60.25, 40.0), (62.75, 40.0)),
        "parts": (
            (57.1, 66.5, 22.8, 32.2, 0.9),  # LAN7515, photo
            (10.7, 15.7, 12.7, 17.7, 0.9),  # PMIC, photo
        ),
    },
    "pi4b": {
        "profile": pi4,
        "hole": 2.7,
        "usb_flange": {"usb2": 0.5, "usb3": 0.3},
        "soc": (21.75, 36.75, 25.0, 40.0, 2.4),
        "shield": (6.6, 17.4, 36.1, 49.1),
        "camera_x": 45.05,
        "poe": (61.5, 46.35, 5.0, 5.0),
        "j2": ((9.45, 20.5), (12.0, 20.5), (14.55, 20.5)),
        "parts": (
            (39.05, 50.55, 25.0, 40.0, 1.1),  # RAM
            (55.5, 63.5, 20.0, 28.0, 0.9),  # USB controller
            (55.5, 61.5, 35.0, 41.0, 0.9),  # Ethernet PHY
            (7.4, 12.4, 9.7, 14.7, 0.9),  # PMIC
            (12.9, 16.9, 14.1, 18.1, 1.9),  # inductor
            (18.2, 21.8, 6.3, 10.7, 2.1),  # input diode
            (65.55, 69.85, 29.75, 37.05, 1.9),  # bulk capacitor
            (60.0, 63.0, 16.1, 18.3, 0.9),
            (51.4, 54.4, 18.6, 20.6, 0.8),
        ),
    },
}


# Connectors are built with the mouth at Y=0, depth along +Y, the axis at X=0
# and the PCB top at Z=0. Each returns {suffix: (solids, color)}; the suffix is
# appended to the port name. Solids in one group must not touch, so that the
# group tessellates to closed meshes for the viewer.
def _block(width, y0, y1, z0, z1, x=0.0):
    return box((x - width / 2, y0, z0), (x + width / 2, y1, z1))


def _prism(points, vector):
    wire = cq.Wire.makePolygon([cq.Vector(*p) for p in points], close=True)
    return cq.Solid.extrudeLinear(wire, [], cq.Vector(*vector))


def _tapered(top, bottom, z0, z1, z_taper, y0, y1):
    """HDMI and micro-USB section: full width above z_taper, narrower at z0."""
    half = [(bottom / 2, z0), (top / 2, z_taper), (top / 2, z1)]
    section = half + [(-x, z) for x, z in reversed(half)]
    return _prism([(x, y0, z) for x, z in section], (0, y1 - y0, 0))


def _ethernet(height):
    depth = 21.35
    # The LED pockets widen the lower part of the shield window.
    window = _block(12.5, 0.2, 13.5, 3.3, 11.3).fuse(
        _block(13.7, 0.2, 13.5, 0.9, 3.3), _block(5.0, 0.2, 13.5, 0.3, 0.9)).clean()
    mouth = window.fuse(window.translate((0, -0.3, 0))).clean()
    socket = _block(11.7, 0, 13, 4.0, 11.0).fuse(
        _block(6.1, 0, 13, 2.2, 4.0), _block(4.2, 0, 13, 0.6, 2.2)).clean()
    leds = [_block(2.95, 0.2, 2.2, 1.0, 3.1, x) for x in (-5.2, 5.2)]
    contacts = [_prism([(1.02 * i - 3.8, y, z) for y, z in
                        ((3.0, 11.0), (3.4, 11.0), (9.4, 8.3), (9.0, 8.3))], (0.46, 0, 0))
                for i in range(8)]
    return {
        "": ([_block(15.5, 0, depth, 0, height).cut(mouth)], STEEL),
        "-insert": ([window.cut(socket, *leds)], BLACK),
        "-leds": (leds, LED),
        "-contacts": (contacts, GOLD),
    }


def _usb_stack(height, flange, depth, tongue_color):
    shell = _block(13.15, 0, depth, 0, height - 0.6).fuse(
        _block(14.7, 0, flange, 1.7, 14.1), _block(11, 0, flange, 14, height)).clean()
    bays = (0.8, 9.6)
    shell = shell.cut(*(_block(12.5, -1, 13.5, z, z + 5.3) for z in bays))
    inserts = [_block(12.5, 12.5, 13.5, z, z + 5.3).fuse(
        _block(11.1, 0.8, 13, z + 2.7, z + 4.4)).clean() for z in bays]
    return {
        "": ([shell], STEEL),
        "-insert": (inserts, tongue_color),
        "-contacts": ([_block(1.0, 1.5, 9, z + 2.5, z + 2.7, x)
                       for z in bays for x in (-3.5, -1, 1, 3.5)], GOLD),
    }


def _hdmi(height):
    shell = _tapered(14.5, 11.4, 0.4, height, 2.0, 0, 12.15)
    shell = shell.cut(_tapered(14.0, 10.9, 0.8, 5.5, 2.2, -1, 10.5))
    insert = _tapered(14.0, 10.9, 0.8, 5.5, 2.2, 9.5, 10.5).fuse(
        _block(10, 1.5, 10, 3.0, 3.9)).clean()
    feet = [_block(1.0, 0.5, 11, 0, 0.4, x) for x in (-5, 5)]
    return {"": ([shell], STEEL), "-insert": ([insert, *feet], BLACK)}


def _micro_hdmi(height):
    depth = 7.95
    half = [(3.6, 0), (3.6, 0.1), (3.1, 0.6), (3.1, depth)]
    plan = half + [(-x, y) for x, y in reversed(half)]
    shell = _prism([(x, y, 0) for x, y in plan], (0, 0, height))
    shell = shell.cut(_tapered(5.8, 4.6, 0.3, 2.7, 1.1, -1, 6.5))
    insert = _tapered(5.8, 4.6, 0.3, 2.7, 1.1, 5.5, 6.5).fuse(
        _block(3.6, 1.0, 6, 1.5, 2.1)).clean()
    return {"": ([shell], STEEL), "-insert": ([insert], BLACK)}


def _slot(width, height, y0, y1, z):
    # The XZ workplane normal is -Y.
    slot = cq.Workplane("XZ", origin=(0, y0, z)).slot2D(width, height).extrude(y0 - y1)
    return slot.val()


def _usb_c(height):
    axis = height / 2
    shell = _slot(8.65, height, 0, 7.4, axis).cut(_slot(8.3, 2.6, -1, 6.4, axis))
    insert = _slot(8.3, 2.6, 5.6, 6.4, axis).fuse(
        _block(6.7, 0.8, 6, axis - 0.35, axis + 0.35)).clean()
    return {"": ([shell], STEEL), "-insert": ([insert], BLACK)}


def _micro_usb(height):
    shell = _tapered(7.5, 5.8, 0.2, height - 0.2, 1.3, 0, 5.9).fuse(
        _tapered(8.0, 6.3, 0, height, 1.2, 0, 0.6)).clean()
    shell = shell.cut(_tapered(6.9, 5.4, 0.55, 2.4, 1.35, -1, 5.2))
    insert = _tapered(6.9, 5.4, 0.55, 2.4, 1.35, 4.4, 5.2).fuse(
        _block(3.6, 0.8, 5, 1.65, 2.1)).clean()
    return {"": ([shell], STEEL), "-insert": ([insert], BLACK)}


def _audio():
    body = _block(7, 2.5, 15, 0, 6).fuse(
        cq.Solid.makeCylinder(3, 3, (0, 0, 3), (0, 1, 0))).clean()
    return {"": ([body.cut(cq.Solid.makeCylinder(1.8, 15, (0, -1, 3), (0, 1, 0)))], BLACK)}


SIDE_BUILDERS = {"usb-c": _usb_c, "micro-usb": _micro_usb, "hdmi": _hdmi,
                 "hdmi-0": _micro_hdmi, "hdmi-1": _micro_hdmi}


def _ports(spec):
    """Place the connectors on the axes and faces of the case fit profile."""
    profile, placed = spec["profile"], {}

    def add(name, details, place):
        for suffix, (solids, color) in details.items():
            placed[name + suffix] = ([place(s) for s in solids], color)

    front = profile.END_X - PCB_ORIGIN_X
    for name, y, _, _, height in profile.END:
        if name == "ethernet":
            details = _ethernet(height)
        else:
            color, depth = (USB3_BLUE, 17.5) if name == "usb3" else (BLACK, 17.7)
            details = _usb_stack(height, spec["usb_flange"][name], depth, color)
        add(name, details, lambda s, y=y: s.rotate((0, 0, 0), (0, 0, 1), 90)
            .translate((front, y, PCB_THICKNESS)))
    for name, x, _, _, projection, height in profile.SIDE:
        add(name, SIDE_BUILDERS[name](height),
            lambda s, x=x, y=-projection: s.translate((x, y, PCB_THICKNESS)))
    add("audio", _audio(),
        lambda s: s.translate((profile.AUDIO_X - PCB_ORIGIN_X, -2.5, PCB_THICKNESS)))
    return placed


def _pcb(spec):
    outline = cq.Workplane("XY").box(85, 56, PCB_THICKNESS, centered=False).edges("|Z").fillet(3)
    mounts = [(x, y) for x in (3.5, 61.5) for y in (3.5, 52.5)]
    cuts = [cq.Solid.makeCylinder(d / 2, PCB_THICKNESS, (x, y, 0))
            for d, axes in ((spec["hole"], mounts), (1.0, spec["j2"])) for x, y in axes]
    return outline.val().cut(*cuts)


def _header(x, y, columns, length, width, top):
    """Return the notched base and pins of a two-row 2.54 header."""
    z, pitch, notch = PCB_THICKNESS, 2.54, 0.4
    edge = [(-length / 2, width / 2 - notch), (-length / 2 + notch, width / 2)]
    for i in range(1, columns):
        cut = (i - columns / 2) * pitch
        edge += [(cut - notch, width / 2), (cut, width / 2 - notch), (cut + notch, width / 2)]
    edge += [(length / 2 - notch, width / 2), (length / 2, width / 2 - notch)]
    outline = edge + [(-u, -v) for u, v in edge]
    base = _prism([(x + u, y + v, z) for u, v in outline], (0, 0, 2.54))
    pins = [_block(0.64, y + v - 0.32, y + v + 0.32, z + 2.54, z + top,
                   x + (i - (columns - 1) / 2) * pitch)
            for i in range(columns) for v in (-pitch / 2, pitch / 2)]
    return base, pins


def _ffc(x0, y0, mirror):
    """Return the 15-way FFC body and latch. The slot faces +X unless mirrored."""
    # DISPLAY outline relative to its low corner. CAMERA is the same part turned 180°.
    outline = [(1.15, 0), (3.95, 0), (3.95, 22.4), (1.1, 22.4), (1.1, 19.0),
               (0, 17.9), (0, 4.5), (1.15, 3.35)]
    slot = box((3.05, 3.2, 1.0), (3.65, 19.2, 5))
    body = _prism([(x, y, 0) for x, y in outline], (0, 0, 4.4)).cut(slot)
    latch = _prism([(x, y, 4.4) for x, y in outline], (0, 0, 1.1)).cut(
        box((3.05, 3.2, 4), (5, 19.2, 6)))
    result = []
    for shape in (body, latch):
        if mirror:
            shape = shape.rotate((1.975, 11.2, 0), (1.975, 11.2, 1), 180)
        result.append(shape.translate((x0, y0, PCB_THICKNESS)))
    return result


def _chip(x0, x1, y0, y1, height, z=0.0):
    return box((x0, y0, PCB_THICKNESS + z), (x1, y1, PCB_THICKNESS + height))


def _processor(x0, x1, y0, y1, height):
    """Return the substrate and the stepped metal lid."""
    lid = _chip(x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, height - 0.4, 0.8).fuse(
        _chip(x0 + 2, x1 - 2, y0 + 2, y1 - 2, height, 0.8)).clean()
    return _chip(x0, x1, y0, y1, 0.8), lid


def _sd_socket():
    # Push-pull socket on the underside, open toward the card end.
    return box((1.0, 22, -1.4), (12.5, 34, 0)).cut(box((0, 22.4, -1.1), (12, 33.6, -0.25)))


def build_reference(board: str) -> dict[str, tuple[cq.Shape, tuple[float, float, float]]]:
    """Return {name: (shape, RGB)} in the PCB frame, for pi3b-plus or pi4b."""
    if board not in BOARDS:
        raise ValueError(f"No reference model for {board}")
    spec, prefix = BOARDS[board], board[:3] + "-"
    gpio, gpio_pins = _header(32.5, 52.5, 20, 50.8, 5.0, 8.5)
    x, y, length, width = spec["poe"]
    poe, poe_pins = _header(x, y, 2, length, width, 8.0)
    display, display_latch = _ffc(1.5, 16.8, mirror=False)
    camera, camera_latch = _ffc(spec["camera_x"], 0.3, mirror=True)
    substrate, lid = _processor(*spec["soc"])
    groups = {
        **_ports(spec),
        "gpio": (gpio_pins + poe_pins, GOLD),
        "gpio-base": ([gpio, poe], BLACK),
        "ffc": ([display, camera], IVORY),
        "ffc-latches": ([display_latch, camera_latch], BLACK),
        "processor": ([lid], STEEL),
        "processor-base": ([substrate], SUBSTRATE),
        "wifi-shield": ([_chip(*spec["shield"], 1.5)], STEEL),
        "parts": ([_chip(*part) for part in spec["parts"]], CHIP),
        "sd": ([_sd_socket()], STEEL),
    }
    result = {f"{board}-pcb": (_pcb(spec), GREEN)}
    for name, (solids, color) in groups.items():
        shape = solids[0] if len(solids) == 1 else cq.Compound.makeCompound(solids)
        result[prefix + name] = (shape, color)
    return result


def build_assembly(board: str) -> cq.Assembly:
    assembly = cq.Assembly(name=f"{board}-reference")
    for name, (shape, color) in build_reference(board).items():
        assembly.add(shape, name=name, color=cq.Color(*color))
    return assembly


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m cad.legacy_pi_reference OUTPUT_DIR")
    for board in BOARDS:
        path = Path(sys.argv[1]) / f"{board}-reference.step"
        write_step(build_assembly(board), path)
        print(path)


if __name__ == "__main__":
    main()
