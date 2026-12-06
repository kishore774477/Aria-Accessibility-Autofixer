"""Held-out checks, not assumed correctness:

1. Detection accuracy: does each bundled sample page's detected set of
   issue types match its known, hand-labeled ground truth?
2. Fix verification: of the issues the fixer claims to fix, how many
   actually disappear on a genuine re-scan of the fixed HTML?
"""
from .checks import run_all_checks
from .fixer import generate_fixes
from .parser import parse
from .sample_pages import SAMPLE_GROUND_TRUTH, SAMPLE_PAGES
from .scorer import score


def detection_accuracy() -> dict:
    results = []
    all_tp, all_fp, all_fn = 0, 0, 0
    for name, html in SAMPLE_PAGES.items():
        doc = parse(html)
        issues = run_all_checks(doc)
        detected = {i.check for i in issues}
        expected = SAMPLE_GROUND_TRUTH[name]
        tp = len(detected & expected)
        fp = len(detected - expected)
        fn = len(expected - detected)
        all_tp += tp
        all_fp += fp
        all_fn += fn
        results.append({"page": name, "detected": sorted(detected), "expected": sorted(expected),
                         "false_positives": sorted(detected - expected), "false_negatives": sorted(expected - detected)})
    precision = round(all_tp / (all_tp + all_fp), 3) if (all_tp + all_fp) else None
    recall = round(all_tp / (all_tp + all_fn), 3) if (all_tp + all_fn) else None
    return {"pages": results, "precision": precision, "recall": recall}


def fix_verification() -> dict:
    results = []
    total_fixable, total_resolved = 0, 0
    for name, html in SAMPLE_PAGES.items():
        doc = parse(html)
        issues = run_all_checks(doc)
        before_score = score(issues)
        fixable = [i for i in issues if i.fixable]

        fixed_html, records = generate_fixes(doc, issues)
        doc2 = parse(fixed_html)
        issues_after = run_all_checks(doc2)
        after_score = score(issues_after)

        checks_before = {i.check for i in fixable}
        checks_after = {i.check for i in issues_after}
        resolved = checks_before - checks_after
        total_fixable += len(checks_before)
        total_resolved += len(resolved)

        results.append({
            "page": name, "before_score": before_score, "after_score": after_score,
            "issues_before": len(issues), "issues_after": len(issues_after),
            "fix_types_attempted": sorted(checks_before), "fix_types_resolved": sorted(resolved),
        })
    resolution_rate = round(100 * total_resolved / total_fixable, 1) if total_fixable else None
    return {"pages": results, "fix_resolution_rate_pct": resolution_rate}


def sweep() -> dict:
    return {"detection": detection_accuracy(), "fixes": fix_verification()}
