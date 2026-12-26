"""P33 variant with a UUGear Mega4 under the Pi 5 in one shared chamber.

Assembly frame: X 0..94 with the Pi ports toward +X, Y 0..63, Z 0 = bottom face of the standalone
P33 base. Design, sources, hardware and assembly are in docs/mega4.md.
"""
from __future__ import annotations

import math

import cadquery as cq

from cad import mega4_hub as hub
from cad.p33 import MEGA4_SD_Z1, SD_MOUTH_HALF

DEFAULTS: dict[str, float | list[float]] = {
    "outline_z": 1.5,  # sample the base outline above its 1 mm bottom-edge round
    "wall": 2.5,
    # Stack: the Pi board bottom sits on the vendor riser tops at the original P33 boss height.
    "pi_bottom_z": 8.5,
    "pi_thickness": 1.6,
    "riser_length": 10.0,
    "riser_across_flats": 5.0,
    "riser_stud_length": 6.0,
    "riser_female_depth": 5.0,
    # Both boards share the 85 x 56 outline and 58 x 49 hole pattern (origin: PCB -X/-Y corner).
    "board_offset_x": 3.5,
    "board_offset_y": 3.5,
    "pcb_length": 85.0,
    "pcb_width": 56.0,
    "pcb_thickness": 1.6,
    "pcb_corner_radius": 3.0,
    "pcb_clearance": 0.3,
    "hole_pitch_x": 58.0,
    "hole_pitch_y": 49.0,
    "hole_inset": 3.5,
    "hole_diameter": 2.75,
    "hole_keepout_diameter": 6.5,
    "component_height": hub.COMPONENT_HEIGHT,
    "underside_height": 1.6,
    # Centres of the printed USB-A and USB-C openings in the hub frame. These approved positions come
    # from earlier photo estimates and stay fixed; cad/mega4_hub.py holds the corrected connector
    # positions. The USB-IN opening is centred on the hub model's plug axis instead.
    "opening_a_x": [14.4, 43.7, 72.8],
    "opening_a4_y": 29.9,
    "opening_c_x": 10.9,
    "opening_c_face": 1.5,  # receptacle face past the PCB edge assumed by the USB-C pocket depth
    "opening_upstream_width": 17.5,
    # Compact mating plugs (shoulder envelopes).
    "plug_a_width": 14.8,
    "plug_a_height": 7.5,
    "plug_c_width": 12.4,
    "plug_c_height": 6.5,
    "plug_c_shell_width": 8.4,
    "plug_c_shell_height": 2.6,
    "plug_c_overmold_gap": 0.35,  # overmold may stop this far short of the receptacle face
    "plug_length": 30.0,
    # Female USB-A housing on the upstream plug, concentric with the plug axis. Its size is a photo
    # estimate; the real, fully seated housing is unmeasured. The opening grows, equally on opposite
    # sides, only when a custom housing would reach its side edges or the flat floor.
    "ext_width": 16.5,
    "ext_height": 8.5,
    "ext_drop": 0.0,  # extra depth below, for asymmetric overmolds
    "ext_length": 40.0,
    "ext_gap": 0.3,  # full seating: the housing face stops this far from the PCB recess
    "upstream_web": 2.0,  # minimum shell bridge above the window, under the Z 9.2 board-port zone
    "floor_web": 1.5,  # minimum floor left under a floor notch for a deep housing
    "window_clearance": 0.5,
    "usb_c_throat_clearance": 0.5,
    "usb_c_throat_radius": 1.2,
    "pocket_corner_radius": 1.0,
    "lip_clearance": 0.2,
    # Service floor.
    "post_height": 3.0,
    "post_diameter": 6.0,  # inside the hub's Ø6.5 underside keepout
    "post_base_diameter": 7.0,  # tapers to post_diameter just below the hub underside envelope
    # Raised collars over the floor-screw heads, in matching shell sockets: square across flats
    # (covering the whole cap head) with tapered conical corners. The height keeps the top under
    # the hub's underside envelope, so the collars need no cut-back near the hub.
    "collar_height": 1.35,
    "collar_width": 4.6,
    "collar_base_diameter": 6.0,
    "collar_top_diameter": 5.0,
    "collar_clearance": 0.2,  # radial, socket to collar
    "collar_top_gap": 0.1,  # socket ceiling above the collar; the seam bears
    "floor_thickness": 3.4,
    "floor_vent_count": 5,
    "floor_vent_width": 2.5,
    "floor_vent_margin_x": 15.0,
    "floor_vent_margin_y": 12.0,
    # M2.5 socket head cap screws (ISO 4762, maximum head) in Ø4.7 bores; lengths under the head.
    "cap_head_diameter": 4.5,
    "cap_head_height": 2.5,
    "cap_bore_diameter": 4.7,
    "cap_head_inset": 0.2,
    "riser_cap_screw_length": 10.0,
    "floor_cap_screw_length": 8.0,  # into the +X bosses and rear pads
    "riser_clearance_diameter": 2.9,
    "floor_pilot_diameter": 2.05,  # M2.5 thread formed in the print
    "min_thread_engagement": 3.0,
    # +X wall bosses.
    "boss_axis_inset": 3.3,  # from the +X outer face; balances floor edge and boss skin
    "boss_y_inset": 10.0,
    "boss_width": 7.0,
    "boss_cap": 1.0,
}

