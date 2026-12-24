import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.db import engine

st.set_page_config(page_title="Poland Air Quality Monitor", layout="wide")

PL_TO_ASCII = str.maketrans("ĄĆĘŁŃÓŚŹŻąćęłńóśźż", "ACELNOSZZacelnoszz")

MONTHS = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

SEASONS = {True: "Heating season (Oct–Mar)", False: "Rest of the year"}
SEASON_COLORS = {"Heating season (Oct–Mar)": "#FF8C42", "Rest of the year": "#7FB3E8"}


@st.cache_data(ttl=3600)
def load_city_daily() -> pd.DataFrame:
    """Daily PM10 and weather for each city."""
    return pd.read_sql("SELECT * FROM city_daily", engine, parse_dates=["day"])


@st.cache_data(ttl=3600)
def load_bans() -> dict:
    """Coal ban dates for the treated cities."""
    bans = pd.read_sql(
        "SELECT city, effective_date FROM policy WHERE role = 'treated'",
        engine,
        parse_dates=["effective_date"],
    )
    return dict(zip(bans["city"], bans["effective_date"]))


@st.cache_data(ttl=3600)
def load_station_years() -> pd.DataFrame:
    """Annual PM10 mean for each station, with its location."""
    query = """
        SELECT s.station_code, s.name, s.city, s.lat, s.lon,
               EXTRACT(YEAR FROM d.day)::int AS year,
               AVG(d.pm10_mean) AS pm10_mean,
               COUNT(*) AS n_days
        FROM pm_daily d
        JOIN station s USING (station_code)
        GROUP BY s.station_code, s.name, s.city, s.lat, s.lon, year
    """
    return pd.read_sql(query, engine)


@st.cache_data(ttl=86400)
def load_hourly_profile() -> pd.DataFrame:
    """Sum and count of hourly PM10 by city, hour and season, 2015-2025."""
    query = """
        SELECT s.city,
               EXTRACT(HOUR FROM m.ts - INTERVAL '1 hour')::int AS hour,
               EXTRACT(MONTH FROM m.ts - INTERVAL '1 hour') IN (10, 11, 12, 1, 2, 3) AS is_heating,
               SUM(m.value) AS total,
               COUNT(*) AS n
        FROM measurement_hourly m
        JOIN station s USING (station_code)
        WHERE m.pollutant = 'PM10' AND m.ts <= '2026-01-01'
        GROUP BY 1, 2, 3
    """
    return pd.read_sql(query, engine)


@st.cache_data(ttl=600)
def load_runs() -> pd.DataFrame:
    """Last 10 data loads from the ETL log."""
    runs = pd.read_sql(
        "SELECT started_at, job, status, rows_loaded FROM etl_run ORDER BY run_id DESC LIMIT 10",
        engine,
    )
    started = pd.to_datetime(runs["started_at"], utc=True).dt.tz_convert(
        "Europe/Warsaw"
    )
    runs["started_at"] = started.dt.strftime("%d %b %Y, %H:%M")
    return runs


