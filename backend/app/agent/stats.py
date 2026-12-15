"""Statistical anomaly detection for constructora approval rates.

Computes mean and standard deviation of approval rates across all
constructoras; flags those with |rate - mean| > 2σ.

Requirements: 4.4
Property 15: Anomaly Detection Correctness
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass
class ConstructoraStats:
    constructora_id: str
    name: str
    approval_rate: float


@dataclass
class AnomalyResult:
    constructora_id: str
    name: str
    approval_rate: float
    mean: float
    std_dev: float
    z_score: float
    is_anomalous: bool


def detect_anomalies(
    stats: Sequence[ConstructoraStats],
    threshold: float = 2.0,
) -> list[AnomalyResult]:
    """Detect constructoras with anomalous approval rates.

    Args:
        stats: Sequence of ConstructoraStats objects.
        threshold: Number of standard deviations from the mean to flag as
            anomalous (default 2.0 → ±2σ).

    Returns:
        List of AnomalyResult for every constructora (is_anomalous=True means
        the approval rate deviates more than *threshold* σ from the mean).
    """
    if not stats:
        return []

    rates = [s.approval_rate for s in stats]
    n = len(rates)
    mean = sum(rates) / n

    if n < 2:
        std_dev = 0.0
    else:
        variance = sum((r - mean) ** 2 for r in rates) / (n - 1)
        std_dev = math.sqrt(variance)

    results: list[AnomalyResult] = []
    for s in stats:
        z_score = (s.approval_rate - mean) / std_dev if std_dev > 0 else 0.0
        results.append(
            AnomalyResult(
                constructora_id=s.constructora_id,
                name=s.name,
                approval_rate=s.approval_rate,
                mean=mean,
                std_dev=std_dev,
                z_score=z_score,
                is_anomalous=abs(z_score) > threshold,
            )
        )
    return results