# Rear (-X) floor-screw pads: integrated wall thickening, positions from the outline's -X/-Y corner.
REAR_AXIS_X = -0.1  # behind the original rear face
REAR_Y = (11.0, 52.0)  # clear of the -X LED guide (Y 44.5) and the corner arcs
REAR_PAD_DEPTH = 3.5
REAR_PAD_HALF_WIDTH = 4.0  # at the original rear face
REAR_PAD_CHAMFER = 2.0

BRASS = (0.78, 0.60, 0.25, 1.0)
STEEL = (0.20, 0.20, 0.22, 1.0)
ENVELOPE_COLORS: dict[str, tuple[float, float, float, float]] = {
    "pi5-pcb": (0.10, 0.45, 0.20, 1.0),
    **hub.COLORS,
    "mega4-risers": BRASS,
    "mega4-hub-screws": STEEL,
    "floor-screws": STEEL,
    "usb3-extension-female": (0.10, 0.25, 0.65, 0.6),
}


def _box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> cq.Solid:
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def _cyl(cx: float, cy: float, z0: float, z1: float, d: float) -> cq.Solid:
    return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(cx, cy, z0))


def _hex(cx: float, cy: float, z0: float, z1: float, across_flats: float) -> cq.Solid:
    r = across_flats / math.sqrt(3)
    pts = [cq.Vector(cx + r * math.cos(math.radians(60 * i)), cy + r * math.sin(math.radians(60 * i)), z0)
           for i in range(6)]
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True)),
                                  cq.Vector(0, 0, z1 - z0))


def _prism(wire: cq.Wire, z0: float, z1: float) -> cq.Solid:
    wire = wire.moved(cq.Location(cq.Vector(0, 0, z0 - wire.Center().z)))
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire), cq.Vector(0, 0, z1 - z0))


def _rounded_rect(x0: float, y0: float, x1: float, y1: float, r: float, z0: float, z1: float) -> cq.Shape:
    return (cq.Workplane("XY", origin=((x0 + x1) / 2, (y0 + y1) / 2, z0))
            .rect(x1 - x0, y1 - y0).extrude(z1 - z0).edges("|Z").fillet(r).val())


def _wall_profile(axis: str, plane: float, depth: float, pts: list[tuple[float, float]]) -> cq.Solid:
    """Extrude a (u, z) profile through a wall: u runs along X for 'y' walls and along Y for 'x' walls."""
    if axis == "y":
        vecs = [cq.Vector(u, plane, z) for u, z in pts]
        direction = cq.Vector(0, depth, 0)
    else:
        vecs = [cq.Vector(plane, u, z) for u, z in pts]
        direction = cq.Vector(depth, 0, 0)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(vecs, close=True)), direction)


