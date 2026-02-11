import streamlit as st
import pandas as pd

# Snowflake imports
from snowflake.snowpark import Session
from snowflake.snowpark.context import get_active_session

# --------------------------------
# PAGE CONFIG
# --------------------------------
st.set_page_config(
    page_title="Electricity Analytics Dashboard",
    layout="wide"
)

st.title("⚡ Electricity Consumption Analytics Dashboard")
st.caption("Powered by Snowflake Medallion Architecture")

# --------------------------------
# CREATE SNOWFLAKE SESSION
# Works BOTH inside Snowflake + Streamlit Cloud
# --------------------------------
@st.cache_resource
def create_session():

    try:
        # If running inside Snowflake Streamlit
        return get_active_session()

    except Exception:
        # Running externally → use secrets
        connection_parameters = {
            "account": st.secrets["snowflake"]["account"],
            "user": st.secrets["snowflake"]["user"],
            "password": st.secrets["snowflake"]["password"],
            "role": st.secrets["snowflake"]["role"],
            "warehouse": st.secrets["snowflake"]["warehouse"],
            "database": st.secrets["snowflake"]["database"],
            "schema": st.secrets["snowflake"]["schema"],
        }

        return Session.builder.configs(connection_parameters).create()

session = create_session()

# --------------------------------
# QUERY FUNCTION (cached)
# --------------------------------
@st.cache_data(ttl=600)
def run_query(query):
    try:
        return session.sql(query).to_pandas()
    except Exception as e:
        st.error(f"Query failed: {e}")
        return pd.DataFrame()

# ============================================================
# 1️⃣ SEASONAL TRENDS
# ============================================================
st.header("📈 Seasonal Consumption Trends")

seasonal_df = run_query("""
SELECT *
FROM GOLD.SEASONAL_TRENDS
ORDER BY hour_slot
""")

if not seasonal_df.empty:

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Hourly Avg Consumption")
        hourly = seasonal_df.groupby("HOUR_SLOT")["AVG_CONSUMPTION"].mean()
        st.line_chart(hourly)

    with col2:
        st.subheader("Yearly Avg Consumption")
        yearly = seasonal_df.groupby("YEAR_SLOT")["AVG_CONSUMPTION"].mean()
        st.bar_chart(yearly)

# ============================================================
# 2️⃣ WEATHER CORRELATION
# ============================================================
st.header("🌦 Weather Impact Analysis")

weather_df = run_query("""
SELECT *
FROM GOLD.WEATHER_CORRELATION
""")

if not weather_df.empty:

    col1, col2, col3 = st.columns(3)

    col1.metric("Temperature Correlation",
                f"{weather_df.iloc[0]['CORR_TEMPERATURE']:.3f}")

    col2.metric("Humidity Correlation",
                f"{weather_df.iloc[0]['CORR_HUMIDITY']:.3f}")

    col3.metric("Wind Speed Correlation",
                f"{weather_df.iloc[0]['CORR_WINDSPEED']:.3f}")

# ============================================================
# 3️⃣ ZONE CONSUMPTION
# ============================================================
st.header("🏙 Zone-wise Consumption Comparison")

zone_df = run_query("""
SELECT *
FROM GOLD.ZONE_WISE_TRENDS
ORDER BY hour_slot
""")

if not zone_df.empty:

    zone_chart = zone_df.set_index("HOUR_SLOT")[
        ["ZONE1_AVG", "ZONE2_AVG", "ZONE3_AVG"]
    ]

    st.line_chart(zone_chart)

# ============================================================
# FOOTER
# ============================================================
st.divider()
st.success("✅ Dashboard Loaded Successfully")
