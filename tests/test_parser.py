from aria.parser import parse


def test_start_tag_spans_are_exact():
    html = '<p class="x">hello</p>'
    doc = parse(html)
    p = doc.by_tag("p")[0]
    assert html[p.start_offset:p.tag_end_offset + 1] == '<p class="x">'


def test_void_tag_not_pushed_as_parent():
    html = "<div><img src='a.jpg'><span>text</span></div>"
    doc = parse(html)
    span = doc.by_tag("span")[0]
    img = doc.by_tag("img")[0]
    assert span.parent_id != img.elem_id


def test_text_aggregates_nested_children():
    html = "<p>Hello <b>bold</b> world</p>"
    doc = parse(html)
    p = doc.by_tag("p")[0]
    assert "Hello" in p.text(doc.elements)
    assert "bold" in p.text(doc.elements)
    assert "world" in p.text(doc.elements)


def test_empty_element_has_empty_text():
    html = "<img src='a.jpg'>"
    doc = parse(html)
    img = doc.by_tag("img")[0]
    assert img.text(doc.elements) == ""


def test_ancestors_returns_parent_chain_in_order():
    html = "<div><section><p>text</p></section></div>"
    doc = parse(html)
    p = doc.by_tag("p")[0]
    ancestor_tags = [a.tag for a in doc.ancestors(p.elem_id)]
    assert ancestor_tags == ["section", "div"]


def test_attributes_with_angle_bracket_in_quotes_do_not_break_span():
    html = '<a title="a > b">link</a>'
    doc = parse(html)
    a = doc.by_tag("a")[0]
    assert html[a.start_offset:a.tag_end_offset + 1] == '<a title="a > b">'


def test_self_closing_tag_is_handled():
    html = "<br/><p>text</p>"
    doc = parse(html)
    assert len(doc.by_tag("br")) == 1
    assert doc.by_tag("p")[0].text(doc.elements) == "text"
