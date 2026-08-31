"""
Tests for the churn-prediction pipeline: feature extraction from SQL
and the scikit-learn model training step.
"""

import sys
import os
import sqlite3
import pandas as pd
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
from churn_model import train_churn_model, CHURN_THRESHOLD_DAYS


@pytest.fixture
def synthetic_features():
    """
    Hand-built feature set with a clean separation between churned and
    active customers, so the model's learned behavior is verifiable
    rather than just "runs without crashing".
    """
    rows = []
    # 30 clearly active customers: frequent, high value, recent, long tenure
    for i in range(30):
        rows.append({
            "customer_id": i,
            "recency_days": 10, "tenure_days": 400, "frequency": 8, "monetary": 4000, "avg_order_value": 500,
        })
    # 30 clearly churned customers: infrequent, low value, long ago, long tenure
    for i in range(30, 60):
        rows.append({
            "customer_id": i,
            "recency_days": 200, "tenure_days": 400, "frequency": 1, "monetary": 150, "avg_order_value": 150,
        })
    df = pd.DataFrame(rows)
    df["churned"] = (df["recency_days"] > CHURN_THRESHOLD_DAYS).astype(int)
    return df


class TestChurnLabeling:
    def test_churn_threshold_applied_correctly(self, synthetic_features):
        active = synthetic_features[synthetic_features["recency_days"] <= CHURN_THRESHOLD_DAYS]
        churned = synthetic_features[synthetic_features["recency_days"] > CHURN_THRESHOLD_DAYS]
        assert (active["churned"] == 0).all()
        assert (churned["churned"] == 1).all()


class TestChurnModelTraining:
    def test_model_trains_without_error(self, synthetic_features):
        model, accuracy, report = train_churn_model(synthetic_features)
        assert model is not None

    def test_model_achieves_high_accuracy_on_separable_data(self, synthetic_features):
        # with two obviously distinct customer clusters, a linear model
        # should separate them almost perfectly
        _, accuracy, _ = train_churn_model(synthetic_features)
        assert accuracy >= 0.9

    def test_model_predicts_both_classes(self, synthetic_features):
        model, _, _ = train_churn_model(synthetic_features)
        preds = model.predict(synthetic_features[["tenure_days", "frequency", "monetary", "avg_order_value"]])
        assert set(preds.tolist()) == {0, 1}