def _y_wall_rounded(y0: float, depth: float, uc: float, zc: float, w: float, h: float, r: float) -> cq.Shape:
    """Rounded rectangle in the XZ plane, extruded from y0 toward +Y by depth."""
    return (cq.Workplane("XZ", origin=(uc, y0 + depth, zc)).rect(w, h).extrude(depth)
            .edges("|Y").fillet(r).val())


def _tidy(shape: cq.Shape) -> cq.Shape:
    """Merge coplanar faces when that keeps the B-Rep valid (it does not on the imported base)."""
    cleaned = shape.clean()
    return cleaned if cleaned.isValid() else shape


def _single_solid(shape: cq.Shape, name: str) -> cq.Solid:
    solids = shape.Solids()
    if len(solids) != 1 or not shape.isValid():
        raise ValueError(f"{name}: expected one valid solid, got {len(solids)}")
    return solids[0]


def merged_params(params: dict | None) -> dict:
    params = dict(params or {})
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"Unknown [mega4] parameters: {sorted(unknown)}")
    p = DEFAULTS | params
    count = p["floor_vent_count"]
    if not (isinstance(count, int) and not isinstance(count, bool) and count >= 0):
        raise ValueError("floor_vent_count must be a non-negative integer")
    for key in ("wall", "riser_length", "post_height", "floor_thickness", "floor_vent_width",
                "cap_head_height", "cap_head_inset",
                "riser_cap_screw_length", "floor_cap_screw_length", "cap_head_diameter", "cap_bore_diameter",
                "collar_height", "collar_top_diameter", "collar_width", "post_base_diameter",
                "ext_width", "ext_height", "floor_web"):
        if not (isinstance(p[key], (int, float)) and math.isfinite(p[key]) and p[key] > 0):
            raise ValueError(f"{key} must be finite and positive")
    return p


def base_outline(base: cq.Shape, z: float) -> cq.Wire:
    """Return the outer wire of the base cross-section at height z."""
    bb = base.BoundingBox()
    slab = base.intersect(_box(bb.xmin - 1, bb.ymin - 1, z, bb.xmax + 1, bb.ymax + 1, z + 0.01))
    faces = [f for f in slab.Faces() if f.normalAt().z < -0.99 and abs(f.Center().z - z) < 1e-6]
    if not faces:
        raise ValueError(f"P33 base has no cross-section at Z {z}")
    return max(faces, key=lambda f: f.Area()).outerWire()


