## Framing

The P33 Pi 5 case gains a variant with a UUGear Mega4 hub mounted under the Pi, in the same
chamber, on the vendor's 10 mm brass risers. The P33 shell keeps its upper body and lids. The
original intermediate floor and Pi bosses are removed, the perimeter walls continue down, and a
removable service floor closes the bottom. This revision fits it for printing: tight plug
windows, floor lips, and recessed socket head fasteners. Raised collars reinforce the floor over
the floor-screw heads. Every board shares one upstream passage for a short USB-A extension.

## Assumptions

- The Pi 5 and the Mega4 share the 85 × 56 mm outline and 58 × 49 mm M2.5 hole pattern.
  [Pi 5 mechanical drawing](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf),
  [Mega4 manual](https://www.uugear.com/doc/MEGA4_UserManual.pdf)
- In the native P33 STEP, the Pi holes are at (7, 7), (65, 7), (7, 56) and (65, 56) in assembly
  XY, the Pi board bottom is at Z 8.5, and the walls are 2.5 mm thick. The Mega4 variant is
  built from the base without the broad rear microSD mouth. `build_mega4` cuts one rear
  opening centred on the case for both USB-A 4 and the Pi card, ceiling at Z 9.20.
- The Mega4 kit risers are M2.5 brass with a 10 mm body, a 6 mm upper stud and an assumed 5 mm
  female depth. The P33 upper spacers must bear directly on the Pi PCB to keep the HAT's seating
  height.
- The hub's plan geometry comes from UUGear's own 2D drawing, its USB-IN height from the
  operator's measurements, and the rest from photos. See [Hub model](#hub-model).
- Screws are M2.5 hex socket. The default is ISO 4762 socket head cap screws, modelled at the
  maximum Ø4.5 × 2.5 mm head. The user's own heads measure Ø4.6 (flat-bottom hex socket) and
  Ø4.4 (tapered).
- The upstream plug takes the female end of a short USB-A extension on every board. Its 16.5 × 8.5 mm
  size is a photo estimate. The real housing, fully seated, has not been measured.
  UUGear's product page shows the fixed plug and the mating connector.
  [Product page](https://www.uugear.com/product/mega4-4-port-usb-3-ppps-hub-for-raspberry-pi-4b/)

## Non-goals

- No certified Mega4 model and no claim of physical fit, in particular for the USB-A extension housing.
- No modelled cable bend or reach to the Pi USB 3 port.
- No changes to the standalone P33 parts or lids.

## Goals

- Clamp the hub and Pi together on four coaxial risers with a 10.0 mm PCB gap, with no
  divider between the boards.
- Fixed hub connectors pass up through bottom-open windows. Floor lips close each window below
  its plug opening, and all six connections take compact plugs.
- Fasten the floor on both ends. Cap screw heads sink fully into the floor. At least 2 mm of floor covers each whole floor-screw cap head.
- Show the hub as it is built, with USB-IN straddling the PCB, and keep that model separate from the
  clearance envelopes and the approved printed openings.
- Pass the extension housing fully seated through one wall window over a flat floor. Keep a solid
  shell bridge above the window, below the Z 9.2 zone used by board port cuts.

## Hub model

`cad/mega4_hub.py` builds the hub from original solids. No UUGear file is included here.

| Source | Used for |
| --- | --- |
| [MEGA4.dwg](http://www.uugear.com/repo/MEGA4/MEGA4.dwg), a simplified 2D layout in mm | PCB outline, holes, USB-IN recess and slot, connector centres, LEDs |
| Operator measurements (2026-12-23) | PCB 1.56 mm thick, plug 4.5 mm thick, plug height relative to the PCB |
| [Product photos](https://www.uugear.com/product/mega4-4-port-usb-3-ppps-hub-for-raspberry-pi-4b/) and [manual](https://www.uugear.com/doc/MEGA4_UserManual.pdf), scaled on the drilled holes | Connector overhangs, small parts, can heights (about ±0.6 mm) |

UUGear [has no 3D model](https://www.uugear.com/forums/technial-support-discussion/mega4-hub-cad/) and
links the DWG instead. Searches on 2026-12-23 found no third-party STEP. The DWG and photos state no
redistribution licence, so only their dimensions are used.

Positions are in millimetres from the PCB corner at −X/−Y, which is at (3.5, 3.5) in the assembly.
The approved USB-A and USB-C openings keep their earlier photo-estimated centres. The USB-IN opening is
centred on the plug.

| Connector | Centre | Opening centre | Direction and overhang |
| --- | --- | --- | --- |
| USB-A 1–3 | X 14.6, 43.6, 72.6 | X 14.4, 43.7, 72.8 | +Y, 1.9 (2.6 with the flared lips) |
| USB-A 4 | Y 29.0 | Shared rear opening | −X, 2.9 (3.6 with the lips) |
| USB-C power | X 11.2 | X 10.9 | −Y, about 1.0 |
| USB-IN (male) | Y 27.0 | Y 27.0 | +X, tip 6.4 past the PCB edge |

The manual lists the USB-IN projection as 7 mm. The drawing gives 6.4 mm and the photos agree.

**USB-IN height.** The plug sits in a slot in the PCB edge, not on top of the board. The operator
measured about 2.0 mm of plug above the PCB top and 0.6 mm below its underside. With the 1.56 mm PCB
that adds up to 4.16 mm, while the plug itself measures 4.5 mm. The model keeps 4.5 mm about the
midpoint, so each face lies 0.17 mm further out than measured. The plug axis is then 0.08 mm below the
PCB top, at Z −1.58. Earlier revisions put it at Z 0.75, 2.33 mm too high.

**USB-IN recess.** The PCB edge steps back 2.5 mm to X 82.5 over Y 17–37, and a 12.2 mm slot continues
to X 76.5. A housing narrower than 20 mm therefore stops at the recess, with 8.9 mm of plug exposed.

**Estimates.** USB-A shell size (13.2 × 7.0), USB-C shell size and all chip heights are typical part
sizes. The 680 µF can is modelled 7.7 mm tall. The manual's side view suggests up to 8.2 mm, which is
the component envelope. The manual's 9 mm board height is nominal. Small parts show position and size
only; silkscreen and markings are left out.

Names starting `mega4-` are visible hardware. `clearance-` names are fit envelopes: they are checked
against the printed parts but not exported. `usb3-extension-female` is also an envelope and is
shown translucent.

## Mechanical layout

| Piece | Features | Print orientation |
| --- | --- | --- |
| `p33-mega4-base` | P33 shell without its floor or Pi bosses. Walls extend to Z −6.1. Bottom-open windows, the USB-C pocket, two +X screw bosses, two rear screw pads and four collar sockets. | Upright, open bottom on the bed, no rotation |
| `mega4-floor` | 3.4 mm service floor at Z −9.5 to −6.1. Four tapered posts reach the hub underside. Eight M2.5 socket-head seats, four raised collars, two rear pads, connector lips and five intake slots. | As modelled, bottom on the bed |

The assembled case spans X −3.5–94.02, Y 0–63 and Z −9.5 to the standalone top. That is 9.5 mm
taller than the standalone P33. The two rear pads add 3.5 mm at −X (to X −3.5) at Y 7–15
and 48–56. There are no ears.

| Item | Z (mm) |
| --- | --- |
| Floor bottom | −9.5 |
| Cap head faces (0.2 mm inset) | −9.3 |
| Cap head bearing plane (bore ceiling) | −6.8 |
| Floor top | −6.1 |
| Floor-screw collar top | −4.75 |
| Collar socket ceiling (floor-screw thread start) | −4.65 |
| Hub PCB bottom (1.6 mm allowance; the measured 1.56 mm board ends at −3.06) | −3.1 |
| Hub PCB top / riser bottom | −1.5 |
| USB-IN plug axis | −1.58 |
| Hub component envelope top | +6.7 |
| Pi PCB bottom / riser top | 8.5 |

## Windows, lips and envelopes

Every window is bottom-open through the wall so the fixed connectors rise through it. The
rectangular plug openings use 0.5 mm of design clearance. The rear window is wider to
accommodate the card. A floor lip, 0.2 mm narrower on each side, fills the slot from the
floor top up to the window bottom.

| Port | Plug envelope (W × H) | Window (W, Z range) | Lip top Z |
| --- | --- | --- | --- |
| USB-A 1–3 | 14.8 × 7.5 compact shoulder | 15.8, Z −2.25 to 6.25 | −2.25 |
| USB-A 4 + microSD | 14.8 × 7.5 compact shoulder | 19.6, Z −2.25 to 9.20 | −2.25 |
| Upstream + extension | Estimated housing, 16.5 wide, Z −5.83 to 2.67 | 17.5, Z −6.1 (flat floor) to 2.94 | No lip |
| USB-C | Metal shell 8.4 × 2.6; overmold 12.4 × 6.5 | See below | Throat centre (Z 0.1) |

- USB-A 4 and the Pi card share one rear rectangle centred on the case (Y 31.5). Its
  half-width is the larger of the USB-A 4 window's reach from that centre and the 7.6 mm card
  mouth. By default it spans Y 21.7–41.3 (19.6 mm), from the floor lip (Z −2.25) up to the card
  ceiling at Z 9.20. A centred lip, 19.2 mm wide, fills the slot below.
- The USB-C port has a Pi-style recessed surround. A 10.0 × 4.2 throat with R1.2 corners
  passes the plug shell; its lower half is shaped by the floor lip.
- A 13.4 × 7.5 pocket with R1.0 corners is recessed 1.65 mm into the 2.5 mm wall. The
  overmold may stop 0.35 mm short of a receptacle face 1.5 mm past the PCB edge. The hub model now
  puts that face at about 1.0 mm, which leaves a gap of about 0.85 mm. Check that the plug latches.
- The plug envelopes run 30 mm out from each receptacle face. The audit checks each of
  these, the swept hub stack and the extension housing against both printed pieces.
- The extension housing envelope is centred on the corrected plug axis (Y 30.5, Z −1.58). Its face
  stops 0.3 mm from the PCB recess at X 86.3. Its 40 mm body runs out through the wall, so it also
  covers the X mating sweep.
- The window is centred on the plug axis both ways. It reaches 8.75 mm to each side, and 4.52 mm down to
  the flat floor and up to Z 2.94. That leaves 2.27 mm between the plug's metal shell and the floor,
  which the operator confirmed on 2026-12-23, and the same above the plug.
- The estimated housing clears the window by 0.50 mm on each side and by 0.27 mm above and below. The
  0.27 mm gaps are within the uncertainty of the estimate, so they do not show that a real housing fits.

| Housing centred on the plug axis | Limit before it touches | With 0.5 mm all round |
| --- | --- | --- |
| Width | 17.5 | 16.5 |
| Height | 9.0 | 8.0 |
| Depth below the axis (flat floor) | 4.52 | 4.02 |
| Height above the axis (window top) | 4.52 | 4.02 |

- **Measure before printing:** the housing's width, and its depth below the centre of its USB opening.
  Compare them with the table.
- `ext_width`, `ext_height` and `ext_drop` describe the housing. The window grows only when the housing
  would reach it, and stays centred on the plug. A wider housing moves both side edges out, to clear it
  by `window_clearance`. A housing that reaches the floor cuts a notch from X 85.8 out through the +X
  edge, and the window top rises by the depth of that notch. The build stops if less than `floor_web`
  (1.5 mm) of floor would remain, which allows a depth of 5.92 below the axis.
- The shell above the window stays solid from Z 2.94 to the 9.2 board-port zone. The build
  stops if that bridge would be less than `upstream_web` (2.0 mm). Board adaptations keep the
  +X wall solid at Y 21.75–39.25 below Z 9.2.
- Board tolerance: 0.3 mm from the PCB edge to the +X bosses. The wall gap is 1.0 mm at −X
  and ±Y and 3.0 mm at +X.

### Changed `[mega4]` overrides

A `params.toml` with custom values may need an update:

- `ext_width` and `ext_height` still work, but are now centred on the corrected plug axis.
- `ext_drop` is the extra depth below that lower axis, and its default is 0. For the same housing, use
  a value 2.33 mm smaller than before. With the default height, values above 1.67 stop the build.
- `window_clearance` no longer resizes the USB-IN window by itself. Set `opening_upstream_width` for its
  width. Its height follows from the floor and the housing.
- `opening_upstream_y` and `opening_upstream_top` are gone, and the build rejects them as unknown. The
  centre comes from the plug position in `cad/mega4_hub.py`, and the top mirrors the bottom about it.
- The `usb_a_*`, `usb_c_*` and `upstream_*` connector sizes and positions are gone, and the build
  rejects them as unknown. `usb_c_throat_*` and `upstream_web` remain. Move a USB-A or
  USB-C opening with its `opening_*` keys; change the hub itself in `cad/mega4_hub.py`.

## Hardware and assembly

The printed Mega4 build was verified with eight M2.5 × 10 mm socket-head cap
screws, four for the service floor and four at the hub risers. Check that the
floor seats flush. The table records the nominal screw lengths and engagement
in the CAD reference.

| Qty | Cap screw | Into | Engagement |
| --- | --- | --- | --- |
| 4 | M2.5 × 10 | Floor post, hub hole, riser female | 4.7 mm of 5 |
| 2 | M2.5 × 8 | +X wall bosses (Ø2.05 pilot) at X 90.72, Y 10 and 53 | 5.85 mm |
| 2 | M2.5 × 8 | Rear (−X) pads (Ø2.05 pilot) at X −0.1, Y 11 and 52 | 5.85 mm |

Floor-screw engagement is measured from the collar socket ceiling at Z −4.65. The pilots end at
Z 1.7. Cap screw lengths are under the head, and ISO 4762 screws take a 2 mm hex key.

**Tapered heads:** a head up to Ø4.6 enters the bore, but there is no matching conical seat. The
taper sinks until it meets the edge of the Ø2.9 clearance hole at Z −6.8 (Ø2.7 at Z 3.0 in the
standalone base). How deep it sits, and so the screw length and thread engagement, depends on the
actual head profile. Do not reuse the M2.5 × 12 and × 10 countersunk lengths from earlier
revisions, because they can bottom out. Before assembly, seat each screw in the loose floor and
measure the tip. It must stand less than 6.6 mm above a hub post (riser depth) and less than
6.45 mm above a floor collar (pilot depth).

- A Ø4.7 bore rises 2.7 mm from the floor bottom. A cap head bears on its ceiling at Z −6.8,
  0.2 mm recessed. The ceiling is a 4.7 mm bridge over the Ø2.9 clearance hole.
- Each floor-screw axis carries a raised collar 1.35 mm tall, from Z −6.1 to −4.75. Its
  2.05 mm of floor covers the whole Ø4.5 cap head and its Ø2.9–Ø4.5 bearing annulus.
- The collar is square, 4.6 mm across flats. Its corners taper on a cone from Ø6.0 at the
  floor top to Ø5.0 at the collar top. Its top stays 0.05 mm under the assumed 1.6 mm hub pin
  envelope (Z −4.7). It needs no cut-back where it passes under the hub edge.
- The shell has matching sockets with 0.2 mm lateral clearance and a 0.1 mm gap over each
  collar. The floor top seam carries the bearing, and the collars locate the floor laterally.
- The +X sockets open inward under the hub edge. All other socket skins are at least
  0.8 mm, except 0.68 mm at the rear-pad chamfer corners.
- Hub posts taper from Ø7.0 at the floor top to Ø6.0 at Z −4.8, below the hub underside
  envelope. They continue at Ø6.0 inside the Ø6.5 pin keepout.
- The bore is straight to the floor bottom, with no chamfer or countersink. The `cap_*` settings
  describe the bore and head. `riser_cap_screw_length` and `floor_cap_screw_length` give the
  screw lengths.

The +X bosses are limited by the hub PCB edge at X 88.5, with 0.3 mm clearance. They are 7 mm
wide in Y, so the socket walls are 1.0 mm thick. Their axis inset of 3.3 mm balances two thin
walls: 0.95 mm of floor outside the Ø4.7 bore and a 0.67 mm boss skin inside the M2.5 thread. The
rear pads leave 1.05 mm of floor outside the bore, with 2.15 mm of thread wall outward and 1.35 mm
inward.

The rear wall thickens into two pads, 3.5 mm proud of the original rear face, so the rear screws
can sit outside the hub PCB (which reaches X 3.5).

- Each pad spans Y ±4 mm about its screw at the original face, with 2 mm 45° outer chamfers.
- The pad runs full depth from the floor up to Z 2.2. Its top then slopes back at 45° and meets
  the original face at Z 5.7, so the shell still prints upright without support.
- The floor carries the same pad outline flush below.
- Inside the rear wall, each pad gains a support block from X 1.0 to 3.2, up to Z −3.65. It
  stops 0.3 mm from the hub PCB, and it closes the inner side of the collar socket.
- Both pads stay inside the flat rear face, clear of the corner arcs, the shared USB-A 4 / card
  opening and the −X LED window (Y 44.5).

1. Screw the hub to the floor posts and risers from below. Leave the screws slightly loose, as
   the manual advises.
2. Raise the floor, hub and riser stack into the shell. The fixed connectors pass up through the
   bottom-open windows, and the lips close them.
3. Fit four floor screws that let the floor seat flush. The verified build used
   M2.5 × 10 mm at the floor. In the CAD reference, the floor pilots end at Z 1.7,
   1.5 mm short of a seated 10 mm screw tip. Then snug the four M2.5 × 10 mm hub
   riser screws.
4. With the lid off, fit the Pi from above, its end ports in the +X opening as on the
   standalone case. Either thread female-bottom P33 spacers onto the riser studs, or thread
   male-bottom P33 spacers through the Pi PCB into female-to-female risers. The upper spacers
   seat on the PCB. Install the P33 board on its spacers.
5. Plug the short USB-A extension's female end onto the hub's upstream plug at +X. Loop the
   cable to a Pi USB port (USB 3 on Pi 4B and Pi 5; Pi 3B+ runs it at USB 2.0).

Follow the [52Pi P33 assembly guide](https://wiki-md.52pi.com/docs/EP-0241) for the HAT
connections. Verify thread compatibility and usable depth with your hardware.

## Limits

- Printed M2.5 threads in a Ø2.05 pilot and the 0.67 mm boss skin at the +X bosses need a test
  print. So does the Ø4.7 bore: a Ø4.6 head has only 0.05 mm of clearance per side.
- The plug envelopes are typical compact sizes and the extension housing is a photo estimate. Bulkier
  overmolds need a larger `plug_*` or `ext_*` value. Whether the female end mates fully with 8.9 mm of
  exposed plug, and whether it clears the floor, needs a hardware check.
- The collar clearances, the 1.35 mm collar under an assumed 1.6 mm pin envelope and the
  socket bridges need a test print.
- Whether the Pi port stack clears the shell while being lowered through the top mouth follows
  the standalone P33 design. Only the board outline is checked here.
- Intake slots in the floor need adhesive feet (the original design uses 4 mm silicone feet).
- The shared rear opening stops at Z 9.20, under the button frame. The card is reachable when
  port 4 has no cable; a cable in port 4 blocks it.
