## Framing

The Pi 3 Model B+ and Pi 4 Model B share a case datum but need different
port openings. Physical fit is unverified.

## Assumptions

Use the nominal 85 × 56 mm PCB at (3.5, 3.5), with the 58 × 49 mm mounting
pattern and PCB top at Z 10.1 mm. Mega4 uses 10 mm risers and a short
USB-A extension. The Pi 3B+ host runs at USB 2.0 speed.

## Non-goals

The envelopes omit connector internals, cable overmolds and custom PCB
offsets or riser sizes.

## Goals

Keep the common floor, mounting seats, hub access and web above the hub
opening. Allow the side jacks to roll into position before securing the
board. Match the lid step to Ethernet at either end of the connector row.

## Pi 3B+ port layout

Raspberry Pi drawing RP-008337-DS-2 locates Ethernet at Y 10.25 and
the two USB stacks at Y 29 and 47, measured from the side-I/O edge.
The 13.5 mm Ethernet and 16 mm USB heights fit the Pi 5 lid step.
From the card end, micro-USB is at X 10.6, full-size HDMI at X 32
and A/V at X 53.5. HDMI is 6.5 mm high. The 3 mm micro-USB height,
body footprints and projections are estimates from the outlines.
The front faces project about 2 mm beyond the PCB to case X 90.5.

## Pi 4B port layout

