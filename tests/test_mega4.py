"""Mega4 shared-chamber variant: board stack, fit, insertion, hardware and printability."""
from collections import Counter
from decimal import Decimal
from itertools import combinations
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile
from pathlib import Path
import tomllib
import unittest

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

from cad.export import print_orientation, tessellate_closed, write_3mf
from cad.mega4 import ENVELOPE_COLORS, base_outline, build_mega4, hub_envelopes, layout
from cad.p33 import build_p33

ROOT = Path(__file__).resolve().parents[1]
EPS = 0.01  # mm³; touching faces give zero volume.
SEAT_TOLERANCE = 0.02  # mm; bound seating depth for the modeled heads.


def overlap(a: cq.Shape, b: cq.Shape) -> float:
    return a.intersect(b).Volume()


def hole_axes(shape: cq.Shape, max_diameter: float, z_range: tuple[float, float],
              min_diameter: float = 0.0) -> list[tuple[float, float]]:
    """Distinct XY axes of vertical cylindrical faces of `shape` with a diameter in range, within a Z range."""
    axes = []
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
        bb = face.BoundingBox()
        diameter = 2 * cylinder.Radius()
        if (abs(cylinder.Axis().Direction().Z()) > 0.999 and min_diameter - 0.01 < diameter < max_diameter + 0.01
                and z_range[0] - 1e-6 <= bb.zmin and bb.zmax <= z_range[1] + 1e-6):
            centre = (round(cylinder.Location().X(), 2), round(cylinder.Location().Y(), 2))
            if all(abs(centre[0] - a[0]) + abs(centre[1] - a[1]) > 0.1 for a in axes):
                axes.append(centre)
    return sorted(axes)


