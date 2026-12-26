
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "aggregated_dashboard_data"

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)


@st.cache_data
def load_data():
    orders = pd.read_csv(DATA_DIR / "aggregated_orders.csv")
    experiment = pd.read_csv(DATA_DIR / "experiment_summary.csv")
    store_costs = pd.read_csv(DATA_DIR / "night_store_costs.csv")
    repeat = pd.read_csv(DATA_DIR / "repeat_summary.csv")

    orders["week"] = orders["week"].astype(str)
    orders["hour"] = orders["hour"].astype(int)

    return orders, experiment, store_costs, repeat


orders, experiment, store_costs, repeat = load_data()

st.title("🌙 Zippto Night Owl")
st.subheader("Are late-night orders making or losing money?")
st.caption(
    "Business performance dashboard | "
    "Night = 00:00–04:00 IST | Since launch = 28 September 2026"
)

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

cities = sorted(orders["city"].dropna().unique())
weeks = sorted(orders["week"].dropna().unique())
hours = sorted(orders["hour"].dropna().unique())
groups = sorted(orders["experiment_group"].dropna().unique())

selected_cities = st.sidebar.multiselect(
    "Select cities",
    cities,
    default=cities
)

launch_weeks = [
    week for week in weeks
    if week >= "2026-09-28/2026-10-04"
]

selected_weeks = st.sidebar.multiselect(
    "Select weeks",
    weeks,
    default=launch_weeks
)

selected_hours = st.sidebar.multiselect(
    "Select hours",
    hours,
    default=hours
)

selected_groups = st.sidebar.multiselect(
    "Experiment group",
    groups,
    default=groups
)

filtered = orders[
    orders["city"].isin(selected_cities)
    & orders["week"].isin(selected_weeks)
    & orders["hour"].isin(selected_hours)
    & orders["experiment_group"].isin(selected_groups)
].copy()

# --------------------------------------------------
# METRIC CALCULATIONS
# --------------------------------------------------

total_orders = filtered["orders"].sum()
total_gmv = filtered["gmv"].sum()
total_net_gmv = filtered["net_gmv"].sum()

total_aov = (
    total_gmv / total_orders if total_orders else 0
)

total_on_time = filtered["on_time_orders"].sum()

on_time_rate = (
    total_on_time / total_orders * 100 if total_orders else 0
)

variable_contribution = filtered["variable_contribution"].sum()

# Fixed store cost is calculated for selected city-weeks.
# Allocate it proportionally when an experiment group is selected.

all_night = orders[
    orders["time_period"] == "Night"
]

selected_night = filtered[
    filtered["time_period"] == "Night"
]

all_night_by_city_week = (
    all_night.groupby(["city", "week"])["orders"]
    .sum()
    .rename("all_night_orders")
    .reset_index()
)

selected_night_by_city_week = (
    selected_night.groupby(["city", "week"])["orders"]
    .sum()
    .rename("selected_night_orders")
    .reset_index()
)

cost_base = store_costs[
    store_costs["city"].isin(selected_cities)
    & store_costs["week"].isin(selected_weeks)
].copy()

cost_base = cost_base.merge(
    all_night_by_city_week,
    on=["city", "week"],
    how="left"
)

cost_base = cost_base.merge(
    selected_night_by_city_week,
    on=["city", "week"],
    how="left"
)

cost_base[["all_night_orders", "selected_night_orders"]] = (
    cost_base[["all_night_orders", "selected_night_orders"]]
    .fillna(0)
)

cost_base["allocated_cost"] = 0.0

valid = cost_base["all_night_orders"] > 0

cost_base.loc[valid, "allocated_cost"] = (
    cost_base.loc[valid, "night_store_cost"]
    * cost_base.loc[valid, "selected_night_orders"]
    / cost_base.loc[valid, "all_night_orders"]
)

night_fixed_cost = cost_base["allocated_cost"].sum()

total_contribution = variable_contribution - night_fixed_cost

margin_per_order = (
    total_contribution / total_orders if total_orders else 0
)

# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

st.header("Business Performance")

c1, c2, c3 = st.columns(3)

c1.metric("Delivered Orders", f"{total_orders:,.0f}")
c2.metric("Gross Merchandise Value", f"₹{total_gmv:,.0f}")
c3.metric("Net GMV", f"₹{total_net_gmv:,.0f}")

c4, c5, c6 = st.columns(3)

c4.metric("Average Order Value", f"₹{total_aov:,.2f}")
c5.metric("On-Time Delivery", f"{on_time_rate:.2f}%")
c6.metric("Contribution / Order", f"₹{margin_per_order:,.2f}")

st.caption(
    f"Variable contribution: ₹{variable_contribution:,.2f} | "
    f"Allocated night store cost: ₹{night_fixed_cost:,.2f} | "
    f"Total contribution: ₹{total_contribution:,.2f}"
)

