"""
Camera motion expressions for FFmpeg's zoompan filter.

x_ratio / y_ratio define the focal point (0.0–1.0) where:
  (0.5, 0.5) = center
  (0.0, 0.0) = top-left
  (1.0, 1.0) = bottom-right

The expressions clamp to valid bounds so the viewport never exceeds the image.
"""


def build_camera_expressions(
    x_ratio: float = 0.5,
    y_ratio: float = 0.5,
) -> tuple[str, str]:
    """
    Build zoompan x/y expressions that track a focal point.

    The zoompan filter's coordinate system:
      - x, y = top-left corner of the viewport
      - iw, ih = input (scaled) image dimensions
      - The viewport size is (iw/zoom, ih/zoom)

    To center the viewport on (x_ratio, y_ratio):
      x = iw * x_ratio - (iw/zoom)/2
      y = ih * y_ratio - (ih/zoom)/2

    We clamp to [0, iw - iw/zoom] so the viewport stays inside the image.
    """
    # Target position minus half-viewport, clamped to valid range
    x_expr = (
        f"min(max(iw*{x_ratio} - (iw/zoom/2), 0), iw - iw/zoom)"
    )
    y_expr = (
        f"min(max(ih*{y_ratio} - (ih/zoom/2), 0), ih - ih/zoom)"
    )
    return x_expr, y_expr
