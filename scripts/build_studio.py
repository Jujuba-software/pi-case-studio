#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the Case Studio page from the native STEP assemblies."""
import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from struct import pack
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cadquery as cq

from cad.board_reference import display_color, placed_reference
from cad.bridge_reference import build_bridge
from cad.export import tessellate_closed, tessellate_welded

PREVIEW = Path("previews") / "p33-mega4-rear.webp"
PI5_LICENSE = ROOT / "source" / "boards" / "raspberry-pi-5-license.txt"


def role(name):
    """Identify the printed parts and fit models shown in the viewer."""
    if name.startswith("lid-"):
        return "lid"
    if name.startswith("led-window-"):
        return "led"
    if name == "mega4-floor":
        return "floor"
    if name in {"hat-p33-screws", "mega4-hub-screws", "floor-screws"}:
        return "screw"
    if name.startswith("hat-standoff-"):
        return "standoff"
    if name.startswith("hat-"):
        return "hat"
    if name == "mega4-risers":
        return "riser"
    if name.endswith("-base"):
        return "shell"
    if name == "mega4-pcb":
        return "hub"
    if name.startswith(("pi3", "pi4", "pi5")) and name.endswith("-pcb"):
        return "pi"
    if name.startswith(("pi3-", "pi4-", "pi5-", "mega4-usb-", "mega4-upstream-")):
        return "port"
    if name in {"mega4-contacts", "mega4-ics", "mega4-capacitors", "mega4-passives", "mega4-leds"}:
        return "port"
    return None


def encode(shape, name, linear, angular, *, printable):
    if printable:
        vertices, faces = tessellate_closed(shape, name, linear, angular)
    else:
        # The official Pi 5 HDMI STEP bodies are surface shells for display.
        vertices, faces = tessellate_welded(shape, linear, angular)
    if not faces:
        raise ValueError(f"{name} has no display triangles")
    points = b"".join(pack("<3f", *vertex) for vertex in vertices)
    indices = b"".join(pack("<3I", *face) for face in faces)
    return {
        "points": b64encode(points).decode(),
        "faces": b64encode(indices).decode(),
        "min": [min(v[axis] for v in vertices) for axis in range(3)],
        "max": [max(v[axis] for v in vertices) for axis in range(3)],
    }


def load_variants(step_dir, linear, angular):
    manifest = step_dir.parent / "configurations.json"
    if manifest.is_file():
        cases = json.loads(manifest.read_text())
    else:
        # Early exports had no manifest. Discover their assembly files directly.
        cases = {path.stem: {"label": path.stem.replace("-", " ")}
                 for path in sorted(step_dir.glob("*.step"))}
    if not cases:
        raise ValueError(f"No assembly STEPs to display in {step_dir}")
    meshes, variants = {}, []
    reference_parts = {}

    def add_part(name, shape, kind, color=None):
        printable = kind in {"shell", "lid", "floor", "led"}
        mesh = encode(shape, name, linear if printable else max(linear, 0.08),
                      angular if printable else max(angular, 0.24), printable=printable)
        # Content key: parts shared between assemblies (floor, lids) embed once.
        key = sha256((mesh["points"] + mesh["faces"]).encode()).hexdigest()[:16]
        meshes.setdefault(key, mesh)
        part = {"name": name, "mesh": key, "role": kind}
        # Parts sharing a legend entry can move on different layers.
        if kind == "port":
            part["layer"] = "hub" if name.startswith("mega4-") else "pi"
        if kind == "screw":
            part["layer"] = "topScrews" if name == "hat-p33-screws" else "bottomScrews"
        if color is not None:
            part["color"] = color[:3]
        return part

    for stem, case in cases.items():
        print(f"Tessellating {stem}.step", file=sys.stderr, flush=True)
        assembly = cq.Assembly.importStep(str(step_dir / f"{stem}.step"))
        board = case.get("board")
        pcb_name = f"{board}-pcb"
        parts = []
        for child in assembly.children:
            name = child.name
            kind = role(name)
            if kind is None:
                continue
            if board and (name == pcb_name or (kind == "port" and name.startswith(board[:3] + "-"))):
                continue
            shape = child.toCompound()
            if not shape.Faces():
                continue
            color = display_color(child) if kind in {
                "pi", "hub", "port", "hat", "standoff", "riser", "screw"
            } else None
            parts.append(add_part(name, shape, kind, color))
        if board:
            seat = assembly.objects[pcb_name].toCompound()
            b = seat.BoundingBox()
            placement = (board, b.xmin, b.ymin, b.zmin)
            if placement not in reference_parts:
                reference_parts[placement] = [
                    add_part(name, shape, "pi" if name == pcb_name else "port", color)
                    for name, (shape, color) in placed_reference(board, seat).items()
                ]
            parts.extend(reference_parts[placement])
        if not any(part["role"] == "shell" for part in parts):
            raise ValueError(f"{stem}.step has no enclosure shell")
        objects = assembly.objects
        if {"usb3-extension-female", "mega4-upstream-plug"} <= objects.keys():
            shell = next(part for part in parts if part["role"] == "shell")
            parts.extend(add_part(name, shape, "bridge", color) for name, (shape, color) in build_bridge(
                objects["usb3-extension-female"].toCompound(),
                objects["mega4-upstream-plug"].toCompound(),
                meshes[shell["mesh"]]["max"][0],
            ).items())
        lid = next((part for part in parts if part["role"] == "lid"), None)
        roof = round(meshes[lid["mesh"]]["max"][2] - 2.5, 3) if lid else None
        hat_top = max((meshes[p["mesh"]]["max"][2] for p in parts if p["role"] == "hat"), default=0)
        variants.append({
            "id": stem, "label": case["label"], "parts": parts,
            "board": board, "hat": case.get("hat"), "hub": case.get("hub"), "roof": roof,
            "hatTop": round(hat_top, 3), "printParts": case.get("parts", []),
            "mmuBase": case.get("mmu_base"), "printFiles": print_files(step_dir.parent, case),
        })
    return {"variants": variants, "meshes": meshes}


