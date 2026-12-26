## Framing

PR #1 needs a stronger Mega4 service-floor joint and one upstream connector interface.
Extend the same enclosure to selectable Raspberry Pi and HAT combinations.

## Assumptions

- Pi 3 means Raspberry Pi 3 Model B+ (RP-008337-DS-2). It shares the 85 × 56 mm
  outline and 58 × 49 mm hole pattern with the existing boards. Include
  Mega4 on Pi 3B+ at USB 2.0 speed.
- All Mega4 versions use a short USB-A extension and share the upstream
  opening.
- Use +2 mm over the tallest USB receptacle for the photographed Waveshare
  PoE HAT (D) and +6 mm for the GeeekPi/52Pi EP-0127. Add 2 mm clearance
  above either HAT. Bare Pi 3B+ and Pi 4B use their respective Waveshare
  printed shell and lid. Use vendor CAD or dimensions and photo
  envelopes to locate the fan, with estimates identified.
- The existing P33 configuration is the Pi 5 EP-0241. Its verified assembly
  height is the starting point for that profile.

## Non-goals

- No rigid-adapter enclosure or thin port separators. Physical fit and thermal
  performance require tests on the hardware.
- No change to PR classification, merge or external GitHub publication.

## Goals

- Replace the nominal 0.7 mm floor screw-head ceiling with four raised
  tapered collars and complementary shell pockets. Aim for at least
  2.0 mm above the head under the current floor screw axes and verify
  thread engagement, joint bearing, screw fit and assembly.
- Carry one adjustable female USB-A housing and insertion sweep through
  the shell cut, above a flat floor by default. Retain a continuous bridge above
  the hub aperture and a freely removable floor.
- Decouple Pi port profiles, HAT keepouts and cover vents, and the Mega4
  chamber/floor. Generate and check all 16 board/HAT/hub configurations.
- Retain the default generator commands and existing P33 print filenames,
  give new configurations stable explicit identifiers, and build the review viewer
  from the exported parts.

## Implementation plan

Working estimate is 520 production and 225 test lines.

1. Mega4 slice: implement the reinforced joint, tapered hub mounting posts
   as clearance permits, and shared female housing passage. Test section
   thickness, cap-head fit, bearing, thread length, zero interference
   and vertical floor installation.
2. Boards slice: use board-specific exterior port and hardware envelopes
   in a common frame. Preserve the Pi 4B audio and insertion checks. Add
   Pi 3B+ micro-USB, HDMI, circular A/V and its different end-port order.
   Remove the old Pi 4B cut that merges the two openings.
3. HAT/roof slice: profile P33, Waveshare D, EP-0127 and no HAT. Alter the
   shared straight wall band to meet required HAT heights while preserving
   the lid seat. Keep a ventilated roof and test an open air path over each
   fan footprint and passive venting on the bare boards.
4. Composition and delivery: validate the matrix from one compatibility
   table, generate STEP/3MF for each configuration, verify closures and
   clearances, then publish revised print files and viewer to PR #1. Start
   Type 3 correctness and scope reviews alongside Forgejo CI.

## Measurements for implementation

- Current STEP probe at X 93, Y 30.9, Z 5.6–9.3 mm finds solid material in
  the Pi 5 shell and none in the Pi 4B shell. Current floor lip centre at
  X 93, Y 30.9 rises from the seam at Z −6.1 to Z −4.0. The old cable envelope
  was an 8.5 mm tall concentric body. Test additional lower-side depth at
  a full-seating X datum and size the lower clearance independently of the
  compact border above the connector.
- A 1.4–1.6 mm raised seat above the existing floor can provide 2.1–2.3 mm
  of material over the cap head. Use the final pocket depth and board
  underside clearance to calculate practical M2.5 engagement. The
  existing floor bearing is at Z −6.8, seam Z −6.1.
- RP-008337-DS-2 gives Pi 3B+ end-port transverse centres at 10.25 mm
  (Ethernet), 29 mm and 47 mm (USB stacks), measured from the side-port
  edge of the PCB. Both USB stacks are 16 mm above the PCB. Side centres
  from the card end are 10.6 mm (micro-USB), 32 mm (full HDMI) and
  53.5 mm (A/V). The card-side datum and mounting pattern match the
  nominal shared frame.
- Waveshare's actual D product page gives 58.90 × 54.92 mm. The wiki
  specification table appears to include copy from model B. The linked
  POE-HAT_D-20260331.stp measures 58.92 × 54.918 mm at the board outline.
  The CAD fan axis is (42.94, 27.576) in vendor XY with a 30 mm throat.
  Align it using the GPIO/PoE contacts and mounting hole before making
  final keepouts. Treat vendor STEP as measurement input, outside Git.

## Fan alignment from the supplied reference images

Waveshare D's mounted photograph identifies its lone screw as the Pi's
port-side corner on the side-I/O edge, (65, 7). Vendor local (3.5, 53)
maps to that point, with both vendor XY axes reversed in the shared frame.
The vendor fan axis (42.94, 27.576) therefore maps to about (25.56, 32.42).
The fan throat is Ø30 in its STEP. Reference: https://www.waveshare.com/wiki/PoE_HAT_(D)
and its Hardware connection photograph.

The underside GeeekPi EP-0127 photo shows three coaxial mounting points.
The lower-left photo screw by the GPIO power connector maps to (7, 56),
the upper-left to (7, 7), and the lower-right by PoE to (65, 56). Scaling
from those axes maps the image fan centre to about (31.5, 34.8). Treat this
as photo-derived and use the specified 30 × 30 mm fan footprint. Reference:
https://wiki.52pi.com/index.php/RPi_Isolated_PoE_Hat_SKU:_EP-0127

One legacy-board roof vent field can serve both fans. Cover the union of
both 30 mm footprints with positional margin and verify clear passages
over each inlet in the assembled STEP. Apply the supplied +2/+6 mm height
offsets independently of the common vent field.
