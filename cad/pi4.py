"""Raspberry Pi 4 Model B connector dimensions in mm, RP-008343-DS-1."""

# End connectors (name, Y from PCB edge, width, depth, height).
END = (
    ("usb2", 9, 14.6, 17.8, 16),
    ("usb3", 27, 14.6, 17.8, 16),
    ("ethernet", 45.75, 16, 21.5, 13.5),
)
END_X = 91.5
# Side connectors (name, X from PCB edge, width, depth, projection, height).
SIDE = (
    ("usb-c", 11.2, 9, 7.5, 1.25, 3.2),
    ("hdmi-0", 26, 7.4, 8, 1.5, 3),
    ("hdmi-1", 39.5, 7.4, 8, 1.5, 3),
)
AUDIO_X = 3.5 + 54
