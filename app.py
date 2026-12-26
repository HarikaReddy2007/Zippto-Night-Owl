from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

# --------------------------------------------------
# PAGE SETTINGS
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Owl Dashboard",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 Zippto Night Owl")
st.subheader("Late-Night Orders: Business Performance Dashboard")
st.caption("Analysis period: 16 weeks | Launch date: 28 September 2026")

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "cleaned"
RAW_DIR = BASE_DIR / "data" / "raw" / "extracted"

@st.cache_data
def load_data():
    delivered = pd.read_csv(DATA_DIR / "cleaned_delivered.csv")
    refunds = pd.read_csv(DATA_DIR / "cleaned_refunds.csv")

    delivered["created_at_ist"] = pd.to_datetime(
        delivered["created_at_ist"], errors="coerce"
    )
    refunds["created_at_ist"] = pd.to_datetime(
        refunds["created_at_ist"], errors="coerce"
    )

    delivered["date"] = delivered["created_at_ist"].dt.date
    delivered["week"] = (
        delivered["created_at_ist"]
        .dt.to_period("W")
        .astype(str)
    )
    delivered["hour"] = delivered["created_at_ist"].dt.hour

    delivered["time_period"] = delivered["hour"].apply(
        lambda h: "Night" if 0 <= h <= 3 else "Day"
    )

    delivered["rider_cost"] = delivered["hour"].apply(
        lambda h: 58 if 0 <= h <= 3
        else 42 if h in [4, 5, 22, 23]
        else 34
    )

    # Link refund rows to their original delivered orders.
    refunds["original_order_id"] = (
        refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
    )

    refund_totals = (
        refunds.groupby("original_order_id")["gmv"]
        .sum()
        .abs()
        .reset_index(name="refunded_gmv")
    )

    delivered = delivered.merge(
        refund_totals,
        left_on="order_id",
        right_on="original_order_id",
        how="left"
    )

    delivered["refunded_gmv"] = delivered["refunded_gmv"].fillna(0)

    # Load experiment assignments if the file is available.
    experiment_path = RAW_DIR / "experiment_assignment.csv"

    if experiment_path.exists():
        experiment = pd.read_csv(experiment_path)
        delivered = delivered.merge(
            experiment[["customer_id", "experiment_group"]],
            on="customer_id",
            how="left"
        )
    else:
        delivered["experiment_group"] = "Not available"

    return delivered


try:
    df = load_data()
except Exception as e:
    st.error(f"Unable to load the data: {e}")
    st.info(
        "Check that cleaned_delivered.csv and cleaned_refunds.csv "
        "are inside data/cleaned."
    )
    st.stop()

# --------------------------------------------------
# FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

cities = sorted(df["city"].dropna().unique().tolist())
selected_cities = st.sidebar.multiselect(
    "Select city",
    cities,
    default=cities
)

weeks = sorted(df["week"].dropna().unique().tolist())

launch_weeks = [
    week for week in weeks
    if week.split("/")[0] >= "2026-09-28"
]

selected_weeks = st.sidebar.multiselect(
    "Select week",
    weeks,
    default=launch_weeks
)

hours = sorted(df["hour"].dropna().unique().tolist())
selected_hours = st.sidebar.multiselect(
    "Select hour",
    hours,
    default=hours
)

groups = sorted(df["experiment_group"].dropna().unique().tolist())
selected_groups = st.sidebar.multiselect(
    "Experiment group",
    groups,
    default=groups
)

filtered = df[
    df["city"].isin(selected_cities)
    & df["week"].isin(selected_weeks)
    & df["hour"].isin(selected_hours)
    & df["experiment_group"].isin(selected_groups)
].copy()

if filtered.empty:
    st.warning("No orders match these filters. Please change your selections.")
    st.stop()

# --------------------------------------------------
# BUSINESS METRICS
# --------------------------------------------------

filtered["net_revenue"] = (
    0.22 * (filtered["gmv"] - filtered["discount"])
    + filtered["delivery_fee"]
)

filtered["variable_contribution"] = (
    filtered["net_revenue"]
    - filtered["rider_cost"]
    - 7
)

filtered["net_gmv"] = (
    filtered["gmv"] - filtered["refunded_gmv"]
)

night_mask = filtered["time_period"] == "Night"
night_orders = filtered[night_mask]
day_orders = filtered[~night_mask]

# Fixed night store cost:
# 16 night-enabled stores × ₹2,300 per store-night.
# For a city selection, allocate the total equally across four cities.
# Fixed night store costs are charged for every selected
# calendar night, including nights with zero orders.

selected_nights = 0

if any(0 <= hour <= 3 for hour in selected_hours):
    for week in selected_weeks:
        week_start, week_end = week.split("/")
        week_start = pd.to_datetime(week_start)
        week_end = pd.to_datetime(week_end)

        launch_date = pd.Timestamp("2026-09-28")
        last_date = pd.Timestamp("2026-11-22")

        start = max(week_start, launch_date)
        end = min(week_end, last_date)

        if start <= end:
            selected_nights += (end - start).days + 1

