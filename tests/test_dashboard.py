from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from zippto_night_owl.review import complete, overview, read_json, verify_answers

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" if complete(ROOT / "artifacts") else ROOT / "app_data"
prepared_data = pytest.mark.skipif(not complete(OUT), reason="Build the local artifacts first")


def app():
    return AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=45).run()


def test_missing_artifacts(monkeypatch, tmp_path):
    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(tmp_path))
    page = app()
    assert not page.exception and page.error
    assert "python -m zippto_night_owl phase2" in page.code[0].value
    assert not page.dataframe


@prepared_data
def test_sections_filters_and_search(monkeypatch):
    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(OUT))
    page = app()
    assert not page.exception
    assert len(page.dataframe) == 4
    page.button_group(key="band").set_value("Night").run()
    page.selectbox(key="city").select("Hyderabad").run()
    value = overview(OUT, "Hyderabad", "Night")[0]["orders"]
    assert f"{value:,}" in page.get("html")[-1].proto.body
    page.button[0].click().run()
    assert page.selectbox[0].value == "All cities" and page.button_group(key="band").value == "All"
    page.selectbox(key="period").select("Custom dates").run()
    assert not page.exception
    from zippto_night_owl.config import LAUNCH, START

    page.date_input[0].set_value((START, LAUNCH)).run()
    assert not page.exception
    page.selectbox(key="period").select("Prelaunch").run()
    page.button_group(key="band").set_value("Night").run()
    assert page.info and not page.exception
    page.button[0].click().run()
    if read_json(OUT / "reports/manifest.json")["analysis"] == "phase2":
        page.button_group(key="section").set_value("Experiment").run()
        assert not page.exception and len(page.get("download_button")) >= 6
    page.button_group(key="section").set_value("Data Quality").run()
    assert not page.exception and len(page.get("download_button")) == 1
    page.text_input[0].set_value("no such audit item").run()
    assert page.info
    page.button_group(key="section").set_value("Questions & SQL").run()
    assert not page.exception and len(page.expander) == 12
    assert len(page.get("download_button")) == 3
    page.text_input[0].set_value("Q6").run()
    assert len(page.expander) == 1 and "q06.sql" in page.expander[0].label
    page.text_input[0].set_value("no such question").run()
    assert page.info and not page.exception


@prepared_data
def test_dashboard_reconciles_with_saved_answers():
    assert verify_answers(OUT) == 12
    official = read_json(OUT / "reports/answers.json")
    for band in ("Night", "Day"):
        totals, _, weekly = overview(OUT, band=band)
        assert weekly.orders.sum() == totals["orders"]
        for n, key in ((4, "aov"), (5, "on_time_pct"), (6, "contribution_per_order")):
            row = next(r for r in official[n - 1]["results"] if r["band"] == band)
            assert totals[key] == pytest.approx(row[key])
        if band == "Night":
            assert totals["repeat_pct"] == pytest.approx(official[7]["results"][0]["repeat_pct"])
    empty = overview(OUT, "unknown city")[0]
    assert not empty["orders"] and empty["aov"] is None


def test_packaged_experiment_and_forecast_downloads(monkeypatch):
    monkeypatch.setenv("ZIPPTO_ARTIFACTS", str(ROOT / "app_data"))
    page = app()
    for section, expected in {
        "Experiment": {
            "experiment.md",
            "effects.csv",
            "balance.csv",
            "weekly.csv",
            "novelty.csv",
            "spillover.md",
            "spillover.csv",
            "Download baseline groups",
            "Download robust estimates",
        },
        "Forecast": {
            "forecast.md",
            "forecast_daily.csv",
            "forecast_weekly.csv",
            "forecast_total.csv",
            "forecast_metrics.csv",
            "forecast_backtest.csv",
            "Download outlook.json",
            "Download future_calendar.csv",
            "Download joint_paths.json",
            "Download forecast comparison",
            "Download interval checks",
            "daily_demand.csv",
        },
    }.items():
        page.button_group(key="section").set_value(section).run()
        assert not page.exception and not page.error
        assert {b.proto.label for b in page.get("download_button")} == expected
    assert page.metric[0].value == "14,322.7"
    page.selectbox(key="forecast_city").select("Mumbai").run()
    page.radio[0].set_value("Daily").run()
    assert not page.exception and len(page.dataframe[0].value) == 28
    assert set(page.dataframe[0].value.city) == {"Mumbai"}
