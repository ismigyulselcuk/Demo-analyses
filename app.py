"""Interactive Streamlit dashboard for the order analytics demo."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from analytics import analyze_orders, load_orders


DEFAULT_ORDERS = Path(__file__).with_name("orders.csv")

st.set_page_config(page_title="Анализ на онлайн магазин", layout="wide")
st.title("Анализ на реалната печалба и клиентите")
st.caption(
    "Качи CSV с поръчки или използвай примерния orders.csv. "
    "Необходими са всички колони от шаблона."
)

uploaded_file = st.file_uploader("Качи CSV файл", type=["csv"])

try:
    if uploaded_file is not None:
        orders = load_orders(BytesIO(uploaded_file.getvalue()))
        source_label = uploaded_file.name
    elif DEFAULT_ORDERS.exists():
        orders = load_orders(DEFAULT_ORDERS)
        source_label = DEFAULT_ORDERS.name
    else:
        st.info("Не е намерен orders.csv. Стартирай generate_data.py или качи CSV файл.")
        st.stop()

    tables = analyze_orders(orders)
except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as error:
    st.error(f"Неуспешно зареждане на поръчките: {error}")
    st.stop()

st.caption(f"Източник: {source_label} · {len(orders):,} поръчки")

products = tables["product_profitability"]
customers = tables["customer_rfm"]
monthly = tables["monthly_trend"]
channels = tables["channel_performance"]

total_revenue = products["revenue"].sum()
net_profit = products["net_profit"].sum()
profit_margin = net_profit / total_revenue * 100 if total_revenue else 0
return_rate = orders["status"].eq("Returned").mean() * 100

kpi_columns = st.columns(4)
kpi_columns[0].metric("Общ оборот", f"{total_revenue:,.2f}")
kpi_columns[1].metric("Нетна печалба", f"{net_profit:,.2f}")
kpi_columns[2].metric("Марж", f"{profit_margin:.1f}%")
kpi_columns[3].metric("Върнати поръчки", f"{return_rate:.1f}%")

left_chart, right_chart = st.columns(2)
with left_chart:
    st.subheader("Оборот и печалба по месеци")
    trend_chart = px.line(
        monthly,
        x="month",
        y=["revenue", "net_profit"],
        markers=True,
        labels={"month": "Месец", "value": "Сума", "variable": "Показател"},
    )
    st.plotly_chart(trend_chart, use_container_width=True)

with right_chart:
    st.subheader("Нетна печалба по продукти")
    product_chart = px.bar(
        products.sort_values("net_profit"),
        x="net_profit",
        y="product_name",
        orientation="h",
        color="net_profit",
        color_continuous_scale="RdYlGn",
        hover_data=["revenue", "return_rate_pct"],
        labels={
            "net_profit": "Нетна печалба",
            "product_name": "Продукт",
            "revenue": "Оборот",
            "return_rate_pct": "Върнати поръчки (%)",
        },
    )
    st.plotly_chart(product_chart, use_container_width=True)

left_chart, right_chart = st.columns(2)
with left_chart:
    st.subheader("Клиентски сегменти")
    segment_counts = (
        customers["segment"].value_counts().rename_axis("segment").reset_index(name="customers")
    )
    segment_chart = px.pie(
        segment_counts,
        names="segment",
        values="customers",
        hole=0.45,
        labels={"segment": "Сегмент", "customers": "Клиенти"},
    )
    st.plotly_chart(segment_chart, use_container_width=True)

with right_chart:
    st.subheader("Печалба на поръчка по канал")
    channel_chart = px.bar(
        channels.sort_values("net_profit_per_order"),
        x="net_profit_per_order",
        y="marketing_channel",
        orientation="h",
        color="net_profit_per_order",
        color_continuous_scale="Blues",
        labels={
            "net_profit_per_order": "Печалба на поръчка",
            "marketing_channel": "Канал",
        },
    )
    st.plotly_chart(channel_chart, use_container_width=True)

st.subheader("Резултати")
with st.expander("Печалба по продукти", expanded=True):
    st.dataframe(products, hide_index=True, use_container_width=True)
with st.expander("Резултати по маркетингови канали"):
    st.dataframe(channels, hide_index=True, use_container_width=True)
with st.expander("Месечни резултати"):
    st.dataframe(monthly, hide_index=True, use_container_width=True)
with st.expander("RFM данни за клиенти"):
    segment_options = sorted(customers["segment"].unique())
    selected_segments = st.multiselect(
        "Филтрирай по сегмент", segment_options, default=segment_options
    )
    st.dataframe(
        customers.loc[customers["segment"].isin(selected_segments)],
        hide_index=True,
        use_container_width=True,
    )
