# Board reference STEP files

These models use the same PCB datum as the case. The USB and Ethernet
edge points along +X, the HDMI edge along −Y, and the PCB underside is Z 0.
The viewer places each board using the mount datum in its case STEP. The
case generator uses the defined fit envelopes for its boolean checks.

## Raspberry Pi 5

`pi5.step` is a subset of the [official Raspberry Pi 5 STEP without graphics](https://pip.raspberrypi.com/categories/892-raspberry-pi-5).
It retains the PCB, major ports, GPIO header, microSD socket and larger
components. The PCB underside is translated to Z 0. The micro HDMI sockets
remain the surface shells from the original file. Tiny components and
graphics are omitted. See [the original MIT notice](raspberry-pi-5-license.txt).
The SHA-256 of the upstream ZIP is
`6841637b4cfa97637bf34b529bfe896f24d9634b2c40b57a156781f55d88f06f`.

## Pi 3B+ and Pi 4B

The [Pi 3B+ drawing](https://pip-assets.raspberrypi.com/categories/532-raspberry-pi-3-model-b/documents/RP-008337-DS-2-raspberry-pi-3-b-plus-mechanical-drawing.pdf)
and [Pi 4B drawing](https://pip-assets.raspberrypi.com/categories/545-raspberry-pi-4-model-b/documents/RP-008343-DS-1-raspberry-pi-4-mechanical-drawing.pdf)
give the PCB and port datums. The STEP models are original mechanical
reconstructions. The drawing fixes the external locations and specified
heights. Connector internals and undimensioned component sizes are
estimates. See `cad/legacy_pi_reference.py` for the model source.
Run `./scripts/run_cq.sh -m cad.legacy_pi_reference OUT_DIR` to regenerate
the two reference assemblies.
