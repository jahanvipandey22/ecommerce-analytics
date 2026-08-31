"""
Churn Prediction Pipeline
--------------------------
Extracts RFM-style features per customer directly from the SQL layer,
labels customers as churned using a business rule (no order in the
last 90 days), then trains a Logistic Regression classifier to predict
churn risk — demonstrating the SQL-to-ML handoff pattern used in real
analytics systems.
"""

import sqlite3
import logging
import os

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

logger = logging.getLogger("churn_model")

FEATURE_QUERY = """
WITH order_revenue AS (
    SELECT
        o.order_id, o.customer_id, o.order_date,
        SUM(oi.quantity * p.unit_price) AS order_total
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY o.order_id, o.customer_id, o.order_date
)
SELECT
    c.customer_id,
    JULIANDAY('2026-08-31') - JULIANDAY(MAX(orv.order_date)) AS recency_days,
    JULIANDAY('2026-08-31') - JULIANDAY(c.signup_date) AS tenure_days,
    COUNT(DISTINCT orv.order_id) AS frequency,
    SUM(orv.order_total) AS monetary,
    AVG(orv.order_total) AS avg_order_value
FROM customers c
JOIN order_revenue orv ON orv.customer_id = c.customer_id
GROUP BY c.customer_id
"""

CHURN_THRESHOLD_DAYS = 90


def load_features(db_path: str = None) -> pd.DataFrame:
    if db_path is None:
        db_path = os.path.join(os.path.dirname(__file__), "..", "ecommerce.db")
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(FEATURE_QUERY, conn)
    conn.close()
    df["churned"] = (df["recency_days"] > CHURN_THRESHOLD_DAYS).astype(int)
    return df


def train_churn_model(df: pd.DataFrame):
    """
    Trains a Logistic Regression churn classifier on frequency and
    monetary features (recency is deliberately excluded from the
    feature set, since it directly defines the label and would leak
    the answer — frequency/monetary are the genuinely predictive,
    label-independent signals).
    """
    features = df[["tenure_days", "frequency", "monetary", "avg_order_value"]]
    labels = df["churned"]

    X_train, X_test, y_train, y_test = train_test_split(
        features, labels, test_size=0.25, random_state=42, stratify=labels
    )

    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    accuracy = accuracy_score(y_test, predictions)

    logger.info(f"Churn model accuracy on holdout set: {accuracy:.3f}")
    return model, accuracy, classification_report(y_test, predictions, output_dict=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    data = load_features()
    print(f"Loaded {len(data)} customers, {data['churned'].sum()} labeled churned")
    trained_model, acc, report = train_churn_model(data)
    print(f"Holdout accuracy: {acc:.3f}")
