from aria.checks import run_all_checks
from aria.fixer import generate_fixes
from aria.parser import parse


def fix_html(html):
    doc = parse(html)
    issues = run_all_checks(doc)
    fixed_html, records = generate_fixes(doc, issues)
    return fixed_html, records


def test_fix_adds_alt_attribute():
    fixed, records = fix_html('<img src="team-photo.jpg">')
    assert 'alt="' in fixed
    doc2 = parse(fixed)
    assert "missing_alt" not in {i.check for i in run_all_checks(doc2)}


def test_fix_preserves_untouched_markup_byte_for_byte():
    html = '<div class="wrapper"><p>Untouched paragraph.</p><img src="a.jpg"></div>'
    fixed, _ = fix_html(html)
    assert '<div class="wrapper">' in fixed
    assert '<p>Untouched paragraph.</p>' in fixed


def test_fix_adds_aria_label_to_unlabeled_input():
    fixed, _ = fix_html('<input type="text" name="phone">')
    assert 'aria-label="phone"' in fixed


def test_fix_resolves_low_contrast_and_is_verified():
    html = '<p style="color:#999999;background-color:#ffffff">text</p>'
    fixed, records = fix_html(html)
    doc2 = parse(fixed)
    assert "low_contrast" not in {i.check for i in run_all_checks(doc2)}
    contrast_record = next(r for r in records if r.issue.check == "low_contrast")
    assert contrast_record.needs_human_review is False


def test_fix_adds_lang_attribute():
    fixed, _ = fix_html("<html><body>hi</body></html>")
    assert 'lang="en"' in fixed


def test_fix_adds_title_when_missing():
    fixed, _ = fix_html("<html><head></head><body>hi</body></html>")
    assert "<title>" in fixed and "</title>" in fixed


def test_fix_fills_empty_title():
    fixed, _ = fix_html("<html><head><title></title></head><body>hi</body></html>")
    assert "<title>Untitled Page</title>" in fixed


def test_heading_skip_is_never_touched_by_fixer():
    html = "<h1>One</h1><h3>Three</h3>"
    fixed, records = fix_html(html)
    assert fixed == html
    assert records == []


def test_alt_and_label_fixes_are_marked_needing_review():
    fixed, records = fix_html('<img src="a.jpg"><input type="text" name="phone">')
    assert all(r.needs_human_review for r in records)


def test_multiple_fixes_on_same_page_do_not_corrupt_offsets():
    html = ('<html><head><title></title></head><body>'
            '<img src="a.jpg"><input type="text" name="phone">'
            '<p style="color:#999999;background-color:#ffffff">x</p>'
            '<a href="/x"></a></body></html>')
    fixed, records = fix_html(html)
    # 6 fixable issues: missing_alt, unlabeled_input, low_contrast, empty_control, missing_lang, missing_title
    assert len(records) == 6
    doc2 = parse(fixed)
    assert run_all_checks(doc2) == []
