"""Raspberry Pi 3 Model B+ connector dimensions in mm, RP-008337-DS-2."""

# End connectors (name, Y from PCB edge, width, depth, height).
END = (
    ("ethernet", 10.25, 16, 21.5, 13.5),
    ("usb2-0", 29, 14.6, 17.8, 16),
    ("usb2-1", 47, 14.6, 17.8, 16),
)
END_X = 3.5 + 85 + 2  # PCB edge at 88.5, body projects ~2 mm
# Side connectors (name, X from PCB edge, width, depth, projection, height).
SIDE = (
    ("micro-usb", 10.6, 8.2, 6, 1.25, 3),
    ("hdmi", 32, 14.6, 12.2, 1.5, 6.5),
)
AUDIO_X = 3.5 + 53.5
