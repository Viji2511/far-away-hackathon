"""
interface/strategic_api.py
----------------------------
FastAPI router for the GGDO Strategic Fire-Station Optimization Extension.

Mounted into the existing app.py under the /strategic prefix.
Does NOT modify or replace any existing dispatch, routing, prediction,
escalation, or real-time WebSocket functionality.

Endpoints:
  POST /strategic/run           — run full GGDO optimization, return before/after
  GET  /strategic/report        — full strategic report (uses cached result)
  GET  /strategic/gaps          — coverage gap analysis
  GET  /strategic/heatmap       — response-time heatmap grid data
  GET  /strategic/districts     — district-level coverage statistics
  GET  /strategic/stations      — station-level performance (existing + candidates)
  GET  /strategic/log           — optimization iteration log
  GET  /strategic/hazards       — hazard zone list with coverage status
  GET  /strategic/status        — quick summary metrics
"""

import time
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from optimization.station_optimizer import (
    GGDOOptimizer,
    GCC_DEMAND_NODES,
    GCC_HAZARD_ZONES,
    GCC_EXISTING_STATIONS,
    evaluate_coverage,
    multi_source_dijkstra,
)
from optimization.coverage_analysis import (
    full_strategic_report,
    district_level_coverage,
    station_level_performance,
    identify_coverage_gaps,
    response_time_heatmap_data,
    format_iteration_log,
)

router = APIRouter(prefix="/strategic", tags=["Strategic Planning"])

# ── In-memory result cache (reset on each /run call) ──────────────────────────
_cache: Dict[str, Any] = {
    "last_run_ts":        None,
    "optimization_result": None,
    "full_report":         None,
}


# ── Request / Response models ──────────────────────────────────────────────────

class RunOptimizationRequest(BaseModel):
    max_candidates:    Optional[int]   = 10
    max_iterations:    Optional[int]   = 20
    overlap_threshold: Optional[float] = 0.80
    convergence_threshold: Optional[float] = 0.005


# ── Helper ────────────────────────────────────────────────────────────────────

def _require_cache():
    if _cache["optimization_result"] is None:
        raise HTTPException(
            status_code=400,
            detail="No optimization result available. Call POST /strategic/run first."
        )


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/run")
def run_optimization(req: RunOptimizationRequest = RunOptimizationRequest()):
    """
    Run the full GGDO (Graph Grammar-Guided Dijkstra Optimization) to propose
    candidate fire-station locations.

    Returns before/after coverage comparison, candidate list, and iteration log.
    Result is cached for all other /strategic/* endpoints.
    """
    optimizer = GGDOOptimizer(
        existing_stations=GCC_EXISTING_STATIONS,
        demand_nodes=GCC_DEMAND_NODES,
        hazard_zones=GCC_HAZARD_ZONES,
    )
    optimizer.MAX_CANDIDATES          = req.max_candidates
    optimizer.MAX_ITERATIONS          = req.max_iterations
    optimizer.OVERLAP_THRESHOLD       = req.overlap_threshold
    optimizer.CONVERGENCE_THRESHOLD   = req.convergence_threshold

    t0 = time.time()
    result = optimizer.optimize()
    elapsed = round(time.time() - t0, 2)

    # Build full report using candidate + existing stations
    candidate_objs = optimizer.candidate_stations
    report = full_strategic_report(
        existing_stations=GCC_EXISTING_STATIONS,
        candidate_stations=candidate_objs,
        demand_nodes=GCC_DEMAND_NODES,
        hazard_zones=GCC_HAZARD_ZONES,
        iteration_log=result["iteration_log"],
    )

    _cache["last_run_ts"]         = time.time()
    _cache["optimization_result"] = result
    _cache["full_report"]         = report
    _cache["candidate_objs"]      = candidate_objs

    return {
        "status":            "ok",
        "elapsed_seconds":   elapsed,
        "candidates_added":  len(result["candidates"]),
        "comparison":        result["comparison"],
        "candidates":        result["candidates"],
        "iteration_log":     format_iteration_log(result["iteration_log"]),
        "before_metrics": {
            "coverage_pct":          result["before"]["coverage_pct"],
            "covered_population":    result["before"]["covered_population"],
            "total_population":      result["before"]["total_population"],
            "avg_response_time_min": result["before"]["avg_response_time_min"],
            "max_response_time_min": result["before"]["max_response_time_min"],
            "med_response_time_min": result["before"]["med_response_time_min"],
            "station_count":         result["before"]["station_count"],
        },
        "after_metrics": {
            "coverage_pct":          result["after"]["coverage_pct"],
            "covered_population":    result["after"]["covered_population"],
            "total_population":      result["after"]["total_population"],
            "avg_response_time_min": result["after"]["avg_response_time_min"],
            "max_response_time_min": result["after"]["max_response_time_min"],
            "med_response_time_min": result["after"]["med_response_time_min"],
            "station_count":         result["after"]["station_count"],
        },
    }


