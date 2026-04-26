"""
Centralized configuration for the video engine.
All defaults live here — no magic numbers elsewhere.
"""

DEFAULT_FPS = 24
DEFAULT_RESOLUTION = (1920, 1080)
DEFAULT_ZOOM_SPEED = 0.002
DEFAULT_FADE_DURATION = 1.0

# FFmpeg encoding defaults
VCODEC = "libx264"
PIX_FMT = "yuv420p"

# zoompan requires input image to be larger than output to allow pan/zoom room.
# This multiplier scales the image before zoompan processes it.
ZOOMPAN_INPUT_SCALE = 1.5