def layout(base: cq.Shape, params: dict | None = None) -> dict:
    """Derive the frames, Z stack and fastener axes from the base and parameters."""
    p = merged_params(params)
    outline = base_outline(base.copy(), p["outline_z"])
    ob = outline.BoundingBox()
    x0, y0 = ob.xmin + p["board_offset_x"], ob.ymin + p["board_offset_y"]
    hub_top = p["pi_bottom_z"] - p["riser_length"]
    hub_bottom = hub_top - p["pcb_thickness"]
    floor_top = hub_bottom - p["post_height"]
    floor_bottom = floor_top - p["floor_thickness"]
    if p["post_height"] < p["underside_height"] + 0.5:
        raise ValueError("Floor posts leave no clearance under the hub pins")
    if hub_top + p["component_height"] > p["pi_bottom_z"] - 0.5:
        raise ValueError("Hub components reach the Pi board")
    # Cap heads bear on the bore ceiling.
    bearing = floor_bottom + p["cap_head_inset"] + p["cap_head_height"]
    if not (p["cap_head_diameter"] < p["cap_bore_diameter"] and floor_bottom < bearing < floor_top):
        raise ValueError("Cap bore and floor thickness are inconsistent")
    riser_tip = bearing + p["riser_cap_screw_length"]
    boss_tip = bearing + p["floor_cap_screw_length"]
    if not p["min_thread_engagement"] <= riser_tip - hub_top <= p["riser_female_depth"]:
        raise ValueError(f"The board screw engages {riser_tip - hub_top:.2f} mm of the riser thread")
    # Floor screws thread into the shell above the collar sockets.
    socket_top = floor_top + p["collar_height"] + p["collar_top_gap"]
    if not (p["cap_head_diameter"] < p["collar_width"] < p["collar_top_diameter"] <= p["collar_base_diameter"]
            and p["collar_clearance"] >= 0 and p["collar_top_gap"] >= 0
            and p["post_diameter"] <= p["post_base_diameter"]):
        raise ValueError("Collar or post diameters are inconsistent")
    if boss_tip - socket_top < p["min_thread_engagement"]:
        raise ValueError(f"The floor screw engages {boss_tip - socket_top:.2f} mm of its boss")
    # Upstream passage: centred on the plug axis both ways. The flat floor, or a notch where a deep
    # housing would touch it, sets the bottom; the top mirrors it, under a shell bridge below the
    # board-port zone. The housing never reaches further above the axis than below, so the top clears it.
    clr = p["window_clearance"]
    upstream_y, upstream_z = y0 + hub.PLUG_Y, hub_top + hub.PLUG_AXIS_Z
    housing_y = upstream_y - p["ext_width"] / 2, upstream_y + p["ext_width"] / 2
    housing_z = upstream_z - p["ext_height"] / 2 - p["ext_drop"], upstream_z + p["ext_height"] / 2
    opening_half = p["opening_upstream_width"] / 2
    if p["ext_width"] / 2 > opening_half:
        opening_half = p["ext_width"] / 2 + clr
    notch = housing_z[0] - clr if housing_z[0] < floor_top else floor_top
    upstream_top = 2 * upstream_z - notch
    if upstream_top + p["upstream_web"] > MEGA4_SD_Z1:
        raise ValueError(f"The upstream window top Z {upstream_top:.2f} leaves under {p['upstream_web']} mm of web")
    if socket_top - p["collar_top_gap"] > hub_bottom - p["underside_height"]:
        raise ValueError("The floor-screw collars reach the hub underside envelope")
    if p["ext_drop"] < 0 or notch < floor_bottom + p["floor_web"]:
        raise ValueError(f"The upstream housing reaches Z {notch:.2f}, through the floor web")
    bosses = [(ob.xmax - p["boss_axis_inset"], y) for y in (ob.ymin + p["boss_y_inset"], ob.ymax - p["boss_y_inset"])]
    rear = [(ob.xmin + REAR_AXIS_X, ob.ymin + y) for y in REAR_Y]
    holes = [(x0 + p["hole_inset"] + i * p["hole_pitch_x"], y0 + p["hole_inset"] + j * p["hole_pitch_y"])
             for i in (0, 1) for j in (0, 1)]
    return {
        "p": p, "outline": outline, "bounds": ob,
        "x0": x0, "y0": y0, "x1": x0 + p["pcb_length"], "y1": y0 + p["pcb_width"],
        "housing_x": x0 + hub.RECESS_X + p["ext_gap"],
        "pocket_floor": y0 - p["opening_c_face"] - p["plug_c_overmold_gap"],
        "hub_top": hub_top, "hub_bottom": hub_bottom,
        "floor_top": floor_top, "floor_bottom": floor_bottom, "bearing": bearing,
        "riser_tip": riser_tip, "boss_tip": boss_tip, "socket_top": socket_top,
        "upstream_z": upstream_z, "upstream_top": upstream_top, "upstream_bottom": notch,
        "upstream_y": (upstream_y - opening_half, upstream_y + opening_half),
        "housing_y": housing_y, "housing_z": housing_z,
        "bosses": bosses, "rear": rear, "holes": holes,
    }


def _board(L: dict, z0: float, z1: float, holes: list[tuple[float, float]] = ()) -> cq.Shape:
    p = L["p"]
    pcb = _rounded_rect(L["x0"], L["y0"], L["x1"], L["y1"], p["pcb_corner_radius"], z0, z1)
    if holes:
        pcb = pcb.cut(*[_cyl(x, y, z0 - 1, z1 + 1, p["hole_diameter"]) for x, y in holes])
    return pcb