Dimensions below are in mm relative to the PCB corner, from the
[Pi 4B drawing](https://pip-assets.raspberrypi.com/categories/545-raspberry-pi-4-model-b/documents/RP-008343-DS-1-raspberry-pi-4-mechanical-drawing.pdf).
Heights are above the PCB. Body widths, depths and projections are estimates
scaled from the outlines. The audio axis follows the drawing's 7 and 7.5 mm
offsets from HDMI 1.

| Face | Connector | Axis | Body height |
| --- | --- | --- | --- |
| +X | USB 2, USB 3 | Y 9, 27 | 16 |
| +X | Ethernet | Y 45.75 | 13.5 |
| −Y | USB-C | X 11.2 | 3.2 |
| −Y | micro HDMI 0, 1 | X 26, 39.5 | 3 |
| −Y | 3.5 mm A/V | X ≈54 | 6 |

The [Pi 5 drawing](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf)
puts Ethernet at Y 10.2 and USB at 29.1 and 47. The Pi 4 lid moves the low
ceiling to the high-Y end. Both ceilings leave 0.65 mm above the nominal
port bodies. The side wall keeps the shared recessed pocket and the two
shortened vents beside the jack.

Look straight into the port row with the PCB at the bottom. Ethernet is on
the left for the Pi 3B+ and Pi 5, and on the right for the Pi 4B. This is the
orientation of the viewer's **Front I/O** preset.

## Board models in the fit check

Every assembly, with or without the hub, includes the Pi PCB and simplified
connector bodies. The generator stops if one overlaps a printed part by more
than 0.01 mm³. The bodies are also in the assembly STEP files, named by board,
for example `pi5-pcb` and `pi5-usb-0`.

Pi 5 port axes, the 3 mm end projection and the HDMI height are dimensioned
in the drawing above. The other sizes are estimates from its outlines and
Raspberry Pi's [STEP model](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-010083-CA-1-rpi-5%203D%20STEP%20-%20No%20Graphics%20small%20file.zip).
The viewer shows the [board reference STEP files](../source/boards/README.md)
positioned on the PCB seat from each assembly.
In nominal CAD the closest gaps to the shell are:

| Pi 5 body | Gap (mm) |
| --- | --- |
| Ethernet and USB faces to the front sill | 0.02 |
| HDMI | 0.03 |
| USB-C | 0.15 |

These gaps are smaller than print and board tolerances, so a passing check
does not prove a physical fit. In the STEP model the Ethernet shield projects
3.05 mm. With that board seated at Z 8.5 mm, the shield overlaps the sill
by 0.03 mm (0.1 mm³). The other STEP connector bodies clear. Check the
Ethernet end when fitting a Pi 5.

The bodies omit the USB spring tips and HDMI shield flares. GPIO pins, chips,
the power button, the card socket, solder joints and cable overmolds are also
not modeled. With custom Mega4 PCB offsets, the Pi 5 ports move with the PCB
and the build stops if they hit the shell. Pi 3B+ and Pi 4B ports stay at the
standard position.

## Rear indicators and power button

The clear MMU windows lie in the rear wall at the side-emitting LED axes.
The table uses board coordinates plus the 3.5 mm case offset. Window
centres are 0.5 mm above the installed PCB top.

| Board | Case Y centres (mm) | Placement source |
| --- | --- | --- |
| Pi 3B+ | 11.40, 15.00 | [Pi 3B+ drawing](https://pip-assets.raspberrypi.com/categories/532-raspberry-pi-3-model-b/documents/RP-008337-DS-2-raspberry-pi-3-b-plus-mechanical-drawing.pdf), scaled from the LED outlines |
| Pi 4B | 11.35, 14.95 | [Pi 4B drawing](https://pip-assets.raspberrypi.com/categories/545-raspberry-pi-4-model-b/documents/RP-008343-DS-1-raspberry-pi-4-mechanical-drawing.pdf), scaled from the LED outlines |
| Pi 5 | 16.80 | [Pi 5 reference STEP](https://pip.raspberrypi.com/categories/892-raspberry-pi-5), component OBJ5148 |

The Pi 5 button retains its round Ø3.6 opening and square guide. The
recess roof slopes up inward at 45°, and the guide roof is pitched
across the opening for upright printing. The Pi 3B+
and Pi 4B versions close the inherited switch opening.

## Shared A/V clearance

The **Ø7.8 mm** bore is at case X 57.0 on Pi 3B+ and X 57.5 on Pi 4B.
Its axis at Z 13.1 leaves the shell below Z 9.2 intact. [Raspberry Pi’s Pi 4B port guide](https://www.raspberrypi.com/documentation/computers/sbcs.html)
specifies a 3.5 mm four-pole TRRS plug. That size describes the shaft.
The drawing shows a 6 mm high jack and its outline scales to about 6 mm
across at the nose. The model assumes a centered Ø6 mm collar projecting
2.5 mm beyond the PCB and a 7 × 12.5 × 6 mm body behind it. The collar
face sits 1 mm inside the exterior. A compact Ø7.5 mm plug barrel has
0.15 mm nominal radial clearance to reach that face. Check your plug and
the actual collar before printing.

## Install the Pi first

A straight drop traps the side connectors against the wall before the PCB seats. The Pi 4 shell
removes the inside R2 fillet beside USB 2 above the sill to allow a tilt.
The exterior corner is unchanged. Use the following order in place of the Pi 5
assembly sequence.

1. Leave the lid, floor assembly, cables and microSD card out.
   Hold the Pi with its USB stacks toward +X. Raise the GPIO edge
   toward +Z by about 24° around the long axis. Keep the underside of
   that edge about 0.5 mm from the +Y wall and the rear PCB edge about
   0.65 mm from the flat −X wall.
2. Lower the tilted Pi through the top until the underside at the jack
   edge reaches Z 8.5 mm, the riser seating height. Roll the GPIO
   edge down, maintaining its gap to the +Y wall and the jack edge's
   height. The side connectors swing into their openings.
3. With the Pi level, slide it 0.5 mm toward the jacks (−Y) and 0.35 mm
   toward the front (+X). On a standalone base, secure the board to the
   posts. For Mega4, support it in this position while raising
   the assembled floor, hub and risers straight up from below. Align all
   four studs with the holes before seating the Pi. A second pair of
   hands may help. Do not pull a misaligned stack together with screws.
4. For Mega4, secure the floor as in [the Mega4 instructions](mega4.md), then fit
   the short extension before closing the lid.

These offsets describe a nominal CAD path. The test bounds the continuous
drop, roll and slide of the rounded PCB and the connector bodies, then
checks the hub and stud sweep against the seated board and connectors.
For the jack, the test compares clearance at half-degree intervals with an
upper bound on travel between samples. The straight bore needs no extra
inside relief in this model. Contact at the riser seats is allowed.
Real tolerances, solder, underside components and access for fingers
still need a physical fit check.

Check cable shoulders at the recessed side ports and confirm microSD
insertion and removal before final assembly. The rear slot comes from
the shared shell. Card reach and socket depth have not been measured.
