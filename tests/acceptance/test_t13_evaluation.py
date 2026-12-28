"""T13: a number that says whether the ranking is any good."""

import pytest

evaluation = pytest.importorskip("job_pipeline.evaluation")


def test_report():
    scores = {"a": 90, "b": 80, "c": 70, "d": 60, "e": 40, "unlabelled": 99}
    labels = {"a": "apply", "b": "skip", "c": "apply", "d": "maybe", "e": "apply"}
    report = evaluation.evaluate(scores, labels, shortlist=60, k=3)
    assert report.labelled == 5
    assert report.precision_at_k == pytest.approx(2 / 3)
    assert report.missed == ["e"]
    assert report.wasted == ["b"]


def test_fewer_labels_than_k():
    report = evaluation.evaluate({"a": 90}, {"a": "apply"}, shortlist=60, k=10)
    assert report.precision_at_k == 1.0


def test_no_labels_yet():
    report = evaluation.evaluate({"a": 90}, {}, shortlist=60)
    assert (report.labelled, report.precision_at_k) == (0, 0.0)
