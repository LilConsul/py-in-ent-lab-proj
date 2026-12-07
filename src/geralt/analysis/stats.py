"""Statistical analysis of a snapshot (issue 2, owner: Michał)."""


def analyze(snapshot: dict) -> dict:
    """Return the analysis of one snapshot's points and events.

    Shape (every list aligned with snapshot["points"] where noted):
      "soil_forecast": {"slope_per_hour": float|None, "hours_to_thirsty": float|None,
                        "fitted": [float|None, ...]},          # aligned with points
      "event_effects": [{"kind": str, "count": int, "mood_before": float|None,
                         "mood_after": float|None, "recovery_minutes": float|None}],
      "anomalies": [{"time": str, "metric": str, "value": float, "z": float}],
      "correlations": {"metrics": [str, ...], "matrix": [[float|None, ...], ...]},
      "comfort_share": {"soil_moisture": float, "air_temperature": float,
                        "air_humidity": float, "light": float}   # 0..1
    """
    raise NotImplementedError("Issue 2: forecast, event effects, anomalies, correlations.")
