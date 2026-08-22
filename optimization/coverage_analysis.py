"""
optimization/coverage_analysis.py
-----------------------------------
Coverage analysis utilities for the GGDO strategic extension.

This module is an EXTENSION only. It does NOT modify any existing
dispatch, routing, prediction, or escalation functionality.

Provides:
  - district_level_coverage()   : per-district population/coverage stats
  - station_level_performance() : per-station coverage contribution metrics
  - identify_coverage_gaps()    : categorised gap lists (urban, rural, hazard)
  - response_time_heatmap_data(): grid of response-time values for map overlay
  - format_iteration_log()      : human-readable iteration log summary
  - full_strategic_report()     : single call that returns everything
"""

import math
from typing import List, Dict, Optional
from collections import defaultdict

from optimization.station_optimizer import (
    PopulationDemandNode,
    HazardZone,
    StrategicStation,
    GCC_DEMAND_NODES,
    GCC_HAZARD_ZONES,
    GCC_EXISTING_STATIONS,
    OptimizationIteration,
    multi_source_dijkstra,
    evaluate_coverage,
    _travel_time_seconds,
    _haversine_km,
    URBAN_THRESHOLD_S,
    RURAL_THRESHOLD_S,
    INF_TIME,
)


# ── District-level coverage ────────────────────────────────────────────────────

def district_level_coverage(
    stations: List[StrategicStation],
    demand_nodes: List[PopulationDemandNode],
) -> List[Dict]:
    """
    Compute per-district coverage statistics.

    Returns list of dicts:
      district, total_population, covered_population, coverage_pct,
      avg_response_time_min, node_count, covered_node_count, uncovered_node_count
    """
    rt_map = multi_source_dijkstra(stations, demand_nodes)

    district_data: Dict[str, Dict] = defaultdict(lambda: {
        "total_population": 0.0,
        "covered_population": 0.0,
        "response_times": [],
        "node_count": 0,
        "covered_node_count": 0,
    })

    for node in demand_nodes:
        d = node.district
        t, _ = rt_map.get(node.node_id, (INF_TIME, ""))
        is_covered = t <= node.threshold_seconds

        district_data[d]["total_population"]   += node.population
        district_data[d]["node_count"]         += 1
        if t < INF_TIME:
            district_data[d]["response_times"].append(t)
        if is_covered:
            district_data[d]["covered_population"] += node.population
            district_data[d]["covered_node_count"] += 1

    rows = []
    for district, dd in district_data.items():
        total_pop  = dd["total_population"]
        cov_pop    = dd["covered_population"]
        cov_pct    = (cov_pop / total_pop * 100) if total_pop > 0 else 0.0
        rts        = dd["response_times"]
        avg_rt     = (sum(rts) / len(rts) / 60) if rts else None
        rows.append({
            "district":              district,
            "total_population":      round(total_pop),
            "covered_population":    round(cov_pop),
            "coverage_pct":          round(cov_pct, 2),
            "avg_response_time_min": round(avg_rt, 2) if avg_rt is not None else None,
            "node_count":            dd["node_count"],
            "covered_node_count":    dd["covered_node_count"],
            "uncovered_node_count":  dd["node_count"] - dd["covered_node_count"],
        })

    rows.sort(key=lambda r: r["coverage_pct"])   # worst-covered first
    return rows


# ── Station-level performance ──────────────────────────────────────────────────

def station_level_performance(
    stations: List[StrategicStation],
    demand_nodes: List[PopulationDemandNode],
) -> List[Dict]:
    """
    Compute per-station strategic performance.

    For each station, determines which demand nodes it is the nearest station
    to AND covers within threshold.  Reports:
      station_id, name, district, station_type,
      population_served, covered_node_count, avg_response_time_min,
      coverage_radius_km  (approx — max haversine to any covered node)
    """
    rt_map = multi_source_dijkstra(stations, demand_nodes)

    # Group nodes by nearest station
    station_nodes: Dict[str, List] = defaultdict(list)
    for node in demand_nodes:
        t, nearest = rt_map.get(node.node_id, (INF_TIME, ""))
        if nearest and t <= node.threshold_seconds:
            station_nodes[nearest].append((node, t))

    rows = []
    for stn in stations:
        covered = station_nodes.get(stn.station_id, [])
        pop_served  = sum(n.population for n, _ in covered)
        rts         = [t for _, t in covered]
        avg_rt      = (sum(rts) / len(rts) / 60) if rts else None
        max_dist_km = max(
            (_haversine_km(stn.latitude, stn.longitude, n.latitude, n.longitude)
             for n, _ in covered),
            default=0.0
        )
        rows.append({
            "station_id":            stn.station_id,
            "name":                  stn.name,
            "district":              stn.district,
            "station_type":          stn.station_type,
            "latitude":              stn.latitude,
            "longitude":             stn.longitude,
            "population_served":     round(pop_served),
            "covered_node_count":    len(covered),
            "avg_response_time_min": round(avg_rt, 2) if avg_rt is not None else None,
            "coverage_radius_km":    round(max_dist_km, 2),
        })

    rows.sort(key=lambda r: -r["population_served"])
    return rows


