"""A lightweight, position-tracked HTML parser built on the stdlib's
html.parser.HTMLParser. Unlike a full DOM parser, this keeps the raw
source's exact byte offsets for every start tag, so fixes can be applied
as surgical string patches on the ORIGINAL text -- no reserialization,
no risk of reformatting or mangling markup the fixer didn't touch.
"""
from dataclasses import dataclass, field
from html.parser import HTMLParser

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "param", "source", "track", "wbr"}


@dataclass
class Element:
    elem_id: int
    tag: str
    attrs: dict
    start_offset: int   # index of '<'
    tag_end_offset: int  # index of the '>' that closes the START tag
    parent_id: int = None
    children_ids: list = field(default_factory=list)
    own_text_parts: list = field(default_factory=list)

    def text(self, by_id: dict) -> str:
        parts = list(self.own_text_parts)
        # Interleaving own text with children's text in document order would
        # need per-child insertion points; for the purposes of this project
        # (checking whether an element has ANY meaningful text) concatenation
        # order doesn't matter, only content.
        for cid in self.children_ids:
            parts.append(by_id[cid].text(by_id))
        return " ".join(p.strip() for p in parts if p.strip())


def _offset_table(raw: str):
    """Maps 1-indexed (line, col) from HTMLParser.getpos() to an absolute
    character offset into `raw`."""
    starts = [0]
    for ch in raw:
        if ch == "\n":
            starts.append(len(starts))
    # starts[i] will be filled properly below; simpler: build via splitlines
    line_starts = [0]
    idx = 0
    for line in raw.splitlines(keepends=True):
        idx += len(line)
        line_starts.append(idx)
    return line_starts


def _to_offset(line_starts, line, col):
    return line_starts[line - 1] + col


def find_tag_end(raw: str, start_offset: int) -> int:
    """Given the offset of '<' for a start tag, returns the offset of the
    '>' that closes it, correctly skipping '>' inside quoted attribute
    values (a small, deliberately simple quote-aware scanner -- see
    README Limitations for what it doesn't handle)."""
    i = start_offset
    n = len(raw)
    quote = None
    while i < n:
        ch = raw[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == ">":
            return i
        i += 1
    return n - 1


class _TreeBuilder(HTMLParser):
    def __init__(self, raw: str):
        super().__init__(convert_charrefs=True)
        self.raw = raw
        self.line_starts = _offset_table(raw)
        self.elements = {}
        self.order = []
        self._stack = []
        self._next_id = 0

    def handle_starttag(self, tag, attrs):
        line, col = self.getpos()
        start_offset = _to_offset(self.line_starts, line, col)
        tag_end = find_tag_end(self.raw, start_offset)
        elem_id = self._next_id
        self._next_id += 1
        parent_id = self._stack[-1] if self._stack else None
        el = Element(elem_id=elem_id, tag=tag.lower(), attrs=dict(attrs),
                     start_offset=start_offset, tag_end_offset=tag_end, parent_id=parent_id)
        self.elements[elem_id] = el
        self.order.append(elem_id)
        if parent_id is not None:
            self.elements[parent_id].children_ids.append(elem_id)
        if tag.lower() not in VOID_TAGS:
            self._stack.append(elem_id)

    def handle_startendtag(self, tag, attrs):
        # Self-closed tags like <img ... />: same as handle_starttag but
        # never pushed onto the stack.
        line, col = self.getpos()
        start_offset = _to_offset(self.line_starts, line, col)
        tag_end = find_tag_end(self.raw, start_offset)
        elem_id = self._next_id
        self._next_id += 1
        parent_id = self._stack[-1] if self._stack else None
        el = Element(elem_id=elem_id, tag=tag.lower(), attrs=dict(attrs),
                     start_offset=start_offset, tag_end_offset=tag_end, parent_id=parent_id)
        self.elements[elem_id] = el
        self.order.append(elem_id)
        if parent_id is not None:
            self.elements[parent_id].children_ids.append(elem_id)

    def handle_endtag(self, tag):
        for i in range(len(self._stack) - 1, -1, -1):
            if self.elements[self._stack[i]].tag == tag.lower():
                del self._stack[i:]
                return

    def handle_data(self, data):
        if self._stack:
            self.elements[self._stack[-1]].own_text_parts.append(data)


@dataclass
class ParsedDocument:
    raw: str
    elements: dict
    order: list

    def by_tag(self, tag: str) -> list:
        return [self.elements[i] for i in self.order if self.elements[i].tag == tag]

    def ancestors(self, elem_id: int) -> list:
        out = []
        cur = self.elements[elem_id].parent_id
        while cur is not None:
            out.append(self.elements[cur])
            cur = self.elements[cur].parent_id
        return out


def parse(raw_html: str) -> ParsedDocument:
    builder = _TreeBuilder(raw_html)
    builder.feed(raw_html)
    return ParsedDocument(raw=raw_html, elements=builder.elements, order=builder.order)
