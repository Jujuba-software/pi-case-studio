"""P33 case rebuilt from the native jeepers01 base and grille STEP solids."""
from pathlib import Path

import cadquery as cq
from OCP.OSD import OSD_ThreadPool

SOURCE = Path(__file__).resolve().parents[1] / "source"
ROOF_THICKNESS = 2.50
WALL_SPLIT_Z = 30
PORT_LEDGE_Z = 10.20
# The original Ethernet opening ends at this Y in the normalized frame.
ETHERNET_WINDOW_END = 23.6125889
# Rear microSD mouth, measured on the with-SD source in this same frame.
# Side walls there are Y=24.02 and Y=38.96 (center 31.49). A 15.0 mm card needs
# 15.2 mm, so the mouth is centered at 31.5. The rectangular button frame
# (Y<=24.40, Z>=9.30) is not cut; the variant round button is not used.
SD_CENTER_Y = 31.5
SD_MOUTH_HALF = 7.6
# Mega4 card ceiling (cad/mega4.py), under the button frame (Z=9.30).
MEGA4_SD_Z1 = 9.20


def box(low, high):
    dx, dy, dz = (b - a for a, b in zip(low, high))
    return cq.Solid.makeBox(dx, dy, dz, cq.Vector(*low))


def load_case():
    base = cq.importers.importStep(str(SOURCE / "Waveshare_Case_No_SD_v28.step")).val()
    lid = cq.importers.importStep(str(SOURCE / "Top_Cover_Grille_Waveshare_v27.step")).val()
    # Source Y points upward. The final port end points toward positive X.
    base = base.rotate((0, 0, 0), (1, 0, 0), 90)
    lid = lid.rotate((0, 0, 0), (1, 0, 0), 90)
    base_box, lid_box = base.BoundingBox(), lid.BoundingBox()
    base = base.translate((-base_box.xmin, -base_box.ymin, -base_box.zmin))
    roof_z = base_box.zlen
    lid = lid.translate((-lid_box.xmin, -lid_box.ymin, roof_z + ROOF_THICKNESS - lid_box.zmax))
    return base, lid, roof_z


def build_p33(params: dict, *, roof_underside: float | None = None) -> dict[str, cq.Shape]:
    # Preserve the order of Boolean result faces across CAD exports.
    pool = OSD_ThreadPool.DefaultPool_s()
    if pool.NbThreads() != 1:
        pool.Init(1)

    ethernet = params["ethernet_ceiling"]
    usb = params["usb_ceiling"]
    base, lid, roof_z = load_case()
    if roof_underside is None:
        if params["rise"] <= 0:
            raise ValueError("P33 rise must be positive")
        roof_underside = roof_z + params["rise"]
    if not PORT_LEDGE_Z < ethernet < usb < roof_underside:
        raise ValueError("Port ceilings must stay between the ledge and lid roof")
    rise = roof_underside - roof_z
    bounds = base.BoundingBox()
    outside_min = (bounds.xmin - 1, bounds.ymin - 1)
    outside_max = (bounds.xmax + 1, bounds.ymax + 1)
    # For a shorter case, join the stock upper rim to a lower section cut at
    # the rim's translated split height. The port deck and bosses are fixed.
    lower_cut = WALL_SPLIT_Z + min(0.0, rise)
    lower = base.intersect(box((*outside_min, -1), (*outside_max, lower_cut)))
    upper = base.intersect(box((*outside_min, WALL_SPLIT_Z), (*outside_max, roof_z + 1)))
    extensions = []
    if rise > 0:
        band_faces = [face for face in lower.Faces()
                      if face.geomType() == "PLANE" and abs(face.Center().z - WALL_SPLIT_Z) < 1e-6
                      and face.normalAt().z > 0.99]
        if not band_faces:
            raise ValueError("Could not locate the constant-wall section of the original base")
        extensions = [cq.Solid.extrudeLinear(face.outerWire(), face.innerWires(), (0, 0, rise))
                      for face in band_faces]
    fitted = lower.fuse(*extensions, upper.translate((0, 0, rise))).clean()

    outer = lid.BoundingBox().xmax
    inner = outer - 2.0
    # Replace the old end plate and its inward fins below the original roof.
    core = lid.cut(box((77.4, 4.6, -1), (95, 59, roof_z))).translate((0, 0, rise))
    plate = box((inner, 5, usb), (outer, 58.9, roof_underside + 0.01))
    ethernet_step = box((inner, 5, ethernet), (outer, ETHERNET_WINDOW_END, usb + 0.01))
    opened = core.fuse(plate, ethernet_step).clean()
    return {"p33-base": fitted, "lid-open": opened}


def open_microsd(base: cq.Shape) -> cq.Shape:
    """Cut the rear card mouth and the floor grip. Leaves the existing button."""
    y0, y1 = SD_CENTER_Y - SD_MOUTH_HALF, SD_CENTER_Y + SD_MOUTH_HALF
    # Mouth through the rear wall, groove inward along the floor, upper slot
    # beside the button, and the outer top lip from the source.
    mouth = box((-1.0, y0, -0.05), (2.55, y1, 9.22))
    upper = box((-1.0, 24.50, 9.18), (2.55, y1, 10.40))
    groove = box((2.40, y0, -0.05), (5.05, y1, 2.55))
    lip = box((-1.0, 25.70, 10.35), (1.05, 37.30, 11.40))
    return base.cut(mouth, upper, groove, lip)
