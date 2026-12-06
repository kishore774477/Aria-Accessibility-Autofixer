from aria.checks import run_all_checks
from aria.parser import parse


def check_names(html):
    return {i.check for i in run_all_checks(parse(html))}


def test_img_with_alt_passes():
    assert "missing_alt" not in check_names('<img src="a.jpg" alt="description">')


def test_img_without_alt_fails():
    assert "missing_alt" in check_names('<img src="a.jpg">')


def test_input_with_label_for_passes():
    html = '<label for="e">Email</label><input id="e" name="email" type="text">'
    assert "unlabeled_input" not in check_names(html)


def test_input_wrapped_in_label_passes():
    html = '<label>Email <input name="email" type="text"></label>'
    assert "unlabeled_input" not in check_names(html)


def test_input_with_aria_label_passes():
    assert "unlabeled_input" not in check_names('<input name="email" type="text" aria-label="Email">')


def test_input_without_any_label_fails():
    assert "unlabeled_input" in check_names('<input name="email" type="text">')


def test_hidden_and_submit_inputs_are_exempt():
    assert "unlabeled_input" not in check_names('<input type="hidden" name="token" value="x">')
    assert "unlabeled_input" not in check_names('<input type="submit" value="Go">')


def test_checkbox_without_label_still_flagged():
    assert "unlabeled_input" in check_names('<input type="checkbox" name="agree">')


def test_low_contrast_detected():
    html = '<p style="color:#999999;background-color:#ffffff">text</p>'
    assert "low_contrast" in check_names(html)


def test_sufficient_contrast_passes():
    html = '<p style="color:#000000;background-color:#ffffff">text</p>'
    assert "low_contrast" not in check_names(html)


def test_link_without_text_or_label_fails():
    assert "empty_control" in check_names('<a href="/x"></a>')


def test_link_with_text_passes():
    assert "empty_control" not in check_names('<a href="/x">Click here</a>')


def test_link_with_aria_label_passes():
    assert "empty_control" not in check_names('<a href="/x" aria-label="Go to page"></a>')


def test_missing_lang_detected():
    assert "missing_lang" in check_names("<html><body>hi</body></html>")


def test_lang_present_passes():
    assert "missing_lang" not in check_names('<html lang="en"><body>hi</body></html>')


def test_missing_title_detected_when_absent():
    assert "missing_title" in check_names("<html><head></head><body>hi</body></html>")


def test_missing_title_detected_when_empty():
    assert "missing_title" in check_names("<html><head><title></title></head><body>hi</body></html>")


def test_title_with_text_passes():
    assert "missing_title" not in check_names("<html><head><title>My Page</title></head><body>hi</body></html>")


def test_heading_skip_detected():
    assert "heading_skip" in check_names("<h1>One</h1><h3>Three</h3>")


def test_sequential_headings_pass():
    assert "heading_skip" not in check_names("<h1>One</h1><h2>Two</h2><h3>Three</h3>")


def test_heading_skip_is_not_fixable():
    issues = run_all_checks(parse("<h1>One</h1><h3>Three</h3>"))
    skip_issue = next(i for i in issues if i.check == "heading_skip")
    assert skip_issue.fixable is False
