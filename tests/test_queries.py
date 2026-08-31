"""
Tests for the SQL analytics queries. Builds a small, fully-controlled
in-memory database with known values (not the large seeded dataset)
so that expected query results can be computed by hand and asserted
exactly — this is what makes the SQL layer genuinely verifiable.
"""

import sqlite3
import os
import pytest

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "schema.sql")
QUERIES_DIR = os.path.join(os.path.dirname(__file__), "..", "queries")


@pytest.fixture
def conn():
    connection = sqlite3.connect(":memory:")
    with open(SCHEMA_PATH) as f:
        connection.executescript(f.read())

    cur = connection.cursor()

    # Known, hand-computable dataset:
    # customer 1: 3 orders, all recent, high spend -> should be "Champion"-ish
    # customer 2: 1 order, long ago, low spend -> should be "Churned"-ish
    cur.execute("INSERT INTO customers VALUES (1, 'Alice', '2025-01-01', 'North')")
    cur.execute("INSERT INTO customers VALUES (2, 'Bob', '2025-01-01', 'South')")

    cur.execute("INSERT INTO products VALUES (1, 'Widget', 'Home', 100.0)")
    cur.execute("INSERT INTO products VALUES (2, 'Gadget', 'Electronics', 200.0)")

    # Alice: 3 recent orders
    cur.execute("INSERT INTO orders VALUES (1, 1, '2026-08-01')")
    cur.execute("INSERT INTO orders VALUES (2, 1, '2026-08-10')")
    cur.execute("INSERT INTO orders VALUES (3, 1, '2026-08-20')")
    # Bob: 1 order, long ago
    cur.execute("INSERT INTO orders VALUES (4, 2, '2025-06-01')")

    # order items: Alice buys Gadgets (higher value), Bob buys one Widget
    cur.execute("INSERT INTO order_items VALUES (1, 1, 2, 2)")  # 2x Gadget = 400
    cur.execute("INSERT INTO order_items VALUES (2, 2, 2, 1)")  # 1x Gadget = 200
    cur.execute("INSERT INTO order_items VALUES (3, 3, 1, 1)")  # 1x Widget = 100
    cur.execute("INSERT INTO order_items VALUES (4, 4, 1, 1)")  # 1x Widget = 100

    connection.commit()
    yield connection
    connection.close()


def run_query(connection, filename):
    path = os.path.join(QUERIES_DIR, filename)
    with open(path) as f:
        query = f.read()
    return connection.execute(query).fetchall()


class TestRFMSegmentation:
    def test_alice_has_more_orders_and_higher_spend_than_bob(self, conn):
        results = run_query(conn, "rfm_segmentation.sql")
        by_customer = {row[0]: row for row in results}

        alice = by_customer[1]
        bob = by_customer[2]

        # columns: customer_id, recency_days, frequency, monetary, r,f,m, rfm_total, segment
        assert alice[2] == 3          # frequency
        assert bob[2] == 1
        assert alice[3] == 700.0      # monetary
        assert bob[3] == 100.0

    def test_alice_scores_higher_than_bob_overall(self, conn):
        results = run_query(conn, "rfm_segmentation.sql")
        by_customer = {row[0]: row for row in results}
        assert by_customer[1][7] > by_customer[2][7]  # rfm_total

    def test_segment_labels_are_valid(self, conn):
        results = run_query(conn, "rfm_segmentation.sql")
        valid_segments = {"Champion", "Loyal", "At Risk", "Churned"}
        for row in results:
            assert row[8] in valid_segments


class TestRevenueTrend:
    def test_revenue_trend_has_expected_months(self, conn):
        results = run_query(conn, "revenue_trend.sql")
        months = [row[0] for row in results]
        assert "2026-08" in months
        assert "2025-06" in months

    def test_august_revenue_matches_expected_total(self, conn):
        results = run_query(conn, "revenue_trend.sql")
        by_month = {row[0]: row for row in results}
        # Alice's 3 August orders: 400 + 200 + 100 = 700
        assert by_month["2026-08"][1] == 700.0


class TestTopProductByRegion:
    def test_north_top_product_is_gadget(self, conn):
        results = run_query(conn, "top_product_by_region.sql")
        by_region = {row[0]: row for row in results}
        assert by_region["North"][1] == "Gadget"

    def test_south_top_product_is_widget(self, conn):
        results = run_query(conn, "top_product_by_region.sql")
        by_region = {row[0]: row for row in results}
        assert by_region["South"][1] == "Widget"
