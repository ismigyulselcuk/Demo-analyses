from datetime import date
import unittest

import pandas as pd

from analytics import analyze_orders
from generate_data import generate_orders


class GenerateOrdersTests(unittest.TestCase):
    def test_generates_reproducible_orders_with_problematic_return_rates(self) -> None:
        first = generate_orders(seed=7, end_date=date(2026, 12, 15))
        second = generate_orders(seed=7, end_date=date(2026, 12, 15))

        pd.testing.assert_frame_equal(first, second)
        self.assertEqual(len(first), 1500)
        self.assertEqual(first["customer_id"].nunique(), 450)
        self.assertEqual(first["order_id"].nunique(), 1500)
        self.assertTrue(first["order_date"].between("2025-12-16", "2026-12-15").all())
        high_return_rates = (
            first.groupby("product_name")["status"]
            .apply(lambda status: status.eq("Returned").mean())
            .nlargest(2)
        )
        self.assertTrue(high_return_rates.between(0.25, 0.45).all())
        profitability = analyze_orders(first, as_of_date=date(2026, 12, 15))[
            "product_profitability"
        ]
        top_revenue_product = profitability.iloc[0]
        self.assertEqual(top_revenue_product["product_name"], "Premium cookware set")
        self.assertLess(top_revenue_product["net_profit"], 0)


class AnalyzeOrdersTests(unittest.TestCase):
    def test_profit_rfm_month_and_channel_metrics(self) -> None:
        orders = pd.DataFrame(
            [
                {
                    "order_id": "O1",
                    "order_date": "2026-12-01",
                    "customer_id": "C1",
                    "product_name": "Item",
                    "category": "Home",
                    "quantity": 1,
                    "unit_price": 100,
                    "unit_cogs": 40,
                    "shipping_cost": 5,
                    "marketing_channel": "Meta Ads",
                    "status": "Delivered",
                },
                {
                    "order_id": "O2",
                    "order_date": "2026-12-02",
                    "customer_id": "C1",
                    "product_name": "Item",
                    "category": "Home",
                    "quantity": 1,
                    "unit_price": 100,
                    "unit_cogs": 40,
                    "shipping_cost": 5,
                    "marketing_channel": "Meta Ads",
                    "status": "Returned",
                },
                {
                    "order_id": "O3",
                    "order_date": "2026-08-01",
                    "customer_id": "C2",
                    "product_name": "Item",
                    "category": "Home",
                    "quantity": 1,
                    "unit_price": 100,
                    "unit_cogs": 40,
                    "shipping_cost": 5,
                    "marketing_channel": "Organic",
                    "status": "Delivered",
                },
                {
                    "order_id": "O4",
                    "order_date": "2026-12-03",
                    "customer_id": "C3",
                    "product_name": "Item",
                    "category": "Home",
                    "quantity": 1,
                    "unit_price": 100,
                    "unit_cogs": 40,
                    "shipping_cost": 5,
                    "marketing_channel": "Organic",
                    "status": "Delivered",
                },
            ]
        )

        result = analyze_orders(orders, as_of_date=date(2026, 12, 15))

        product = result["product_profitability"].iloc[0]
        self.assertEqual(product["revenue"], 300)
        self.assertEqual(product["cogs"], 160)
        self.assertEqual(product["shipping_cost"], 20)
        self.assertEqual(product["net_profit"], 120)
        self.assertEqual(product["return_rate_pct"], 25)

        segments = result["customer_rfm"].set_index("customer_id")["segment"]
        self.assertEqual(segments["C1"], "Лоялни")
        self.assertEqual(segments["C2"], "В риск от загуба")
        self.assertEqual(segments["C3"], "Нови")
        self.assertEqual(result["monthly_trend"].shape[0], 2)
        self.assertEqual(
            result["channel_performance"].iloc[0]["marketing_channel"], "Organic"
        )


if __name__ == "__main__":
    unittest.main()
