"""Exercise the files consumed by slicers and mechanical CAD."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import cadquery as cq

from cad.export import print_orientation, write_3mf, write_step
from scripts.build_studio import load_variants

NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}


class ExportTests(unittest.TestCase):
    def test_print_lid_is_one_closed_mesh_on_bed_with_roof_down(self):
        roof = cq.Solid.makeBox(10, 7, 2, cq.Vector(11, -5, 10))
        skirt = cq.Solid.makeBox(2, 7, 8, cq.Vector(11, -5, 2))
        lid = roof.fuse(skirt).clean()
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "lid.3mf"
            write_3mf(print_orientation(lid, 180), file, 0.04, 0.12)
            first = file.read_bytes()
            write_3mf(print_orientation(lid, 180), file, 0.04, 0.12)
            self.assertEqual(first, file.read_bytes())
            with ZipFile(file) as archive:
                self.assertIsNone(archive.testzip())
                model = ET.fromstring(archive.read("3D/3dmodel.model"))
        self.assertEqual(model.attrib["unit"], "millimeter")
        obj = model.find(".//m:object", NS)
        self.assertEqual(model.find("m:build/m:item", NS).attrib["objectid"], obj.attrib["id"])
        points = [tuple(float(v.attrib[k]) for k in "xyz") for v in obj.findall(".//m:vertex", NS)]
        self.assertEqual(min(z for _, _, z in points), 0)
        self.assertEqual(max(x for x, _, z in points if z == 0), 10)
        self.assertEqual(max(x for x, _, z in points if z == 10), 2)
        volume_times_six = 0.0
        for triangle in obj.findall(".//m:triangle", NS):
            a, b, c = (int(triangle.attrib[k]) for k in ("v1", "v2", "v3"))
            self.assertEqual(len({a, b, c}), 3)
            self.assertTrue(all(0 <= i < len(points) for i in (a, b, c)))
            va, vb, vc = (cq.Vector(*points[i]) for i in (a, b, c))
            volume_times_six += va.dot(vb.cross(vc))
        self.assertAlmostEqual(volume_times_six / 6, lid.Volume(), places=6)

    def test_step_round_trip_preserves_cylindrical_brep(self):
        shape = cq.Solid.makeBox(9, 8, 5).cut(cq.Solid.makeCylinder(2, 5, cq.Vector(4, 4, 0)))
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "part.step"
            write_step(shape, file)
            self.assertNotIn(tmp, file.read_text())
            solid, = cq.importers.importStep(str(file)).val().Solids()
        self.assertTrue(solid.isValid())
        self.assertAlmostEqual(solid.Volume(), shape.Volume(), places=6)
        self.assertIn("CYLINDER", {face.geomType() for face in solid.Faces()})

    def test_viewer_shows_the_bridge_on_the_hub_axis_instead_of_the_housing_envelope(self):
        # Build through STEP so a change in assembly-name handling cannot silently remove fit models.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assembly = cq.Assembly(name="fit")
            expected = {"pi4b-base": "shell", "pi4b-pcb": "pi", "mega4-pcb": "hub",
                        "pi4-usb3": "port",
                        "pi4-hdmi-shield": "port", "mega4-upstream-core": "port"}
            for i, name in enumerate([*expected, "clearance-plug-usb-a", "mega4-components"]):
                origin = cq.Vector(i * 2, 0, 0)
                shape = (cq.Face.makePlane(1, 1, origin) if name == "pi4-hdmi-shield"
                         else cq.Solid.makeBox(1, 1, 1, origin))
                assembly.add(shape, name=name, color=cq.Color(0.2, 0.4, 0.8))
            assembly.add(cq.Solid.makeBox(12, 12, 4.5, cq.Vector(78, 20, -4)),
                         name="mega4-upstream-plug")
            assembly.add(cq.Solid.makeBox(40, 16.5, 8.5, cq.Vector(85, 17.75, -6)),
                         name="usb3-extension-female")
            write_step(assembly, root / "fit.step")
            data = load_variants(root, 0.04, 0.12)
        variant, = data["variants"]
        parts = {part["name"]: part for part in variant["parts"]}
        expected["mega4-upstream-plug"] = "port"
        expected.update({f"mega4-bridge-{kind}": "bridge" for kind in
                         ("pcb", "male", "female", "inserts", "contacts", "solder")})
        self.assertEqual({name: part["role"] for name, part in parts.items()}, expected)
        sleeve = data["meshes"][parts["mega4-bridge-female"]["mesh"]]
        self.assertAlmostEqual((sleeve["min"][1] + sleeve["max"][1]) / 2, 26)
        self.assertLess(sleeve["max"][0], 100, "the display must not include the long housing envelope")
        core = next(part for part in variant["parts"] if part["name"] == "mega4-upstream-core")
        self.assertAlmostEqual(core["color"][2], 0.8)

    def test_viewer_places_reference_on_the_exported_seat_and_keeps_the_pi5_shell(self):
        seat = cq.Solid.makeBox(85, 56, 1.6, cq.Vector(3.5, 3.5, 8.5))
        source_pcb = cq.Solid.makeBox(85, 56, 1.4)
        source_port = cq.Solid.makeBox(4, 3, 2, cq.Vector(80, 10, 1.4))
        reference = {"pi5-pcb": (source_pcb, (0.1, 0.5, 0.2, 1)),
                     "pi5-usb-0": (source_port, (0.2, 0.3, 0.8, 1))}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "step").mkdir()
            (root / "configurations.json").write_text(json.dumps({"fit": {"board": "pi5", "label": "Pi 5"}}))
            assembly = cq.Assembly(name="fit")
            assembly.add(seat, name="pi5-pcb")
            assembly.add(cq.Solid.makeBox(1, 1, 1), name="pi5-base")
            assembly.add(cq.Solid.makeBox(20, 20, 20), name="pi5-usb-0")
            write_step(assembly, root / "step" / "fit.step")
            with patch("cad.board_reference.load_reference", return_value=reference):
                data = load_variants(root / "step", 0.04, 0.12)
        variant, = data["variants"]
        parts = {part["name"]: part for part in variant["parts"]}
        self.assertEqual(parts["pi5-base"]["role"], "shell")
        mesh = data["meshes"][parts["pi5-usb-0"]["mesh"]]
        self.assertEqual(mesh["min"], [83.5, 13.5, 9.9])


if __name__ == "__main__":
    unittest.main()
