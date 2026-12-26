## Framing

This records the first print-fit iteration. The
[configurable-case design](configurable-case.md) describes the current enclosure.

The first print establishes the Mega4 connector locations and exposes excess clearance
at the port openings. This revision fits the lower panel to the hardware, adds
optional clear LED windows, and starts a Pi 4B plus Mega4 version.

## Assumptions

- The existing Pi and Mega4 stack uses four 10 mm risers and a removable floor.
- The floor attaches with M2 hex-socket countersunk screws. The Mega4 mounting
  posts retain M2.5 riser screws with deeper or wider seats for flush heads.
- Compact cable envelopes guide the smallest openings. The upstream housing
  remains adjustable until the adapter can be checked fully seated.
- One clear light-guide window per downstream port shows the nearby activity
  and power LEDs. The same case can print with opaque walls using the project setting.
- The Pi 4B fit model shares the Mega4 USB-A extension opening.

## Non-goals

Hardware fit remains a print check. The Pi 4B model is an initial prototype.
Public release follows the operator's approval of the Forgejo PR.

## Goals

- Reduce gaps around the six Mega4 connections while preserving plug access
  and the lower board insertion path. Give the hub USB-C the Pi USB-C pocket style.
- Print aligned shell and clear LED pieces together via 3MF and retain native
  STEP parts. Provide an opaque option.
- Put the floor fasteners inside the footprint with flush heads.
- Restore a usable microSD opening and produce Pi 4B fit geometry.
- Verify the CAD and slicer artifacts and render the revised exterior and LED detail.

### Implementation

Update Mega4 port and floor geometry, restore the Pi 5 microSD opening from
the original v28 case source, and model Pi 4B-specific port fit.
Extend the existing exporter for aligned MMU components, then verify all
parts and generate render previews. Estimate 480 CAD/export lines and 160
test lines. No relevant issues in the tracker. Existing Type 3 PR #1.