# ── Coverage gap identification ────────────────────────────────────────────────

def identify_coverage_gaps(
    stations: List[StrategicStation],
    demand_nodes: List[PopulationDemandNode],
    hazard_zones: List[HazardZone],
) -> Dict:
    """
    Categorise all coverage gaps:
      - covered_nodes            : list of covered demand node IDs
      - uncovered_nodes          : list of uncovered demand node IDs
      - high_population_gaps     : uncovered nodes with population > median
      - rural_hill_gaps          : uncovered rural/hill nodes
      - hazard_coverage_gaps     : hazard zones with response > 8-min threshold
      - gap_summary              : counts and total uncovered population
    """
    rt_map = multi_source_dijkstra(stations, demand_nodes)

    covered      = []
    uncovered    = []
    high_pop_gap = []
    rural_gap    = []

    populations = [n.population for n in demand_nodes]
    median_pop  = sorted(populations)[len(populations) // 2] if populations else 0

    for node in demand_nodes:
        t, nearest = rt_map.get(node.node_id, (INF_TIME, ""))
        is_covered = t <= node.threshold_seconds
        entry = {
            "node_id":             node.node_id,
            "district":            node.district,
            "latitude":            node.latitude,
            "longitude":           node.longitude,
            "population":          node.population,
            "zone_type":           node.zone_type,
            "response_time_min":   round(t / 60, 2) if t < INF_TIME else None,
            "nearest_station":     nearest,
            "threshold_min":       round(node.threshold_seconds / 60, 1),
        }
        if is_covered:
            covered.append(entry)
        else:
            uncovered.append(entry)
            if node.population > median_pop:
                high_pop_gap.append(entry)
            if node.zone_type in ("rural", "hill"):
                rural_gap.append(entry)

    # Hazard gaps
    hazard_gaps = []
    for hz in hazard_zones:
        min_t = INF_TIME
        nearest_s = ""
        for stn in stations:
            t = _travel_time_seconds(
                stn.latitude, stn.longitude,
                hz.latitude, hz.longitude, "urban"
            )
            if t < min_t:
                min_t = t
                nearest_s = stn.station_id
        if min_t > URBAN_THRESHOLD_S:
            hazard_gaps.append({
                "hazard_id":          hz.hazard_id,
                "name":               hz.name,
                "type":               hz.hazard_type,
                "severity":           hz.severity,
                "latitude":           hz.latitude,
                "longitude":          hz.longitude,
                "response_time_min":  round(min_t / 60, 2) if min_t < INF_TIME else None,
                "nearest_station":    nearest_s,
            })

    uncovered_pop = sum(e["population"] for e in uncovered)
    return {
        "covered_nodes":         covered,
        "uncovered_nodes":       uncovered,
        "high_population_gaps":  high_pop_gap,
        "rural_hill_gaps":       rural_gap,
        "hazard_coverage_gaps":  hazard_gaps,
        "gap_summary": {
            "total_nodes":             len(demand_nodes),
            "covered_count":           len(covered),
            "uncovered_count":         len(uncovered),
            "high_pop_gap_count":      len(high_pop_gap),
            "rural_hill_gap_count":    len(rural_gap),
            "hazard_gap_count":        len(hazard_gaps),
            "total_uncovered_population": round(uncovered_pop),
        },
    }


# ── Response-time heatmap data ────────────────────────────────────────────────

def response_time_heatmap_data(
    stations: List[StrategicStation],
    demand_nodes: List[PopulationDemandNode],
    grid_lat_steps: int = 12,
    grid_lon_steps: int = 12,
) -> List[Dict]:
    """
    Generate a lat/lon grid of minimum response times for heatmap rendering.
    Each cell contains: lat, lon, response_time_min, coverage_status.
    Covers the bounding box of all demand nodes with a regular grid.
    """
    if not demand_nodes:
        return []

    lats = [n.latitude  for n in demand_nodes]
    lons = [n.longitude for n in demand_nodes]
    lat_min, lat_max = min(lats) - 0.02, max(lats) + 0.02
    lon_min, lon_max = min(lons) - 0.02, max(lons) + 0.02

    lat_step = (lat_max - lat_min) / grid_lat_steps
    lon_step = (lon_max - lon_min) / grid_lon_steps

    cells = []
    for i in range(grid_lat_steps):
        for j in range(grid_lon_steps):
            cell_lat = lat_min + (i + 0.5) * lat_step
            cell_lon = lon_min + (j + 0.5) * lon_step

            min_t = INF_TIME
            for stn in stations:
                t = _travel_time_seconds(
                    stn.latitude, stn.longitude,
                    cell_lat, cell_lon, "urban"
                )
                if t < min_t:
                    min_t = t

            rt_min = round(min_t / 60, 2) if min_t < INF_TIME else None
            status = "covered" if (min_t <= URBAN_THRESHOLD_S) else (
                     "partial"  if (min_t <= RURAL_THRESHOLD_S)  else "uncovered"
            )
            cells.append({
                "lat":               round(cell_lat, 5),
                "lon":               round(cell_lon, 5),
                "response_time_min": rt_min,
                "coverage_status":   status,
            })

    return cells


# ── Iteration log formatter ───────────────────────────────────────────────────

def format_iteration_log(iteration_log: List[Dict]) -> List[Dict]:
    """
    Enrich raw iteration log with human-readable descriptions.
    Returns the same list with an added 'description' field per entry.
    """
    rule_descriptions = {
        "P1": "Station Seed — proposed candidate in high-population uncovered area",
        "P2": "Redundancy Elimination — removed overlapping candidate station",
        "P3": "Hazard Zone Boost — added candidate near high-severity hazard zone",
        "P4": "Rural Corridor — added relay candidate for rural/hill coverage gap",
        "P5 (CONVERGENCE)": "Convergence — optimization stopped, no further meaningful improvement",
    }
    enriched = []
    for entry in iteration_log:
        desc = rule_descriptions.get(entry.get("rule_applied", ""), entry.get("rule_applied", ""))
        row = dict(entry)
        row["description"] = desc
        row["coverage_pct"] = round(entry.get("coverage_score", 0) * 100, 2)
        enriched.append(row)
    return enriched


# ── Full strategic report ─────────────────────────────────────────────────────

def full_strategic_report(
    existing_stations: List[StrategicStation] = None,
    candidate_stations: List[StrategicStation] = None,
    demand_nodes: List[PopulationDemandNode] = None,
    hazard_zones: List[HazardZone] = None,
    iteration_log: List[Dict] = None,
) -> Dict:
    """
    Assemble a complete strategic analysis report.
    Can be called with existing-only stations (before) or existing+candidates (after).

    Returns:
      district_coverage       : list of district-level stats
      station_performance     : list of station-level stats
      coverage_gaps           : categorised gap data
      heatmap_data            : grid cells for response-time heatmap
      iteration_log_formatted : enriched iteration log (if provided)
      summary_metrics         : top-level KPIs
    """
    existing_stations   = existing_stations   or GCC_EXISTING_STATIONS
    candidate_stations  = candidate_stations  or []
    demand_nodes        = demand_nodes        or GCC_DEMAND_NODES
    hazard_zones        = hazard_zones        or GCC_HAZARD_ZONES
    iteration_log       = iteration_log       or []

    all_stations = existing_stations + candidate_stations

    district_cov  = district_level_coverage(all_stations, demand_nodes)
    station_perf  = station_level_performance(all_stations, demand_nodes)
    gaps          = identify_coverage_gaps(all_stations, demand_nodes, hazard_zones)
    heatmap       = response_time_heatmap_data(all_stations, demand_nodes)
    log_fmt       = format_iteration_log(iteration_log)

    # Top-level summary metrics from evaluate_coverage
    cov_result = evaluate_coverage(all_stations, demand_nodes, hazard_zones)
    summary = {
        "total_population":          cov_result["total_population"],
        "covered_population":        cov_result["covered_population"],
        "coverage_pct":              cov_result["coverage_pct"],
        "avg_response_time_min":     cov_result["avg_response_time_min"],
        "max_response_time_min":     cov_result["max_response_time_min"],
        "med_response_time_min":     cov_result["med_response_time_min"],
        "station_count":             len(all_stations),
        "existing_station_count":    len(existing_stations),
        "candidate_station_count":   len(candidate_stations),
        "covered_node_count":        cov_result["covered_node_count"],
        "uncovered_node_count":      cov_result["uncovered_node_count"],
        "hazard_zones_covered":      sum(1 for h in cov_result["hazard_results"] if h["is_covered"]),
        "hazard_zones_total":        len(cov_result["hazard_results"]),
    }

    return {
        "summary_metrics":        summary,
        "district_coverage":      district_cov,
        "station_performance":    station_perf,
        "coverage_gaps":          gaps,
        "heatmap_data":           heatmap,
        "iteration_log":          log_fmt,
        "hazard_results":         cov_result["hazard_results"],
        "node_results":           list(cov_result["node_results"].values()),
    }
