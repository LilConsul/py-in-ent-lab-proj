"""Geralt's health rules and notices (issue 2, owner: Michał).

Based on a short research on Ficus benjamina: list the sources here.
"""


def assess(conditions: dict) -> dict:
    """Turn the current conditions into Geralt's reaction.

    Called by the plant model (geralt/sim/model.py) on every tick, and by the
    dashboard on the latest point to show the notices.

    conditions = {"soil_moisture": %, "light": lux, "air_temperature": C,
                  "air_humidity": %, "toxicity": 0..100, "pests": str | None,
                  "daytime": bool}
    Return {
      "mood_target": float,         # 0..100; the model moves mood towards it
      "health_per_hour": float,     # > 0 recovers, < 0 declines (per simulated hour)
      "notices": [{"metric": str, "value": float | None, "ideal": str,
                   "severity": "ok" | "warn" | "bad", "text": str}]
    }
    Example notice: {"metric": "soil_moisture", "value": 22.0, "ideal": "40-70 %",
                     "severity": "bad", "text": "Soil is 22%; a ficus wants 40-70%. Water him."}
    """
    raise NotImplementedError("Issue 2: health rules and notices from the ficus research.")
