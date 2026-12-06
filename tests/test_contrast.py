from aria.contrast import (
    AA_NORMAL_TEXT_THRESHOLD, contrast_ratio, darken_or_lighten_to_meet_contrast,
    parse_inline_style_colors, rgb_to_hex,
)


def test_black_on_white_is_exactly_21():
    assert abs(contrast_ratio((0, 0, 0), (255, 255, 255)) - 21.0) < 1e-9


def test_same_color_has_ratio_of_1():
    assert abs(contrast_ratio((100, 100, 100), (100, 100, 100)) - 1.0) < 1e-9


def test_ratio_is_symmetric_regardless_of_argument_order():
    a = contrast_ratio((50, 50, 50), (200, 200, 200))
    b = contrast_ratio((200, 200, 200), (50, 50, 50))
    assert abs(a - b) < 1e-9


def test_parse_inline_style_colors_extracts_both():
    fg, bg = parse_inline_style_colors("color:#999999;background-color:#ffffff")
    assert fg == (0x99, 0x99, 0x99)
    assert bg == (0xff, 0xff, 0xff)


def test_parse_inline_style_colors_does_not_confuse_background_color_with_color():
    fg, bg = parse_inline_style_colors("background-color:#000000;color:#ffffff")
    assert fg == (0xff, 0xff, 0xff)
    assert bg == (0, 0, 0)


def test_parse_inline_style_colors_handles_shorthand_hex():
    fg, bg = parse_inline_style_colors("color:#999;background-color:#fff")
    assert fg == (0x99, 0x99, 0x99)
    assert bg == (0xff, 0xff, 0xff)


def test_darken_fix_actually_meets_threshold_after_rounding_to_hex():
    fg = (0x99, 0x99, 0x99)
    bg = (0xff, 0xff, 0xff)
    assert contrast_ratio(fg, bg) < AA_NORMAL_TEXT_THRESHOLD
    fixed = darken_or_lighten_to_meet_contrast(fg, bg)
    assert all(isinstance(c, int) for c in fixed)
    assert contrast_ratio(fixed, bg) >= AA_NORMAL_TEXT_THRESHOLD


def test_lighten_fix_works_on_dark_background():
    fg = (0x33, 0x33, 0x33)
    bg = (0x11, 0x11, 0x11)
    assert contrast_ratio(fg, bg) < AA_NORMAL_TEXT_THRESHOLD
    fixed = darken_or_lighten_to_meet_contrast(fg, bg)
    assert contrast_ratio(fixed, bg) >= AA_NORMAL_TEXT_THRESHOLD


def test_rgb_to_hex_roundtrip():
    assert rgb_to_hex((0x76, 0x76, 0x76)) == "#767676"
