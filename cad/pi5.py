"""Raspberry Pi 5 connector dimensions in mm, from the mechanical drawing.

Axes, the 3 mm end projection and the HDMI height are dimensioned. Other sizes are
estimates from the drawing outlines and the official STEP. See docs/pi4-fit.md.
"""

# End connectors (name, Y from PCB edge, width, depth, height).
END = (
    ("ethernet", 10.2, 16, 21.6, 13.9),
    ("usb-0", 29.1, 14.6, 17.7, 16.4),
    ("usb-1", 47, 14.6, 17.7, 16.4),
)
END_X = 3.5 + 85 + 3
# Side connectors (name, X from PCB edge, width, depth, projection, height).
SIDE = (
    ("usb-c", 11.2, 8.9, 7.3, 1.3, 3.3),
    ("hdmi-0", 25.8, 6.5, 8.5, 1.65, 3.4),
    ("hdmi-1", 39.2, 6.5, 8.5, 1.65, 3.4),
)
AUDIO_X = None  # no A/V jack
