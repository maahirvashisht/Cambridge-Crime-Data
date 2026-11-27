import os
import logging
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


load_dotenv(Path(__file__).resolve().parent / ".env")

logging.basicConfig(level=logging.INFO)

TABLE_NAME = "crime_incidents"

BG = "#090B0F"
PANEL = "#11151B"
BORDER = "#252A32"
ACCENT = "#5EC4D2"
TEXT = "#E5E7EB"
MUTED = "#858D98"

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("POSTGRES_USER"),
    password=os.getenv("POSTGRES_PASSWORD"),
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=int(os.getenv("DB_PORT", 5433)),
    database=os.getenv("POSTGRES_DB", "cpd_db"),
    query=(
        {"sslmode": "require"}
        if os.getenv("DB_SSLMODE") == "require"
        else {}
    )
)

st.set_page_config(
    page_title="Crime Analytics",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #090B0F;
    color: #E5E7EB;
}

header[data-testid="stHeader"] {
    background: #090B0F;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background: #0D1015;
    border-right: 1px solid #252A32;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 2rem;
}

h1, h2, h3 {
    color: #E5E7EB !important;
    font-weight: 600 !important;
    letter-spacing: -0.7px;
}

p, label, span {
    color: inherit;
}

.small-label {
    color: #858D98;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1.2px;
    text-transform: uppercase;
}

.dashboard-title {
    font-size: 34px;
    font-weight: 700;
    letter-spacing: -1.5px;
    color: #F0F2F4;
    margin-bottom: 5px;
}

.dashboard-subtitle {
    color: #858D98;
    font-size: 13px;
    margin-bottom: 30px;
}

.section-heading {
    font-size: 19px;
    font-weight: 600;
    color: #E5E7EB;
    margin-top: 25px;
    margin-bottom: 15px;
}

.kpi-card {
    background: #11151B;
    border: 1px solid #252A32;
    border-radius: 9px;
    padding: 19px 20px;
    min-height: 112px;
}

.kpi-label {
    color: #858D98;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    margin-bottom: 12px;
}

.kpi-value {
    color: #F0F2F4;
    font-size: 27px;
    font-weight: 600;
    letter-spacing: -0.8px;
    overflow-wrap: anywhere;
}

.kpi-accent {
    width: 24px;
    height: 3px;
    background: #718F7E;
    border-radius: 3px;
    margin-top: 12px;
}

[data-testid="stMetric"] {
    background: #11151B;
    border: 1px solid #252A32;
    border-radius: 9px;
    padding: 18px;
}

[data-testid="stMetricLabel"] {
    color: #858D98 !important;
}

[data-testid="stMetricValue"] {
    color: #E5E7EB !important;
}

[data-testid="stPlotlyChart"] {
    background: #11151B;
    border: 1px solid #252A32;
    border-radius: 9px;
    padding: 8px;
}

.stTextInput input,
.stDateInput input {
    background: #11151B !important;
    color: #E5E7EB !important;
    border: 1px solid #303640 !important;
    border-radius: 7px !important;
}

.stMultiSelect [data-baseweb="select"] > div {
    background: #11151B;
    border-color: #303640;
    border-radius: 7px;
}

.stButton button,
.stDownloadButton button {
    background: #1A241F;
    color: #A8C1B1;
    border: 1px solid #405449;
    border-radius: 7px;
    font-weight: 500;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background: #26382E;
    color: #FFFFFF;
    border-color: #718F7E;
}

hr {
    border-color: #252A32;
}

