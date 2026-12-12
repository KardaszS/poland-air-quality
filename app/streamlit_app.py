import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.db import engine

st.set_page_config(page_title="Poland Air Quality Monitor", layout="wide")

PL_TO_ASCII = str.maketrans("ĄĆĘŁŃÓŚŹŻąćęłńóśźż", "ACELNOSZZacelnoszz")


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


st.title("Poland Air Quality Monitor")
st.write("Daily PM10 in 11 Polish cities, 2015 to today.")

df = load_city_daily()
bans = load_bans()

tab_city, tab_overview, tab_quality = st.tabs(["City explorer", "Overview", "Data quality"])

with tab_city:
    cities = sorted(df["city"].unique(), key=lambda c: c.translate(PL_TO_ASCII))
    max_year = int(df["day"].dt.year.max())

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

            fig.update_layout(yaxis_title="PM10 (µg/m³)", legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig, use_container_width=True)

    last_day = df["day"].max().strftime("%d %b %Y")
    st.caption(
        f"Last data: {last_day}. Data up to 2025 come from the verified GIOŚ archive. "
        "Data from 2026 come from the GIOŚ API and are provisional. "
        "Weather for 2026 isn't loaded yet."
    )