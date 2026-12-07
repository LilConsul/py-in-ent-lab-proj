"""Plotly figures for the dashboard (issue 3, owner: Viktoria).

Every figure is a function `fig_<name>(snapshot, analysis=None) -> plotly.graph_objects.Figure`,
where `analysis` is exactly the dict returned by geralt.analysis.stats.analyze().
Planned figures:
  fig_timeline      mood and health over time, state-coloured background, event markers
  fig_comfort_map   air temperature x humidity scatter, comfort rectangle, fading trail
  fig_needs_radar   water / light / air / temperature / nutrients: now vs ideal
  fig_daily_light   light over the day with night shading
  fig_soil          soil moisture with the forecast line from analysis["soil_forecast"]
  fig_event_effects mood before/after per event kind from analysis["event_effects"]
  fig_correlations  heatmap of analysis["correlations"]
"""

# Names of the fig_* functions above that are implemented. The dashboard renders
# only these, in this order; add a name here when its function is ready.
CHARTS: list[str] = []
