"""Random events for the plant model (issue 1, owner: Valerii)."""

import random


def roll_events(rng: random.Random, state: dict, sim_dt_seconds: float) -> list[dict]:
    """Return new contract events. Never mutates `state`.

    Called by the plant model (geralt/sim/model.py) on every tick, with the simulated time
    that passed since the previous tick. Each event is a contract event
    (time, kind, source="random", detail) and may carry an "effect" dict that
    the plant model applies:
      weather_change  -> {"weather": "cloudy"}
      pests_appeared  -> {"pests": "spider_mite"}
      anomaly         -> {"metric": "air_temperature", "delta": -4.0, "duration_s": 600}
    """
    raise NotImplementedError("Issue 1: random weather, pests and anomalies.")