def band_means(data: pd.DataFrame, column: str, width: int) -> pd.DataFrame:
    """Mean PM10 in equal-width bands of a weather variable (bands with 10+ days)."""
    valid = data.dropna(subset=[column, "pm10_mean"])
    start = (valid[column] // width * width).astype(int).rename("start")
    bands = (
        valid.groupby(start)["pm10_mean"].agg(mean="mean", n_days="count").reset_index()
    )
    bands = bands[bands["n_days"] >= 10]
    return bands.assign(label=[f"{s} to {s + width}" for s in bands["start"]])


st.title("Poland Air Quality Monitor")
st.write("Daily PM10 in 11 Polish cities, 2015 to today.")

df = load_city_daily()
bans = load_bans()
station_years = load_station_years()

max_year = int(df["day"].dt.year.max())
last_day = df["day"].max().strftime("%d %b %Y")

tab_overview, tab_city, tab_patterns, tab_weather, tab_policy, tab_quality = st.tabs(
    ["Overview", "City explorer", "Patterns", "Weather", "Coal bans", "Data quality"]
)

with tab_city:
    cities = sorted(df["city"].unique(), key=lambda c: c.translate(PL_TO_ASCII))

    c1, c2, c3 = st.columns([1, 2, 1])
    city = c1.selectbox("City", cities)
    years = c2.slider("Years", 2015, max_year, (max_year - 2, max_year))
    show = c3.multiselect(
        "Show",
        ["Daily mean", "30-day mean"],
        default=["Daily mean", "30-day mean"],
    )

    city_df = df[df["city"] == city].set_index("day").sort_index().asfreq("D")
    rolling = city_df["pm10_mean"].rolling("30D", min_periods=20).mean()

    in_years = (city_df.index.year >= years[0]) & (city_df.index.year <= years[1])
    city_df = city_df[in_years]
    rolling = rolling[in_years]

    values = city_df["pm10_mean"].dropna()

    if values.empty:
        st.info("No PM10 data for this city in the selected years.")
    else:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Mean PM10", f"{values.mean():.1f} µg/m³")
        col2.metric("Days over EU limit", f"{(values > 50).sum()}")
        col3.metric(
            "Worst day",
            f"{values.max():.0f} µg/m³",
            values.idxmax().strftime("%d %b %Y"),
            delta_color="off",
            delta_arrow="off",
        )
        col4.metric(
            "Latest value",
            f"{values.iloc[-1]:.0f} µg/m³",
            values.index[-1].strftime("%d %b %Y"),
            delta_color="off",
            delta_arrow="off",
        )

        if not show:
            st.info("Select at least one line to show.")
        else:
            fig = go.Figure()
            if "Daily mean" in show:
                fig.add_scatter(
                    x=city_df.index,
                    y=city_df["pm10_mean"],
                    name="Daily mean",
                    line=dict(color="#7FB3E8", width=1),
                    opacity=0.5,
                    hovertemplate="%{x|%d %b %Y}<br>Daily mean: %{y:.1f} µg/m³<extra></extra>",
                )
            if "30-day mean" in show:
                fig.add_scatter(
                    x=rolling.index,
                    y=rolling,
                    name="30-day mean",
                    line=dict(color="#FF8C42", width=3),
                    hovertemplate="%{x|%d %b %Y}<br>30-day mean: %{y:.1f} µg/m³<extra></extra>",
                )
            fig.add_hline(
                y=50,
                line_dash="dash",
                line_color="#E5484D",
                annotation_text="EU daily limit",
                annotation_font_color="#E5484D",
            )

            ban_date = bans.get(city)
            if ban_date is not None and years[0] <= ban_date.year <= years[1]:
                fig.add_vline(x=ban_date, line_dash="dot", line_color="#B0B0B0")
                fig.add_annotation(
                    x=ban_date,
                    y=1,
                    yref="paper",
                    text="Coal ban",
                    showarrow=False,
                    xanchor="left",
                    font=dict(color="#B0B0B0"),
                )

            fig.update_layout(
                yaxis_title="PM10 (µg/m³)", legend=dict(orientation="h", y=1.1)
            )
            st.plotly_chart(fig, use_container_width=True)

    st.caption(
        f"Last data: {last_day}. Data up to 2025 come from the verified GIOŚ archive. "
        "Data from 2026 come from the GIOŚ API and are provisional. "
        "Weather for 2026 isn't loaded yet."
    )

with tab_overview:
    year_col, _ = st.columns([1, 5])
    year = year_col.selectbox("Year", list(range(max_year, 2014, -1)))

    year_df = df[df["day"].dt.year == year]
    summary = (
        year_df.groupby("city")["pm10_mean"]
        .agg(mean="mean", days_over=lambda s: (s > 50).sum(), n_days="count")
        .reset_index()
    )

    if year == max_year:
        st.caption(
            f"{year} isn't complete yet: data up to {last_day}. "
            "Szczecin has no data since 1 October 2026."
        )

    left, right = st.columns(2)

    by_mean = summary.sort_values("mean")
    fig_mean = px.bar(
        by_mean,
        x="mean",
        y="city",
        orientation="h",
        text_auto=".1f",
        labels={"mean": "Mean PM10 (µg/m³)", "city": ""},
        title=f"Mean PM10 in {year}",
    )
    fig_mean.add_vline(
        x=40,
        line_dash="dash",
        line_color="#E5484D",
        annotation_text="EU annual limit",
        annotation_position="bottom right",
        annotation_font_color="#E5484D",
    )
    left.plotly_chart(fig_mean, use_container_width=True)

    by_days = summary.sort_values("days_over")
    fig_days = px.bar(
        by_days,
        x="days_over",
        y="city",
        orientation="h",
        text_auto=True,
        labels={"days_over": "Days over 50 µg/m³", "city": ""},
        title=f"Days over the EU daily limit in {year}",
    )
    fig_days.add_vline(
        x=35,
        line_dash="dash",
        line_color="#E5484D",
        annotation_text="35 days allowed",
        annotation_position="bottom right",
        annotation_font_color="#E5484D",
    )
    fig_days.update_traces(textangle=0)
    right.plotly_chart(fig_days, use_container_width=True)

    map_df = station_years[station_years["year"] == year]
    fig_map = px.scatter_map(
        map_df,
        lat="lat",
        lon="lon",
        color="pm10_mean",
        color_continuous_scale="YlOrRd",
        range_color=(10, 50),
        hover_name="name",
        custom_data=["pm10_mean", "n_days"],
        labels={"pm10_mean": "Mean PM10 (µg/m³)"},
        zoom=5,
        center={"lat": 52.0, "lon": 19.3},
        map_style="carto-darkmatter",
        height=550,
        title=f"Mean PM10 at each station in {year}",
    )
    fig_map.update_traces(
        marker=dict(size=14),
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Mean PM10: <b>%{customdata[0]:.1f} µg/m³</b><br>"
            "Based on %{customdata[1]} days of data"
            "<extra></extra>"
        ),
        hoverlabel=dict(font_size=14),
    )
    st.plotly_chart(fig_map, use_container_width=True)