# --------------------------------------------------
# DAY VS NIGHT
# --------------------------------------------------

st.divider()
st.header("Day vs Night Performance")

period_summary = (
    filtered.groupby("time_period", as_index=False)
    .agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        variable_contribution=("variable_contribution", "sum"),
        on_time_orders=("on_time_orders", "sum")
    )
)

period_summary["aov"] = (
    period_summary["gmv"] / period_summary["orders"]
)

period_summary["on_time_percentage"] = (
    period_summary["on_time_orders"]
    / period_summary["orders"] * 100
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        period_summary,
        x="time_period",
        y="orders",
        color="time_period",
        title="Delivered Orders: Day vs Night",
        text_auto=True
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        period_summary,
        x="time_period",
        y="aov",
        color="time_period",
        title="Average Order Value: Day vs Night",
        text_auto=".2f"
    )
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# CITY PERFORMANCE
# --------------------------------------------------

st.divider()
st.header("City Performance")

city_summary = (
    filtered.groupby("city", as_index=False)
    .agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

city_summary["variable_contribution_per_order"] = (
    city_summary["variable_contribution"]
    / city_summary["orders"]
)

city_night = selected_night.groupby("city")["orders"].sum()

city_cost = (
    cost_base.groupby("city")["allocated_cost"].sum()
)

city_summary["night_fixed_cost"] = (
    city_summary["city"].map(city_cost).fillna(0)
)

city_summary["total_contribution"] = (
    city_summary["variable_contribution"]
    - city_summary["night_fixed_cost"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        city_summary,
        x="city",
        y="orders",
        title="Delivered Orders by City",
        text_auto=True
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        city_summary,
        x="city",
        y="total_contribution",
        title="Contribution After Allocated Night Store Cost",
        text_auto=".2s"
    )
    st.plotly_chart(fig, use_container_width=True)

st.dataframe(city_summary, use_container_width=True)

# --------------------------------------------------
# WEEKLY TRENDS
# --------------------------------------------------

st.divider()
st.header("Weekly Business Trends")

weekly = (
    filtered.groupby("week", as_index=False)
    .agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

fig = px.line(
    weekly,
    x="week",
    y="orders",
    markers=True,
    title="Weekly Delivered Orders"
)

st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# EXPERIMENT RESULTS
# --------------------------------------------------

st.divider()
st.header("Free Delivery Experiment")

st.caption(
    "Experiment results cover all assigned users and are not changed "
    "by the dashboard's city, week or hour filters."
)

exp_display = experiment.copy()

if "orders_per_assigned_user" in exp_display.columns:
    exp_display["orders_per_assigned_user"] = (
        exp_display["orders_per_assigned_user"].round(4)
    )

if "conversion_percentage" in exp_display.columns:
    exp_display["conversion_percentage"] = (
        exp_display["conversion_percentage"].round(2)
    )

st.dataframe(exp_display, use_container_width=True)

if len(experiment) >= 2:
    control = experiment[
        experiment["experiment_group"] == "control"
    ]

    treatment = experiment[
        experiment["experiment_group"] == "free_delivery"
    ]

    if not control.empty and not treatment.empty:
        control_rate = control.iloc[0]["orders_per_assigned_user"]
        treatment_rate = treatment.iloc[0]["orders_per_assigned_user"]

        lift = (
            (treatment_rate / control_rate - 1) * 100
            if control_rate else 0
        )

        st.metric(
            "Free Delivery Lift in Orders per Assigned User",
            f"{lift:+.2f}%"
        )

# --------------------------------------------------
# REPEAT CUSTOMERS
# --------------------------------------------------

st.divider()
st.header("Night Customer Retention")

repeat_rate = repeat.iloc[0]["night_repeat_rate"]
r1, r2, r3 = st.columns(3)

r1.metric(
    "Customers with Night Orders",
    f"{repeat.iloc[0]['night_customers']:,.0f}"
)

r2.metric(
    "Repeat Night Customers",
    f"{repeat.iloc[0]['repeat_customers']:,.0f}"
)

r3.metric(
    "Night Repeat Rate",
    f"{repeat_rate:.2f}%"
)

# --------------------------------------------------
# AGGREGATED DATA DRILL-DOWN
# --------------------------------------------------

st.divider()
st.header("Aggregated Data Drill-Down")

st.caption(
    "This table contains aggregated city, week, hour and experiment-group "
    "records, not individual customer or order records."
)

st.dataframe(
    filtered.sort_values(
        ["city", "week", "hour", "experiment_group"]
    ),
    use_container_width=True,
    hide_index=True
)

st.caption(
    "Zippto Night Owl | Business Analysis Project | "
    "All financial values in INR"
)