def print_files(input_dir, case):
    files = zip(("base", "lid", "floor"), case.get("print_files", []))
    return {role: name for role, name in files if (input_dir / "3mf" / name).is_file()}


def preview(input_dir):
    fresh = input_dir / PREVIEW
    if fresh.is_file():
        return fresh.read_bytes(), "Showing the static render."
    committed = ROOT / "output" / PREVIEW
    if not committed.is_file():
        raise FileNotFoundError(f"no static render at {fresh} or {committed}")
    print(f"warning: {fresh} missing; using committed {committed} as fallback",
          file=sys.stderr, flush=True)
    return committed.read_bytes(), "Showing the committed static render, which may predate this revision."


def git_revision():
    result = subprocess.run(["git", "-C", str(ROOT), "describe", "--always", "--dirty"],
                            capture_output=True, text=True, check=True)
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "output",
                        help="generator output holding step/ and previews/")
    parser.add_argument("--output", type=Path, required=True, help="HTML file to write")
    parser.add_argument("--revision", help="source revision to display (default: git describe)")
    parser.add_argument("--params", type=Path, default=ROOT / "params.toml")
    args = parser.parse_args()

    with args.params.open("rb") as stream:
        mesh = tomllib.load(stream)["mesh"]
    data = load_variants(args.input_dir / "step", mesh["linear_tolerance"], mesh["angular_tolerance"])
    image, note = preview(args.input_dir)
    revision = args.revision or git_revision()
    studio = ROOT / "web"
    template = studio / "studio.html"
    page = template.read_text()
    for placeholder, value in (
        ("__SOURCE__", f"Source {escape(revision)}"),
        ("__STUDIO_CONTROLS__", (studio / "controls.html").read_text()),
        ("__PREVIEW_NOTE__", escape(note)),
        ("__PREVIEW__", "data:image/webp;base64," + b64encode(image).decode()),
        ("__PI5_LICENSE__", escape(PI5_LICENSE.read_text())),
        # Part names come from STEP files; escaping "<" keeps the JSON inert inside <script>.
        ("__MESHES__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")),
    ):
        if page.count(placeholder) != 1:
            raise ValueError(f"{template.name} must contain {placeholder} exactly once")
        page = page.replace(placeholder, value)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(page)
    print(f"Wrote {args.output} ({len(page) / 1e6:.1f} MB, revision {revision})", file=sys.stderr)


if __name__ == "__main__":
    main()
