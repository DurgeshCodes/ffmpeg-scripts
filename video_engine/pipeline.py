"""
Pipeline: orchestrates the full render from scenes → clips → final video.

Reads the script.json scene format natively.
Phase 1: duration is explicit per scene.
Phase 2: duration will come from audio.
"""

import json
import logging
import os

from .config import DEFAULT_FADE_DURATION, DEFAULT_FPS, DEFAULT_RESOLUTION
from .renderer import render_scene_clip
from .transitions import concat_streams, crossfade_streams
from .utils import ensure_dir, get_media_duration, validate_scene

logger = logging.getLogger(__name__)


def _resolve_duration(scene: dict) -> float:
    """
    Resolve scene duration.

    Priority:
      1. scene["duration"] (explicit override)
      2. scene["audio"]["path"] (probe audio length) — Phase 2
      3. raise
    """
    if "duration" in scene:
        return float(scene["duration"])

    audio = scene.get("audio", {})
    audio_path = audio.get("path")
    if audio_path and os.path.isfile(audio_path):
        dur = get_media_duration(audio_path)
        logger.info(f"[{scene.get('id', '?')}] Duration from audio: {dur:.2f}s")
        return dur

    raise ValueError(
        f"[{scene.get('id', '?')}] Cannot determine duration. "
        "Provide 'duration' or a valid 'audio.path'."
    )


def render_sequence(
    scenes: list[dict],
    output_path: str,
    transition: str | None = None,
    fade_duration: float = DEFAULT_FADE_DURATION,
    fps: int = DEFAULT_FPS,
    resolution: tuple[int, int] = DEFAULT_RESOLUTION,
    tmp_dir: str = "output/clips",
) -> str:
    """
    Render a list of scenes into a final composed video.

    Args:
        scenes: List of scene dicts (script.json format).
        output_path: Final output video path.
        transition: "fade" for crossfade, None for hard cut.
        fade_duration: Crossfade overlap in seconds.
        fps: Frames per second.
        resolution: Output (width, height).
        tmp_dir: Directory for intermediate clip files.

    Returns:
        output_path
    """
    if not scenes:
        raise ValueError("No scenes to render")

    ensure_dir(output_path)
    os.makedirs(tmp_dir, exist_ok=True)

    clip_paths = []
    durations = []

    # Step 1: Resolve durations & validate
    for i, scene in enumerate(scenes):
        validate_scene(scene, i)
        scene["duration"] = _resolve_duration(scene)

    print("\n--- SCENE DURATIONS ---")
    for s in scenes:
        print(s["id"], s["duration"])

    # Step 2: Render individual clips
    for i, scene in enumerate(scenes):
        scene_id = scene.get("id", f"scene_{i}")
        clip_path = os.path.join(tmp_dir, f"{scene_id}.mp4")

        logger.info(
            f"Rendering [{scene_id}] " f"({scene['duration']:.1f}s) → {clip_path}"
        )

        render_scene_clip(
            scene=scene,
            output_path=clip_path,
            fps=fps,
            resolution=resolution,
        )
        actual = get_media_duration(clip_path)
        print(
            f"CLIP GENERATED: {clip_path} | expected={scene['duration']} | actual={actual:.2f}"
        )

        clip_paths.append(clip_path)
        durations.append(scene["duration"])

    # Step 3: Combine clips
    if len(clip_paths) == 1:
        # Single clip — just copy/rename
        import shutil

        ensure_dir(output_path)
        shutil.copy2(clip_paths[0], output_path)
        logger.info(f"Single scene → {output_path}")
    elif transition == "fade":
        logger.info(
            f"Crossfading {len(clip_paths)} clips "
            f"(fade={fade_duration}s) → {output_path}"
        )
        (
            crossfade_streams(clip_paths, durations, fade_duration, output_path)
            .overwrite_output()
            .run(quiet=True)
        )
    else:
        logger.info(f"Concatenating {len(clip_paths)} clips → {output_path}")
        (concat_streams(clip_paths, output_path).overwrite_output().run(quiet=True))

    logger.info(f"✓ Final video: {output_path}")
    return output_path


def render_from_script(
    script_path: str,
    output_path: str = "output/final.mp4",
    tmp_dir: str = "output/clips",
) -> str:
    """
    Load a script.json file and render the full video.

    Reads meta (fps, resolution) and scenes, then calls render_sequence.
    """
    with open(script_path, "r") as f:
        script = json.load(f)

    meta = script.get("meta", {})
    fps = meta.get("fps", DEFAULT_FPS)

    # Parse aspect_ratio to resolution (default 1920x1080)
    resolution = DEFAULT_RESOLUTION
    aspect = meta.get("aspect_ratio", "16:9")
    if aspect == "16:9":
        resolution = (1920, 1080)
    elif aspect == "9:16":
        resolution = (1080, 1920)
    elif aspect == "1:1":
        resolution = (1080, 1080)

    scenes = script.get("scenes", [])
    if not scenes:
        raise ValueError("Script has no scenes")

    # Determine transition from first scene (or None)
    # In Phase 3 (Timeline Engine), each transition will be per-scene.
    first_transition = scenes[0].get("transition", {})
    transition_type = first_transition.get("type")
    fade_duration = first_transition.get("duration", DEFAULT_FADE_DURATION)

    return render_sequence(
        scenes=scenes,
        output_path=output_path,
        transition=transition_type,
        fade_duration=fade_duration,
        fps=fps,
        resolution=resolution,
        tmp_dir=tmp_dir,
    )
