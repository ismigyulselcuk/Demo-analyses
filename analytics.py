"""Analyze order profitability, customer RFM, monthly trends, and channels."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
from typing import IO, TypeAlias

import pandas as pd


REQUIRED_COLUMNS = {
    "order_id",
    "order_date",
    "customer_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "unit_cogs",
    "shipping_cost",
    "marketing_channel",
    "status",
}
NUMERIC_COLUMNS = ("quantity", "unit_price", "unit_cogs", "shipping_cost")
AnalyticsTables: TypeAlias = dict[str, pd.DataFrame]


def load_orders(path: str | Path | IO[bytes]) -> pd.DataFrame:
    """Read an order CSV and report schema or value problems explicitly."""
    orders = pd.read_csv(path)
    missing_columns = sorted(REQUIRED_COLUMNS - set(orders.columns))
    if missing_columns:
        raise ValueError(f"CSV is missing required columns: {', '.join(missing_columns)}")
    if orders.empty:
        raise ValueError("CSV contains no orders")

    orders = orders.copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"], errors="coerce")
    if orders["order_date"].isna().any():
        raise ValueError("order_date contains missing or invalid dates")

    for column in NUMERIC_COLUMNS:
        orders[column] = pd.to_numeric(orders[column], errors="coerce")
        if orders[column].isna().any():
            raise ValueError(f"{column} contains missing or non-numeric values")
        if (orders[column] < 0).any():
            raise ValueError(f"{column} cannot contain negative values")
    if (orders["quantity"] == 0).any():
        raise ValueError("quantity must be greater than zero")

    for column in ("order_id", "customer_id", "product_name", "marketing_channel", "status"):
        if orders[column].isna().any() or orders[column].astype(str).str.strip().eq("").any():
            raise ValueError(f"{column} contains missing or empty values")
    if orders["order_id"].duplicated().any():
        raise ValueError("order_id values must be unique (one product row per order)")

    invalid_statuses = sorted(set(orders["status"].unique()) - {"Delivered", "Returned"})
    if invalid_statuses:
        raise ValueError(
            "status must be 'Delivered' or 'Returned'; found: "
            + ", ".join(map(str, invalid_statuses))
        )
    return orders


def analyze_orders(
    orders: pd.DataFrame, as_of_date: date | pd.Timestamp | None = None
) -> AnalyticsTables:
    """Return product, RFM, monthly, and channel summaries for validated orders."""
    missing_columns = sorted(REQUIRED_COLUMNS - set(orders.columns))
    if missing_columns:
        raise ValueError(f"Orders are missing required columns: {', '.join(missing_columns)}")

    data = orders.copy()
    data["order_date"] = pd.to_datetime(data["order_date"], errors="coerce")
    if data["order_date"].isna().any():
        raise ValueError("order_date contains missing or invalid dates")
    if not data["status"].isin(("Delivered", "Returned")).all():
        raise ValueError("status must contain only 'Delivered' or 'Returned'")

    data["revenue"] = (
        data["quantity"] * data["unit_price"] * data["status"].eq("Delivered")
    )
    data["cogs"] = data["quantity"] * data["unit_cogs"]
    data["net_profit"] = data["revenue"] - data["cogs"] - data["shipping_cost"]
    data["returned"] = data["status"].eq("Returned")
    data["month"] = data["order_date"].dt.to_period("M").astype(str)

    product_profitability = (
        data.groupby(["product_name"], as_index=False)
        .agg(
            category=("category", "first"),
            revenue=("revenue", "sum"),
            cogs=("cogs", "sum"),
            shipping_cost=("shipping_cost", "sum"),
            net_profit=("net_profit", "sum"),
            order_count=("order_id", "nunique"),
            returned_orders=("returned", "sum"),
        )
    )
    product_profitability["return_rate_pct"] = (
        product_profitability["returned_orders"]
        / product_profitability["order_count"]
        * 100
    )
    product_profitability["profit_margin_pct"] = (
        product_profitability["net_profit"]
        .div(product_profitability["revenue"].where(product_profitability["revenue"] != 0))
        .fillna(0)
        * 100
    )
    product_profitability = product_profitability.sort_values(
        "revenue", ascending=False
    ).reset_index(drop=True)

    reference_date = pd.Timestamp(as_of_date or date.today()).normalize()
    customer_rfm = (
        data.groupby("customer_id", as_index=False)
        .agg(
            last_order_date=("order_date", "max"),
            frequency=("order_id", "nunique"),
            monetary=("revenue", "sum"),
        )
    )
    customer_rfm["recency_days"] = (
        reference_date - customer_rfm["last_order_date"].dt.normalize()
    ).dt.days
    if (customer_rfm["recency_days"] < 0).any():
        raise ValueError("as_of_date cannot be earlier than an order date")

    positive_spend = customer_rfm.loc[customer_rfm["monetary"] > 0, "monetary"]
    vip_minimum_spend = positive_spend.quantile(0.75) if not positive_spend.empty else 0

    def assign_segment(customer: pd.Series) -> str:
        if customer["recency_days"] >= 90:
            return "В риск от загуба"
        if (
            customer["frequency"] >= 5
            and customer["monetary"] > 0
            and customer["monetary"] >= vip_minimum_spend
        ):
            return "VIP клиенти"
        if customer["frequency"] <= 1:
            return "Нови"
        return "Лоялни"

    customer_rfm["segment"] = customer_rfm.apply(assign_segment, axis=1)
    customer_rfm = customer_rfm.sort_values(
        ["segment", "monetary"], ascending=[True, False]
    ).reset_index(drop=True)

    monthly_trend = (
        data.groupby("month", as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            cogs=("cogs", "sum"),
            shipping_cost=("shipping_cost", "sum"),
            net_profit=("net_profit", "sum"),
            order_count=("order_id", "nunique"),
            returned_orders=("returned", "sum"),
        )
        .sort_values("month")
        .reset_index(drop=True)
    )
    monthly_trend["return_rate_pct"] = (
        monthly_trend["returned_orders"] / monthly_trend["order_count"] * 100
    )

    channel_performance = (
        data.groupby("marketing_channel", as_index=False)
        .agg(
            revenue=("revenue", "sum"),
            net_profit=("net_profit", "sum"),
            order_count=("order_id", "nunique"),
            returned_orders=("returned", "sum"),
        )
    )
    channel_performance["return_rate_pct"] = (
        channel_performance["returned_orders"]
        / channel_performance["order_count"]
        * 100
    )
    channel_performance["net_profit_per_order"] = (
        channel_performance["net_profit"] / channel_performance["order_count"]
    )
    channel_performance["profit_margin_pct"] = (
        channel_performance["net_profit"]
        .div(channel_performance["revenue"].where(channel_performance["revenue"] != 0))
        .fillna(0)
        * 100
    )
    channel_performance = channel_performance.sort_values(
        "net_profit_per_order", ascending=False
    ).reset_index(drop=True)

    return {
        "product_profitability": product_profitability,
        "customer_rfm": customer_rfm,
        "monthly_trend": monthly_trend,
        "channel_performance": channel_performance,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("orders.csv"),
        help="order CSV path (default: orders.csv)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports"),
        help="directory for generated summary CSVs (default: reports)",
    )
    args = parser.parse_args()

    orders = load_orders(args.input)
    tables = analyze_orders(orders)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(args.output_dir / f"{name}.csv", index=False)

    delivered_revenue = tables["product_profitability"]["revenue"].sum()
    net_profit = tables["product_profitability"]["net_profit"].sum()
    return_rate = orders["status"].eq("Returned").mean() * 100

    print(f"Orders analyzed: {len(orders):,}")
    print(f"Delivered revenue: {delivered_revenue:,.2f}")
    print(f"Net profit: {net_profit:,.2f}")
    print(f"Returned orders: {return_rate:.1f}%")
    print("\nProduct profitability (highest revenue first):")
    print(tables["product_profitability"].to_string(index=False, float_format="%.2f"))
    print("\nCustomer segments:")
    print(tables["customer_rfm"]["segment"].value_counts().to_string())
    print("\nMonthly trend:")
    print(tables["monthly_trend"].to_string(index=False, float_format="%.2f"))
    print("\nChannel performance (net profit per order, highest first):")
    print(tables["channel_performance"].to_string(index=False, float_format="%.2f"))
    print(f"\nSummary CSVs saved to: {args.output_dir}")


if __name__ == "__main__":
    main()
