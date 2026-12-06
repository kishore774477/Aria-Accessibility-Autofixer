"""Generates fixes as surgical (start, end, replacement) string patches on
the ORIGINAL raw HTML -- never a full reserialization -- so untouched
markup is guaranteed byte-identical before and after. Patches are applied
back-to-front so earlier edits never invalidate the offsets of later ones.

Every fix is honestly labeled: contrast fixes are mathematically exact
(the fixed color provably meets the WCAG ratio); alt-text, label and
title fixes are PLACEHOLDERS that resolve the automated check but still
need a human to write real descriptive content -- see README.
"""
import re
from dataclasses import dataclass

from .checks import Issue
from .contrast import contrast_ratio, darken_or_lighten_to_meet_contrast, parse_inline_style_colors, rgb_to_hex
from .parser import ParsedDocument

COLOR_PROP_RE = re.compile(r"(?<!background-)(color)\s*:\s*(#[0-9a-fA-F]{3,6})")


@dataclass
class FixRecord:
    issue: Issue
    description: str
    needs_human_review: bool


def _slugify(text: str) -> str:
    text = re.sub(r"[_\-]+", " ", text)
    text = re.sub(r"\.[a-zA-Z0-9]+$", "", text)  # drop file extension
    return text.strip() or "content"


def _insert_attr_patch(doc: ParsedDocument, elem_id: int, attr_text: str):
    el = doc.elements[elem_id]
    end = el.tag_end_offset
    insert_at = end - 1 if doc.raw[end - 1] == "/" else end
    return (insert_at, insert_at, " " + attr_text + " ")


def generate_fixes(doc: ParsedDocument, issues: list):
    patches = []  # (start, end, replacement)
    records = []

    for issue in issues:
        if not issue.fixable:
            continue
        el = doc.elements[issue.elem_id]

        if issue.check == "missing_alt":
            alt_text = _slugify(el.attrs.get("src", "image").rsplit("/", 1)[-1])
            patches.append(_insert_attr_patch(doc, el.elem_id, f'alt="{alt_text}"'))
            records.append(FixRecord(issue, f'Added alt="{alt_text}" (placeholder from filename).', needs_human_review=True))

        elif issue.check == "unlabeled_input":
            source = el.attrs.get("placeholder") or el.attrs.get("name") or el.attrs.get("id") or el.tag
            label_text = _slugify(source)
            patches.append(_insert_attr_patch(doc, el.elem_id, f'aria-label="{label_text}"'))
            records.append(FixRecord(issue, f'Added aria-label="{label_text}" (placeholder from {el.tag} attributes).', needs_human_review=True))

        elif issue.check == "low_contrast":
            style = el.attrs.get("style", "")
            fg, bg = parse_inline_style_colors(style)
            new_fg = darken_or_lighten_to_meet_contrast(fg, bg)
            if new_fg is None:
                continue
            new_hex = rgb_to_hex(new_fg)
            m = COLOR_PROP_RE.search(doc.raw, el.start_offset, el.tag_end_offset)
            if not m:
                continue
            value_start, value_end = m.start(2), m.end(2)
            patches.append((value_start, value_end, new_hex))
            new_ratio = contrast_ratio(new_fg, bg)
            records.append(FixRecord(issue, f"Adjusted color from a failing contrast to {new_hex} ({new_ratio:.2f}:1, exact math).",
                                      needs_human_review=False))

        elif issue.check == "empty_control":
            source = el.attrs.get("href") or el.attrs.get("name") or el.tag
            label_text = _slugify(source)
            patches.append(_insert_attr_patch(doc, el.elem_id, f'aria-label="{label_text}"'))
            records.append(FixRecord(issue, f'Added aria-label="{label_text}" (placeholder).', needs_human_review=True))

        elif issue.check == "missing_lang":
            patches.append(_insert_attr_patch(doc, el.elem_id, 'lang="en"'))
            records.append(FixRecord(issue, 'Added lang="en" (assumed -- verify the page\'s actual language).', needs_human_review=True))

        elif issue.check == "missing_title":
            titles = doc.by_tag("title")
            if titles and not titles[0].text(doc.elements):
                t = titles[0]
                insert_at = t.tag_end_offset + 1
                patches.append((insert_at, insert_at, "Untitled Page"))
            else:
                insert_at = el.tag_end_offset + 1
                patches.append((insert_at, insert_at, "<title>Untitled Page</title>"))
            records.append(FixRecord(issue, 'Added a placeholder <title>Untitled Page</title> -- replace with a real title.', needs_human_review=True))

    patches.sort(key=lambda p: p[0], reverse=True)
    new_raw = doc.raw
    for start, end, replacement in patches:
        new_raw = new_raw[:start] + replacement + new_raw[end:]

    return new_raw, records
