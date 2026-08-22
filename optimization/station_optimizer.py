"""
optimization/station_optimizer.py
-----------------------------------
GGDO (Graph Grammar-Guided Dijkstra Optimization) Extension
Strategic fire-station location optimization for Tamil Nadu Fire & Rescue Services.

This module is an EXTENSION to the existing Intelligent Fire Dispatch System.
It does NOT replace or modify any existing dispatch, routing, prediction, or
escalation functionality. It adds strategic planning capability only.

Key components:
  - PopulationDemandNode     : demand node with population, density, zone type
  - HazardZone               : hazard point with type and severity
  - StrategicStation         : existing or candidate station representation
  - MultiSourceDijkstra      : minimum response time from all existing stations
  - GGDOOptimizer            : Graph Grammar-Guided Dijkstra Optimization
      P1 — Station Seed            : propose candidate in uncovered high-pop areas
      P2 — Redundancy Elimination  : remove candidates with excessive overlap
      P3 — Hazard Zone Boost       : prioritize coverage of high-risk areas
      P4 — Rural Corridor          : relay stations for rural/hill gaps
      P5 — Convergence             : stop when improvement is negligible
  - BeforeAfterEvaluator     : compares coverage before and after optimization
"""

import math
import heapq
import random
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# ── Coverage thresholds (seconds) ─────────────────────────────────────────────
URBAN_THRESHOLD_S  = 8  * 60   # 8 minutes
RURAL_THRESHOLD_S  = 15 * 60   # 15 minutes
INF_TIME = 99999.0

# ── Data structures ────────────────────────────────────────────────────────────

@dataclass
class PopulationDemandNode:
    node_id:    str
    district:   str
    latitude:   float
    longitude:  float
    population: float
    density:    float           # persons per km²
    zone_type:  str             # "urban" | "peri-urban" | "rural" | "hill"
    source:     str = "synthetic"

    @property
    def threshold_seconds(self) -> float:
        return URBAN_THRESHOLD_S if self.zone_type in ("urban", "peri-urban") else RURAL_THRESHOLD_S


@dataclass
class HazardZone:
    hazard_id:  str
    name:       str
    hazard_type: str            # industrial | chemical | fuel_depot | dense_slum
    latitude:   float
    longitude:  float
    severity:   float           # 0.0 – 1.0
    source:     str = "synthetic"


@dataclass
class StrategicStation:
    station_id:  str
    name:        str
    latitude:    float
    longitude:   float
    station_type: str           # "existing" | "candidate"
    district:    str
    source:      str = "synthetic"


@dataclass
class OptimizationIteration:
    iteration:        int
    rule_applied:     str
    stations_added:   List[str]
    stations_removed: List[str]
    coverage_score:   float
    coverage_change:  float
    population_covered: float
    response_time_change: float
    station_count:    int


# ── Synthetic Chennai-area demand & hazard data ────────────────────────────────

