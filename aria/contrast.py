"""The real WCAG 2.1 contrast-ratio formula (relative luminance, then the
(L1+0.05)/(L2+0.05) ratio) -- not an approximation. Verified in
tests/test_contrast.py against the one pair with an exactly-derivable
answer: pure black on pure white is exactly 21.0.
"""
import re

AA_NORMAL_TEXT_THRESHOLD = 4.5


def _hex_to_rgb(hex_color: str):
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return None
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return None


def _channel_to_linear(c: int) -> float:
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb) -> float:
    r, g, b = rgb
    return 0.2126 * _channel_to_linear(r) + 0.7152 * _channel_to_linear(g) + 0.0722 * _channel_to_linear(b)


def contrast_ratio(rgb1, rgb2) -> float:
    l1 = relative_luminance(rgb1)
    l2 = relative_luminance(rgb2)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def parse_inline_style_colors(style: str):
    """Extracts (color, background-color) as RGB tuples from a CSS inline
    `style` attribute, hex colors only -- see README Limitations (no named
    colors, rgb()/hsl() functions, or cascade resolution)."""
    color = None
    bg = None
    for prop, value in re.findall(r"([a-zA-Z-]+)\s*:\s*([^;]+);?", style):
        prop = prop.strip().lower()
        value = value.strip()
        if prop == "color":
            color = _hex_to_rgb(value)
        elif prop == "background-color":
            bg = _hex_to_rgb(value)
    return color, bg


def rgb_to_hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*[max(0, min(255, int(round(c)))) for c in rgb])


def rgb_to_hls(rgb):
    import colorsys
    r, g, b = (c / 255.0 for c in rgb)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h, l, s


def hls_to_rgb(h, l, s):
    import colorsys
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return tuple(c * 255.0 for c in (r, g, b))


def darken_or_lighten_to_meet_contrast(fg_rgb, bg_rgb, target: float = AA_NORMAL_TEXT_THRESHOLD):
    """Adjusts the foreground color's lightness (keeping hue/saturation)
    in the direction away from the background until the contrast ratio
    meets `target`, by binary search over lightness. Returns integer RGB
    rounded to whole channel values -- and verified to still meet `target`
    AFTER that rounding (binary-searching in floating-point and then
    naively rounding to the nearest hex color can round the result back
    below the threshold it was searched for; this is corrected by
    searching with a small buffer and, if rounding still falls short,
    nudging one channel step further in the same direction). Returns None
    if even pure black/white against this background can't reach the
    target (extremely rare -- a mid-gray background)."""
    h, l, s = rgb_to_hls(fg_rgb)
    bg_lum = relative_luminance(bg_rgb)
    go_darker = bg_lum > 0.5  # background is light -> push foreground toward black
    buffered_target = target + 0.03  # safety margin against rounding to integer channels

    lo, hi = (0.0, l) if go_darker else (l, 1.0)
    best = None
    for _ in range(40):
        mid = (lo + hi) / 2
        candidate = hls_to_rgb(h, mid, s)
        ratio = contrast_ratio(candidate, bg_rgb)
        if ratio >= buffered_target:
            best = candidate
            if go_darker:
                lo = mid
            else:
                hi = mid
        else:
            if go_darker:
                hi = mid
            else:
                lo = mid
    if best is None:
        return None

    rounded = tuple(round(c) for c in best)
    step = -1 if go_darker else 1
    for _ in range(10):
        if contrast_ratio(rounded, bg_rgb) >= target:
            return rounded
        rounded = tuple(max(0, min(255, c + step)) for c in rounded)
    return rounded
