import ffmpeg
import subprocess


# =========================
# CONFIG
# =========================
DEFAULT_FPS = 24
DEFAULT_RESOLUTION = (1280, 720)


# =========================
# CAMERA
# =========================
def build_camera_expressions(x_ratio: float, y_ratio: float):
    x_expr = f"iw*{x_ratio} - (iw/zoom/2)"
    y_expr = f"ih*{y_ratio} - (ih/zoom/2)"
    return x_expr, y_expr


# =========================
# CLIP RENDERING
# =========================
def render_image_clip(
    image_path: str,
    output_path: str,
    duration: float,
    camera=(0.5, 0.5),
    zoom_speed=0.002,
    fps=DEFAULT_FPS,
    resolution=DEFAULT_RESOLUTION,
):
    width, height = resolution
    x_ratio, y_ratio = camera

    x_expr, y_expr = build_camera_expressions(x_ratio, y_ratio)

    (
        ffmpeg.input(image_path, loop=1, t=duration)
        .filter("scale", width, height)
        .filter(
            "zoompan",
            z=f"1+{zoom_speed}*on",
            x=x_expr,
            y=y_expr,
            d=1,
            s=f"{width}x{height}",
            fps=fps,
        )
        .output(
            output_path,
            vcodec="libx264",
            pix_fmt="yuv420p",
            r=fps,
            t=duration,
        )
        .overwrite_output()
        .run()
    )

    return output_path


# =========================
# TRANSITIONS (CORRECT WAY)
# =========================
def crossfade_streams(video_paths, durations, fade_duration, output_path):
    inputs = [ffmpeg.input(v) for v in video_paths]

    filter_chain = []
    current = "[0:v]"
    cumulative = durations[0]

    for i in range(1, len(inputs)):
        next_stream = f"[{i}:v]"
        out = f"[v{i}]"

        offset = cumulative - fade_duration

        filter_chain.append(
            f"{current}{next_stream}xfade=transition=fade:duration={fade_duration}:offset={offset}{out}"
        )

        current = out
        cumulative += durations[i]

    filter_complex = ";".join(filter_chain)

    return ffmpeg.output(
        *inputs,
        output_path,
        filter_complex=filter_complex,
        map=current,
        vcodec="libx264",
        pix_fmt="yuv420p",
    )


def concat_streams(video_paths, output_path):
    inputs = [ffmpeg.input(v) for v in video_paths]

    joined = ffmpeg.concat(*inputs, v=1, a=0)

    return joined.output(output_path, vcodec="libx264", pix_fmt="yuv420p")


# =========================
# PIPELINE
# =========================
def render_sequence(
    scenes,
    output_path,
    transition=None,
    fade_duration=1,
    fps=DEFAULT_FPS,
    resolution=DEFAULT_RESOLUTION,
):
    video_paths = []
    durations = []

    # Step 1: render clips
    for i, scene in enumerate(scenes):
        out = f"output/clip_{i}.mp4"

        render_image_clip(
            image_path=scene["image"],
            output_path=out,
            duration=scene["duration"],
            camera=scene.get("camera", (0.5, 0.5)),
            fps=fps,
            resolution=resolution,
        )

        video_paths.append(out)
        durations.append(scene["duration"])

    # Step 2: combine clips
    if transition == "fade":
        (
            crossfade_streams(
                video_paths,
                durations,
                fade_duration,
                output_path,
            )
            .overwrite_output()
            .run()
        )
    else:
        (concat_streams(video_paths, output_path).overwrite_output().run())

    return output_path


# =========================
# DEBUG UTILS
# =========================
def get_video_duration(video_path):
    result = subprocess.run(
        [
            "ffprobe",
            "-i",
            video_path,
            "-show_entries",
            "format=duration",
            "-v",
            "quiet",
            "-of",
            "csv=p=0",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    return float(result.stdout.strip())


# =========================
# TEST RUN
# =========================
if __name__ == "__main__":
    scenes = [
        {"image": "assets/img1.png", "duration": 3, "camera": (0.5, 0.5)},
        {"image": "assets/img1.png", "duration": 4, "camera": (0.2, 0.5)},
        {"image": "assets/img1.png", "duration": 2, "camera": (0.8, 0.5)},
    ]

    output = render_sequence(
        scenes,
        output_path="final.mp4",
        transition="fade",
        fade_duration=1,
    )

    duration = get_video_duration(output)

    expected = sum(s["duration"] for s in scenes) - (len(scenes) - 1) * 1

    print(f"---Expected duration: {expected:.2f} sec---")
    print(f"---Actual duration:   {duration:.2f} sec---")