def _screw(L: dict, x: float, y: float, tip: float, d: float, drop: float = 0.0, *,
           thread_core: float | None = None) -> cq.Shape:
    """Socket head cap screw at its maximum head size, bearing on its bore ceiling."""
    p, bearing = L["p"], L["bearing"]
    shank = _cyl(x, y, bearing - drop, tip, d if thread_core is None else thread_core)
    head = _cyl(x, y, bearing - p["cap_head_height"] - drop, bearing, p["cap_head_diameter"])
    return shank.fuse(head)


def hub_envelopes(L: dict, drop: float = 0.0) -> dict[str, cq.Shape]:
    """The hub, its clearance envelopes, risers and riser screws, as fitted to the floor.

    With `drop`, each connector becomes its bounding prism extended downward and the small parts are
    left to the component envelope, which gives the vertical insertion sweep.
    """
    p = L["p"]
    top, bottom = L["hub_top"], L["hub_bottom"]
    place = cq.Location(cq.Vector(L["x0"], L["y0"], top))
    out = {name: shape.moved(place) for name, shape in hub.build_hub().items()}
    if drop:
        boxes = {name: shape.BoundingBox() for name, shape in out.items()
                 if name.startswith("mega4-usb-") or name == "mega4-upstream-plug"}
        out = {name: _box(b.xmin, b.ymin, b.zmin - drop, b.xmax, b.ymax, b.zmax)
               for name, b in boxes.items() if not name.endswith(("-core", "-cores"))}
        out["mega4-pcb"] = _board(L, bottom - drop, top)
    keepouts = [_cyl(x, y, bottom - p["underside_height"] - drop - 1, bottom, p["hole_keepout_diameter"])
                for x, y in L["holes"]]
    out["clearance-mega4-components"] = _board(L, top - drop, top + p["component_height"])
    out["clearance-mega4-underside"] = _board(L, bottom - p["underside_height"] - drop, bottom).cut(*keepouts)
    stud_top = p["pi_bottom_z"] + p["riser_stud_length"]
    out["mega4-risers"] = cq.Compound.makeCompound([
        _hex(x, y, top - drop, p["pi_bottom_z"], p["riser_across_flats"]).fuse(
            _cyl(x, y, p["pi_bottom_z"], stud_top, 2.5)) for x, y in L["holes"]])
    out["mega4-hub-screws"] = cq.Compound.makeCompound([
        _screw(L, x, y, L["riser_tip"], 2.5, drop)
        for x, y in L["holes"]])
    return out