with tab_patterns:
    city_col, _ = st.columns([1, 3])
    pattern_city = city_col.selectbox(
        "City", ["All cities"] + cities, key="pattern_city"
    )

    patterns = df[df["day"].dt.year <= 2025]
    if pattern_city != "All cities":
        patterns = patterns[patterns["city"] == pattern_city]

    left, right = st.columns(2)

    monthly = patterns.groupby(patterns["day"].dt.month)["pm10_mean"].mean()
    fig_month = px.bar(
        x=MONTHS,
        y=monthly.values,
        text_auto=".0f",
        labels={"x": "", "y": "Mean PM10 (µg/m³)"},
        title="By month",
    )
    fig_month.update_traces(hovertemplate="%{x}: %{y:.1f} µg/m³<extra></extra>")
    left.plotly_chart(fig_month, use_container_width=True)

    is_heating = patterns["day"].dt.month.isin([10, 11, 12, 1, 2, 3])
    weekly = (
        patterns.assign(
            weekday=patterns["day"].dt.dayofweek,
            season=is_heating.map(SEASONS),
        )
        .groupby(["weekday", "season"], as_index=False)["pm10_mean"]
        .mean()
    )
    weekly["weekday"] = weekly["weekday"].map(dict(enumerate(WEEKDAYS)))
    fig_week = px.line(
        weekly,
        x="weekday",
        y="pm10_mean",
        color="season",
        color_discrete_map=SEASON_COLORS,
        markers=True,
        labels={"weekday": "", "pm10_mean": "Mean PM10 (µg/m³)", "season": ""},
        title="By day of the week",
    )
    fig_week.update_yaxes(rangemode="tozero")
    fig_week.update_layout(legend=dict(orientation="h", y=1.1))
    fig_week.update_traces(hovertemplate="%{x}: %{y:.1f} µg/m³<extra></extra>")
    right.plotly_chart(fig_week, use_container_width=True)

    hourly = load_hourly_profile()
    if pattern_city != "All cities":
        hourly = hourly[hourly["city"] == pattern_city]

    by_hour = hourly.groupby(["hour", "is_heating"], as_index=False)[
        ["total", "n"]
    ].sum()
    by_hour["pm10_mean"] = by_hour["total"] / by_hour["n"]
    by_hour["season"] = by_hour["is_heating"].map(SEASONS)

    fig_hour = px.line(
        by_hour,
        x="hour",
        y="pm10_mean",
        color="season",
        category_orders={"season": list(SEASON_COLORS)},
        color_discrete_map=SEASON_COLORS,
        markers=True,
        labels={
            "hour": "Hour of the day (CET)",
            "pm10_mean": "Mean PM10 (µg/m³)",
            "season": "",
        },
        title="By hour of the day",
    )
    fig_hour.update_traces(hovertemplate="%{x}:00: %{y:.1f} µg/m³<extra></extra>")
    fig_hour.update_xaxes(dtick=2)
    fig_hour.update_yaxes(rangemode="tozero")
    fig_hour.update_layout(legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig_hour, use_container_width=True)

    st.caption("Averages for 2015–2025, based on verified data.")

with tab_weather:
    city_col, _ = st.columns([1, 3])
    weather_city = city_col.selectbox(
        "City", ["All cities"] + cities, key="weather_city"
    )

    is_heating = df["day"].dt.month.isin([10, 11, 12, 1, 2, 3])
    heating = df[is_heating & (df["day"].dt.year <= 2025)]
    if weather_city != "All cities":
        heating = heating[heating["city"] == weather_city]

    charts = [
        ("t_mean", 5, "By daily mean temperature", "Temperature (°C)"),
        ("wind_mean", 1, "By daily mean wind speed", "Wind speed (m/s)"),
    ]
    for box, (column, width, title, axis_title) in zip(st.columns(2), charts):
        fig_band = px.bar(
            band_means(heating, column, width),
            x="label",
            y="mean",
            text_auto=".0f",
            custom_data=["n_days"],
            labels={"label": axis_title, "mean": "Mean PM10 (µg/m³)"},
            title=title,
        )
        fig_band.update_traces(
            hovertemplate="%{x}: %{y:.1f} µg/m³<br>%{customdata[0]} days<extra></extra>"
        )
        fig_band.add_hline(y=50, line_dash="dash", line_color="#E5484D")
        box.plotly_chart(fig_band, use_container_width=True)

    st.caption(
        "Heating season (Oct–Mar), 2015–2025. The dashed line is the EU daily limit (50 µg/m³). "
        "Bands with fewer than 10 days are hidden."
    )