GCC_DEMAND_NODES: List[PopulationDemandNode] = [
    PopulationDemandNode("DEM001", "ROYAPURAM",        13.1087, 80.2946, 185000, 28000, "urban"),
    PopulationDemandNode("DEM002", "TONDIARPET",       13.1167, 80.2833, 210000, 32000, "urban"),
    PopulationDemandNode("DEM003", "THIRU-VI-KA NAGAR",13.0950, 80.2500, 195000, 30000, "urban"),
    PopulationDemandNode("DEM004", "ANNA NAGAR",       13.0850, 80.2101, 220000, 34000, "urban"),
    PopulationDemandNode("DEM005", "TEYNAMPET",        13.0418, 80.2341, 175000, 27000, "urban"),
    PopulationDemandNode("DEM006", "KODAMBAKKAM",      13.0500, 80.2083, 190000, 29000, "urban"),
    PopulationDemandNode("DEM007", "VALASARAVAKKAM",   13.0400, 80.1783, 160000, 22000, "peri-urban"),
    PopulationDemandNode("DEM008", "ALANDUR",          13.0000, 80.2000, 145000, 21000, "peri-urban"),
    PopulationDemandNode("DEM009", "ADYAR",            13.0012, 80.2565, 168000, 25000, "urban"),
    PopulationDemandNode("DEM010", "PERUNGUDI",        12.9567, 80.2433, 130000, 18000, "peri-urban"),
    PopulationDemandNode("DEM011", "SHOLINGANALLUR",   12.9000, 80.2283, 115000, 14000, "peri-urban"),
    PopulationDemandNode("DEM012", "AMBATTUR",         13.1140, 80.1548, 200000, 26000, "urban"),
    PopulationDemandNode("DEM013", "MADHAVARAM",       13.1500, 80.2333, 140000, 17000, "peri-urban"),
    PopulationDemandNode("DEM014", "MANALI",           13.1651, 80.2643, 90000,  11000, "peri-urban"),
    PopulationDemandNode("DEM015", "THIRUVOTTIYUR",    13.1627, 80.3030, 155000, 20000, "urban"),
    # Extended outer nodes for gap detection
    PopulationDemandNode("DEM016", "NORTH_OUTER",      13.2000, 80.2500, 45000,  4000,  "rural"),
    PopulationDemandNode("DEM017", "WEST_OUTER",       13.0700, 80.1200, 38000,  3500,  "rural"),
    PopulationDemandNode("DEM018", "SOUTH_OUTER",      12.8500, 80.1900, 32000,  2800,  "rural"),
    PopulationDemandNode("DEM019", "EAST_COASTAL",     13.1800, 80.3400, 28000,  3000,  "rural"),
    PopulationDemandNode("DEM020", "HILL_FRINGE",      12.9200, 80.1400, 18000,  1200,  "hill"),
]

GCC_HAZARD_ZONES: List[HazardZone] = [
    HazardZone("HAZ001", "Manali Industrial Complex",     "industrial",  13.1651, 80.2643, 0.95),
    HazardZone("HAZ002", "Ennore Thermal Plant",          "industrial",  13.2190, 80.3240, 0.90),
    HazardZone("HAZ003", "Koyambedu Market Complex",      "dense_slum",  13.0696, 80.1952, 0.70),
    HazardZone("HAZ004", "IOC Fuel Depot Tondiarpet",     "fuel_depot",  13.1050, 80.2850, 0.88),
    HazardZone("HAZ005", "Madhavaram Chemical Cluster",   "chemical",    13.1500, 80.2250, 0.82),
    HazardZone("HAZ006", "Ambattur Industrial Estate",    "industrial",  13.1017, 80.1550, 0.85),
    HazardZone("HAZ007", "Perungudi IT Corridor",         "fuel_depot",  12.9567, 80.2433, 0.55),
    HazardZone("HAZ008", "Sholinganallur IT / Warehouse", "industrial",  12.9000, 80.2283, 0.60),
    HazardZone("HAZ009", "North Chennai Slum Belt",       "dense_slum",  13.1400, 80.3100, 0.75),
    HazardZone("HAZ010", "Guindy Industrial Estate",      "industrial",  13.0067, 80.2206, 0.80),
]

