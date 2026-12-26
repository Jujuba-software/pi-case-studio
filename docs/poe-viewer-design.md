## Framing

The enclosure viewer needs to show the supported PoE HATs and the hardware
that separates them from the Pi. Its assembly control should show how the
layers fit together. The Mega4 opening should follow the measured USB-IN
connector position.

## Assumptions

Use original HAT solids based on vendor dimensions and photos where the
source CAD lacks redistribution permission. Record the estimates and measure
them against the installed stack bounds. The flat floor is at Z −6.1 mm and
the nominal USB-IN axis is at Z −1.58 mm. Centre the opening on that axis and
retain the 17.5 mm nominal width.

## Non-goals

This work covers the static viewer and printable case revision. Hardware
qualification and the future web generator are outside this iteration.

## Goals

- Show P33, Waveshare PoE HAT (D) and GeeekPi EP-0127 with their M2.5 posts.
- Use an Explode slider to show the installed layers in assembly order.
- Separate the Mega4 bottom bolts below the floor and the P33 mounting bolts
  above the HAT in the exploded view.
- Centre the Mega4 USB-IN opening on both axes with a flat default floor.

## Implementation and verification

Build the HAT reference assemblies and check their clearance. Add the hardware
to the STEP assemblies and the viewer. Replace the floor-only movement with
layer offsets and account for those offsets in the camera fit. Test the
connector opening and generate all supported configurations. Check the hosted
viewer and put its revision link in Type 3 PR #1.

Estimated change size is 330 production lines and 65 test lines, excluding
generated CAD. No relevant tracker issues.