[data-testid="stDataFrame"] {
    border: 1px solid #252A32;
    border-radius: 8px;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_engine():
    return create_engine(
        DB_URL,
        pool_pre_ping=True
    )


@st.cache_data(ttl=60)
def load_data():

    query = text(f"""
        SELECT
            date_time,
            id,
            type,
            subtype,
            location,
            description,
            last_updated,
            incident_date,
            incident_hour,
            day_of_week,
            incident_month,
            incident_year
        FROM {TABLE_NAME}
        ORDER BY date_time DESC
    """)

    with get_engine().connect() as connection:
        data = pd.read_sql(query, connection)

    data["date_time"] = pd.to_datetime(
        data["date_time"], errors="coerce"
    )

    data["incident_date"] = pd.to_datetime(
        data["incident_date"], errors="coerce"
    )

    for column in [
        "incident_year",
        "incident_month",
        "incident_hour"
    ]:
        data[column] = pd.to_numeric(
            data[column], errors="coerce"
        )

    data["day_of_week"] = (
        data["day_of_week"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    return data



def style_chart(fig, height=350):

    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor=PANEL,
        plot_bgcolor=PANEL,
        font=dict(
            family="Inter",
            color=TEXT,
            size=11
        ),
        title=dict(
            font=dict(size=14, color=TEXT),
            x=0.03,
            xanchor="left"
        ),
        margin=dict(
            l=25,
            r=25,
            t=65,
            b=35
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=MUTED)
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            linecolor=BORDER,
            tickfont=dict(color=MUTED)
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="#242A31",
            zeroline=False,
            linecolor=BORDER,
            tickfont=dict(color=MUTED)
        )
    )

    return fig



st.markdown("""
<div class="small-label">
    CAMBRIDGE / CRIME INTELLIGENCE
</div>

<div class="dashboard-title">
    Crime Analytics
</div>

<div class="dashboard-subtitle">
    Incident monitoring · Cambridge Police Department
</div>
""", unsafe_allow_html=True)

try:
    df = load_data()

except Exception as error:
    st.error(f"Database connection failed: {error}")
    st.stop()

if df.empty:
    st.warning("No incident records found.")
    st.stop()

st.sidebar.markdown("""
<div class="small-label">ANALYTICS</div>
<h3 style="margin-top:8px;">Filters</h3>
""", unsafe_allow_html=True)

crime_types = sorted(
    df["type"].dropna().unique().tolist()
)

selected_types = st.sidebar.multiselect(
    "Crime category",
    crime_types,
    default=crime_types
)

years = sorted(
    df["incident_year"].dropna().astype(int).unique().tolist()
)

selected_years = st.sidebar.multiselect(
    "Incident year",
    years,
    default=years
)

locations = sorted(
    df["location"].dropna().unique().tolist()
)

selected_locations = st.sidebar.multiselect(
    "Location",
    locations
)

min_date = df["incident_date"].min()
max_date = df["incident_date"].max()

if pd.notna(min_date) and pd.notna(max_date):

    date_range = st.sidebar.date_input(
        "Date range",
        value=(min_date.date(), max_date.date()),
        min_value=min_date.date(),
        max_value=max_date.date()
    )

else:
    date_range = None

st.sidebar.divider()

if st.sidebar.button("Reset filters", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

if st.sidebar.button("Refresh data", use_container_width=True):
    st.cache_data.clear()
    st.rerun()


filtered_df = df[
    df["type"].isin(selected_types)
    & df["incident_year"].isin(selected_years)
].copy()

if selected_locations:
    filtered_df = filtered_df[
        filtered_df["location"].isin(selected_locations)
    ]

if date_range and len(date_range) == 2:

    start_date, end_date = date_range

    filtered_df = filtered_df[
        filtered_df["incident_date"].dt.date.between(
            start_date, end_date
        )
    ]


st.markdown(
    '<div class="section-heading">Overview</div>',
    unsafe_allow_html=True
)

total_incidents = len(filtered_df)

crime_categories = filtered_df["type"].nunique()

most_common = (
    filtered_df["type"].mode().iloc[0]
    if not filtered_df.empty else "N/A"
)

unique_locations = filtered_df["location"].nunique()


def kpi_card(label, value):

    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-accent"></div>
    </div>
    """, unsafe_allow_html=True)


col1, col2, col3, col4 = st.columns(4)

with col1:
    kpi_card("Total incidents", f"{total_incidents:,}")

with col2:
    kpi_card("Crime categories", f"{crime_categories:,}")

with col3:
    kpi_card("Top category", str(most_common))

with col4:
    kpi_card("Unique locations", f"{unique_locations:,}")


st.markdown("---")


if filtered_df.empty:

    st.warning(
        "No incidents match the selected filters. "
        "Try changing your filter selections."
    )

    st.stop()


st.markdown(
    '<div class="section-heading">Crime distribution</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

crime_counts = (
    filtered_df["type"]
    .value_counts()
    .reset_index()
)

crime_counts.columns = ["Crime Type", "Incidents"]

with col1:

    fig = px.bar(
        crime_counts.head(15).sort_values("Incidents"),
        x="Incidents",
        y="Crime Type",
        orientation="h",
        title="Most reported crime types",
        color_discrete_sequence=[ACCENT]
    )

    fig.update_layout(
        yaxis_title=None,
        xaxis_title="Incidents"
    )

    st.plotly_chart(
        style_chart(fig, 420),
        use_container_width=True
    )


with col2:

    fig = px.pie(
        crime_counts.head(10),
        names="Crime Type",
        values="Incidents",
        title="Crime category breakdown",
        hole=0.65,
        color_discrete_sequence=[
            "#5EC4D2",
            "#1A3E43",
            "#305641",
            "#2A4233",
            "#3D5146",
            "#657F73",
            "#C1D0C6"
        ]
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent"
    )

    st.plotly_chart(
        style_chart(fig, 420),
        use_container_width=True
    )


st.markdown(
    '<div class="section-heading">Crime trends</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)


with col1:

    monthly = (
        filtered_df.dropna(subset=["incident_date"])
        .assign(
            Month=lambda x: (
                x["incident_date"]
                .dt.to_period("M")
                .astype(str)
            )
        )
        .groupby("Month")
        .size()
        .reset_index(name="Incidents")
    )

    fig = px.line(
        monthly,
        x="Month",
        y="Incidents",
        markers=True,
        title="Monthly incident activity",
        color_discrete_sequence=[ACCENT]
    )

    fig.update_traces(
        line=dict(width=2),
        marker=dict(size=5)
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


with col2:

    yearly = (
        filtered_df.dropna(subset=["incident_year"])
        .groupby("incident_year")
        .size()
        .reset_index(name="Incidents")
    )

    fig = px.bar(
        yearly,
        x="incident_year",
        y="Incidents",
        title="Yearly incident activity",
        color_discrete_sequence=[ACCENT]
    )

    fig.update_layout(
        xaxis_title="Year",
        yaxis_title="Incidents"
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


st.markdown(
    '<div class="section-heading">Time analysis</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)


with col1:

    day_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    day_counts = (
        filtered_df["day_of_week"]
        .value_counts()
        .reindex(day_order, fill_value=0)
        .reset_index()
    )

    day_counts.columns = ["Day", "Incidents"]

    fig = px.bar(
        day_counts,
        x="Day",
        y="Incidents",
        title="Incidents by day",
        color_discrete_sequence=[ACCENT]
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


with col2:

    hour_counts = (
        filtered_df["incident_hour"]
        .dropna()
        .value_counts()
        .sort_index()
        .reset_index()
    )

    hour_counts.columns = ["Hour", "Incidents"]

    fig = px.bar(
        hour_counts,
        x="Hour",
        y="Incidents",
        title="Incidents by hour",
        color_discrete_sequence=[ACCENT]
    )

    fig.update_layout(
        xaxis=dict(
            tickmode="linear",
            dtick=2,
            title="Hour of day"
        )
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


st.markdown("---")

st.markdown(
    '<div class="section-heading">Incident explorer</div>',
    unsafe_allow_html=True
)

search = st.text_input(
    "Search records",
    placeholder="Search ID, description, location or crime type..."
)

explorer_df = filtered_df.copy()

if search:

    search_columns = [
        "id",
        "type",
        "subtype",
        "location",
        "description"
    ]

    mask = pd.Series(
        False,
        index=explorer_df.index
    )

    for column in search_columns:

        mask |= explorer_df[column].astype(str).str.contains(
            search,
            case=False,
            na=False,
            regex=False
        )

    explorer_df = explorer_df[mask]


st.caption(
    f"{len(explorer_df):,} matching records"
)

st.dataframe(
    explorer_df,
    use_container_width=True,
    hide_index=True,
    height=450
)

csv = explorer_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "Export CSV",
    data=csv,
    file_name="crime_incidents.csv",
    mime="text/csv"
)


st.markdown("---")

st.markdown(
    f"""
    <div style="
        display:flex;
        justify-content:space-between;
        color:#707985;
        font-size:11px;
        padding:10px 0;
    ">
        <span>CAMBRIDGE CRIME ANALYTICS</span>
        <span>{len(explorer_df):,} displayed / {len(df):,} total records</span>
        <span>POSTGRESQL · STREAMLIT</span>
    </div>
    """,
    unsafe_allow_html=True
)