from __future__ import annotations

from pathlib import Path
from typing import Iterable, Mapping

import pandas as pd


DATA_PATH = Path("data/signal_samples.csv")
REQUIRED_COLUMNS = {
    "Latitude",
    "Longitude",
    "CellID",
    "Band",
    "RSRP_dBm",
    "SINR_dB",
    "TerminalType",
    "Download_Mbps",
}
NUMERIC_COLUMNS = ["Latitude", "Longitude", "RSRP_dBm", "SINR_dB", "Download_Mbps"]


def validate_columns(df: pd.DataFrame) -> None:
    """Validate that the input data contains all fields required by the dashboard."""
    missing_columns = sorted(REQUIRED_COLUMNS.difference(df.columns))
    if missing_columns:
        missing = ", ".join(missing_columns)
        raise ValueError(f"signal data is missing required columns: {missing}")


def load_signal_data(path: str | Path = DATA_PATH) -> pd.DataFrame:
    """Load and normalize the 5G signal sample data."""
    df = pd.read_csv(path)
    validate_columns(df)

    normalized = df.copy()
    for column in NUMERIC_COLUMNS:
        normalized[column] = pd.to_numeric(normalized[column], errors="coerce")

    if normalized[NUMERIC_COLUMNS].isna().any().any():
        raise ValueError("signal data contains invalid numeric values")

    return normalized


def rsrp_color(rsrp_dbm: float) -> list[int]:
    """Return an RGBA color for a fixed RSRP quality tier."""
    if rsrp_dbm > -90:
        return [34, 177, 76, 190]
    if rsrp_dbm < -110:
        return [220, 53, 69, 190]
    return [245, 158, 11, 190]


def add_rsrp_colors(df: pd.DataFrame) -> pd.DataFrame:
    """Attach pydeck-ready RSRP colors without mutating the source frame."""
    colored = df.copy()
    colored["RSRP_Color"] = colored["RSRP_dBm"].apply(rsrp_color)
    return colored


def _as_list(values: Iterable[str] | None) -> list[str] | None:
    if values is None:
        return None
    return list(values)


def filter_signal_data(
    df: pd.DataFrame,
    bands: Iterable[str] | None = None,
    terminal_types: Iterable[str] | None = None,
    rsrp_range: tuple[float, float] | None = None,
) -> pd.DataFrame:
    """Filter data by sidebar selections."""
    filtered = df.copy()
    band_values = _as_list(bands)
    terminal_values = _as_list(terminal_types)

    if band_values is not None:
        filtered = filtered[filtered["Band"].isin(band_values)]
    if terminal_values is not None:
        filtered = filtered[filtered["TerminalType"].isin(terminal_values)]
    if rsrp_range is not None:
        min_rsrp, max_rsrp = rsrp_range
        filtered = filtered[filtered["RSRP_dBm"].between(min_rsrp, max_rsrp)]

    return filtered.reset_index(drop=True)


def summarize_by_band(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize visible samples by 5G band."""
    if df.empty:
        return pd.DataFrame(columns=["Band", "SampleCount"])
    return (
        df.groupby("Band", as_index=False)
        .agg(SampleCount=("CellID", "count"))
        .sort_values("SampleCount", ascending=False)
        .reset_index(drop=True)
    )


def summarize_by_terminal(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize visible samples by terminal type and share."""
    if df.empty:
        return pd.DataFrame(columns=["TerminalType", "SampleCount", "Share"])

    summary = (
        df.groupby("TerminalType", as_index=False)
        .agg(SampleCount=("CellID", "count"))
        .sort_values("SampleCount", ascending=False)
        .reset_index(drop=True)
    )
    summary["Share"] = summary["SampleCount"] / summary["SampleCount"].sum()
    return summary


def query_values(params: Mapping[str, object], key: str) -> list[str]:
    """Read one or many query parameter values from Streamlit or a plain mapping."""
    if hasattr(params, "get_all"):
        return [str(value) for value in params.get_all(key)]

    value = params.get(key)
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]
    return [str(value)]


def query_float(params: Mapping[str, object], key: str, fallback: float) -> float:
    values = query_values(params, key)
    if not values:
        return fallback
    try:
        return float(values[0])
    except ValueError:
        return fallback


def default_filter_state(
    df: pd.DataFrame,
    params: Mapping[str, object],
) -> tuple[list[str], list[str], tuple[float, float]]:
    """Derive sidebar defaults from query params, falling back to all visible data."""
    band_options = sorted(df["Band"].dropna().unique().tolist())
    terminal_options = sorted(df["TerminalType"].dropna().unique().tolist())
    rsrp_min = float(df["RSRP_dBm"].min())
    rsrp_max = float(df["RSRP_dBm"].max())

    query_bands = [band for band in query_values(params, "band") if band in band_options]
    query_terminals = [
        terminal
        for terminal in query_values(params, "terminal")
        if terminal in terminal_options
    ]
    selected_rsrp = (
        max(rsrp_min, query_float(params, "rsrp_min", rsrp_min)),
        min(rsrp_max, query_float(params, "rsrp_max", rsrp_max)),
    )

    if selected_rsrp[0] > selected_rsrp[1]:
        selected_rsrp = (rsrp_min, rsrp_max)

    return query_bands or band_options, query_terminals or terminal_options, selected_rsrp


