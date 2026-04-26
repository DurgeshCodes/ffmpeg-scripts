"""
Transition functions: crossfade (xfade) and hard cut (concat).

Key fix: xfade offset calculation.

Given clips A (5s), B (5s), C (5s) with fade_duration=1:

  WRONG (old code):
    offset_1 = cumulative(A) - fade = 5 - 1 = 4        ✓
    cumulative = 5 + 5 = 10
    offset_2 = 10 - 1 = 9                               ✗ (too late, AB only lasts 9s total)

  CORRECT:
    offset_1 = 5 - 1 = 4                                ✓
    AB_duration = 5 + 5 - 1 = 9
    offset_2 = 9 - 1 = 8                                ✓

The rule: each xfade shortens the timeline by fade_duration.
So cumulative must subtract fade_duration after each transition.
"""

import ffmpeg

from .config import PIX_FMT, VCODEC


def crossfade_streams(
    video_paths: list[str],
    durations: list[float],
    fade_duration: float,
    output_path: str,
) -> ffmpeg.nodes.OutputStream:
    """
    Build an xfade filter chain for N clips with crossfade transitions.

    Returns an ffmpeg output stream (caller must .run() it).
    """
    if len(video_paths) != len(durations):
        raise ValueError("video_paths and durations must have same length")
    if len(video_paths) < 2:
        raise ValueError("Need at least 2 clips for crossfade")
    if fade_duration <= 0:
        raise ValueError("fade_duration must be positive")

    inputs = [ffmpeg.input(v) for v in video_paths]

    filter_chain = []
    current = "[0:v]"
    # Running offset tracks where the NEXT transition starts on the timeline.
    # After each xfade, the combined duration = sum(durations) - n_fades * fade_duration.
    running_offset = durations[0]

    for i in range(1, len(inputs)):
        next_stream = f"[{i}:v]"
        out_label = f"[v{i}]"

        offset = running_offset - fade_duration

        if offset < 0:
            raise ValueError(
                f"Transition {i}: offset={offset:.2f} is negative. "
                f"Clip durations are too short for fade_duration={fade_duration}."
            )

        filter_chain.append(
            f"{current}{next_stream}xfade=transition=fade"
            f":duration={fade_duration}:offset={offset}{out_label}"
        )

        current = out_label
        # The merged stream's duration so far:
        # previous_total + this_clip - fade_overlap
        running_offset += durations[i] - fade_duration

    filter_complex = ";".join(filter_chain)

    return ffmpeg.output(
        *inputs,
        output_path,
        **{"filter_complex": filter_complex},
        map=current,
        vcodec=VCODEC,
        pix_fmt=PIX_FMT,
    )


def concat_streams(
    video_paths: list[str],
    output_path: str,
) -> ffmpeg.nodes.OutputStream:
    """
    Hard-cut concatenation of N clips using ffmpeg concat filter.

    Returns an ffmpeg output stream (caller must .run() it).
    """
    if not video_paths:
        raise ValueError("Need at least 1 clip for concat")

    inputs = [
        ffmpeg.input(v)
        .filter("fps", fps=24)
        .filter("format", "yuv420p")
        .filter("setpts", "PTS-STARTPTS")
        for v in video_paths
    ]
    joined = ffmpeg.concat(*inputs, v=1, a=0)
    return joined.output(output_path, vcodec=VCODEC, pix_fmt=PIX_FMT)
