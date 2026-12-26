"""Board-specific LED windows and the Pi 5 rear power-button opening."""
import cadquery as cq

from cad.export import require_solid
from cad.p33 import box


# Y from the rear/power corner of the PCB. The 3B+/4B drawings show two
# side-emitting packages. The Pi 5 vendor STEP's OBJ5148 is the dual-color LED.
BOARD_LED_Y = {"pi3b-plus": (7.9, 11.5), "pi4b": (7.85, 11.45), "pi5": (13.3,)}


def rear_controls(shell: cq.Shape, board: str) -> cq.Shape:
    """Close the inherited light opening and keep the switch access on Pi 5."""
    if board != "pi5":
        # Both openings are Pi 5-specific. Stop short of the microSD mouth.
        return shell.fuse(box((0, 14.5, 9.24), (2.5, 24.45, 14.4))).clean()

    # Sweep the circular mouth up at 45° through its 1 mm recess.
    # The existing bore preserves the lower half of the button clearance.
    y, z = 21.899365, 11.795901
    mouth = cq.Wire.makeCircle(1.8, cq.Vector(0, y, z), cq.Vector(1, 0, 0))
    recess_roof = cq.Solid.extrudeLinear(mouth, [], cq.Vector(1.01, 0, 1.01))
    # The square guide starts behind the recess. Pitch its roof across the guide.
    guide_roof = cq.Workplane("YZ", origin=(1, y, z)).polyline(
        [(-2.52, 2.48), (2.52, 2.48), (0, 5)]
    ).close().extrude(1.6).val()

    return shell.fuse(box((0, 14.55, 9.6), (2.5, 19.05, 14.05))).cut(
        recess_roof, guide_roof
    ).clean()


def split_led_windows(
    shell: cq.Shape, hub_top: float | None = None, *, board: str | None = None, pcb: cq.Shape | None = None
) -> tuple[cq.Shape, list[cq.Shape]]:
    """Partition the wall itself, preserving its exterior and interior surfaces."""
    # Estimated LED centers come from Mega4 manual p. 2 and the assembled PCB
    # photo. Shift the windows away from the cable shoulders to leave a web.
    guides = []
    if hub_top is not None:
        z = hub_top + 1.85
        guides += [cq.Solid.makeCone(1.65, 1.22, 4.8, cq.Vector(x, 59.2, z), cq.Vector(0, 1, 0))
                   for x in (29, 58, 86.5)]
        guides.append(cq.Solid.makeCone(1.65, 1.22, 4.8, cq.Vector(3.8, 44.5, z), cq.Vector(-1, 0, 0)))
    if board is not None:
        b = pcb.BoundingBox()
        guides += [cq.Solid.makeCone(1.35, 1.05, 4.8, cq.Vector(b.xmin + 0.3, b.ymin + y, b.zmax + 0.5),
                                    cq.Vector(-1, 0, 0)) for y in BOARD_LED_Y[board]]

    windows = [shell.copy().intersect(guide) for guide in guides]
    opaque = shell.copy().cut(*guides)
    require_solid(opaque, "opaque LED shell")
    for i, window in enumerate(windows, 1):
        require_solid(window, f"LED light window {i}")
    if abs(opaque.Volume() + sum(window.Volume() for window in windows) - shell.Volume()) > 0.01:
        raise ValueError("LED windows must partition the original shell")
    return opaque, windows
