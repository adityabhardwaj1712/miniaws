"""
services/anomaly_service.py — AI-powered anomaly detection.
Uses Isolation Forest (sklearn) as primary detector.
Falls back gracefully if insufficient data.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List, Optional

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.metric import Metric

logger = logging.getLogger(__name__)


@dataclass
class AnomalyResult:
    """Result of anomaly detection for a single data point."""
    timestamp: datetime
    value: float
    expected: float
    lower_bound: float
    upper_bound: float
    severity: str  # low | medium | high | critical
    confidence: float


def _classify_severity(value: float, expected: float, upper: float, lower: float) -> str:
    """Classify anomaly severity based on deviation magnitude."""
    if expected == 0:
        return "low"
    deviation = abs(value - expected) / max(abs(upper - lower), 1.0)
    if deviation > 3.0:
        return "critical"
    elif deviation > 2.0:
        return "high"
    elif deviation > 1.5:
        return "medium"
    return "low"


def _detect_with_isolation_forest(values: np.ndarray, timestamps: list) -> List[AnomalyResult]:
    """Use Isolation Forest to detect anomalies in metric data."""
    from sklearn.ensemble import IsolationForest

    if len(values) < 5:
        return []

    # Reshape for sklearn
    X = values.reshape(-1, 1)

    model = IsolationForest(
        contamination=0.05,  # expect ~5% anomalies
        random_state=42,
        n_estimators=100,
    )
    predictions = model.fit_predict(X)
    scores = model.decision_function(X)

    # Calculate rolling statistics for expected/bounds
    window = min(10, len(values) // 2)
    rolling_mean = np.convolve(values, np.ones(window) / window, mode="same")
    rolling_std = np.array([
        np.std(values[max(0, i - window):i + 1]) for i in range(len(values))
    ])
    rolling_std = np.where(rolling_std == 0, 1.0, rolling_std)

    results = []
    for i, pred in enumerate(predictions):
        if pred == -1:  # anomaly
            confidence = min(abs(float(scores[i])) * 2, 1.0)
            expected = float(rolling_mean[i])
            std = float(rolling_std[i])
            lower = expected - 2 * std
            upper = expected + 2 * std
            severity = _classify_severity(float(values[i]), expected, upper, lower)

            results.append(AnomalyResult(
                timestamp=timestamps[i],
                value=float(values[i]),
                expected=round(expected, 2),
                lower_bound=round(max(0, lower), 2),
                upper_bound=round(min(100, upper), 2),
                severity=severity,
                confidence=round(confidence, 3),
            ))

    return results


def _detect_with_prophet(values: np.ndarray, timestamps: list) -> List[AnomalyResult]:
    """Use Facebook Prophet for time-series anomaly detection (optional)."""
    try:
        from prophet import Prophet
        import pandas as pd

        df = pd.DataFrame({"ds": timestamps, "y": values})
        model = Prophet(interval_width=0.95, daily_seasonality=True)
        model.fit(df)
        forecast = model.predict(df)

        results = []
        for i, row in forecast.iterrows():
            actual = float(values[i])
            if actual > row["yhat_upper"] or actual < row["yhat_lower"]:
                severity = _classify_severity(
                    actual, float(row["yhat"]),
                    float(row["yhat_upper"]), float(row["yhat_lower"])
                )
                results.append(AnomalyResult(
                    timestamp=timestamps[i],
                    value=actual,
                    expected=round(float(row["yhat"]), 2),
                    lower_bound=round(max(0, float(row["yhat_lower"])), 2),
                    upper_bound=round(min(100, float(row["yhat_upper"])), 2),
                    severity=severity,
                    confidence=round(0.95, 3),
                ))
        return results
    except ImportError:
        logger.info("Prophet not installed, falling back to Isolation Forest")
        return _detect_with_isolation_forest(values, timestamps)


async def detect_anomalies(
    db: AsyncSession,
    server_id: int,
    metric: str = "cpu",
    lookback_hours: int = 24,
) -> List[AnomalyResult]:
    """
    Detect anomalies in server metrics using ML.
    Uses Prophet if available and data >= 30 points, else Isolation Forest.

    Args:
        db: Async database session
        server_id: Target server ID
        metric: Metric type (cpu, ram, disk)
        lookback_hours: Hours of historical data to analyze

    Returns:
        List of detected anomalies with severity and confidence scores
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    metric_col = {"cpu": Metric.cpu_pct, "ram": Metric.ram_pct, "disk": Metric.disk_pct}.get(metric)
    if not metric_col:
        return []

    result = await db.execute(
        select(Metric)
        .where(Metric.server_id == server_id, Metric.timestamp >= cutoff)
        .order_by(Metric.timestamp.asc())
    )
    rows = result.scalars().all()

    if len(rows) < 5:
        logger.info("Insufficient data (%d points) for server %d", len(rows), server_id)
        return []

    values = np.array([getattr(r, metric_col.key) for r in rows])
    timestamps = [r.timestamp for r in rows]

    # Use Prophet for larger datasets, Isolation Forest for smaller
    if len(rows) >= 30:
        try:
            return _detect_with_prophet(values, timestamps)
        except Exception as e:
            logger.warning("Prophet failed, using Isolation Forest: %s", e)

    return _detect_with_isolation_forest(values, timestamps)