def _openings(L: dict) -> tuple[list[cq.Shape], list[cq.Shape], list[cq.Shape]]:
    """Wall cutters, floor lips that fill each bottom-open slot below its opening, and floor cuts.

    Each slot is a bottom-open prism through the wall, so the hub's fixed connectors pass during
    insertion. The lip rises with the floor and closes the slot below the visible opening.
    """
    p, ob, top = L["p"], L["bounds"], L["hub_top"]
    clr, lip_c, wall = p["window_clearance"], p["lip_clearance"], p["wall"]
    z_bot = L["floor_top"]
    cutters, lips, notches = [], [], []
    depth = wall + 2
    half = max(p["plug_a_width"], hub.USB_A_WIDTH) / 2 + clr
    zc = top + hub.USB_A_HEIGHT / 2
    z_lo = min(zc - p["plug_a_height"] / 2, top) - clr
    z_hi = max(zc + p["plug_a_height"] / 2, top + hub.USB_A_HEIGHT) + clr
    slots = [("y", ob.ymax - wall - 1, depth, L["x0"] + x - half, L["x0"] + x + half, z_lo, z_hi)
             for x in p["opening_a_x"]]
    # One rectangle centred on the case serves USB-A 4 and the Pi card: a symmetric superset of the
    # plug window and the card mouth, up to the card ceiling. The cut stops just past the wall,
    # under the card ceiling's inner features.
    uc, yc = (ob.ymin + ob.ymax) / 2, L["y0"] + p["opening_a4_y"]
    rear = max(uc - (yc - half), yc + half - uc, SD_MOUTH_HALF)
    slots.append(("x", ob.xmin - 1, wall + 1.05, uc - rear, uc + rear, z_lo, max(z_hi, MEGA4_SD_Z1)))
    slots.append(("x", ob.xmax - wall - 1, depth, *L["upstream_y"], L["upstream_bottom"], L["upstream_top"]))
    for axis, plane, cut_depth, u0, u1, z0, z1 in slots:
        cutters.append(_wall_profile(axis, plane, cut_depth, [(u0, z_bot - 1), (u1, z_bot - 1), (u1, z1), (u0, z1)]))
        if z0 < z_bot:
            # A deeper custom housing sinks into a floor notch along its X mating sweep.
            notches.append(_box(L["housing_x"] - clr, u0, z0, ob.xmax + 1, u1, z_bot + 1))
        elif z0 - z_bot > 0.3:
            lips.append(_wall_profile(axis, plane + 1, wall, [
                (u0 + lip_c, z_bot - 0.1), (u1 - lip_c, z_bot - 0.1), (u1 - lip_c, z0), (u0 + lip_c, z0)]))

    # USB-C: a rounded throat (upper half in the shell, lower half in the lip) behind a recessed
    # pocket sized for a compact overmold, imitating the Pi side-port surround.
    uc, zc = L["x0"] + p["opening_c_x"], top + hub.USB_C_HEIGHT / 2
    tw = hub.USB_C_WIDTH + 2 * p["usb_c_throat_clearance"]
    th = hub.USB_C_HEIGHT + 2 * p["usb_c_throat_clearance"]
    throat = _y_wall_rounded(ob.ymin - 1, depth, uc, zc, tw, th, p["usb_c_throat_radius"])
    slot = _wall_profile("y", ob.ymin - 1, depth, [(uc - tw / 2, z_bot - 1), (uc + tw / 2, z_bot - 1),
                                                   (uc + tw / 2, zc), (uc - tw / 2, zc)])
    pocket = _y_wall_rounded(ob.ymin - 1, L["pocket_floor"] - ob.ymin + 1, uc, zc, p["plug_c_width"] + 2 * clr,
                             p["plug_c_height"] + 2 * clr, p["pocket_corner_radius"])
    cutters += [throat, slot, pocket]
    lw = tw / 2 - lip_c
    lip = _wall_profile("y", ob.ymin, wall, [(uc - lw, z_bot - 0.1), (uc + lw, z_bot - 0.1),
                                             (uc + lw, zc), (uc - lw, zc)])
    lips.append(lip.cut(throat, pocket))
    return cutters, lips, notches


def _cone(x: float, y: float, z0: float, z1: float, d0: float, d1: float) -> cq.Solid:
    return cq.Solid.makeCone(d0 / 2, d1 / 2, z1 - z0, cq.Vector(x, y, z0))


def _collar(L: dict, x: float, y: float, grow: float = 0.0, z0: float | None = None,
            z1: float | None = None) -> cq.Solid:
    """The collar over a floor-screw head, grown laterally by `grow`, between z0 and z1."""
    p, ftop = L["p"], L["floor_top"]
    z0 = ftop if z0 is None else z0
    z1 = ftop + p["collar_height"] if z1 is None else z1
    taper = (p["collar_base_diameter"] - p["collar_top_diameter"]) / p["collar_height"]

    def d(z):
        return p["collar_base_diameter"] + 2 * grow - taper * (z - ftop)
    half = p["collar_width"] / 2 + grow
    return _cone(x, y, z0, z1, d(z0), d(z1)).intersect(_box(x - half, y - half, z0 - 1, x + half, y + half, z1 + 1))