def build_3d_deck(df: pd.DataFrame):
    """Build a pydeck 3D column map for visible samples."""
    import pydeck as pdk

    visible = add_rsrp_colors(df)
    if visible.empty:
        center_latitude = 31.2304
        center_longitude = 121.4737
    else:
        center_latitude = float(visible["Latitude"].mean())
        center_longitude = float(visible["Longitude"].mean())

    layer = pdk.Layer(
        "ColumnLayer",
        data=visible,
        get_position="[Longitude, Latitude]",
        get_elevation="Download_Mbps",
        elevation_scale=2.5,
        radius=90,
        get_fill_color="RSRP_Color",
        pickable=True,
        auto_highlight=True,
        coverage=0.85,
    )

    tooltip = {
        "html": (
            "<b>CellID:</b> {CellID}<br/>"
            "<b>Band:</b> {Band}<br/>"
            "<b>Terminal:</b> {TerminalType}<br/>"
            "<b>RSRP:</b> {RSRP_dBm} dBm<br/>"
            "<b>SINR:</b> {SINR_dB} dB<br/>"
            "<b>Download:</b> {Download_Mbps} Mbps"
        ),
        "style": {"backgroundColor": "#111827", "color": "white"},
    }

    return pdk.Deck(
        layers=[layer],
        initial_view_state=pdk.ViewState(
            latitude=center_latitude,
            longitude=center_longitude,
            zoom=12,
            pitch=48,
            bearing=-18,
        ),
        map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
        tooltip=tooltip,
    )


def render_dashboard() -> None:
    import altair as alt
    import streamlit as st

    st.set_page_config(page_title="5G 信号可视化看板", layout="wide")

    st.title("5G 信号可视化看板")
    st.caption("基于 500 条模拟路测数据的本地交互式 Streamlit 看板")

    data = load_signal_data(DATA_PATH)
    default_bands, default_terminals, default_rsrp = default_filter_state(
        data,
        st.query_params,
    )

    with st.sidebar:
        st.header("筛选条件")
        band_options = sorted(data["Band"].dropna().unique().tolist())
        terminal_options = sorted(data["TerminalType"].dropna().unique().tolist())
        rsrp_min = float(data["RSRP_dBm"].min())
        rsrp_max = float(data["RSRP_dBm"].max())

        selected_bands = st.multiselect("频段 Band", band_options, default=default_bands)
        selected_terminals = st.multiselect(
            "终端类型 TerminalType",
            terminal_options,
            default=default_terminals,
        )
        selected_rsrp = st.slider(
            "RSRP 范围 (dBm)",
            min_value=rsrp_min,
            max_value=rsrp_max,
            value=default_rsrp,
            step=0.01,
        )

        st.divider()
        st.markdown("**RSRP 分级**")
        st.markdown("绿色：>-90 dBm")
        st.markdown("橙色：-110 到 -90 dBm")
        st.markdown("红色：<-110 dBm")

    filtered = filter_signal_data(
        data,
        bands=selected_bands,
        terminal_types=selected_terminals,
        rsrp_range=selected_rsrp,
    )

    metric_cols = st.columns(4)
    metric_cols[0].metric("样本数", f"{len(filtered):,}", f"总量 {len(data):,}")
    metric_cols[1].metric(
        "平均 RSRP",
        "N/A" if filtered.empty else f"{filtered['RSRP_dBm'].mean():.1f} dBm",
    )
    metric_cols[2].metric(
        "平均 SINR",
        "N/A" if filtered.empty else f"{filtered['SINR_dB'].mean():.1f} dB",
    )
    metric_cols[3].metric(
        "平均下载速率",
        "N/A" if filtered.empty else f"{filtered['Download_Mbps'].mean():.1f} Mbps",
    )

    st.subheader("3D 下载速率柱状地图")
    if filtered.empty:
        st.warning("当前筛选条件下没有数据，请放宽筛选范围。")
    else:
        st.pydeck_chart(build_3d_deck(filtered), use_container_width=True)

    chart_cols = st.columns(2)
    with chart_cols[0]:
        st.subheader("各频段样本数量")
        band_summary = summarize_by_band(filtered)
        if band_summary.empty:
            st.info("暂无频段数据")
        else:
            st.bar_chart(band_summary, x="Band", y="SampleCount", use_container_width=True)

    with chart_cols[1]:
        st.subheader("终端类型占比")
        terminal_summary = summarize_by_terminal(filtered)
        if terminal_summary.empty:
            st.info("暂无终端类型数据")
        else:
            terminal_chart = (
                alt.Chart(terminal_summary)
                .mark_arc(innerRadius=55)
                .encode(
                    theta=alt.Theta("SampleCount:Q"),
                    color=alt.Color("TerminalType:N", title="终端类型"),
                    tooltip=[
                        alt.Tooltip("TerminalType:N", title="终端类型"),
                        alt.Tooltip("SampleCount:Q", title="样本数"),
                        alt.Tooltip("Share:Q", title="占比", format=".1%"),
                    ],
                )
            )
            st.altair_chart(terminal_chart, use_container_width=True)

    st.subheader("筛选后明细")
    detail_columns = [
        "CellID",
        "Band",
        "TerminalType",
        "RSRP_dBm",
        "SINR_dB",
        "Download_Mbps",
        "Latitude",
        "Longitude",
    ]
    st.dataframe(
        filtered[detail_columns].sort_values("Download_Mbps", ascending=False),
        use_container_width=True,
        hide_index=True,
    )


if __name__ == "__main__":
    render_dashboard()