night_store_cost = (
    16 * 2300 * selected_nights * len(selected_cities) / 4
)
total_orders = len(filtered)
total_gmv = filtered["gmv"].sum()
net_gmv = filtered["net_gmv"].sum()
aov = filtered["gmv"].mean()
on_time_orders = (
    filtered["delivered_minutes"] <= filtered["promised_minutes"]
).sum()
on_time_rate = 100 * on_time_orders / total_orders

repeat_customers = (
    night_orders.groupby("customer_id").size()
    .gt(1).sum()
)
night_customers = night_orders["customer_id"].nunique()
night_repeat_rate = (
    100 * repeat_customers / night_customers
    if night_customers else 0
)

total_contribution = (
    filtered["variable_contribution"].sum() - night_store_cost
)
margin_per_order = total_contribution / total_orders

# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

st.header("Business Performance")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Net GMV", f"₹{net_gmv:,.0f}")
c3.metric("Average Order Value", f"₹{aov:,.2f}")
c4.metric("On-Time Delivery", f"{on_time_rate:.2f}%")

c5, c6, c7, c8 = st.columns(4)

c5.metric("Contribution Margin", f"₹{total_contribution:,.0f}")
c6.metric("Margin per Order", f"₹{margin_per_order:,.2f}")
c7.metric("Night Repeat Rate", f"{night_repeat_rate:.2f}%")
c8.metric("Night Orders", f"{len(night_orders):,}")

st.divider()

# --------------------------------------------------
# NIGHT VS DAY ANALYSIS
# --------------------------------------------------

st.header("Night vs Day Performance")

comparison = pd.DataFrame({
    "Time Period": ["Day", "Night"],
    "Orders": [len(day_orders), len(night_orders)],
    "AOV": [
        day_orders["gmv"].mean() if len(day_orders) else 0,
        night_orders["gmv"].mean() if len(night_orders) else 0
    ],
    "Margin per Order": [
        day_orders["variable_contribution"].mean()
        if len(day_orders) else 0,
        (
            night_orders["variable_contribution"].sum()
            - night_store_cost
        ) / len(night_orders)
        if len(night_orders) else 0
    ]
})

left, right = st.columns(2)

with left:
    fig = px.bar(
        comparison,
        x="Time Period",
        y="Orders",
        color="Time Period",
        title="Delivered Orders: Day vs Night",
        text_auto=True
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        comparison,
        x="Time Period",
        y="AOV",
        color="Time Period",
        title="Average Order Value: Day vs Night",
        text_auto=".2f"
    )
    st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------
# CITY PERFORMANCE
# --------------------------------------------------

st.header("City-wise Performance")

city_summary = (
    filtered.groupby("city")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
    .reset_index()
)

city_summary["night_orders"] = (
    filtered[filtered["time_period"] == "Night"]
    .groupby("city")["order_id"]
    .count()
    .reindex(city_summary["city"])
    .fillna(0)
    .values
)

city_summary["allocated_night_store_cost"] = (
    night_store_cost / len(selected_cities)
    if selected_cities else 0
)

city_summary["contribution_margin"] = (
    city_summary["variable_contribution"]
    - city_summary["allocated_night_store_cost"]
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
        y="contribution_margin",
        title="Contribution Margin by City",
        text_auto=".2s"
    )
    st.plotly_chart(fig, use_container_width=True)

st.dataframe(city_summary, use_container_width=True)

# --------------------------------------------------
# WEEKLY TRENDS
# --------------------------------------------------

st.header("Weekly Order Trends")

weekly = (
    filtered.groupby("week")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum")
    )
    .reset_index()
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
# EXPERIMENT ANALYSIS
# --------------------------------------------------



# --------------------------------------------------
# ORDER-LEVEL DRILL-DOWN
# --------------------------------------------------
st.header("Order-level Details")

detail_columns = [
    "order_id",
    "customer_id",
    "city",
    "created_at_ist",
    "time_period",
    "gmv",
    "discount",
    "delivery_fee",
    "refunded_gmv",
    "experiment_group"
]

st.dataframe(
    filtered[detail_columns].sort_values(
        "created_at_ist",
        ascending=False
    ),
    use_container_width=True,
    hide_index=True
)
# --------------------------------------------------
# EXPERIMENT ANALYSIS
# --------------------------------------------------

st.header("Free Delivery Experiment")

experiment = pd.read_csv(
    RAW_DIR / "experiment_assignment.csv"
)

night_user_orders = (
    df[
        (df["time_period"] == "Night")
        & (df["created_at_ist"] >= "2026-09-28")
    ]
    .groupby("customer_id")
    .size()
    .reset_index(name="night_orders")
)

experiment_results = experiment.merge(
    night_user_orders,
    on="customer_id",
    how="left"
)

experiment_results["night_orders"] = (
    experiment_results["night_orders"].fillna(0)
)

experiment_summary = (
    experiment_results.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "count"),
        converted_users=("night_orders", lambda x: (x > 0).sum()),
        total_night_orders=("night_orders", "sum"),
        orders_per_assigned_user=("night_orders", "mean")
    )
    .reset_index()
)

experiment_summary["conversion_percentage"] = (
    100 * experiment_summary["converted_users"]
    / experiment_summary["assigned_users"]
)

st.dataframe(
    experiment_summary.round(4),
    use_container_width=True,
    hide_index=True
)

st.caption(
    "Experiment results use all assigned users, including users "
    "with zero night orders. Results cover the full experiment period."
)