with tab_policy:
    city_col, _ = st.columns([1, 3])
    ban_city = city_col.selectbox("City with a coal ban", sorted(bans))
    ban_season = bans[ban_city].year

    month = df["day"].dt.month
    winter = df.assign(season=df["day"].dt.year - (month < 10).astype(int))
    winter = winter[
        month.isin([10, 11, 12, 1, 2, 3]) & winter["season"].between(2015, 2024)
    ]
    city_seasons = winter.groupby(["city", "season"], as_index=False)[
        "pm10_mean"
    ].mean()

    control_name = "Control cities (average)"
    treated = city_seasons[city_seasons["city"] == ban_city].assign(group=ban_city)
    control = city_seasons[~city_seasons["city"].isin(list(bans))].assign(
        group=control_name
    )
    lines = (
        pd.concat([treated, control])
        .groupby(["group", "season"], as_index=False)["pm10_mean"]
        .mean()
    )

    is_before = lines["season"] < ban_season
    before = lines[is_before].groupby("group")["pm10_mean"].mean()
    after = lines[~is_before].groupby("group")["pm10_mean"].mean()
    change = 100 * (after / before - 1)

    m1, m2, m3 = st.columns(3)
    m1.metric(f"Change in {ban_city}", f"{change[ban_city]:.1f}%")
    m2.metric("Change in control cities", f"{change[control_name]:.1f}%")
    m3.metric("Difference", f"{change[ban_city] - change[control_name]:.1f} pp")

    fig_ban = px.line(
        lines,
        x="season",
        y="pm10_mean",
        color="group",
        color_discrete_map={ban_city: "#FF8C42", control_name: "#7FB3E8"},
        markers=True,
        labels={
            "season": "Heating season",
            "pm10_mean": "Mean PM10 (µg/m³)",
            "group": "",
        },
        title="Mean PM10 in each heating season (Oct–Mar)",
    )
    fig_ban.update_traces(hovertemplate="%{y:.1f} µg/m³<extra></extra>")
    fig_ban.add_vline(
        x=ban_season - 0.5,
        line_dash="dot",
        line_color="#B0B0B0",
        annotation_text="Coal ban",
        annotation_font_color="#B0B0B0",
    )
    seasons = list(range(2015, 2025))
    fig_ban.update_xaxes(
        tickvals=seasons, ticktext=[f"{s}/{s - 1999}" for s in seasons]
    )
    fig_ban.update_yaxes(rangemode="tozero")
    fig_ban.update_layout(legend=dict(orientation="h", y=1.1))
    st.plotly_chart(fig_ban, use_container_width=True)

    st.caption(
        "Preliminary comparison, not adjusted for weather, so it doesn't prove that a ban worked. "
        "Warszawa has only two full heating seasons after its ban."
    )

with tab_quality:
    last_date = df["day"].max()
    days_in_year = {
        y: last_date.dayofyear if y == max_year else pd.Timestamp(y, 12, 31).dayofyear
        for y in range(2015, max_year + 1)
    }

    quality = station_years.copy()
    quality["coverage"] = 100 * quality["n_days"] / quality["year"].map(days_in_year)
    coverage = quality.pivot(index="name", columns="year", values="coverage").fillna(0)
    coverage.columns = coverage.columns.astype(str)

    fig_quality = px.imshow(
        coverage,
        text_auto=".0f",
        color_continuous_scale="RdYlGn",
        zmin=0,
        zmax=100,
        aspect="auto",
        labels={"x": "Year", "y": "", "color": "% of days"},
        title="Days with valid PM10 data (%)",
        height=600,
    )
    fig_quality.update_xaxes(type="category")
    st.plotly_chart(fig_quality, use_container_width=True)
    st.caption("A day is valid when the station has at least 18 hourly values.")

    st.subheader("Latest data loads")
    st.dataframe(
        load_runs().rename(
            columns={
                "started_at": "Started (Polish time)",
                "job": "Job",
                "status": "Status",
                "rows_loaded": "Rows loaded",
            }
        ),
        hide_index=True,
    )
