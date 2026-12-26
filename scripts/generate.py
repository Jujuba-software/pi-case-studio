#!/usr/bin/env python3
"""Build selected Raspberry Pi, HAT and Mega4 enclosure configurations."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import shutil
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cadquery as cq

from cad.configurations import BOARD_HATS, HAT_LABELS, configurations
from cad.export import print_orientation, require_solid, write_3mf, write_mmu_3mf, write_step


def export_assembly(path, solids, hardware=None):
    assembly = cq.Assembly(name=path.stem)
    for name, shape in solids.items():
        color = (0.27, 0.30, 0.33)
        if name.startswith("lid-"):
            color = (0.23, 0.39, 0.48)
        if name.startswith("led-window-"):
            color = (0.22, 0.75, 0.97, 0.67)
        assembly.add(shape, name=name, color=cq.Color(*color))
    for name, (shape, color) in (hardware or {}).items():
        assembly.add(shape, name=name, color=cq.Color(*color))
    write_step(assembly, path)


def shown_hardware(hardware, colors):
    colors = {f"{board}-pcb": colors["pi5-pcb"] for board in BOARD_HATS} | colors
    return {name: (shape, colors.get(name, (0.68, 0.71, 0.74, 1.0)))
            for name, shape in hardware.items() if not name.startswith("clearance-")}


def audit_hardware(parts, hardware):
    for name, shape in hardware.items():
        for part, enclosure in parts.items():
            overlap = shape.intersect(enclosure).Volume()
            if overlap > 0.01:
                raise ValueError(f"{name} and {part} overlap by {overlap:.3f} mm³")


def build_cases(cases, params, mega_params, led_enabled):
    from cad.boards import adapt_board, seat_ports, standalone_pcb
    from cad.hat_reference import build_hat_reference
    from cad.hats import build_case_height, hat_envelopes
    from cad.led import split_led_windows
    from cad.mega4 import build_mega4
    from cad.p33 import open_microsd

    parts, mmu, assemblies, manifest = {}, {}, {}, {}
    height_templates, board_hardware = {}, {}
    for case in cases:
        if case.base not in parts:
            print(f"Building {case.base}", flush=True)
            key = (case.board, case.printed_hat)
            if key not in height_templates:
                height_templates[key] = build_case_height(params["p33"], *key)
            template = height_templates[key]
            base, lid = template["p33-base"].copy(), template["lid-open"].copy()
            hardware = {}
            if case.mega4:
                mega4, hardware = build_mega4(base, mega_params)
                base = mega4["p33-mega4-base"]
                parts.setdefault("mega4-floor", mega4["mega4-floor"])
                if case.board != "pi5":
                    hardware[f"{case.board}-pcb"] = hardware.pop("pi5-pcb")
            else:
                hardware[f"{case.board}-pcb"] = standalone_pcb(base)
                base = open_microsd(base)
            base, lid, ports = adapt_board(base, lid, case.board)
            if case.board == "pi5":
                ports = seat_ports(ports, hardware["pi5-pcb"])
            parts[case.base] = base
            parts.setdefault(case.lid, lid)
            board_hardware[case.base] = hardware | ports
            hub_top = hardware["mega4-pcb"].BoundingBox().zmax if led_enabled and case.mega4 else None
            mmu[case.base] = split_led_windows(base, hub_top, board=case.board, pcb=hardware[f"{case.board}-pcb"])

        part_names = [case.base, case.lid]
        print_names = [case.print_base, case.print_lid]
        if case.mega4:
            part_names.append("mega4-floor")
            print_names.append("mega4-floor")
        solids = {name: parts[name] for name in part_names}
        installed = board_hardware[case.base]
        hat_reference = build_hat_reference(case.hat, installed[f"{case.board}-pcb"])
        electronics = installed | hat_envelopes(case.board, case.hat)
        electronics.update({name: shape for name, (shape, _) in hat_reference.items()})
        for (name_a, a), (name_b, b) in combinations(solids.items(), 2):
            overlap = a.intersect(b).Volume()
            if overlap > 0.01:
                raise ValueError(f"{case.assembly}: {name_a} and {name_b} overlap by {overlap:.3f} mm³")
        try:
            audit_hardware(solids, electronics)
        except ValueError as error:
            raise ValueError(f"{case.assembly}: {error}") from error
        assemblies[case.assembly] = (solids, electronics)
        manifest[case.assembly] = {
            "label": case.label,
            "board": case.board,
            "hat": case.hat,
            "hub": "mega4" if case.mega4 else "none",
            "parts": part_names,
            "print_files": [f"{name}.3mf" for name in print_names],
            "mmu_base": f"{case.base}-mmu" if case.base in mmu else None,
        }
    return parts, mmu, assemblies, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--params", type=Path, default=ROOT / "params.toml")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "output")
    parser.add_argument("--format", choices=("all", "3mf", "step"), default="all")
    parser.add_argument("--board", choices=("all", *BOARD_HATS), default="all")
    parser.add_argument("--hat", choices=("all", *HAT_LABELS), default="all")
    parser.add_argument("--hub", choices=("all", "none", "mega4"), default="all")
    args = parser.parse_args()
    cases = configurations(args.board, args.hat, args.hub)
    if not cases:
        parser.error(f"No supported enclosure for --board {args.board} --hat {args.hat} --hub {args.hub}")
    from cad.hat_reference import HAT_COLORS
    from cad.mega4 import ENVELOPE_COLORS

    with args.params.open("rb") as stream:
        params = tomllib.load(stream)

    mega_params = dict(params["mega4"])
    led_enabled = mega_params.pop("led_windows", True)
    if not isinstance(led_enabled, bool):
        raise ValueError("mega4.led_windows must be a boolean")

    parts, mmu, assemblies, manifest = build_cases(cases, params, mega_params, led_enabled)
    for name, shape in parts.items():
        require_solid(shape, name)

    if args.format in ("all", "3mf"):
        print("Exporting print-oriented 3MF parts", flush=True)
        mesh = params["mesh"]
        print_files = {}
        for entry in manifest.values():
            print_files.update(zip(entry["parts"], entry["print_files"]))
        for name, shape in parts.items():
            path = args.out_dir / "3mf" / print_files[name]
            if name in mmu:
                body, windows = mmu[name]
                write_mmu_3mf(body, windows, path, mesh["linear_tolerance"], mesh["angular_tolerance"])
            else:
                pitch = 180 if name.startswith("lid-") else 0
                write_3mf(print_orientation(shape, pitch), path,
                          mesh["linear_tolerance"], mesh["angular_tolerance"])

    if args.format in ("all", "step"):
        print("Exporting STEP parts and assemblies", flush=True)
        for name, shape in parts.items():
            write_step(shape, args.out_dir / "step" / "parts" / f"{name}.step")
        split_parts = {}
        for shell_name, (body, windows) in mmu.items():
            led_parts = {shell_name: body}
            led_parts.update({f"led-window-{i}": window for i, window in enumerate(windows, 1)})
            export_assembly(args.out_dir / "step" / "parts" / f"{shell_name}-mmu.step", led_parts)
            split_parts[shell_name] = led_parts
        for case in cases:
            assembly_name = case.assembly
            assembly, electronics = assemblies[assembly_name]
            if case.base in split_parts:
                assembly = assembly | split_parts[case.base]
            export_assembly(args.out_dir / "step" / f"{assembly_name}.step",
                            assembly, shown_hardware(electronics, ENVELOPE_COLORS | HAT_COLORS))

    (args.out_dir / "configurations.json").write_text(json.dumps(manifest, indent=2) + "\n")
    shutil.copyfile(ROOT / "MODEL-LICENSE.md", args.out_dir / "MODEL-LICENSE.md")
    shutil.copyfile(ROOT / "source" / "original-license.txt", args.out_dir / "original-license.txt")
    print(f"Output: {args.out_dir}", flush=True)


if __name__ == "__main__":
    main()
