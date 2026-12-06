from aria.evaluate import detection_accuracy, fix_verification, sweep


def test_detection_precision_and_recall_are_perfect_on_bundled_samples():
    result = detection_accuracy()
    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    for page in result["pages"]:
        assert page["false_positives"] == []
        assert page["false_negatives"] == []


def test_fix_resolution_rate_is_high():
    result = fix_verification()
    assert result["fix_resolution_rate_pct"] == 100.0
    for page in result["pages"]:
        assert page["after_score"] >= page["before_score"]


def test_sweep_returns_both_sections():
    result = sweep()
    assert "detection" in result and "fixes" in result
