"""Generate a reproducible sample order export for the analytics demo."""

from __future__ import annotations

import argparse
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd


PRODUCTS = [
    {
        "product_name": "Premium cookware set",
        "category": "Home",
        "unit_price": 59.90,
        "unit_cogs": 29.95,
        "shipping_cost": 18.00,
        "return_rate": 0.35,
        "weight": 10,
    },
    {
        "product_name": "Travel organizer",
        "category": "Accessories",
        "unit_price": 49.90,
        "unit_cogs": 22.45,
        "shipping_cost": 11.00,
        "return_rate": 0.35,
        "weight": 2,
    },
    {
        "product_name": "Wireless earbuds",
        "category": "Electronics",
        "unit_price": 69.90,
        "unit_cogs": 27.96,
        "shipping_cost": 5.50,
        "return_rate": 0.09,
        "weight": 4,
    },
    {
        "product_name": "Desk lamp",
        "category": "Home",
        "unit_price": 44.90,
        "unit_cogs": 17.96,
        "shipping_cost": 6.00,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Everyday backpack",
        "category": "Accessories",
        "unit_price": 89.90,
        "unit_cogs": 40.46,
        "shipping_cost": 8.00,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Phone case",
        "category": "Accessories",
        "unit_price": 19.90,
        "unit_cogs": 6.97,
        "shipping_cost": 4.00,
        "return_rate": 0.09,
        "weight": 4,
    },
    {
        "product_name": "Weekly planner",
        "category": "Stationery",
        "unit_price": 14.90,
        "unit_cogs": 4.47,
        "shipping_cost": 3.50,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Fast charger",
        "category": "Electronics",
        "unit_price": 29.90,
        "unit_cogs": 11.96,
        "shipping_cost": 4.00,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Mechanical keyboard",
        "category": "Electronics",
        "unit_price": 54.90,
        "unit_cogs": 24.71,
        "shipping_cost": 6.50,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Wireless mouse",
        "category": "Electronics",
        "unit_price": 34.90,
        "unit_cogs": 13.96,
        "shipping_cost": 4.50,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Yoga mat",
        "category": "Fitness",
        "unit_price": 39.90,
        "unit_cogs": 15.96,
        "shipping_cost": 6.00,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Skincare set",
        "category": "Beauty",
        "unit_price": 64.90,
        "unit_cogs": 22.72,
        "shipping_cost": 5.50,
        "return_rate": 0.09,
        "weight": 2,
    },
    {
        "product_name": "Sleep mask",
        "category": "Wellness",
        "unit_price": 12.90,
        "unit_cogs": 3.87,
        "shipping_cost": 3.50,
        "return_rate": 0.09,
        "weight": 2,
    },
    {
        "product_name": "Fitness band",
        "category": "Fitness",
        "unit_price": 49.90,
        "unit_cogs": 22.46,
        "shipping_cost": 5.50,
        "return_rate": 0.09,
        "weight": 3,
    },
    {
        "product_name": "Insulated lunch bag",
        "category": "Accessories",
        "unit_price": 24.90,
        "unit_cogs": 9.96,
        "shipping_cost": 4.00,
        "return_rate": 0.09,
        "weight": 1,
    },
]

MARKETING_CHANNELS = ("Meta Ads", "Google Ads", "Organic")


def generate_orders(
    num_orders: int = 1500,
    num_customers: int = 450,
    seed: int = 42,
    end_date: date | None = None,
) -> pd.DataFrame:
    """Create one product row per order, including repeat customers and returns."""
    if num_orders < 1:
        raise ValueError("num_orders must be at least 1")
    if not 1 <= num_customers <= num_orders:
        raise ValueError("num_customers must be between 1 and num_orders")

    rng = random.Random(seed)
    last_day = end_date or date.today()
    customer_ids = [f"CUST-{number:04d}" for number in range(1, num_customers + 1)]
    repeat_weights = [1 / (number**0.7) for number in range(1, num_customers + 1)]
    product_weights = [product["weight"] for product in PRODUCTS]
    product_order_indices = {product["product_name"]: [] for product in PRODUCTS}
    rows = []

    for order_number in range(1, num_orders + 1):
        if order_number <= num_customers:
            customer_id = customer_ids[order_number - 1]
        else:
            customer_id = rng.choices(customer_ids, weights=repeat_weights, k=1)[0]

        product = rng.choices(PRODUCTS, weights=product_weights, k=1)[0]
        order_date = last_day - timedelta(days=rng.randrange(365))
        quantity = rng.choices((1, 2, 3), weights=(0.82, 0.15, 0.03), k=1)[0]
        product_order_indices[product["product_name"]].append(len(rows))
        rows.append(
            {
                "order_id": f"ORD-{order_number:06d}",
                "order_date": order_date.isoformat(),
                "customer_id": customer_id,
                "product_name": product["product_name"],
                "category": product["category"],
                "quantity": quantity,
                "unit_price": product["unit_price"],
                "unit_cogs": product["unit_cogs"],
                "shipping_cost": product["shipping_cost"],
                "marketing_channel": rng.choices(
                    MARKETING_CHANNELS, weights=(40, 35, 25), k=1
                )[0],
                "status": "Delivered",
            }
        )

    for product in PRODUCTS:
        product_indices = product_order_indices[product["product_name"]]
        return_count = round(len(product_indices) * product["return_rate"])
        for index in rng.sample(product_indices, k=return_count):
            rows[index]["status"] = "Returned"

    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=int, default=1500, help="number of orders")
    parser.add_argument("--customers", type=int, default=450, help="unique customers")
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("orders.csv"),
        help="destination CSV path (default: orders.csv)",
    )
    args = parser.parse_args()

    orders = generate_orders(args.orders, args.customers, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    orders.to_csv(args.output, index=False)
    print(f"Generated {len(orders):,} orders for {orders['customer_id'].nunique():,} "
          f"customers: {args.output}")


if __name__ == "__main__":
    main()
