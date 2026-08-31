# E-commerce Analytics System — SQL Backend & Churn Prediction

A SQL-backed analytics system: a relational e-commerce database
(customers, orders, order items, products), advanced SQL queries
(CTEs, window functions) for customer segmentation and revenue
reporting, and a Python/scikit-learn churn-prediction model trained
directly on SQL-derived features.

## Architecture

```
SQLite Database (customers, orders, order_items, products)
     |
     |-- SQL Layer (queries/*.sql)
     |     |-- RFM segmentation (CTEs + NTILE window function)
     |     |-- Monthly revenue trend (LAG window function)
     |     |-- Top product per region (RANK window function)
     |
     |-- ML Layer (scripts/churn_model.py)
           |-- Feature extraction via SQL (recency, tenure, frequency, monetary)
           |-- Logistic Regression churn classifier
```

## Why these design choices

- **RFM via CTEs + NTILE()**: builds recency/frequency/monetary per
  customer in one readable pipeline, then scores each into quintiles —
  the same pattern used in real marketing-analytics SQL.
- **Recency excluded from churn-model features**: recency directly
  *defines* the churn label (>90 days = churned), so including it as a
  model feature would leak the answer. Tenure, frequency, and monetary
  value are used instead — this was a real debugging finding: an
  earlier version without a tenure feature scored only 52% accuracy
  because new and churned customers looked identical on
  frequency/monetary alone. Adding customer tenure (from signup date)
  raised holdout accuracy to 84%.

## What it tests (11 automated tests)

- SQL queries are tested against a small, fully hand-computed dataset
  (not the large synthetic one) so expected outputs can be asserted
  exactly — e.g. "customer with 3 orders totaling ₹700 should rank
  above a customer with 1 order totaling ₹100."
- Churn labeling logic (threshold correctness)
- Model training pipeline: trains successfully, achieves high accuracy
  on cleanly-separable synthetic data, predicts both classes (not
  collapsing to a single output)

## Tech stack

Python · SQLite · pandas · scikit-learn (Logistic Regression) · pytest
· GitHub Actions (CI)

## Running locally

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python scripts/seed_data.py     # generates ecommerce.db with 100 synthetic customers
python scripts/churn_model.py   # trains and evaluates the churn model

pytest tests/ -v                # runs the 11-test suite
```

To explore the SQL queries directly:
```bash
sqlite3 ecommerce.db < queries/rfm_segmentation.sql
```

The RFM segmentation and revenue-trend query outputs are structured to
be dropped straight into a Power BI/Tableau data source for
dashboarding.

## Continuous Integration

Every push/PR to `main` runs the full test suite via GitHub Actions.
