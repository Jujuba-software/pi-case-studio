## Framing

The roof height follows the chosen HAT, and the original grille vents the
common chamber. A bare Pi 3B+ or Pi 4B uses the same printed parts as its
Waveshare configuration.

## Assumptions

- In the case coordinates the tallest USB stack reaches Z 26.1 mm.
  With the measured HAT offsets and a 2 mm allowance, the Waveshare
  and GeeekPi roofs start at Z 30.1 and Z 34.1 respectively.
- The Waveshare fan axis is at (25.56, 32.42) with a 30 mm throat. The
  mounted vendor STEP uses a 180° rotation about Z and a translation
  of (68.5, 60, 25.611). Above Z 27.2, the remaining component is inboard
  at X 62.34–64.96 and Y 18.4–24.2. [Waveshare PoE HAT (D)](https://www.waveshare.com/wiki/PoE_HAT_(D))
- The GeeekPi fan centre is estimated at (31.5, 34.8) from the
  mounting holes in the supplied underside photo. The fan footprint is
  30 × 30 mm. The board outline and top component band are photo-derived.
  [GeeekPi EP-0127](https://wiki.52pi.com/index.php/RPi_Isolated_PoE_Hat_SKU:_EP-0127)
- Pi 5 with P33 uses the existing increase in height from `params.toml`.
  Bare Pi 5 uses the 30.1 mm roof underside.

## Non-goals

Physical fit and cooling performance require hardware tests. The P33
profile carries forward its existing headroom and grille.

## Goals

- Leave 2 mm above the nominal tallest Waveshare and GeeekPi components.
- Keep the original lid seat, the Mega4 floor interface and the open port row.
- Maintain roof openings above both fan footprints. A 1 mm grid found
  about 36% direct opening over Waveshare and 39% over GeeekPi.

## Reference models

`cad/hat_reference.py` builds each HAT and its M2.5 posts from original
solids. The posts stand on the Pi PCB, whose top is at Z 10.1. The dimensions
come from the vendor sources below.

| HAT | Posts | Post length | PCB underside | Highest part | Room to the roof |
| --- | --- | --- | --- | --- | --- |
| P33 (EP-0241) | 4 | 17 mm | Z 27.1 | Z 39.5, transformer | 8.25 mm |
| Waveshare PoE HAT (D) | 1 | 14 mm | Z 24.1 | Z 28.19, power component | 1.91 mm |
| GeeekPi EP-0127 | 3 | 8 mm | Z 18.1 | Z 32.1, transformer | 2.0 mm |

**P33.** 52Pi's parts photo lists 17 mm posts, and its board photo gives
88 × 56 mm. [Core Electronics](https://core-electronics.com.au/52pi-p33-m2-nvme-poe-plus-hat-raspberry-pi-5.html)
lists 19 mm. A camera fit to 52Pi's assembly photo puts the screw heads about
19.1 mm above the Pi. That agrees with 17 mm posts under a 1.6 mm PCB. Check
the posts in your kit: 19 mm posts would raise the HAT by 2 mm and still leave
6.25 mm. Component positions are scaled from the front photo, good to about
0.5 mm. The transformer height is set from 52Pi's 31 mm stack height, and the
other heights are estimates.
[EP-0241 wiki](https://wiki.52pi.com/index.php?title=EP-0241) ·
[Archived copy](https://web.archive.org/web/20251229094942/https://wiki.52pi.com/index.php?title=EP-0241)

The four top bolts follow the kit's M2.5 × 4 mm screws. A plain Ø2.5 shaft
passes through the PCB and 2.4 mm into each post. The Ø5 × 1.6 mm head and its
cross recess are indicative. The screws are shown in steel for contrast,
although the kit's are black.

**Waveshare PoE HAT (D).** The outline, post, fan, transformer and main parts
are measured from the vendor STEP named in [the case design](configurable-case.md).
The 14 mm post seats the HAT 0.09 mm above the fitted offset used by the
clearance boxes, so the nominal room is 1.91 mm.

**GeeekPi EP-0127.** The outline and parts are scaled from the vendor's top and
underside photos, good to about 0.7 mm. The 8 mm post is an estimate: a camera
fit puts the top of the HAT PCB 9.4 to 10.2 mm above the Pi. The transformer
top is set to the measured 6 mm above the USB stack. It reaches X 68.05, past
the X 65 edge of the upper clearance box. The generator checks the detailed
body against the printed parts. [EP-0127 wiki](https://wiki.52pi.com/index.php/EP-0127) ·
[Archived copy](https://web.archive.org/web/20210916214020/https://wiki.52pi.com/index.php/EP-0127)

Omitted: fan leads, the P33 PCIe ribbon, an SSD, the screws under the Pi,
markings and most small passives. Lead shapes, header heights and fan blades
are representative. Do not derive a plug or screw fit from them.
