# SPDX-License-Identifier: MIT
"""Solid STEP and deterministic 3MF export, adapted from micro-itx-nas-4."""
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import cadquery as cq
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IMeshTools import IMeshTools_MeshAlgoType, IMeshTools_Parameters
from OCP.ShapeUpgrade import ShapeUpgrade_ShapeDivideClosed

from cad.metadata import scrub_step_file, write_clean_zip_entry

MODEL_NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
CONTENT_TYPES = """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>
"""
RELATIONSHIPS = """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def require_solid(shape: cq.Shape, name: str) -> None:
    if len(shape.Solids()) != 1 or not shape.isValid() or shape.Volume() <= 0:
        raise ValueError(f"{name} must be one valid positive-volume solid")


def print_orientation(shape: cq.Shape, pitch: float = 0) -> cq.Shape:
    if pitch:
        shape = shape.rotate((0, 0, 0), (1, 0, 0), pitch)
    bounds = shape.BoundingBox()
    return shape.translate((-bounds.xmin, -bounds.ymin, -bounds.zmin))


def tessellate_welded(shape: cq.Shape, linear: float, angular: float):
    raw_vertices, raw_faces = shape.tessellate(linear, angular)
    indices = {}
    vertices = []
    remap = []
    for point in raw_vertices:
        key = tuple(round(coordinate, 5) for coordinate in point.toTuple())
        if key not in indices:
            indices[key] = len(vertices)
            vertices.append(key)
        remap.append(indices[key])

    faces = []
    for i, j, k in raw_faces:
        face = (remap[i], remap[j], remap[k])
        if len(set(face)) == 3:
            faces.append(face)
    return vertices, faces


def is_closed_mesh(faces) -> bool:
    edges = Counter(edge for i, j, k in faces for edge in ((i, j), (j, k), (k, i)))
    return bool(faces) and all(n == edges[j, i] == 1 for (i, j), n in edges.items())


def has_degenerate_triangles(vertices, faces) -> bool:
    # Check exact triangle areas on the integer grid used by the 3MF writer.
    grid = [tuple(round(value * 100_000) for value in point) for point in vertices]
    for i, j, k in faces:
        a, b, c = grid[i], grid[j], grid[k]
        ux, uy, uz = (v - u for u, v in zip(a, b))
        vx, vy, vz = (v - u for u, v in zip(a, c))
        if (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) == (0, 0, 0):
            return True
    return False


def tessellate_closed(shape: cq.Shape, name: str, linear: float, angular: float):
    vertices, faces = tessellate_welded(shape, linear, angular)
    if not is_closed_mesh(faces):
        # OCCT skips one periodic cone around an original Pi mounting boss.
        # Split closed faces on the tessellation copy so the mesher can trim
        # each half. The editable STEP retains the original B-Rep.
        split = ShapeUpgrade_ShapeDivideClosed(shape.copy().wrapped)
        split.SetNbSplitPoints(1)
        split.Perform()
        mesh_shape = cq.Shape.cast(split.Result()).fix()
        require_solid(mesh_shape, name)
        if abs(mesh_shape.Volume() - shape.Volume()) > shape.Volume() * 1e-6:
            raise ValueError(f"{name} changed volume while splitting periodic faces")
        shape = mesh_shape
        vertices, faces = tessellate_welded(shape, linear, angular)
    if has_degenerate_triangles(vertices, faces):
        # OCCT's default planar triangulator can close the shell's straight
        # bottom seam with a zero-area face. Delabella retriangulates the
        # same edges without changing the solid or dropping an edge.
        shape = shape.copy()
        meshing = IMeshTools_Parameters()
        meshing.Deflection = linear
        meshing.Angle = angular
        meshing.MeshAlgo = IMeshTools_MeshAlgoType.IMeshTools_MeshAlgoType_Delabella
        BRepMesh_IncrementalMesh(shape.wrapped, meshing)
        vertices, faces = tessellate_welded(shape, linear, angular)
    if not is_closed_mesh(faces) or has_degenerate_triangles(vertices, faces):
        raise ValueError(f"{name} tessellation is not a closed, consistently wound mesh of nonzero-area triangles")
    return vertices, faces


def _append_mesh(points, triangles, shapes, name, linear, angular, properties=None):
    for shape in shapes:
        require_solid(shape, name)
        vertices, faces = tessellate_closed(shape, name, linear, angular)
        if min(z for _, _, z in vertices) < -0.001:
            raise ValueError(f"{name} would print below the build plate")
        offset = len(points)
        for vertex in vertices:
            ET.SubElement(points, "vertex", {axis: f"{v:.5f}" for axis, v in zip("xyz", vertex)})
        for face in faces:
            indices = {f"v{i}": str(index + offset) for i, index in enumerate(face, 1)}
            ET.SubElement(triangles, "triangle", indices | (properties or {}))


def _mesh_nodes(resources, attributes):
    obj = ET.SubElement(resources, "object", attributes)
    mesh = ET.SubElement(obj, "mesh")
    return ET.SubElement(mesh, "vertices"), ET.SubElement(mesh, "triangles")


def _model(path):
    model = ET.Element("model", {"unit": "millimeter", "xmlns": MODEL_NS})
    ET.SubElement(model, "metadata", {"name": "Title"}).text = path.stem
    return model, ET.SubElement(model, "resources")


def _write_package(model, path, build_id, slicer_config=None):
    ET.SubElement(ET.SubElement(model, "build"), "item", {"objectid": build_id})
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w") as archive:
        write_clean_zip_entry(archive, "[Content_Types].xml", CONTENT_TYPES)
        write_clean_zip_entry(archive, "_rels/.rels", RELATIONSHIPS)
        write_clean_zip_entry(archive, "3D/3dmodel.model", ET.tostring(model, encoding="utf-8", xml_declaration=True))
        if slicer_config is not None:
            write_clean_zip_entry(archive, "Metadata/Slic3r_PE_model.config",
                                  ET.tostring(slicer_config, encoding="utf-8", xml_declaration=True))


def write_3mf(shape: cq.Shape, path: Path, linear: float, angular: float) -> None:
    model, resources = _model(path)
    nodes = _mesh_nodes(resources, {"id": "1", "type": "model", "name": path.stem})
    _append_mesh(*nodes, (shape,), path.stem, linear, angular)
    _write_package(model, path, "1")


def write_mmu_3mf(shell: cq.Shape, windows: list[cq.Shape], path: Path, linear: float, angular: float) -> None:
    """Keep both materials registered as volumes of a single build object."""
    if not windows:
        raise ValueError("MMU shell needs at least one clear LED window")
    bounds = [shape.BoundingBox() for shape in (shell, *windows)]
    offset = tuple(-min(getattr(box, key) for box in bounds) for key in ("xmin", "ymin", "zmin"))
    model, resources = _model(path)
    model.set("xmlns:slic3rpe", "http://schemas.slic3r.org/3mf/2017/06")
    version = ET.Element("metadata", {"name": "slic3rpe:Version3mf"})
    version.text = "1"
    model.insert(0, version)
    materials = ET.SubElement(resources, "basematerials", {"id": "1"})
    groups = (
        ("Opaque shell", "#4D5158", (shell,)),
        ("Clear LED windows", "#68BDDEAA", windows),
    )
    for name, color, _ in groups:
        ET.SubElement(materials, "base", {"name": name, "displaycolor": color})

    nodes = _mesh_nodes(resources, {"id": "2", "type": "model", "name": path.stem, "pid": "1", "pindex": "0"})
    triangles = nodes[1]
    # PrusaSlicer 2.x treats generic component meshes as independently printable
    # objects and lowers each to the bed. Its volume ranges preserve both parts
    # in this single mesh and retain the standard per-triangle material groups.
    config = ET.Element("config")
    cfg_object = ET.SubElement(config, "object", {"id": "2", "instances_count": "1"})
    ET.SubElement(cfg_object, "metadata", {"type": "object", "key": "name", "value": path.stem})
    for i, (name, _, shapes) in enumerate(groups):
        first = len(triangles)
        _append_mesh(*nodes, (s.translate(offset) for s in shapes), name, linear, angular,
                     {"pid": "1", "p1": str(i)})
        volume = ET.SubElement(cfg_object, "volume", {"firstid": str(first), "lastid": str(len(triangles) - 1)})
        for key, value in (("name", name), ("volume_type", "ModelPart"), ("extruder", str(i + 1))):
            ET.SubElement(volume, "metadata", {"type": "volume", "key": key, "value": value})
    _write_package(model, path, "2", config)


def write_step(shape: cq.Shape | cq.Assembly, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(shape, cq.Assembly):
        shape.export(str(path), "STEP")
    else:
        require_solid(shape, path.stem)
        cq.exporters.export(shape, str(path), "STEP")
    scrub_step_file(path)
