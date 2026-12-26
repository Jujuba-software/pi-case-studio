# Raspberry Pi Case Studio

A family of vented cases for the Raspberry Pi 3B+, 4B and 5, with room for
optional PoE HATs and a UUGear Mega4 USB hub. The Pi 5 P33 variant also houses
an NVMe SSD.

The base and grille lid are adapted from **jeepers01**’s original
[Raspberry Pi 5 PCIe NVMe Case for Waveshare M.2 HAT+](https://www.thingiverse.com/thing:6489077).
See the [model attribution and license](MODEL-LICENSE.md).

The browser-based Case Studio follows the [hwkit](https://codeberg.org/AlexanderSidorenko/hwkit)
approach to interactive hardware previews.

[Print-ready 3MFs](output/3mf) · [Native STEP models](output/step) ·
[Run Case Studio locally](#browser-case-generator)

## Completed build photos

### Pi 4B with Mega4

Raspberry Pi 4B with a Waveshare PoE HAT (D), Mega4 USB hub and a two-color
`RPI4-42` lid.

| Assembled case | PoE HAT and hub ports |
| --- | --- |
| ![Assembled Pi 4B enclosure with orange RPI4-42 lid text and the Mega4 bridge](docs/photos/pi4b-mega4-assembled.webp) | ![Waveshare PoE HAT and fan inside the enclosure, with four Mega4 USB ports visible](docs/photos/pi4b-mega4-poe-hat.webp) |

| Power and display ports | Mega4 USB bridge |
| --- | --- |
| ![Side view showing USB-C, micro-HDMI and the round audio jack](docs/photos/pi4b-mega4-side-ports.webp) | ![Lid-off view showing the Pi 4B Ethernet and USB stacks with the Mega4 bridge installed](docs/photos/pi4b-mega4-usb-bridge.webp) |

### Pi 3B+

Raspberry Pi 3B+ with a fan-cooled PoE HAT and a two-color `RPI3-42` lid.

| Assembled case | PoE HAT and side ports | Ethernet and USB ports |
| --- | --- | --- |
| ![Assembled Pi 3B+ enclosure with orange RPI3-42 lid text](docs/photos/pi3b-plus-assembled.webp) | ![Pi 3B+ with the lid off, showing the PoE HAT fan, microSD opening and side ports](docs/photos/pi3b-plus-poe-hat.webp) | ![Pi 3B+ with the lid off, showing its Ethernet jack and two USB stacks](docs/photos/pi3b-plus-end-ports.webp) |

### Pi 5 with P33

Raspberry Pi 5 with a P33 PoE and NVMe HAT, an installed SSD and a two-color
`RPI5-03` lid.

| Assembled case | SSD and side ports | SSD, Ethernet and USB ports |
| --- | --- | --- |
| ![Assembled Pi 5 enclosure with orange RPI5-03 lid text](docs/photos/pi5-assembled.webp) | ![Pi 5 with the lid off, showing the SSD above the USB-C and micro-HDMI ports](docs/photos/pi5-side-ports.webp) | ![Pi 5 with the lid off, showing the SSD, Ethernet jack and two USB stacks](docs/photos/pi5-ssd-and-end-ports.webp) |

*The build photos are AI-retouched for studio lighting and backgrounds. Small
hardware and surface details may differ. SSD labels were obscured. See the CAD
previews for enclosure geometry.*

## CAD previews

| Pi 5 with P33 | Pi 4B with Waveshare and Mega4 |
| --- | --- |
| ![CAD preview of the Pi 5 P33 enclosure](output/previews/p33-assembled.webp) | ![CAD preview of the Pi 4B with its Waveshare HAT and Mega4 hub](output/previews/pi4b-waveshare-mega4.webp) |

| Pi 3B+ with GeeekPi and Mega4 | Mega4 service floor |
| --- | --- |
| ![CAD preview of the Pi 3B+ with its GeeekPi HAT and Mega4 hub](output/previews/pi3b-plus-geeekpi-mega4.webp) | ![CAD preview of the reinforced Mega4 service floor](output/previews/p33-mega4-floor.webp) |

## Compatibility at a glance

| Board | HAT choices | Hub choices |
| --- | --- | --- |
| Pi 5 | Bare board or 52Pi P33 (EP-0241) | None or Mega4 |
| Pi 4B | Bare board, Waveshare PoE HAT (D), or GeeekPi EP-0127 | None or Mega4 |
| Pi 3B+ | Bare board, Waveshare PoE HAT (D), or GeeekPi EP-0127 | None or Mega4 at USB 2.0 speed |

The Pi 3B+ and Pi 4B bare-board builds share the Waveshare shell and lid. The
GeeekPi and P33 variants use taller shells. See the
[HAT dimensions and clearances](docs/hats.md).

For a Mega4 build, use a short USB-A male-to-female extension. The stock rigid
bridge is modeled about 2 mm off-axis on the Pi 3B+ and Pi 5. See the
[Mega4 port dimensions](docs/mega4.md#windows-lips-and-envelopes).

## Fasteners

Use flat-bearing M2.5 socket-head cap screws (ISO 4762) for the case. The
verified Mega4 build uses eight M2.5 × 10 mm screws and four 10 mm M2.5
risers. Use the mounting hardware for your chosen HAT.
See the [Mega4 fastener notes](docs/mega4.md#hardware-and-assembly).

## 3D printing guide

Print a shell and lid from the [3MF files](output/3mf) in their supplied
orientations. For Mega4, use the matching `-base-mega4.3mf` and the shared
`mega4-floor.3mf`. The `print_files` lists in the
[configuration index](output/configurations.json) name the parts for each build.

### MMU printing and LED windows

Import the base 3MF as one multi-part object. On an MMU or toolchanger, assign
opaque filament to **Opaque shell** and transparent filament to **Clear LED windows**.
Use the same polymer for both. For single-filament printing, assign both parts
to the same filament. For two-color lids exported from Case Studio, assign a
second filament to the logo or text inlay.

Pi 3B+ and Pi 4B have two rear status windows. Pi 5 has one dual-color status
window beside the power button. Mega4 adds one window per downstream USB port.

Set `led_windows = false` under `[mega4]` to omit the four hub windows. The
board status windows are included in both the standalone and Mega4 bases.

## Regenerating CAD and print files

On machines with Nix, run these commands from the repository root.

```sh
nix run .#setup
nix run .#all
nix run .#test
```

On a regular Python 3.11+ installation with CadQuery’s platform libraries, use the portable runner.

```sh
./scripts/run_cq.sh --setup
./scripts/run_cq.sh scripts/generate.py
./scripts/run_cq.sh -m unittest discover -s tests
```

Adjust the named dimensions in [params.toml](params.toml). Use
`--params path/to/params.toml` and `--out-dir path/to/output` to build a
variant without overwriting these files. `nix run .#3mf` and
`nix run .#step` build one format at a time. The default build exports all
16 configurations. To generate one:

```sh
nix run .#all -- --board pi4b --hat waveshare --hub mega4 --out-dir ./build/pi4b
```

Use `--hub none` for the stand-alone base. Run `nix run .#all -- --help` for
the allowed selectors. A selection with no compatible configurations exits
with an error.

## Browser case generator

The hosted build will be available on [Jujuba Software](https://jujubasoftware.com/open-source/hardware/raspberry-pi-case-studio/studio/).

To run it locally with Nix, run these commands from the repository root.

```sh
nix run .#setup
nix develop --command npm --prefix web ci --ignore-scripts
nix develop --command npm --prefix web run build -- "$PWD/web/dist"
nix develop --command python -m http.server 8000 --bind 127.0.0.1 --directory web/dist
```

Open [localhost:8000](http://localhost:8000/) once the server starts.

## Files

- [output/3mf](output/3mf) contains individual slicer-ready parts in print orientation.
- [output/step/parts](output/step/parts) contains editable individual solids in their assembly positions.
- [output/step](output/step) contains one STEP assembly for each case version. The Mega4 assembly also shows the board and riser layout.

The generator reads the original STEP files under [source/](source)
and writes 3MF and STEP from the resulting OpenCASCADE solids. For 3MF, the
mesher splits the periodic faces on a copy when it encounters the original
conical mounting-boss seam. The native STEP retains the analytic surfaces.
