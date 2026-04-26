"""
Utility functions: probing, validation, path helpers.
"""

import os
import subprocess


def get_media_duration(path: str) -> float:
    """Get duration of a media file (video or audio) via ffprobe."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Media file not found: {path}")

    result = subprocess.run(
        [
            "ffprobe",
            "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "csv=p=0",
            "-i", path,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {path}: {result.stderr.strip()}")

    raw = result.stdout.strip()
    if not raw:
        raise RuntimeError(f"ffprobe returned empty duration for {path}")

    return float(raw)


def validate_scene(scene: dict, index: int) -> None:
    """Validate a scene dict has required fields."""
    scene_id = scene.get("id", f"scene_{index}")

    visual = scene.get("visual")
    if not visual or not visual.get("path"):
        raise ValueError(f"[{scene_id}] Missing visual.path")

    if not os.path.isfile(visual["path"]):
        raise FileNotFoundError(
            f"[{scene_id}] Visual file not found: {visual['path']}"
        )

    # Phase 1: duration must be provided explicitly
    # Phase 2: will derive from audio
    if "duration" not in scene and "audio" not in scene:
        raise ValueError(
            f"[{scene_id}] Must have either 'duration' or 'audio' (Phase 2+)"
        )


def ensure_dir(path: str) -> None:
    """Create parent directories for a file path if they don't exist."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
