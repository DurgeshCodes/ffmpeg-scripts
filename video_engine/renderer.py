"""
Stateless renderer: takes a scene dict, produces a video clip.

Key fix from original: zoompan `d` parameter must equal total_frames (duration * fps),
NOT `d=1`. With d=1, zoompan only outputs 1 frame per input frame — producing a
near-empty video from a still image.
"""

import ffmpeg

from .camera import build_camera_expressions
from .config import (
    DEFAULT_FPS,
    DEFAULT_RESOLUTION,
    DEFAULT_ZOOM_SPEED,
    PIX_FMT,
    VCODEC,
    ZOOMPAN_INPUT_SCALE,
)
from .utils import ensure_dir


def render_image_clip(
    image_path: str,
    output_path: str,
    duration: float,
    x_ratio: float = 0.5,
    y_ratio: float = 0.5,
    zoom_speed: float = DEFAULT_ZOOM_SPEED,
    fps: int = DEFAULT_FPS,
    resolution: tuple[int, int] = DEFAULT_RESOLUTION,
) -> str:
    """
    Render a still image into a video clip with camera motion (zoompan).

    Args:
        image_path: Path to source image.
        output_path: Where to write the .mp4 clip.
        duration: Clip length in seconds.
        x_ratio: Horizontal focal point (0.0=left, 1.0=right).
        y_ratio: Vertical focal point (0.0=top, 1.0=bottom).
        zoom_speed: Zoom increment per frame (0.002 = slow push).
        fps: Frames per second.
        resolution: Output (width, height).

    Returns:
        output_path
    """
    ensure_dir(output_path)

    width, height = resolution
    total_frames = int(duration * fps)

    x_expr, y_expr = build_camera_expressions(x_ratio, y_ratio)

    # Scale image larger than output so zoompan has room to move.
    # zoompan works on the input dimensions — if input == output, there's
    # nowhere to pan. We scale up, then zoompan crops to output size.
    scaled_w = int(width * ZOOMPAN_INPUT_SCALE)
    scaled_h = int(height * ZOOMPAN_INPUT_SCALE)

    (
        ffmpeg.input(image_path, loop=1, t=duration)
        .filter("scale", scaled_w, scaled_h)
        .filter(
            "zoompan",
            z=f"1+{zoom_speed}*on",
            x=x_expr,
            y=y_expr,
            d=total_frames,  # FIX: generate ALL frames, not just 1
            s=f"{width}x{height}",
            fps=fps,
        )
        .filter("setpts", "PTS-STARTPTS")  # normalize timestamps
        .output(
            output_path,
            vcodec=VCODEC,
            pix_fmt=PIX_FMT,
            r=fps,
            t=duration,
        )
        .overwrite_output()
        .run(quiet=True)
    )

    return output_path


def render_scene_clip(
    scene: dict,
    output_path: str,
    fps: int = DEFAULT_FPS,
    resolution: tuple[int, int] = DEFAULT_RESOLUTION,
) -> str:
    """
    Render a scene dict (matching script.json format) into a video clip.

    Extracts visual, camera, and duration info from the scene structure.
    """
    image_path = scene["visual"]["path"]
    duration = scene["duration"]  # must be resolved before calling this

    camera = scene.get("camera", {})
    x_ratio = camera.get("x_ratio", 0.5)
    y_ratio = camera.get("y_ratio", 0.5)
    zoom_speed = camera.get("zoom_speed", DEFAULT_ZOOM_SPEED)

    return render_image_clip(
        image_path=image_path,
        output_path=output_path,
        duration=duration,
        x_ratio=x_ratio,
        y_ratio=y_ratio,
        zoom_speed=zoom_speed,
        fps=fps,
        resolution=resolution,
    )