# Existing stations (mirrors STATIONS_INFO in app.py — kept separate to avoid import)
GCC_EXISTING_STATIONS: List[StrategicStation] = [
    StrategicStation("ESPLANADE",    "Esplanade Fire Station",    13.0900, 80.2867, "existing", "ROYAPURAM"),
    StrategicStation("KORUKKUPET",   "Korukkupet Fire Station",   13.1010, 80.2870, "existing", "TONDIARPET"),
    StrategicStation("ROYAPURAM",    "Royapuram Fire Station",    13.1087, 80.2946, "existing", "ROYAPURAM"),
    StrategicStation("SEMBIUM",      "Sembium Fire Station",      13.1000, 80.2500, "existing", "THIRU-VI-KA NAGAR"),
    StrategicStation("TONDIARPET",   "Tondiarpet Fire Station",   13.1167, 80.2833, "existing", "TONDIARPET"),
    StrategicStation("VOCNAGAR",     "V.O.C Nagar Fire Station",  13.0950, 80.2750, "existing", "ROYAPURAM"),
    StrategicStation("VYASARPADI",   "Vyasarpadi Fire Station",   13.1000, 80.2500, "existing", "THIRU-VI-KA NAGAR"),
    StrategicStation("WASHERMANPET", "Washermanpet Fire Station", 13.1100, 80.2900, "existing", "TONDIARPET"),
    StrategicStation("KILPAUK",      "Kilpauk Fire Station",      13.0833, 80.2333, "existing", "ANNA NAGAR"),
    StrategicStation("VEPERY",       "Vepery Fire Station",       13.0862, 80.2629, "existing", "THIRU-VI-KA NAGAR"),
    StrategicStation("KOYAMBEDU",    "Koyambedu Fire Station",    13.0696, 80.1952, "existing", "KODAMBAKKAM"),
    StrategicStation("ASHOKNAGAR",   "Ashok Nagar Fire Station",  13.0333, 80.2167, "existing", "KODAMBAKKAM"),
    StrategicStation("TNAGAR",       "T Nagar Fire Station",      13.0418, 80.2341, "existing", "TEYNAMPET"),
    StrategicStation("TEYNAMPET",    "Teynampet Fire Station",    13.0400, 80.2467, "existing", "TEYNAMPET"),
    StrategicStation("MYLAPORE",     "Mylapore Fire Station",     13.0432, 80.2776, "existing", "ADYAR"),
    StrategicStation("SAIDAPET",     "Saidapet Fire Station",     13.0200, 80.2283, "existing", "ALANDUR"),
    StrategicStation("RAJBHAVAN",    "Raj Bhavan Fire Station",   13.0500, 80.2350, "existing", "TEYNAMPET"),
    StrategicStation("GUINDY",       "Guindy Fire Station",       13.0067, 80.2206, "existing", "ALANDUR"),
    StrategicStation("THIRUVANMIYUR","Thiruvanmiyur Fire Station",12.9833, 80.2667, "existing", "ADYAR"),
    StrategicStation("TAMBARAM",     "Tambaram Fire Station",     12.9236, 80.1156, "existing", "SHOLINGANALLUR"),
]


# ── Utility ────────────────────────────────────────────────────────────────────

def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _travel_time_seconds(lat1: float, lon1: float, lat2: float, lon2: float,
                          zone_type: str = "urban") -> float:
    """
    Estimate road-network travel time using haversine distance + zone speed model.
    Uses the existing data/road_network.get_travel_time() when available,
    falls back to speed-based estimate so this module always works standalone.
    """
    try:
        from data.road_network import get_travel_time
        t = get_travel_time(lat1, lon1, lat2, lon2, traffic_factor=1.0)
        if t and not math.isinf(t) and t > 0:
            return float(t)
    except Exception:
        pass
    # Fallback: speed-based estimate
    dist_km = _haversine_km(lat1, lon1, lat2, lon2)
    speed_kmh = 38.0 if zone_type in ("urban", "peri-urban") else 50.0
    return (dist_km / speed_kmh) * 3600.0


# ── Multi-Source Dijkstra ──────────────────────────────────────────────────────

def multi_source_dijkstra(
    stations: List[StrategicStation],
    demand_nodes: List[PopulationDemandNode],
) -> Dict[str, Tuple[float, str]]:
    """
    Compute minimum travel time from any station to each demand node.
    Returns: {node_id: (min_time_seconds, nearest_station_id)}

    Uses a priority queue over (time, station_id, demand_node_id) triples.
    For each demand node, tries every station and keeps the minimum.
    This is equivalent to initialising Dijkstra with all station sources simultaneously.
    """
    # For a small graph (20 stations × 20 nodes) we do an exhaustive
    # O(|S| × |D|) evaluation, which is exact and fast enough for strategic planning.
    results: Dict[str, Tuple[float, str]] = {}
    for node in demand_nodes:
        min_time = INF_TIME
        nearest = ""
        for station in stations:
            t = _travel_time_seconds(
                station.latitude, station.longitude,
                node.latitude, node.longitude,
                node.zone_type
            )
            if t < min_time:
                min_time = t
                nearest = station.station_id
        results[node.node_id] = (min_time, nearest)
    return results


# ── Coverage evaluation ────────────────────────────────────────────────────────

