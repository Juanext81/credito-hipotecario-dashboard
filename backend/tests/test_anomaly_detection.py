"""Unit tests for anomaly detection.

Property 15: Anomaly Detection Correctness
Requirements: 4.4
"""

import pytest
from app.agent.stats import ConstructoraStats, detect_anomalies


def test_no_anomalies_in_uniform_data():
    stats = [ConstructoraStats(str(i), f"C{i}", 50.0) for i in range(5)]
    results = detect_anomalies(stats, threshold=2.0)
    assert all(not r.is_anomalous for r in results)


def test_outlier_flagged_as_anomalous():
    # Cluster tightly at ~50%, then one extreme outlier at 100%.
    # With a tight cluster the std_dev is small so z-score of the outlier
    # will clearly exceed the 2σ threshold.
    stats = [
        ConstructoraStats("1", "Normal1", 50.0),
        ConstructoraStats("2", "Normal2", 50.5),
        ConstructoraStats("3", "Normal3", 49.5),
        ConstructoraStats("4", "Normal4", 50.2),
        ConstructoraStats("5", "Normal5", 49.8),
        ConstructoraStats("6", "Outlier", 100.0),  # extreme outlier
    ]
    results = detect_anomalies(stats, threshold=2.0)
    outlier = next(r for r in results if r.name == "Outlier")
    assert outlier.is_anomalous, (
        f"Expected outlier to be anomalous (z={outlier.z_score:.2f}, "
        f"mean={outlier.mean:.2f}, std={outlier.std_dev:.2f})"
    )


def test_empty_stats_returns_empty():
    assert detect_anomalies([]) == []


def test_single_stat_returns_no_anomaly():
    stats = [ConstructoraStats("1", "Solo", 75.0)]
    results = detect_anomalies(stats)
    assert len(results) == 1
    assert not results[0].is_anomalous
