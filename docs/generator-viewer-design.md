## Framing

The enclosure viewer becomes a configurator for the existing Raspberry Pi
and Mega4 cases. The same edited solids drive its preview and downloads.

## Assumptions

Existing presets are the starting points. Custom HAT height is measured from
the top of the Pi PCB. The cable toggle controls the lid slot above the GPIO
edge. Uploaded grille and logo files describe filled vector shapes in SVG.

## Non-goals

The release candidate runs on the existing static artifact host. User SVG
files are processed in the browser. It adds no server-side CAD runtime,
accounts or saved uploads.

## Goals

- Keep all 16 presets and their board, hub, HAT and fastener views.
- Change the top chamber height while keeping the board mounts, ports and
  floor on their existing datums.
- Offer the original grille, alternate patterns and an SVG grille. Toggle
  the GPIO lid slot independently.
- Replace the stock logo with an SVG inlay and register its second
  material alongside the lid, as for the shell's LED windows.
- Export print-oriented 3MF parts and an editable STEP assembly directly
  from the same browser build.

A manually run build packages the existing STEP assets and the browser
code. A Web Worker edits the native solids and returns tessellation for
the viewer. The interface separates case controls from camera controls.
Verify presets, custom geometry, both exports and a mobile layout on
the hosted release candidate.

Estimated change size is 850 source lines and 150 test lines, excluding
the dependency lockfile and generated assets. No relevant tracker issues.
