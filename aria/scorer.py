"""There is no single official WCAG "score" -- conformance is pass/fail
per success criterion. This is an illustrative weighted-deduction score
(100 = no detected issues), useful for a before/after comparison in this
project, not a standardized or industry-recognized metric.
"""
ISSUE_WEIGHTS = {
    "missing_alt": 6,
    "unlabeled_input": 6,
    "low_contrast": 8,
    "empty_control": 5,
    "missing_lang": 3,
    "missing_title": 3,
    "heading_skip": 3,
}


def score(issues: list) -> int:
    deduction = sum(ISSUE_WEIGHTS.get(i.check, 4) for i in issues)
    return max(0, 100 - deduction)
