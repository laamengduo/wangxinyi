from pathlib import Path

import pandas as pd
import pytest

from app import (
    REQUIRED_COLUMNS,
    add_rsrp_colors,
    default_filter_state,
    filter_signal_data,
    load_signal_data,
    query_float,
    query_values,
    rsrp_color,
    summarize_by_band,
    summarize_by_terminal,
    validate_columns,
)


def sample_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Latitude": 31.20,
                "Longitude": 121.40,
                "CellID": 1001,
                "Band": "n78",
                "RSRP_dBm": -85.0,
                "SINR_dB": 20.0,
                "TerminalType": "Smartphone",
                "Download_Mbps": 700.0,
            },
            {
                "Latitude": 31.21,
                "Longitude": 121.41,
                "CellID": 1002,
                "Band": "n28",
                "RSRP_dBm": -100.0,
                "SINR_dB": 12.0,
                "TerminalType": "CPE",
                "Download_Mbps": 420.0,
            },
            {
                "Latitude": 31.22,
                "Longitude": 121.42,
                "CellID": 1003,
                "Band": "n78",
                "RSRP_dBm": -115.0,
                "SINR_dB": 5.0,
                "TerminalType": "IoT",
                "Download_Mbps": 60.0,
            },
        ]
    )


def test_load_signal_data_reads_500_rows_and_required_columns():
    df = load_signal_data(Path("data/signal_samples.csv"))

    assert len(df) == 500
    assert REQUIRED_COLUMNS.issubset(df.columns)
    assert pd.api.types.is_numeric_dtype(df["RSRP_dBm"])


def test_validate_columns_reports_missing_fields():
    df = sample_frame().drop(columns=["RSRP_dBm", "SINR_dB"])

    with pytest.raises(ValueError, match="RSRP_dBm, SINR_dB"):
        validate_columns(df)


@pytest.mark.parametrize(
    ("rsrp", "expected"),
    [
        (-89.9, [34, 177, 76, 190]),
        (-90.0, [245, 158, 11, 190]),
        (-110.0, [245, 158, 11, 190]),
        (-110.1, [220, 53, 69, 190]),
    ],
)
def test_rsrp_color_boundaries(rsrp, expected):
    assert rsrp_color(rsrp) == expected


def test_add_rsrp_colors_does_not_mutate_source_frame():
    df = sample_frame()
    colored = add_rsrp_colors(df)

    assert "RSRP_Color" not in df.columns
    assert colored["RSRP_Color"].tolist() == [
        [34, 177, 76, 190],
        [245, 158, 11, 190],
        [220, 53, 69, 190],
    ]


def test_filter_signal_data_combines_band_terminal_and_rsrp_filters():
    filtered = filter_signal_data(
        sample_frame(),
        bands=["n78"],
        terminal_types=["Smartphone", "IoT"],
        rsrp_range=(-120.0, -90.0),
    )

    assert filtered["CellID"].tolist() == [1003]


def test_filter_signal_data_empty_selection_returns_empty_frame():
    filtered = filter_signal_data(sample_frame(), bands=[])

    assert filtered.empty


def test_summarize_by_band_counts_visible_samples():
    summary = summarize_by_band(sample_frame())

    assert summary.to_dict("records") == [
        {"Band": "n78", "SampleCount": 2},
        {"Band": "n28", "SampleCount": 1},
    ]


def test_summarize_by_terminal_calculates_share():
    summary = summarize_by_terminal(sample_frame())

    assert set(summary["TerminalType"]) == {"Smartphone", "CPE", "IoT"}
    assert summary["SampleCount"].sum() == 3
    assert summary["Share"].sum() == pytest.approx(1.0)


def test_query_helpers_support_single_and_multi_values():
    params = {
        "band": ["n78", "n28"],
        "rsrp_min": "-100",
        "bad_number": "not-a-number",
    }

    assert query_values(params, "band") == ["n78", "n28"]
    assert query_float(params, "rsrp_min", -120.0) == -100.0
    assert query_float(params, "bad_number", -120.0) == -120.0


def test_default_filter_state_uses_valid_query_params_only():
    bands, terminals, rsrp_range = default_filter_state(
        sample_frame(),
        {
            "band": ["n78", "missing"],
            "terminal": "Smartphone",
            "rsrp_min": "-100",
            "rsrp_max": "-80",
        },
    )

    assert bands == ["n78"]
    assert terminals == ["Smartphone"]
    assert rsrp_range == (-100.0, -85.0)
