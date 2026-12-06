from aria.checks import run_all_checks
from aria.parser import parse
from aria.scorer import score


def test_no_issues_is_perfect_score():
    assert score([]) == 100


def test_more_issues_lower_the_score():
    html_clean = '<html lang="en"><head><title>T</title></head><body><img src="a.jpg" alt="x"></body></html>'
    html_dirty = '<html><head></head><body><img src="a.jpg"></body></html>'
    clean_score = score(run_all_checks(parse(html_clean)))
    dirty_score = score(run_all_checks(parse(html_dirty)))
    assert dirty_score < clean_score


def test_score_never_goes_below_zero():
    many_issues = [i for i in run_all_checks(parse("<img src='a.jpg'>" * 50))]
    assert score(many_issues) == 0
