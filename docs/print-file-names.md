# Print file names

## Framing

The files in `output/3mf` use the generator's internal CAD part names, such as
`p33-mega4-base-mmu.3mf` and `lid-open.3mf`. The released print pack uses names
that identify the board and HAT. The difference has this cause:

1. The committed files don't match the pack because the generator names each
   3MF after its key in the `parts` dictionary.
2. Those keys describe shared CAD geometry. They also name the STEP files and
   the entries in `configurations.json`, so they were never print names.
3. The agreed names existed only in a one-off packing script that renamed files
   while building the zip. The script was never committed.

The generator can own the print names, so the investigation stops there.

## Assumptions

The released pack is the reference for file names. It holds 19 solids. For a
Mega4 base it ships the two-material file, which also prints in one material
when both parts are assigned the same filament.

## Non-goals

Geometry, STEP files and their paths, the viewer, and the `parts` and
`mmu_base` manifest values stay as they are. The generator does not build the
zip or keep aliases for the old file names.

## Goals

- `scripts/generate.py` writes exactly the pack's 19 names to `3mf/`.
- Each Mega4 base is one file with its opaque and clear parts. With
  `led_windows = false` the same name holds the solid shell.
- `configurations.json` lists the files to print for each configuration.
- The title and object name inside each 3MF match its file name.

## Names

| Part | File name |
| --- | --- |
| Shell | `<board>[-<hat>]-base.3mf` |
| Shell for a Mega4 build | `<board>[-<hat>]-base-mega4.3mf` |
| Lid, with or without Mega4 | `<board>[-<hat>]-lid.3mf` |
| Mega4 floor, all boards | `mega4-floor.3mf` |

Boards are `pi3b+`, `pi4b` and `pi5b`. HATs are `p33`, `geekpi` and
`waveshare`. A bare Pi 5 has no HAT part in its name. A bare Pi 3B+ or Pi 4B
uses the `waveshare` files because the parts are identical.

## Plan

One pull request, estimated at 25 production and 25 test lines, plus the
regenerated 3MF files. No relevant tracker issues.

1. Add the print names to `Configuration` in `cad/configurations.py`. Test them
   against the pack's file list, including the files shared between builds.
2. Name the 3MFs from them in `scripts/generate.py` and add a `print_files` list
   to each manifest entry, in the same order as `parts`.
3. Regenerate `output/3mf` and `output/configurations.json`, remove the 25 old
   3MFs, and update the README.
4. Compare every new 3MF with the file it replaces. Meshes, materials and
   slicer settings must match, with only the names changed. The STEP files must
   not change.

`mega4-floor.3mf` keeps its name, so the committed file stays. A new build splits
six of its 12,000 triangles differently, with the same vertices and volume. The
code before this change does the same.
