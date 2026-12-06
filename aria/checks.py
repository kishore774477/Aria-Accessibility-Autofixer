"""WCAG 2.1-inspired checks, each citing the real success criterion it is
modeled on. These operate on the static parsed HTML (see parser.py) --
only inline `style` colors are checked for contrast, there is no CSS
cascade resolution and no real browser rendering. See README Limitations.
"""
from dataclasses import dataclass

from .contrast import AA_NORMAL_TEXT_THRESHOLD, contrast_ratio, parse_inline_style_colors
from .parser import ParsedDocument

HEADING_TAGS = ["h1", "h2", "h3", "h4", "h5", "h6"]
LABELABLE_INPUT_TYPES = {"text", "email", "password", "tel", "number", "search", "url", "date", "textarea"}


@dataclass
class Issue:
    check: str
    wcag: str
    severity: str  # "error" | "warning"
    elem_id: int
    message: str
    fixable: bool


def check_missing_alt(doc: ParsedDocument) -> list:
    issues = []
    for img in doc.by_tag("img"):
        if "alt" not in img.attrs:
            issues.append(Issue("missing_alt", "WCAG 1.1.1 Non-text Content", "error", img.elem_id,
                                 f"<img src=\"{img.attrs.get('src', '')}\"> has no alt attribute.", fixable=True))
    return issues


def _has_label(doc: ParsedDocument, input_el) -> bool:
    if "aria-label" in input_el.attrs or "aria-labelledby" in input_el.attrs:
        return True
    input_id = input_el.attrs.get("id")
    if input_id:
        for label in doc.by_tag("label"):
            if label.attrs.get("for") == input_id:
                return True
    for ancestor in doc.ancestors(input_el.elem_id):
        if ancestor.tag == "label":
            return True
    return False


def check_unlabeled_inputs(doc: ParsedDocument) -> list:
    issues = []
    candidates = doc.by_tag("input") + doc.by_tag("textarea") + doc.by_tag("select")
    for el in candidates:
        if el.tag == "input" and el.attrs.get("type") in ("hidden", "submit", "button"):
            continue
        if not _has_label(doc, el):
            issues.append(Issue("unlabeled_input", "WCAG 1.3.1 / 4.1.2 Name, Role, Value", "error", el.elem_id,
                                 f"<{el.tag}> (name=\"{el.attrs.get('name', '')}\") has no associated label.", fixable=True))
    return issues


def check_low_contrast(doc: ParsedDocument) -> list:
    issues = []
    for eid in doc.order:
        el = doc.elements[eid]
        style = el.attrs.get("style")
        if not style:
            continue
        fg, bg = parse_inline_style_colors(style)
        if fg and bg:
            ratio = contrast_ratio(fg, bg)
            if ratio < AA_NORMAL_TEXT_THRESHOLD:
                issues.append(Issue("low_contrast", "WCAG 1.4.3 Contrast (Minimum)", "error", el.elem_id,
                                     f"<{el.tag}> contrast ratio {ratio:.2f}:1 is below the {AA_NORMAL_TEXT_THRESHOLD}:1 minimum.",
                                     fixable=True))
    return issues


def check_empty_links_and_buttons(doc: ParsedDocument) -> list:
    issues = []
    for el in doc.by_tag("a") + doc.by_tag("button"):
        if "aria-label" in el.attrs or el.attrs.get("title"):
            continue
        if not el.text(doc.elements):
            issues.append(Issue("empty_control", "WCAG 2.4.4 / 4.1.2 Link/Button Purpose", "error", el.elem_id,
                                 f"<{el.tag}> has no accessible text.", fixable=True))
    return issues


def check_missing_lang(doc: ParsedDocument) -> list:
    html_tags = doc.by_tag("html")
    if html_tags and "lang" not in html_tags[0].attrs:
        return [Issue("missing_lang", "WCAG 3.1.1 Language of Page", "error", html_tags[0].elem_id,
                       "<html> has no lang attribute.", fixable=True)]
    return []


def check_missing_title(doc: ParsedDocument) -> list:
    titles = doc.by_tag("title")
    if not titles or not titles[0].text(doc.elements):
        head = doc.by_tag("head")
        target = head[0].elem_id if head else (doc.by_tag("html")[0].elem_id if doc.by_tag("html") else None)
        if target is not None:
            return [Issue("missing_title", "WCAG 2.4.2 Page Titled", "error", target,
                           "<title> is missing or empty.", fixable=True)]
    return []


def check_heading_hierarchy(doc: ParsedDocument) -> list:
    issues = []
    headings = [el for eid in doc.order for el in [doc.elements[eid]] if el.tag in HEADING_TAGS]
    prev_level = 0
    for h in headings:
        level = int(h.tag[1])
        if prev_level and level > prev_level + 1:
            issues.append(Issue("heading_skip", "WCAG 1.3.1 Info and Relationships", "warning", h.elem_id,
                                 f"<{h.tag}> follows an h{prev_level}, skipping heading level(s). Not auto-fixable.",
                                 fixable=False))
        prev_level = level
    return issues


ALL_CHECKS = [
    check_missing_alt, check_unlabeled_inputs, check_low_contrast,
    check_empty_links_and_buttons, check_missing_lang, check_missing_title, check_heading_hierarchy,
]


def run_all_checks(doc: ParsedDocument) -> list:
    issues = []
    for check_fn in ALL_CHECKS:
        issues.extend(check_fn(doc))
    return issues
