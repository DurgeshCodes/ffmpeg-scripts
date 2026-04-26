import os
from video_engine import render_from_script, render_sequence
from video_engine.utils import get_media_duration


def test_from_script():
    print("\n🚀 Running: render_from_script()\n")

    script_path = "script.json"
    output_path = "output/final_from_script.mp4"

    if not os.path.exists(script_path):
        print("❌ script.json not found")
        return

    render_from_script(script_path, output_path)

    duration = get_media_duration(output_path)
    print(f"✅ Output: {output_path}")
    print(f"⏱ Duration: {duration:.2f} sec")


def test_manual_scenes():
    print("\n🚀 Running: render_sequence() (manual scenes)\n")

    scenes = [
        {
            "id": "scene_1",
            "visual": {
                "type": "image",
                "path": "assets/img1.png",
            },
            "camera": {
                "x_ratio": 0.5,
                "y_ratio": 0.5,
            },
            "duration": 3,  # temporary (until audio phase)
        },
        {
            "id": "scene_2",
            "visual": {
                "type": "image",
                "path": "assets/img1.png",
            },
            "camera": {
                "x_ratio": 0.2,
                "y_ratio": 0.5,
            },
            "duration": 4,
        },
    ]

    output_path = "output/final_manual.mp4"

    render_sequence(
        scenes,
        output_path=output_path,
        transition="fade",
        fade_duration=1,
    )

    duration = get_media_duration(output_path)
    print(f"✅ Output: {output_path}")
    print(f"⏱ Duration: {duration:.2f} sec")


if __name__ == "__main__":
    print("\n==============================")
    print("🎬 VIDEO ENGINE TEST RUN")
    print("==============================")

    # Ensure output folder exists
    os.makedirs("output", exist_ok=True)

    # Run tests
    # test_manual_scenes()
    test_from_script()

    print("\n🎉 Done!\n")