@router.get("/status")
def strategic_status():
    """
    Quick summary — returns current coverage metrics without running optimization.
    Uses existing stations only if optimization has not been run yet.
    """
    if _cache["optimization_result"]:
        result = _cache["optimization_result"]
        return {
            "optimization_run":      True,
            "last_run_ts":           _cache["last_run_ts"],
            "candidates_proposed":   len(result["candidates"]),
            "before":                result["comparison"]["before"],
            "after":                 result["comparison"]["after"],
            "improvement":           result["comparison"]["improvement"],
        }

    # Pre-run: just evaluate existing stations
    cov = evaluate_coverage(GCC_EXISTING_STATIONS, GCC_DEMAND_NODES, GCC_HAZARD_ZONES)
    return {
        "optimization_run": False,
        "current_coverage": {
            "coverage_pct":          cov["coverage_pct"],
            "covered_population":    cov["covered_population"],
            "total_population":      cov["total_population"],
            "avg_response_time_min": cov["avg_response_time_min"],
            "max_response_time_min": cov["max_response_time_min"],
            "station_count":         cov["station_count"],
            "covered_node_count":    cov["covered_node_count"],
            "uncovered_node_count":  cov["uncovered_node_count"],
        },
        "existing_stations": [
            {"station_id": s.station_id, "name": s.name,
             "latitude": s.latitude, "longitude": s.longitude,
             "district": s.district, "station_type": s.station_type}
            for s in GCC_EXISTING_STATIONS
        ],
        "demand_nodes": [
            {"node_id": n.node_id, "district": n.district,
             "latitude": n.latitude, "longitude": n.longitude,
             "population": n.population, "zone_type": n.zone_type}
            for n in GCC_DEMAND_NODES
        ],
        "hazard_zones": [
            {"hazard_id": h.hazard_id, "name": h.name,
             "latitude": h.latitude, "longitude": h.longitude,
             "type": h.hazard_type, "severity": h.severity}
            for h in GCC_HAZARD_ZONES
        ],
    }


@router.get("/report")
def get_full_report():
    """Full strategic report — district coverage, station performance, gaps, heatmap."""
    if _cache["full_report"]:
        return _cache["full_report"]

    # Return pre-optimization report (existing stations only)
    report = full_strategic_report(
        existing_stations=GCC_EXISTING_STATIONS,
        candidate_stations=[],
        demand_nodes=GCC_DEMAND_NODES,
        hazard_zones=GCC_HAZARD_ZONES,
        iteration_log=[],
    )
    return report


@router.get("/gaps")
def get_coverage_gaps():
    """
    Coverage gap analysis:
    - uncovered demand nodes
    - high-population gaps
    - rural/hill gaps
    - hazard-zone gaps
    """
    if _cache["optimization_result"]:
        candidate_objs = _cache.get("candidate_objs", [])
        all_stations   = GCC_EXISTING_STATIONS + candidate_objs
    else:
        all_stations = GCC_EXISTING_STATIONS

    gaps = identify_coverage_gaps(all_stations, GCC_DEMAND_NODES, GCC_HAZARD_ZONES)
    return gaps


@router.get("/heatmap")
def get_heatmap(grid_size: int = 12):
    """
    Response-time heatmap grid data.
    Each cell: lat, lon, response_time_min, coverage_status.
    grid_size controls resolution (max 20).
    """
    grid_size = min(max(grid_size, 4), 20)

    if _cache["optimization_result"]:
        candidate_objs = _cache.get("candidate_objs", [])
        all_stations   = GCC_EXISTING_STATIONS + candidate_objs
    else:
        all_stations = GCC_EXISTING_STATIONS

    cells = response_time_heatmap_data(
        all_stations, GCC_DEMAND_NODES,
        grid_lat_steps=grid_size,
        grid_lon_steps=grid_size,
    )
    return {"grid_size": grid_size, "cells": cells, "cell_count": len(cells)}


@router.get("/districts")
def get_district_coverage():
    """Per-district coverage statistics (worst covered first)."""
    if _cache["optimization_result"]:
        candidate_objs = _cache.get("candidate_objs", [])
        all_stations   = GCC_EXISTING_STATIONS + candidate_objs
    else:
        all_stations = GCC_EXISTING_STATIONS

    districts = district_level_coverage(all_stations, GCC_DEMAND_NODES)
    return {"districts": districts, "count": len(districts)}


@router.get("/stations")
def get_station_performance():
    """
    Per-station strategic performance metrics.
    Returns both existing and candidate stations (after /run).
    """
    if _cache["optimization_result"]:
        candidate_objs = _cache.get("candidate_objs", [])
        all_stations   = GCC_EXISTING_STATIONS + candidate_objs
    else:
        all_stations = GCC_EXISTING_STATIONS

    perf = station_level_performance(all_stations, GCC_DEMAND_NODES)
    return {
        "stations":  perf,
        "count":     len(perf),
        "existing":  sum(1 for s in perf if s["station_type"] == "existing"),
        "candidate": sum(1 for s in perf if s["station_type"] == "candidate"),
    }


@router.get("/log")
def get_iteration_log():
    """Optimization iteration log with human-readable rule descriptions."""
    _require_cache()
    result = _cache["optimization_result"]
    log = format_iteration_log(result["iteration_log"])
    return {"log": log, "iterations": len(log)}


@router.get("/hazards")
def get_hazard_coverage():
    """All hazard zones with current response times and coverage status."""
    if _cache["optimization_result"]:
        candidate_objs = _cache.get("candidate_objs", [])
        all_stations   = GCC_EXISTING_STATIONS + candidate_objs
    else:
        all_stations = GCC_EXISTING_STATIONS

    cov = evaluate_coverage(all_stations, GCC_DEMAND_NODES, GCC_HAZARD_ZONES)
    return {
        "hazard_zones":    cov["hazard_results"],
        "total":           len(cov["hazard_results"]),
        "covered":         sum(1 for h in cov["hazard_results"] if h["is_covered"]),
        "uncovered":       sum(1 for h in cov["hazard_results"] if not h["is_covered"]),
    }