def evaluate_coverage(
    stations: List[StrategicStation],
    demand_nodes: List[PopulationDemandNode],
    hazard_zones: List[HazardZone],
) -> Dict:
    """
    Evaluate population coverage for a given set of stations.
    Returns a dict with coverage metrics, node-level results, and gap lists.
    """
    response_times = multi_source_dijkstra(stations, demand_nodes)

    covered_population = 0.0
    total_population = sum(n.population for n in demand_nodes)
    covered_nodes = []
    uncovered_nodes = []
    response_time_values = []

    node_results = {}
    for node in demand_nodes:
        t, nearest = response_times.get(node.node_id, (INF_TIME, ""))
        threshold = node.threshold_seconds
        is_covered = t <= threshold
        node_results[node.node_id] = {
            "node_id":        node.node_id,
            "district":       node.district,
            "latitude":       node.latitude,
            "longitude":      node.longitude,
            "population":     node.population,
            "zone_type":      node.zone_type,
            "response_time_s": round(t, 1),
            "response_time_min": round(t / 60, 2),
            "nearest_station": nearest,
            "threshold_s":    threshold,
            "is_covered":     is_covered,
        }
        response_time_values.append(t)
        if is_covered:
            covered_population += node.population
            covered_nodes.append(node.node_id)
        else:
            uncovered_nodes.append(node.node_id)

    rt_arr = [v for v in response_time_values if v < INF_TIME]
    avg_rt = float(np.mean(rt_arr)) if rt_arr else INF_TIME
    max_rt = float(np.max(rt_arr))  if rt_arr else INF_TIME
    med_rt = float(np.median(rt_arr)) if rt_arr else INF_TIME

    # Hazard coverage check
    hazard_results = []
    for hz in hazard_zones:
        min_t = INF_TIME
        nearest_s = ""
        for station in stations:
            t = _travel_time_seconds(
                station.latitude, station.longitude,
                hz.latitude, hz.longitude, "urban"
            )
            if t < min_t:
                min_t = t
                nearest_s = station.station_id
        hazard_results.append({
            "hazard_id":     hz.hazard_id,
            "name":          hz.name,
            "type":          hz.hazard_type,
            "severity":      hz.severity,
            "response_time_min": round(min_t / 60, 2),
            "nearest_station": nearest_s,
            "is_covered":    min_t <= URBAN_THRESHOLD_S,
        })

    coverage_pct = (covered_population / total_population * 100) if total_population > 0 else 0.0

    return {
        "station_count":       len(stations),
        "total_population":    round(total_population),
        "covered_population":  round(covered_population),
        "coverage_pct":        round(coverage_pct, 2),
        "avg_response_time_min": round(avg_rt / 60, 2),
        "max_response_time_min": round(max_rt / 60, 2),
        "med_response_time_min": round(med_rt / 60, 2),
        "covered_nodes":       covered_nodes,
        "uncovered_nodes":     uncovered_nodes,
        "node_count":          len(demand_nodes),
        "covered_node_count":  len(covered_nodes),
        "uncovered_node_count": len(uncovered_nodes),
        "node_results":        node_results,
        "hazard_results":      hazard_results,
        "response_times":      {k: v[0] for k, v in response_times.items()},
    }


# ── GGDO Optimizer ─────────────────────────────────────────────────────────────

