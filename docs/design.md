## Framing

The Pi 5 case with a 52Pi P33 PoE/NVMe HAT uses the published NAS project's
CadQuery workflow and has two enclosure versions. The Mega4 version holds
the hub and Pi on four 10 mm board-to-board risers in one shared chamber.

## Assumptions

- Original jeepers01 STEP geometry supplies the Pi case. The earlier
  original-only P33 rebuild establishes the lid and port dimensions.
- The Pi and Mega4 share the 58 × 49 mm hole pattern. The Pi mount datum and
  upper port openings stay at the standalone heights in assembly coordinates.
- A short USB 3 Type-A female-to-male extension joins the boards. UUGear
  reports a 2 mm Pi 5 alignment difference with the rigid adapter.
  [UUGear product page](https://www.uugear.com/product/mega4-4-port-usb-3-ppps-hub-for-raspberry-pi-4b/)
- The standalone P33 case and the P33 + Mega4 case share the open lid.

## Non-goals

This iteration leaves publishing and physical fit approval to a later stage.
The electronics are represented by reference envelopes for clearance checks.

## Goals

- Generate reusable print-oriented 3MF parts and native STEP solids for the
  standalone case and the Pi 5 + Mega4 stack.
- Keep the lower hub and the Pi in a continuous cavity and make the six hub
  connections accessible. Use a bottom service plate to insert the hub with
  its fixed connectors on opposite sides.
- Check board spacing, shared fastener axes, port access, insertion, and export
  integrity. Provide a preview in which the risers and chamber are visible.
