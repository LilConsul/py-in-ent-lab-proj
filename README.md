# Room sensors — analysis and browser dashboard

This project reads room measurements from files or simulated sensors, preserves
raw readings, and publishes bounded snapshots for a separate, read-only browser
dashboard.

```text
sensor/file → archive → select and calibrate → statistics and trends
                                               ↓
                                         latest.json
                                               ↓
                                      Streamlit dashboard
```

## Set up with uv

Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. From this
project directory:

```bash
uv sync
```

This creates `.venv`, installs the dashboard dependency, and records resolved
versions in `uv.lock`. Run project commands through `uv run` so
they use the locked project environment.

## Start the dashboard

The bundled source is an offline synthetic demo; it does not need a collector:

```bash
uv run streamlit run dashboard.py --server.address=127.0.0.1
```

Open the local address printed by Streamlit. Keep the dashboard bound to
localhost; this example does not include authentication.

## Start a live simulated session

In a second terminal from the project directory:

```bash
uv run python run.py config/dashboard_live.json
```

In the dashboard, rescan the session folders and select that session's
`latest.json`. The collector records all raw measurements in `raw.jsonl` and
updates a bounded snapshot; browser refreshes only read the snapshot and do not
change the sampling rate. Stop collection with Ctrl+C.

The finite-file workflow is still available with `uv run python run.py`.
Other simulation examples are in `config/`.

## Data and analysis

Each reading has a timestamp, room, sensor ID, metric, value, and unit. Supported
metrics are temperature (C), humidity (%), and pressure (hPa). The bundled CSV
is a small example dataset; simulated values are synthetic. The dashboard shows
the selected series over time, window statistics, a moving average, and a
timestamp-based linear trend. These summaries describe the displayed window;
the trend is descriptive, not a prediction.

The collector and dashboard are separate processes. The collector is the only
writer and sensor owner; the dashboard is a read-only snapshot viewer. The
recording and view windows are bounded in memory, but raw archives and logs can
grow over time.

## Checks

```bash
uv run python -m unittest discover -s checks -p "*.py" -v
uv run python -m unittest discover -s browser_checks -p "test_*.py" -v
```

Browser checks use Streamlit's AppTest and are not a substitute for opening the
dashboard in a browser and checking live updates manually.