class GGDOOptimizer:
    """
    Graph Grammar-Guided Dijkstra Optimization for strategic fire-station placement.

    Grammar rules:
      P1 — Station Seed           : place candidate in highest-pop uncovered area
      P2 — Redundancy Elimination : remove candidates whose coverage overlaps >80%
      P3 — Hazard Zone Boost      : ensure high-severity hazard areas have coverage
      P4 — Rural Corridor         : add relay candidate for rural/hill gaps
      P5 — Convergence            : stop when coverage improvement < 0.5%
    """

    OVERLAP_THRESHOLD     = 0.80   # P2: 80% overlap → redundant
    CONVERGENCE_THRESHOLD = 0.005  # P5: 0.5% improvement threshold
    MAX_CANDIDATES        = 10     # maximum candidate stations to propose
    MAX_ITERATIONS        = 20

    def __init__(
        self,
        existing_stations: List[StrategicStation] = None,
        demand_nodes:       List[PopulationDemandNode] = None,
        hazard_zones:       List[HazardZone] = None,
    ):
        self.existing_stations = existing_stations or GCC_EXISTING_STATIONS
        self.demand_nodes      = demand_nodes or GCC_DEMAND_NODES
        self.hazard_zones      = hazard_zones or GCC_HAZARD_ZONES
        self.candidate_stations: List[StrategicStation] = []
        self.iteration_log: List[OptimizationIteration] = []
        self._candidate_counter = 0

    def _new_candidate_id(self) -> str:
        self._candidate_counter += 1
        return f"CAND{self._candidate_counter:03d}"

    def _all_stations(self) -> List[StrategicStation]:
        return self.existing_stations + self.candidate_stations

    def _coverage_score(self, stations: List[StrategicStation]) -> float:
        """Population-weighted coverage fraction 0..1"""
        result = evaluate_coverage(stations, self.demand_nodes, self.hazard_zones)
        total = result["total_population"]
        covered = result["covered_population"]
        return covered / total if total > 0 else 0.0

    def _covered_nodes_for_station(
        self, station: StrategicStation, other_stations: List[StrategicStation]
    ) -> set:
        """Return set of demand node IDs covered by this station given others are present."""
        all_s = other_stations + [station]
        rt = multi_source_dijkstra(all_s, self.demand_nodes)
        covered = set()
        for node in self.demand_nodes:
            t, nearest = rt.get(node.node_id, (INF_TIME, ""))
            if nearest == station.station_id and t <= node.threshold_seconds:
                covered.add(node.node_id)
        return covered

    # ── P1: Station Seed ──────────────────────────────────────────────────────

    def _p1_station_seed(self, current_score: float) -> Tuple[Optional[StrategicStation], float]:
        """
        Identify the uncovered demand node with the highest population and
        propose a candidate station co-located at (or near) that node.
        """
        all_s = self._all_stations()
        result = evaluate_coverage(all_s, self.demand_nodes, self.hazard_zones)
        uncovered_ids = set(result["uncovered_nodes"])
        if not uncovered_ids:
            return None, current_score

        # Sort uncovered by population descending
        uncovered = sorted(
            [n for n in self.demand_nodes if n.node_id in uncovered_ids],
            key=lambda n: -n.population
        )
        if not uncovered:
            return None, current_score

        target = uncovered[0]
        # Place candidate slightly offset to represent a realistic site
        lat_offset = random.uniform(-0.005, 0.005)
        lon_offset = random.uniform(-0.005, 0.005)

        cand = StrategicStation(
            station_id   = self._new_candidate_id(),
            name         = f"Proposed Station — {target.district}",
            latitude     = round(target.latitude  + lat_offset, 5),
            longitude    = round(target.longitude + lon_offset, 5),
            station_type = "candidate",
            district     = target.district,
        )
        new_score = self._coverage_score(self._all_stations() + [cand])
        if new_score > current_score:
            return cand, new_score
        return None, current_score

    # ── P2: Redundancy Elimination ────────────────────────────────────────────

    def _p2_redundancy_elimination(self) -> List[str]:
        """
        Remove candidate stations whose covered nodes overlap >80% with another
        candidate. Keep the one with higher population coverage.
        """
        removed = []
        others = self.existing_stations + [c for c in self.candidate_stations]
        to_remove = set()

        cands = [c for c in self.candidate_stations if c.station_id not in to_remove]
        for i, ca in enumerate(cands):
            if ca.station_id in to_remove:
                continue
            covered_a = self._covered_nodes_for_station(ca, others)
            for cb in cands[i+1:]:
                if cb.station_id in to_remove:
                    continue
                covered_b = self._covered_nodes_for_station(cb, others)
                if not covered_a or not covered_b:
                    continue
                overlap = len(covered_a & covered_b) / min(len(covered_a), len(covered_b))
                if overlap >= self.OVERLAP_THRESHOLD:
                    # Keep the one with more covered population
                    pop_a = sum(n.population for n in self.demand_nodes if n.node_id in covered_a)
                    pop_b = sum(n.population for n in self.demand_nodes if n.node_id in covered_b)
                    weaker = cb.station_id if pop_a >= pop_b else ca.station_id
                    to_remove.add(weaker)
                    removed.append(weaker)

        self.candidate_stations = [c for c in self.candidate_stations if c.station_id not in to_remove]
        return removed

    # ── P3: Hazard Zone Boost ─────────────────────────────────────────────────

    def _p3_hazard_boost(self, current_score: float) -> Tuple[Optional[StrategicStation], float]:
        """
        Check high-severity (>0.8) hazard zones. If response time exceeds threshold,
        propose a candidate near the hazard centroid.
        """
        all_s = self._all_stations()
        for hz in sorted(self.hazard_zones, key=lambda h: -h.severity):
            if hz.severity < 0.80:
                break  # list is sorted; remaining are lower severity
            min_t = min(
                _travel_time_seconds(s.latitude, s.longitude, hz.latitude, hz.longitude, "urban")
                for s in all_s
            )
            if min_t <= URBAN_THRESHOLD_S:
                continue  # already covered
            # Propose candidate near hazard
            cand = StrategicStation(
                station_id   = self._new_candidate_id(),
                name         = f"Hazard-Priority Station — {hz.name}",
                latitude     = round(hz.latitude  + random.uniform(-0.003, 0.003), 5),
                longitude    = round(hz.longitude + random.uniform(-0.003, 0.003), 5),
                station_type = "candidate",
                district     = "HAZARD_ZONE",
            )
            new_score = self._coverage_score(all_s + [cand])
            if new_score > current_score:
                return cand, new_score
        return None, current_score

    # ── P4: Rural Corridor ────────────────────────────────────────────────────

    def _p4_rural_corridor(self, current_score: float) -> Tuple[Optional[StrategicStation], float]:
        """
        Find rural/hill demand nodes furthest from any station and propose a
        relay candidate at the midpoint between the gap node and its nearest station.
        """
        all_s = self._all_stations()
        rt = multi_source_dijkstra(all_s, self.demand_nodes)
        rural_nodes = [n for n in self.demand_nodes if n.zone_type in ("rural", "hill")]
        if not rural_nodes:
            return None, current_score

        worst = max(rural_nodes, key=lambda n: rt.get(n.node_id, (INF_TIME, ""))[0])
        t_worst, nearest_id = rt.get(worst.node_id, (INF_TIME, ""))
        if t_worst <= RURAL_THRESHOLD_S:
            return None, current_score  # already within threshold

        nearest_stn = next((s for s in all_s if s.station_id == nearest_id), None)
        if nearest_stn is None:
            return None, current_score

        mid_lat = (worst.latitude  + nearest_stn.latitude)  / 2
        mid_lon = (worst.longitude + nearest_stn.longitude) / 2

        cand = StrategicStation(
            station_id   = self._new_candidate_id(),
            name         = f"Rural Relay Station — {worst.district}",
            latitude     = round(mid_lat, 5),
            longitude    = round(mid_lon, 5),
            station_type = "candidate",
            district     = worst.district,
        )
        new_score = self._coverage_score(all_s + [cand])
        if new_score > current_score:
            return cand, new_score
        return None, current_score

    # ── Main optimization loop ────────────────────────────────────────────────

    def optimize(self) -> Dict:
        """
        Run the GGDO optimization loop.
        Returns: {before, after, candidates, iteration_log, comparison}
        """
        random.seed(42)
        np.random.seed(42)

        # ── BEFORE ────────────────────────────────────────────────────────────
        before_result = evaluate_coverage(
            self.existing_stations, self.demand_nodes, self.hazard_zones
        )
        current_score = before_result["covered_population"] / max(before_result["total_population"], 1)

        iteration = 0
        rules_cycle = ["P1", "P3", "P1", "P4", "P2", "P1", "P3", "P2", "P1", "P4"]

        while iteration < self.MAX_ITERATIONS and len(self.candidate_stations) < self.MAX_CANDIDATES:
            rule = rules_cycle[iteration % len(rules_cycle)]
            prev_score = current_score
            added = []
            removed = []

            if rule == "P1":
                cand, new_score = self._p1_station_seed(current_score)
                if cand:
                    self.candidate_stations.append(cand)
                    added = [cand.station_id]
                    current_score = new_score

            elif rule == "P3":
                cand, new_score = self._p3_hazard_boost(current_score)
                if cand:
                    self.candidate_stations.append(cand)
                    added = [cand.station_id]
                    current_score = new_score

            elif rule == "P4":
                cand, new_score = self._p4_rural_corridor(current_score)
                if cand:
                    self.candidate_stations.append(cand)
                    added = [cand.station_id]
                    current_score = new_score

            elif rule == "P2":
                removed = self._p2_redundancy_elimination()
                current_score = self._coverage_score(self._all_stations())

            improvement = current_score - prev_score
            all_s = self._all_stations()
            after_tmp = evaluate_coverage(all_s, self.demand_nodes, self.hazard_zones)

            self.iteration_log.append(OptimizationIteration(
                iteration          = iteration + 1,
                rule_applied       = rule,
                stations_added     = added,
                stations_removed   = removed,
                coverage_score     = round(current_score, 4),
                coverage_change    = round(improvement, 4),
                population_covered = round(after_tmp["covered_population"]),
                response_time_change = round(
                    (before_result["avg_response_time_min"] - after_tmp["avg_response_time_min"]), 2
                ),
                station_count      = len(all_s),
            ))

            iteration += 1

            # P5 — Convergence check
            if abs(improvement) < self.CONVERGENCE_THRESHOLD and iteration >= 4:
                self.iteration_log.append(OptimizationIteration(
                    iteration          = iteration + 1,
                    rule_applied       = "P5 (CONVERGENCE)",
                    stations_added     = [],
                    stations_removed   = [],
                    coverage_score     = round(current_score, 4),
                    coverage_change    = 0.0,
                    population_covered = round(after_tmp["covered_population"]),
                    response_time_change = 0.0,
                    station_count      = len(all_s),
                ))
                break

        # ── AFTER ─────────────────────────────────────────────────────────────
        after_result = evaluate_coverage(
            self._all_stations(), self.demand_nodes, self.hazard_zones
        )

        comparison = _build_comparison(before_result, after_result, self.candidate_stations)

        return {
            "before":        before_result,
            "after":         after_result,
            "candidates":    [_station_to_dict(c) for c in self.candidate_stations],
            "existing":      [_station_to_dict(s) for s in self.existing_stations],
            "iteration_log": [_iter_to_dict(it) for it in self.iteration_log],
            "comparison":    comparison,
        }