def _rear_pad(L: dict, y: float, z0: float, z1: float, taper: bool) -> cq.Shape:
    """Rear-wall thickening around a floor-screw axis, with 45 degree chamfered corners.

    With `taper`, the top slopes back to the original face at 45 degrees, so it prints without support.
    """
    ob = L["bounds"]
    xi, xo = ob.xmin + 1.0, ob.xmin - REAR_PAD_DEPTH
    h, c = REAR_PAD_HALF_WIDTH, REAR_PAD_CHAMFER
    pts = [(xi, y - h), (xo + c, y - h), (xo, y - h + c), (xo, y + h - c), (xo + c, y + h), (xi, y + h)]
    pad = _prism(cq.Wire.makePolygon([cq.Vector(x, v, z0) for x, v in pts], close=True), z0, z1)
    if not taper:
        return pad
    flat = z1 - REAR_PAD_DEPTH
    profile = _wall_profile("y", y - h - 1, 2 * h + 2, [(xi, z0 - 1), (xo - 1, z0 - 1), (xo - 1, flat - 1),
                                                         (ob.xmin, z1), (xi, z1)])
    return pad.intersect(profile)


def build_mega4(base: cq.Shape, params: dict | None = None) -> tuple[dict[str, cq.Shape], dict[str, cq.Shape]]:
    """Build the shared-chamber pieces (shell, service floor) and hardware/clearance envelopes."""
    base = base.copy()  # OCCT Booleans can alter tolerances on shared TShapes of the caller's base.
    L = layout(base, params)
    p, ob = L["p"], L["bounds"]
    outer = L["outline"]
    # The 4 µm arc rounds onto a line when exported as triangles. Use
    # its chord in both parts at the floor seam.
    seam_outline = cq.Wire.assembleEdges([
        cq.Edge.makeLine(edge.startPoint(), edge.endPoint())
        if edge.geomType() == "CIRCLE" and edge.Length() < 0.01 else edge
        for edge in outer.Edges()
    ])
    inner = outer.offset2D(-p["wall"])[0]
    ftop, fbot = L["floor_top"], L["floor_bottom"]
    pi_bottom = p["pi_bottom_z"]
    cutters, lips, notches = _openings(L)
    screw_axes = L["bosses"] + L["rear"]

    # Shell: drop the original floor and Pi bosses and extend the perimeter walls down to the floor.
    cavity = _prism(inner, ftop - 1, pi_bottom)
    walls = _prism(seam_outline, ftop, p["outline_z"]).cut(_prism(inner, ftop - 1, p["outline_z"] + 1))
    hw = p["boss_width"] / 2
    bosses = [_box(L["x1"] + p["pcb_clearance"], y - hw, ftop, ob.xmax - p["wall"] + 0.5, y + hw,
                   L["boss_tip"] + p["boss_cap"]) for _, y in L["bosses"]]
    pad_top = L["boss_tip"] + p["boss_cap"] + REAR_PAD_DEPTH
    pads = [_rear_pad(L, y, ftop, pad_top, taper=True) for _, y in L["rear"]]
    # Inside the rear wall, a block reaching to the hub's insertion clearance encloses each socket.
    supports = [_box(ob.xmin + 1.0, y - REAR_PAD_HALF_WIDTH, ftop, L["x0"] - p["pcb_clearance"],
                     y + REAR_PAD_HALF_WIDTH, L["socket_top"] + 1.0) for _, y in L["rear"]]
    shell = base.cut(cavity).fuse(walls, *bosses, *pads, *supports)
    pilots = [_cyl(x, y, ftop - 1, L["boss_tip"] + 0.5, p["floor_pilot_diameter"]) for x, y in screw_axes]
    sockets = [_collar(L, x, y, p["collar_clearance"], ftop - 1, L["socket_top"]) for x, y in screw_axes]
    shell = _single_solid(_tidy(shell.cut(*cutters, *sockets, *pilots)), "p33-mega4-base")

    # Service floor: riser posts, sunk screw seats, connector lips and intake vents.
    # Posts taper from a wider base to their full diameter just below the hub underside envelope.
    taper_top = L["hub_bottom"] - p["underside_height"] - 0.1
    posts = [_cone(x, y, ftop - 0.1, taper_top, p["post_base_diameter"], p["post_diameter"]).fuse(
        _cyl(x, y, taper_top - 0.1, L["hub_bottom"], p["post_diameter"])) for x, y in L["holes"]]
    collars = [_collar(L, x, y, 0.0, ftop - 0.1) for x, y in screw_axes]
    floor = _prism(seam_outline, fbot, ftop).fuse(
        *[_rear_pad(L, y, fbot, ftop, taper=False) for _, y in L["rear"]], *posts, *collars, *lips)
    cuts = list(notches)
    # Board and floor screws share one straight cap-head bore.
    for x, y in L["holes"] + L["bosses"] + L["rear"]:
        cuts += [_cyl(x, y, fbot - 1, L["hub_bottom"] + 1, p["riser_clearance_diameter"]),
                 _cyl(x, y, fbot - 1, L["bearing"], p["cap_bore_diameter"])]
    n, w = p["floor_vent_count"], p["floor_vent_width"]
    ya, yb = L["y0"] + p["floor_vent_margin_y"], L["y1"] - p["floor_vent_margin_y"]
    for i in range(n):
        yc = ya + (yb - ya) * (i + 0.5) / n
        cuts.append(_box(L["x0"] + p["floor_vent_margin_x"], yc - w / 2, fbot - 1,
                         L["x1"] - p["floor_vent_margin_x"], yc + w / 2, ftop + 1))
    floor = _single_solid(_tidy(floor.cut(*cuts)), "mega4-floor")

    pi_top = pi_bottom + p["pi_thickness"]
    env = {"pi5-pcb": _board(L, pi_bottom, pi_top, L["holes"])} | hub_envelopes(L)
    # Floor-screw shanks are shown at the pilot (thread core) diameter: they form threads in the shell.
    env["floor-screws"] = cq.Compound.makeCompound([
        _screw(L, x, y, L["boss_tip"], 2.5, thread_core=p["floor_pilot_diameter"])
        for x, y in L["bosses"] + L["rear"]])
    # The estimated female housing at full seating. The PCB's recess is wider than the housing, so its
    # face stops at the recess, not at the outer PCB edge. Its body runs out through the wall, so it
    # is also the X mating sweep.
    (hy0, hy1), (hz0, hz1), face = L["housing_y"], L["housing_z"], L["housing_x"]
    env["usb3-extension-female"] = _box(face, hy0, hz0, face + p["ext_length"], hy1, hz1)
    # Compact mating plug shoulders run from each receptacle face outward.
    reach, g = p["plug_length"], 0.05
    w, h, zc = p["plug_a_width"], p["plug_a_height"], L["hub_top"] + hub.USB_A_HEIGHT / 2
    face = L["y1"] + hub.USB_A_FACE + hub.USB_A_LIP + g
    for i, x in enumerate(hub.USB_A_X, 1):
        xc = L["x0"] + x
        env[f"clearance-plug-usb-a-{i}"] = _box(xc - w / 2, face, zc - h / 2, xc + w / 2, face + reach, zc + h / 2)
    yc, face = L["y0"] + hub.USB_A4_Y, L["x0"] - hub.USB_A4_FACE - hub.USB_A_LIP - g
    env["clearance-plug-usb-a-4"] = _box(face - reach, yc - w / 2, zc - h / 2, face, yc + w / 2, zc + h / 2)
    # The USB-C plug's metal shell passes the throat to the receptacle; the pocket floor stops its overmold.
    xc, zc = L["x0"] + hub.USB_C_X, L["hub_top"] + hub.USB_C_HEIGHT / 2
    face, stop = L["y0"] - hub.USB_C_FACE, L["pocket_floor"]
    sw, sh = p["plug_c_shell_width"] / 2, p["plug_c_shell_height"] / 2
    ow, oh = p["plug_c_width"] / 2, p["plug_c_height"] / 2
    shell_part = _box(xc - sw, face - reach, zc - sh, xc + sw, face - g, zc + sh)
    overmold = _box(xc - ow, face - reach, zc - oh, xc + ow, stop - g, zc + oh)
    env["clearance-plug-usb-c"] = shell_part.fuse(overmold)
    return {"p33-mega4-base": shell, "mega4-floor": floor}, env
