"""
video_engine — FFmpeg-based video composition engine.

Usage:
    from video_engine import render_from_script, render_sequence

    # From a script.json file:
    render_from_script("script.json", "output/final.mp4")

    # From scene dicts directly:
    render_sequence(scenes, "output/final.mp4", transition="fade")
"""

from .pipeline import render_from_script, render_sequence

__all__ = ["render_from_script", "render_sequence"]