# ── Before / After evaluator ──────────────────────────────────────────────────

def _build_comparison(before: Dict, after: Dict, candidates: List[StrategicStation]) -> Dict:
    newly_covered_pop = after["covered_population"] - before["covered_population"]
    rt_improvement = before["avg_response_time_min"] - after["avg_response_time_min"]
    return {
        "before": {
            "coverage_pct":          before["coverage_pct"],
            "covered_population":    before["covered_population"],
            "avg_response_time_min": before["avg_response_time_min"],
            "max_response_time_min": before["max_response_time_min"],
            "med_response_time_min": before["med_response_time_min"],
            "station_count":         before["station_count"],
        },
        "after": {
            "coverage_pct":          after["coverage_pct"],
            "covered_population":    after["covered_population"],
            "avg_response_time_min": after["avg_response_time_min"],
            "max_response_time_min": after["max_response_time_min"],
            "med_response_time_min": after["med_response_time_min"],
            "station_count":         after["station_count"],
        },
        "improvement": {
            "stations_added":          len(candidates),
            "population_newly_covered": round(newly_covered_pop),
            "coverage_pct_gained":     round(after["coverage_pct"] - before["coverage_pct"], 2),
            "avg_rt_improvement_min":  round(rt_improvement, 2),
            "covered_nodes_gained":    after["covered_node_count"] - before["covered_node_count"],
        },
    }


# ── Serialisation helpers ──────────────────────────────────────────────────────

def _station_to_dict(s: StrategicStation) -> Dict:
    return {
        "station_id":   s.station_id,
        "name":         s.name,
        "latitude":     s.latitude,
        "longitude":    s.longitude,
        "station_type": s.station_type,
        "district":     s.district,
        "source":       s.source,
    }


def _iter_to_dict(it: OptimizationIteration) -> Dict:
    return {
        "iteration":            it.iteration,
        "rule_applied":         it.rule_applied,
        "stations_added":       it.stations_added,
        "stations_removed":     it.stations_removed,
        "coverage_score":       it.coverage_score,
        "coverage_change":      it.coverage_change,
        "population_covered":   it.population_covered,
        "response_time_change": it.response_time_change,
        "station_count":        it.station_count,
    }