class Mega4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        params = tomllib.loads((ROOT / "params.toml").read_text())
        cls.p33_params = params["p33"]
        cls.base = build_p33(cls.p33_params)["p33-base"]
        cls.mega4_params = dict(params.get("mega4", {}))
        cls.mega4_params.pop("led_windows", None)  # an exporter option, not a geometry parameter
        cls.parts, cls.env = build_mega4(cls.base, cls.mega4_params)
        cls.layout = layout(cls.base, cls.mega4_params)
        cls.shell = cls.parts["p33-mega4-base"]
        cls.floor = cls.parts["mega4-floor"]

    def test_pieces_are_single_valid_solids_that_do_not_overlap(self):
        self.assertEqual(set(self.parts), {"p33-mega4-base", "mega4-floor"})
        for name, shape in self.parts.items():
            self.assertEqual(len(shape.Solids()), 1, name)
            self.assertTrue(shape.isValid(), name)
        for (name_a, a), (name_b, b) in combinations(self.parts.items(), 2):
            self.assertLess(overlap(a, b), EPS, f"{name_a} / {name_b}")

    def test_upper_shell_matches_the_standalone_case_and_input_stays_valid(self):
        # The lids and the Pi port mouth rely on the upper shell staying unchanged above the rear card
        # opening's Z 9.2 ceiling. Thin slabs are compared because OCCT fails on thick boxes coplanar
        # with the old boss tops.
        reference = build_p33(self.p33_params)["p33-base"]
        bb = reference.BoundingBox()
        for z in (9.25, 10.5, 13.0, 17.0, 21.0, 26.0, 31.0, 36.0, 41.0, 46.0):
            slab = cq.Solid.makeBox(bb.xlen + 20, bb.ylen + 2, 0.5, cq.Vector(bb.xmin - 10, bb.ymin - 1, z))
            before, after = reference.intersect(slab).Volume(), self.shell.intersect(slab).Volume()
            self.assertGreater(before, 1.0, z)
            self.assertAlmostEqual(after, before, delta=EPS, msg=f"Z {z}")
        self.assertTrue(self.base.isValid(), "build_mega4 must not damage the caller's base")

    def test_boards_share_axes_with_the_original_pi_mounting_holes(self):
        # The standalone base's Ø2.7 Pi screw holes are the independent reference.
        pi_holes = hole_axes(build_p33(self.p33_params)["p33-base"], 2.8, (2.0, 9.0), min_diameter=2.6)
        self.assertEqual(len(pi_holes), 4)
        hub_holes = hole_axes(self.env["mega4-pcb"], 3.0, (-5, 0))
        pi_board_holes = hole_axes(self.env["pi5-pcb"], 3.0, (8, 11))
        risers = sorted((round(s.Center().x, 2), round(s.Center().y, 2)) for s in self.env["mega4-risers"].Solids())
        floor_holes = hole_axes(self.floor, 3.0, (-10, 0))

        def near_pi(axes):  # Select axes near the original Pi mounting holes.
            return [a for a in axes if any(abs(a[0] - h[0]) + abs(a[1] - h[1]) < 0.5 for h in pi_holes)]

        hub_holes, floor_holes = near_pi(hub_holes), near_pi(floor_holes)
        for axes in (hub_holes, pi_board_holes, risers, floor_holes):
            self.assertEqual(len(axes), 4)
            for (x, y), (px, py) in zip(axes, pi_holes):
                self.assertAlmostEqual(x, px, delta=0.05)
                self.assertAlmostEqual(y, py, delta=0.05)

    def test_risers_set_a_ten_millimetre_board_gap_in_one_open_chamber(self):
        pi, hub, risers = (self.env[n].BoundingBox() for n in ("pi5-pcb", "mega4-pcb", "mega4-risers"))
        # Vendor brass risers have a 10 mm body: Pi bottom on the riser tops, hub top on the riser bottoms.
        self.assertAlmostEqual(pi.zmin - hub.zmax, 10.0, places=3)
        self.assertAlmostEqual(pi.zmin, 8.5, places=3)
        self.assertAlmostEqual(risers.zmin, hub.zmax, places=3)
        # No divider, shelf or boss over the board: the gap is clear of printed material.
        gap = cq.Solid.makeBox(hub.xlen - 4, hub.ylen - 4, 9.8, cq.Vector(hub.xmin + 2, hub.ymin + 2, hub.zmax + 0.1))
        for name, part in self.parts.items():
            self.assertLess(overlap(gap, part), EPS, name)

    def test_installed_hardware_boards_and_plugs_clear_printed_pieces(self):
        # Includes mating plug overmolds that reach each receptacle face and the extension housing.
        for env_name, env in self.env.items():
            for part_name, part in self.parts.items():
                self.assertLess(overlap(env, part), EPS, f"{env_name} vs {part_name}")

    def test_hub_stack_rises_into_the_shell_and_pi_drops_in_from_the_top(self):
        swept = hub_envelopes(self.layout, drop=abs(self.layout["floor_bottom"]) + 10)
        for name, env in swept.items():
            self.assertLess(overlap(env, self.shell), EPS, name)
        pi = self.env["pi5-pcb"].BoundingBox()
        drop_path = cq.Solid.makeBox(pi.xlen - 6, pi.ylen, self.shell.BoundingBox().zmax + 1 - pi.zmin,
                                     cq.Vector(pi.xmin + 3, pi.ymin, pi.zmin))
        self.assertLess(overlap(drop_path, self.shell), EPS)

    def test_floor_stays_inside_the_case_outline(self):
        # No external ears: the floor shares the 94 x 63 shell footprint.
        shell, floor = self.shell.BoundingBox(), self.floor.BoundingBox()
        for a, b in ((floor.xmin, shell.xmin), (floor.ymin, shell.ymin)):
            self.assertGreaterEqual(a, b - 1e-6)
        for a, b in ((floor.xmax, shell.xmax), (floor.ymax, shell.ymax)):
            self.assertLessEqual(a, b + 1e-6)

    def test_four_floor_screws_hold_both_ends(self):
        # User requests: rear bolts as well as +X ones (2026-12-19); four floor screws, no spare-hole
        # screw (2026-12-20). The rear face of the P33 outline is X 0.
        screws = [s.BoundingBox() for s in self.env["floor-screws"].Solids()]
        self.assertEqual(len(screws), 4)
        rear = sorted(b.center.y for b in screws if b.center.x < 1.0)
        self.assertEqual(len(rear), 2)
        self.assertLess(rear[0], 20.0)
        self.assertGreater(rear[1], 43.0)

    def test_floor_screw_seats_and_threads_keep_a_wall_around_them(self):
        # A seat or pilot that breaks out of the floor or shell edge leaves the joint without bearing.
        bed = self.floor.BoundingBox().zmin
        for screw in self.env["floor-screws"].Solids():
            sb = screw.BoundingBox()
            with self.subTest(f"{sb.center.x:.1f},{sb.center.y:.1f}"):
                seat = cq.Vector(sb.center.x, sb.center.y, bed)
                ring = cq.Solid.makeCylinder(3.2, 1.0, seat).cut(cq.Solid.makeCylinder(2.4, 1.0, seat))
                self.assertGreater(overlap(ring, self.floor), 0.95 * ring.Volume())
                thread = cq.Vector(sb.center.x, sb.center.y, sb.zmax - 3.0)
                ring = cq.Solid.makeCylinder(1.85, 3.0, thread).cut(cq.Solid.makeCylinder(1.25, 3.0, thread))
                self.assertGreater(overlap(ring, self.shell), 0.95 * ring.Volume())

    def test_floor_meets_the_shell_flush(self):
        # The floor edge continues the shell's outer wall, including any wall thickening.
        z = self.layout["floor_top"] + 0.1
        outline = base_outline(self.floor, z - 1.6)
        footprint = cq.Solid.extrudeLinear(cq.Face.makeFromWires(outline.moved(cq.Location(cq.Vector(0, 0, 1.6)))),
                                           cq.Vector(0, 0, 0.5))
        slab = cq.Solid.makeBox(200, 200, 0.5, cq.Vector(-50, -50, z))
        self.assertLess(self.shell.intersect(slab).cut(footprint).Volume(), EPS, "shell overhangs the floor")
        # A 1 mm band inside the floor edge is wall or lip; only the 0.2 mm lip side gaps (about
        # 0.1 mm³ each), the collar-socket clearances (about 0.4 mm³ each) and the upstream housing
        # passage (no lip) stay open.
        inner = outline.offset2D(-1.0)[0].moved(cq.Location(cq.Vector(0, 0, 1.6)))
        band = footprint.cut(cq.Solid.extrudeLinear(cq.Face.makeFromWires(inner), cq.Vector(0, 0, 0.5)))
        (y0, y1), x = self.layout["upstream_y"], self.env["usb3-extension-female"].BoundingBox().xmin
        passage = cq.Solid.makeBox(20, y1 - y0, 30, cq.Vector(x, y0, z - 10))
        self.assertLess(band.cut(self.shell).cut(self.floor).cut(passage).Volume(), 3.0,
                        "floor sticks out past the shell")

    def test_measured_heads_reach_the_shoulder_of_every_straight_bore(self):
        # User request (2026-12-23): no widened entry. Their M2.5 heads measure Ø4.6 (flat-bottom
        # hex socket) and Ø4.4 (tapered), so the Ø4.6 probe covers both diameters.
        bed, bearing = self.floor.BoundingBox().zmin, self.layout["bearing"]
        screws = [s for name in ("mega4-hub-screws", "floor-screws") for s in self.env[name].Solids()]
        self.assertEqual(len(screws), 8)
        for screw in screws:
            sb = screw.BoundingBox()
            with self.subTest(f"{sb.center.x:.1f},{sb.center.y:.1f}"):
                self.assertGreater(sb.zmin, bed + 0.1, "cap head must be recessed")
                mouth = cq.Vector(sb.center.x, sb.center.y, bed)
                head = cq.Solid.makeCylinder(2.3, bearing - bed, mouth)
                self.assertLess(overlap(head, self.floor), EPS)
                self.assertGreater(overlap(head.translate((0, 0, SEAT_TOLERANCE)), self.floor), 0.1, "no shoulder")
                rim = cq.Solid.makeCylinder(2.7, bearing - bed, mouth).cut(
                    cq.Solid.makeCylinder(2.36, bearing - bed, mouth))
                self.assertGreater(overlap(rim, self.floor), 0.999 * rim.Volume(), "entry must stay straight")

    def test_screws_engage_their_threads(self):
        # Vendor M2.5 risers: assumed 5 mm female depth; at least 3 mm of engagement.
        hub_top = self.env["mega4-pcb"].BoundingBox().zmax
        for screw in self.env["mega4-hub-screws"].Solids():
            engagement = screw.BoundingBox().zmax - hub_top
            self.assertGreaterEqual(engagement, 3.0)
            self.assertLessEqual(engagement + SEAT_TOLERANCE, self.layout["p"]["riser_female_depth"])
        # Floor screws form threads in the shell: the M2.5 thread zone (Ø2.2 to major Ø2.5) is solid
        # shell over at least the last 3 mm of each screw.
        for screw in self.env["floor-screws"].Solids():
            sb = screw.BoundingBox()
            base = cq.Vector(sb.center.x, sb.center.y, sb.zmax - 3.0)
            annulus = cq.Solid.makeCylinder(1.25, 3.0, base).cut(cq.Solid.makeCylinder(1.1, 3.0, base))
            self.assertGreater(overlap(annulus, self.shell), 0.95 * annulus.Volume(), f"{sb.center}")

    def test_usb_in_straddles_the_pcb_as_measured(self):
        # Operator measurements (2026-12-23): 2.0 mm above the PCB top, 0.6 mm below its underside,
        # plug 4.5 mm and PCB 1.56 mm thick. The model once put the whole plug on top of the PCB.
        pcb, plug = self.env["mega4-pcb"].BoundingBox(), self.env["mega4-upstream-plug"].BoundingBox()
        self.assertAlmostEqual(plug.zmax - pcb.zmax, 2.0, delta=0.2)
        # The solder tabs also reach below the board, so measure the shell beyond its edge.
        outside = cq.Solid.makeBox(20, 40, 20, cq.Vector(pcb.xmax, plug.ymin - 5, pcb.zmin - 10))
        shell = self.env["mega4-upstream-plug"].intersect(outside).BoundingBox()
        self.assertAlmostEqual(pcb.zmin - shell.zmin, 0.6, delta=0.2)
        self.assertAlmostEqual(shell.zlen, 4.5, delta=0.01)

    def test_hub_model_parts_fit_together_and_mesh_for_the_viewer(self):
        # The Case Studio builder stops on an open mesh, which touching solids in one part would cause.
        names = [name for name in self.env if name in ENVELOPE_COLORS and name.startswith("mega4-")
                 and name not in ("mega4-risers", "mega4-hub-screws")]
        for name in names:
            with self.subTest(name):
                self.assertTrue(self.env[name].isValid())
                tessellate_closed(self.env[name].copy(), name, 0.04, 0.12)  # meshing alters bounds
                if name != "mega4-pcb":
                    self.assertLess(overlap(self.env[name], self.env["mega4-pcb"]), EPS)

    def test_flat_floor_takes_a_nine_millimetre_housing_on_the_plug_axis(self):
        # docs/mega4.md gives 9.0 mm as the tallest concentric housing over the approved flat floor.
        parts, env = build_mega4(self.base, self.mega4_params | {"ext_height": 9.0})
        housing, plug = env["usb3-extension-female"], env["mega4-upstream-core"].BoundingBox()
        b = housing.BoundingBox()
        self.assertAlmostEqual(b.center.y, plug.center.y, delta=0.01)
        self.assertAlmostEqual(b.center.z, self.layout["upstream_z"], delta=0.01)
        for name, part in parts.items():
            self.assertLess(overlap(housing, part), EPS, name)
            self.assertAlmostEqual(part.Volume(), self.parts[name].Volume(), delta=EPS, msg=name)

    def test_usb_in_opening_is_centred_on_the_plug_in_both_axes(self):
        # User request (2026-12-23): equal margins left/right and above/below the plug, over a flat
        # floor 2.27 mm below its metal. A deeper housing lowers the bottom and raises the top equally.
        # Measured on the printed pieces: the window once sat 0.4 mm and 1.28 mm off the plug.
        deep = build_mega4(self.base, self.mega4_params | {"ext_drop": 1.5})[0]
        wide = build_mega4(self.base, self.mega4_params | {"ext_width": 20.0})[0]
        slab = cq.Solid.makeBox(0.5, 40, 18, cq.Vector(self.layout["bounds"].xmax - 1.5, 10.0, -9.0))
        # The metal shell where it passes the wall; the whole part also has solder tabs.
        metal = self.env["mega4-upstream-plug"].intersect(slab).BoundingBox()
        plug = metal.center
        for name, parts in (("default", self.parts), ("deep", deep), ("wide", wide)):
            with self.subTest(name):
                void = slab.cut(*parts.values())
                opening = next(b for b in (s.BoundingBox() for s in void.Solids())
                               if b.ymin < plug.y < b.ymax and b.zmin < plug.z < b.zmax)
                self.assertAlmostEqual(plug.y - opening.ymin, opening.ymax - plug.y, delta=0.01)
                self.assertAlmostEqual(plug.z - opening.zmin, opening.zmax - plug.z, delta=0.01)
                if name == "default":
                    self.assertAlmostEqual(opening.ylen, 17.5, delta=0.01)
                    self.assertAlmostEqual(metal.zmin - opening.zmin, 2.27, delta=0.01)

    def test_upstream_passage_keeps_a_shell_bridge_and_a_flat_floor(self):
        # User request (2026-12-23): no recess in the floor under the coupler. The shell keeps a solid
        # bridge above the window, below the Z 9.2 zone the board port cuts may use.
        h, ob = self.env["usb3-extension-female"].BoundingBox(), self.layout["bounds"]
        self.assertLess(h.xmin, self.env["mega4-pcb"].BoundingBox().xmax, "coupler seats in the PCB recess")
        wall_x = ob.xmax - self.layout["p"]["wall"]
        bridge = cq.Solid.makeBox(ob.xmax - wall_x - 0.1, h.ylen, 9.1 - self.layout["upstream_top"],
                                  cq.Vector(wall_x, h.ymin, self.layout["upstream_top"] + 0.1))
        self.assertGreater(overlap(bridge, self.shell), 0.999 * bridge.Volume())
        # Through the X mating sweep and the full window width, the floor is solid to its top face
        # with nothing standing on it.
        bed, top = self.floor.BoundingBox().zmin, self.layout["floor_top"]
        corner = (h.xmin - 0.5, h.ymin - 0.5)
        size = (ob.xmax - 0.1 - corner[0], h.ylen + 1.0)
        ledge = cq.Solid.makeBox(*size, top - bed, cq.Vector(*corner, bed))
        self.assertGreater(overlap(ledge, self.floor), 0.999 * ledge.Volume())
        above = cq.Solid.makeBox(*size, h.zmin - top, cq.Vector(*corner, top))
        self.assertLess(overlap(above, self.floor), EPS)

    def test_deeper_custom_housing_still_gets_a_floor_notch(self):
        # Asymmetric or bulky overmolds still need the option.
        parts, env = build_mega4(self.base, self.mega4_params | {"ext_drop": 1.5})
        housing, floor = env["usb3-extension-female"], parts["mega4-floor"]
        h = housing.BoundingBox()
        self.assertLess(h.zmin, self.layout["floor_top"])
        for name, part in parts.items():
            self.assertLess(overlap(housing, part), EPS, name)
        web = cq.Solid.makeBox(self.layout["bounds"].xmax - h.xmin - 1.0, h.ylen, 1.5,
                               cq.Vector(h.xmin, h.ymin, self.layout["floor_bottom"]))
        self.assertGreater(overlap(web, floor), 0.999 * web.Volume())

    def test_collars_cover_floor_screw_heads_and_locate_in_their_sockets(self):
        # User request (2026-12-22): replace the 0.7 mm ceiling over the floor-screw heads with at
        # least 2 mm of floor over the whole cap head (Ø2.9 clearance to Ø4.5 head).
        bearing = self.layout["bearing"]
        for screw in self.env["floor-screws"].Solids():
            sb = screw.BoundingBox()
            base = cq.Vector(sb.center.x, sb.center.y, bearing)
            ring = cq.Solid.makeCylinder(2.25, 2.0, base).cut(cq.Solid.makeCylinder(1.45, 2.0, base))
            self.assertGreater(overlap(ring, self.floor), 0.999 * ring.Volume(), f"{sb.center}")
        # The collars sit in the shell sockets: a 0.3 mm lateral slip in any direction meets the shell.
        top = self.layout["floor_top"]
        zone = cq.Compound.makeCompound([
            cq.Solid.makeCylinder(4.0, 1.2, cq.Vector(s.BoundingBox().center.x, s.BoundingBox().center.y, top + 0.05))
            for s in self.env["floor-screws"].Solids()])
        for dx, dy in ((0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
            slipped = self.floor.translate(cq.Vector(dx, dy, 0)).intersect(zone)
            self.assertGreater(overlap(slipped, self.shell), 0.01, (dx, dy))

    def test_floor_and_lips_slide_out_downward(self):
        for dz in (0.5, 2.0, 4.0, 7.0, 11.0):
            moved = self.floor.translate(cq.Vector(0, 0, -dz))
            self.assertLess(overlap(moved, self.shell), EPS, f"floor lowered {dz} mm")

    def test_printed_pieces_write_closed_non_degenerate_3mf_meshes(self):
        # The exporter rejects open or zero-area meshes (the shell once had a zero-area bottom-seam
        # triangle; the floor once failed the generator's 3MF gate). Check the written files directly.
        ns = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
        for name, part in self.parts.items():
            with self.subTest(name), TemporaryDirectory() as temp:
                path = Path(temp) / f"{name}.3mf"
                write_3mf(print_orientation(part), path, 0.04, 0.12)
                with ZipFile(path) as archive:
                    model = ElementTree.fromstring(archive.read("3D/3dmodel.model"))
                points = [tuple(int(Decimal(v.get(axis)) * 10**5) for axis in "xyz")
                          for v in model.iter(ns + "vertex")]
                edges = Counter()
                for triangle in model.iter(ns + "triangle"):
                    i, j, k = (int(triangle.get(axis)) for axis in ("v1", "v2", "v3"))
                    a, b, c = points[i], points[j], points[k]
                    ux, uy, uz = (q - p for p, q in zip(a, b))
                    vx, vy, vz = (q - p for p, q in zip(a, c))
                    self.assertNotEqual((uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx), (0, 0, 0))
                    edges.update(((i, j), (j, k), (k, i)))
                self.assertTrue(edges)
                self.assertTrue(all(count == edges[j, i] == 1 for (i, j), count in edges.items()))

    def test_floor_prints_flat_without_support(self):
        # Printed bottom-down. Downward faces sit on the bed, except the cap-bore ceilings, which
        # bridge at most 5 mm (a routine FDM bridge).
        bed = self.floor.BoundingBox().zmin
        for face in self.floor.Faces():
            if face.normalAt().z < -0.71 and abs(face.Center().z - bed) > 1e-3:
                fb = face.BoundingBox()
                self.assertLessEqual(max(fb.xlen, fb.ylen), 5.0, f"unsupported face at {face.Center()}")


if __name__ == "__main__":
    unittest.main()
