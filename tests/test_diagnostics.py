"""Unit tests for analyzer diagnostics configuration and gap tallies."""

from analyzer.diagnostics import summarize_engine_configuration, summarize_gap_severity_mix
from config import Config


def test_engine_configuration_extracts_thresholds():
    cfg = summarize_engine_configuration(Config.__dict__)
    assert cfg["suggestion_threshold"] < cfg["high_confidence_threshold"]
    assert cfg["duplicate_threshold"] == 0.60


def test_gap_severity_mix_counts_priorities():
    mix = summarize_gap_severity_mix([{"priority": "Critical"}, {"priority": "High"}, {"priority": "Critical"}])
    assert mix == {"Critical": 2, "High": 1, "Medium": 0, "Low": 0}


def test_api_diagnostics_endpoint_works(app_factory):
    resp = app_factory("diag").test_client().get("/api/diagnostics")
    assert resp.status_code == 200
    assert resp.get_json()["diagnostics"]["duplicate_threshold"] == 0.60


def test_gap_severity_mix_empty():
    assert summarize_gap_severity_mix([]) == {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
