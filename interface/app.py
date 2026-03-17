"""
interface/app.py  -  Tamil Nadu Fire Dispatch: Web Interface
------------------------------------------------------------
Run:  cd fire_dispatch && python3 interface/app.py
Open: http://localhost:5000
"""

import sys, os, json, random, time
import re
import math
import requests
import numpy as np
import warnings
from datetime import datetime
warnings.filterwarnings("ignore")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from flask import Flask, request, jsonify, render_template_string
from optimization.dispatch_optimizer import (
    Appliance, Incident, MILPDispatcher,
    QLearningAgent, DispatchOptimizer, DispatchEnvironment,
)

app = Flask(__name__)

# -- Load models ----------------------------------------------------------------
BASE = os.path.join(os.path.dirname(__file__), "..")
OUTPUTS_DIR = os.path.join(BASE, "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)
try:
    rl_agent = QLearningAgent.load()
    print("[app] RL agent loaded.")
except Exception:
    print("[app] Training fresh RL agent...")
    env = DispatchEnvironment(20)
    rl_agent = QLearningAgent(env)
    rl_agent.train(1000)

milp      = MILPDispatcher()
optimizer = DispatchOptimizer(milp, rl_agent)

# -- Fleet ----------------------------------------------------------------------
A_TYPES = ["Water Tender", "Foam Tender", "Rescue Van", "Aerial Platform", "Hazmat Unit"]
DISTS = ["Chennai"]

GCC_BOUNDS = {"lat_min": 12.900, "lat_max": 13.230, "lon_min": 80.100, "lon_max": 80.330}

CHENNAI_LOCALITIES = {
    # North Chennai (Zones I-V)
    "Thiruvottiyur": (13.1627, 80.3030),
    "Ennore": (13.2167, 80.3167),
    "Kathivakkam": (13.2020, 80.3050),
    "Manali": (13.1651, 80.2643),
    "Manali New Town": (13.1700, 80.2560),
    "Madhavaram": (13.1500, 80.2333),
    "Puzhal": (13.1500, 80.1833),
    "Tondiarpet": (13.1167, 80.2833),
    "Washermanpet": (13.1100, 80.2900),
    "Royapuram": (13.1087, 80.2946),
    "Korukkupet": (13.1010, 80.2870),
    "George Town": (13.0900, 80.2867),
    "Perambur": (13.1100, 80.2333),
    "Vyasarpadi": (13.1000, 80.2500),
    "Kodungaiyur": (13.1333, 80.2667),
    "Kolathur": (13.1167, 80.2167),
    "Sembium": (13.1000, 80.2500),
    # Central Chennai (Zones VI, IX)
    "Thiru Vi Ka Nagar": (13.0950, 80.2450),
    "Ayanavaram": (13.0950, 80.2550),
    "Otteri": (13.0867, 80.2567),
    "Egmore": (13.0784, 80.2617),
    "Vepery": (13.0862, 80.2629),
    "Park Town": (13.0827, 80.2707),
    "Purasaivakkam": (13.0833, 80.2500),
    "Kilpauk": (13.0833, 80.2333),
    "Chetpet": (13.0733, 80.2400),
    "Nungambakkam": (13.0569, 80.2425),
    "Teynampet": (13.0400, 80.2467),
    "Alwarpet": (13.0350, 80.2567),
    "Triplicane": (13.0600, 80.2783),
    "Chepauk": (13.0633, 80.2800),
    "Royapettah": (13.0500, 80.2633),
    "Mylapore": (13.0431, 80.2778),
    "Chintadripet": (13.0716, 80.2683),
    # Anna Nagar / West-Central (Zones VIII, X)
    "Anna Nagar": (13.0850, 80.2101),
    "Anna Nagar West": (13.0900, 80.2000),
    "Arumbakkam": (13.0733, 80.2133),
    "Koyambedu": (13.0696, 80.1952),
    "Virugambakkam": (13.0500, 80.1967),
    "Saligramam": (13.0500, 80.2000),
    "Kodambakkam": (13.0500, 80.2167),
    "Ashok Nagar": (13.0333, 80.2167),
    "K K Nagar": (13.0417, 80.2083),
    "Vadapalani": (13.0500, 80.2083),
    "T Nagar": (13.0418, 80.2341),
    "Pondy Bazaar": (13.0400, 80.2317),
    "Aminjikarai": (13.0833, 80.2167),
    "Nerkundram": (13.0617, 80.1900),
    # West Chennai (Zones VII, XI)
    "Ambattur": (13.1140, 80.1548),
    "Ambattur Industrial Estate": (13.1017, 80.1550),
    "Mogappair": (13.0950, 80.1783),
    "Nolambur": (13.0833, 80.1667),
    "Maduravoyal": (13.0667, 80.1583),
    "Valasaravakkam": (13.0400, 80.1783),
    "Ramapuram": (13.0283, 80.1817),
    "Porur": (13.0356, 80.1567),
    "Poonamallee": (13.0456, 80.1167),
    "Mugalivakkam": (13.0200, 80.1700),
    "Manapakkam": (13.0117, 80.1733),
    "Karambakkam": (13.0133, 80.1633),
    # South-West (Zone XII)
    "Alandur": (13.0000, 80.2000),
    "St Thomas Mount": (12.9950, 80.1750),
    "Nanganallur": (12.9867, 80.1933),
    "Meenambakkam": (12.9800, 80.1633),
    "Pallavaram": (12.9667, 80.1500),
    "Chromepet": (12.9500, 80.1433),
    "Tambaram": (12.9236, 80.1156),
    "Perungalathur": (12.9000, 80.1000),
    # South Chennai (Zones XIII, XIV, XV)
    "Adyar": (13.0012, 80.2565),
    "Guindy": (13.0067, 80.2206),
    "Saidapet": (13.0200, 80.2283),
    "Velachery": (12.9815, 80.2180),
    "Pallikaranai": (12.9333, 80.2167),
    "Medavakkam": (12.9167, 80.1833),
    "Madipakkam": (12.9450, 80.2017),
    "Ullagaram": (12.9617, 80.2000),
    "Perungudi": (12.9567, 80.2433),
    "Thoraipakkam": (12.9333, 80.2333),
    "Karapakkam": (12.9200, 80.2300),
    "Sholinganallur": (12.9000, 80.2283),
    "Semmencherry": (12.9183, 80.2350),
    "Uthandi": (12.8883, 80.2517),
    "Besant Nagar": (13.0002, 80.2707),
    "Thiruvanmiyur": (12.9833, 80.2667),
    "Palavakkam": (12.9667, 80.2667),
    "Kottivakkam": (12.9500, 80.2667),
    "Neelankarai": (12.9500, 80.2500),
    "Injambakkam": (12.9333, 80.2500),
    # Coast / Central-East
    "Marina Beach": (13.0500, 80.2833),
    "Foreshore Estate": (13.0283, 80.2817),
    "Santhome": (13.0317, 80.2783),
    "Mandaveli": (13.0233, 80.2667),
    "Kotturpuram": (13.0167, 80.2500),
    "Raja Annamalai Puram": (13.0283, 80.2617),
}

CHENNAI_MAJOR_ROADS = {
    # Primary / arterial roads
    "anna salai": "primary",
    "mount road": "primary",
    "rajaji salai": "primary",
    "kamarajar salai": "primary",
    "nehru salai": "primary",
    "poonamallee high road": "primary",
    "grand northern trunk road": "primary",
    "gst road": "primary",
    "old mahabalipuram road": "primary",
    "omr": "primary",
    "ecr": "primary",
    "east coast road": "primary",
    "inner ring road": "primary",
    "outer ring road": "trunk",
    "madhya kailash junction": "primary",
    "kathipara junction": "primary",
    "koyambedu junction": "primary",
    # Secondary roads
    "ranganathan street": "secondary",
    "usman road": "secondary",
    "venkatanarayana road": "secondary",
    "arcot road": "secondary",
    "velachery main road": "secondary",
    "100 feet road": "secondary",
    "200 feet road": "secondary",
    "lloyds road": "secondary",
    "nungambakkam high road": "secondary",
    "dr radhakrishnan salai": "secondary",
    "luz church road": "secondary",
    "lattice bridge road": "secondary",
    "sardar patel road": "secondary",
    "nelson manickam road": "secondary",
    "voc street": "secondary",
    "perambur barracks road": "secondary",
    # Tertiary / local
    "bazullah road": "tertiary",
    "habibullah road": "tertiary",
    "kodambakkam high road": "tertiary",
    "cenotaph road": "tertiary",
    "sterling road": "tertiary",
    "harrington road": "tertiary",
}

GCC_ZONES = [
    {"number": "I", "name": "THIRUVOTTIYUR", "region": "North Chennai", "wards": "1-14",
     "centroid": (13.1627, 80.3030)},
    {"number": "II", "name": "MANALI", "region": "North Chennai", "wards": "15-21",
     "centroid": (13.1651, 80.2643)},
    {"number": "III", "name": "MADHAVARAM", "region": "North Chennai", "wards": "22-33",
     "centroid": (13.1500, 80.2333)},
    {"number": "IV", "name": "TONDIARPET", "region": "North Chennai", "wards": "34-48",
     "centroid": (13.1100, 80.2867)},
    {"number": "V", "name": "ROYAPURAM", "region": "North Chennai", "wards": "49-63",
     "centroid": (13.0950, 80.2867)},
    {"number": "VI", "name": "THIRU-VI-KA NAGAR", "region": "Central Chennai", "wards": "64-78",
     "centroid": (13.0950, 80.2500)},
    {"number": "VII", "name": "AMBATTUR", "region": "South Chennai", "wards": "79-93",
     "centroid": (13.1140, 80.1548)},
    {"number": "VIII", "name": "ANNA NAGAR", "region": "Central Chennai", "wards": "94-109",
     "centroid": (13.0850, 80.2101)},
    {"number": "IX", "name": "TEYNAMPET", "region": "Central Chennai", "wards": "110-126",
     "centroid": (13.0418, 80.2341)},
    {"number": "X", "name": "KODAMBAKKAM", "region": "Central Chennai", "wards": "127-142",
     "centroid": (13.0500, 80.2083)},
    {"number": "XI", "name": "VALASARAVAKKAM", "region": "South Chennai", "wards": "143-155",
     "centroid": (13.0400, 80.1783)},
    {"number": "XII", "name": "ALANDUR", "region": "South Chennai", "wards": "156-165",
     "centroid": (13.0000, 80.2000)},
    {"number": "XIII", "name": "ADYAR", "region": "South Chennai", "wards": "166-176",
     "centroid": (13.0012, 80.2565)},
    {"number": "XIV", "name": "PERUNGUDI", "region": "South Chennai", "wards": "177-188",
     "centroid": (12.9567, 80.2433)},
    {"number": "XV", "name": "SHOLINGANALLUR", "region": "South Chennai", "wards": "189-200",
     "centroid": (12.9000, 80.2283)},
]

STATIONS = [
    # Chennai North Division
    {"station_id": "ESPLANADE", "name": "Esplanade Fire Station", "division": "Chennai North",
     "gcc_zone": "ROYAPURAM", "lat": 13.0900, "lon": 80.2867, "phone": "101",
     "crew_qualifications": ["rescue", "water", "foam"]},
    {"station_id": "KORUKKUPET", "name": "Korukkupet Fire Station", "division": "Chennai North",
     "gcc_zone": "TONDIARPET", "lat": 13.1010, "lon": 80.2870, "phone": "044-25544662",
     "crew_qualifications": ["water", "foam"]},
    {"station_id": "ROYAPURAM", "name": "Royapuram Fire Station", "division": "Chennai North",
     "gcc_zone": "ROYAPURAM", "lat": 13.1087, "lon": 80.2946, "phone": "101",
     "crew_qualifications": ["water", "rescue"]},
    {"station_id": "SEMBIUM", "name": "Sembium Fire Station", "division": "Chennai North",
     "gcc_zone": "THIRU-VI-KA NAGAR", "lat": 13.1000, "lon": 80.2500, "phone": "044-25370101",
     "crew_qualifications": ["water", "foam"]},
    {"station_id": "TONDIARPET", "name": "Tondiarpet Fire Station", "division": "Chennai North",
     "gcc_zone": "TONDIARPET", "lat": 13.1167, "lon": 80.2833, "phone": "101",
     "crew_qualifications": ["water", "foam", "rescue"]},
    {"station_id": "VOCNAGAR", "name": "V.O.C Nagar Fire Station", "division": "Chennai North",
     "gcc_zone": "ROYAPURAM", "lat": 13.0950, "lon": 80.2750, "phone": "101",
     "crew_qualifications": ["water", "rescue"]},
    {"station_id": "VYASARPADI", "name": "Vyasarpadi Fire Station", "division": "Chennai North",
     "gcc_zone": "THIRU-VI-KA NAGAR", "lat": 13.1000, "lon": 80.2500, "phone": "044-25520101",
     "crew_qualifications": ["water", "rescue"]},
    {"station_id": "WASHERMANPET", "name": "Washermanpet Fire Station", "division": "Chennai North",
     "gcc_zone": "TONDIARPET", "lat": 13.1100, "lon": 80.2900, "phone": "101",
     "crew_qualifications": ["water", "foam"]},
    # Chennai Central Division
    {"station_id": "KILPAUK", "name": "Kilpauk Fire Station", "division": "Chennai Central",
     "gcc_zone": "ANNA NAGAR", "lat": 13.0833, "lon": 80.2333, "phone": "044-26428544",
     "crew_qualifications": ["water", "foam", "aerial"]},
    {"station_id": "VEPERY", "name": "Vepery Fire Station", "division": "Chennai Central",
     "gcc_zone": "THIRU-VI-KA NAGAR", "lat": 13.0862, "lon": 80.2629, "phone": "101",
     "crew_qualifications": ["water", "foam", "rescue"]},
    {"station_id": "KOYAMBEDU", "name": "Koyambedu Fire Station", "division": "Chennai Central",
     "gcc_zone": "KODAMBAKKAM", "lat": 13.0696, "lon": 80.1952, "phone": "044-24792610",
     "crew_qualifications": ["water", "foam", "hazmat"]},
    # Chennai South Division
    {"station_id": "ASHOKNAGAR", "name": "Ashok Nagar Fire Station", "division": "Chennai South",
     "gcc_zone": "KODAMBAKKAM", "lat": 13.0333, "lon": 80.2167, "phone": "101",
     "crew_qualifications": ["water", "rescue"]},
    {"station_id": "TNAGAR", "name": "T Nagar Fire Station", "division": "Chennai South",
     "gcc_zone": "TEYNAMPET", "lat": 13.0418, "lon": 80.2341, "phone": "101",
     "crew_qualifications": ["water", "foam", "rescue"]},
    {"station_id": "TEYNAMPET", "name": "Teynampet Fire Station", "division": "Chennai South",
     "gcc_zone": "TEYNAMPET", "lat": 13.0400, "lon": 80.2467, "phone": "101",
     "crew_qualifications": ["water", "foam"]},
    {"station_id": "MYLAPORE", "name": "Mylapore Fire Station", "division": "Chennai South",
     "gcc_zone": "ADYAR", "lat": 13.0432, "lon": 80.2776, "phone": "101",
     "crew_qualifications": ["water", "rescue", "hazmat"]},
    {"station_id": "SAIDAPET", "name": "Saidapet Fire Station", "division": "Chennai South",
     "gcc_zone": "ALANDUR", "lat": 13.0200, "lon": 80.2283, "phone": "101",
     "crew_qualifications": ["water", "foam"]},
    {"station_id": "RAJBHAVAN", "name": "Raj Bhavan Fire Station", "division": "Chennai South",
     "gcc_zone": "TEYNAMPET", "lat": 13.0500, "lon": 80.2350, "phone": "044-22354835",
     "crew_qualifications": ["water", "foam", "aerial"]},
    {"station_id": "GUINDY", "name": "Guindy Fire Station", "division": "Chennai South",
     "gcc_zone": "ALANDUR", "lat": 13.0067, "lon": 80.2206, "phone": "101",
     "crew_qualifications": ["water", "foam", "hazmat"]},
    {"station_id": "THIRUVANMIYUR", "name": "Thiruvanmiyur Fire Station", "division": "Chennai South",
     "gcc_zone": "ADYAR", "lat": 12.9833, "lon": 80.2667, "phone": "044-24401213",
     "crew_qualifications": ["water", "rescue"]},
    {"station_id": "TAMBARAM", "name": "Tambaram Fire Station", "division": "Chennai South",
     "gcc_zone": "SHOLINGANALLUR", "lat": 12.9236, "lon": 80.1156, "phone": "044-22382204",
     "crew_qualifications": ["water", "foam", "rescue"]},
]

WEATHER_FACTOR_MAP = {
    "Clear": 1.0,
    "Light Rain": 1.15,
    "Heavy Rain": 1.45,
    "Fog": 1.30,
    "Cyclone": 2.00,
    "Extreme Heat": 1.05,
}

_geocode_cache = {}


def _in_gcc_bounds(lat: float, lon: float) -> bool:
    return (GCC_BOUNDS["lat_min"] <= lat <= GCC_BOUNDS["lat_max"] and
            GCC_BOUNDS["lon_min"] <= lon <= GCC_BOUNDS["lon_max"])


def _normalize_locality(text: str) -> str:
    text = re.sub(r"[^a-z0-9\s]", " ", text.lower()).strip()
    for suffix in ["road", "street", "nagar", "area", "colony", "layout"]:
        text = re.sub(rf"\b{suffix}\b", "", text).strip()
    return re.sub(r"\s+", " ", text)


def _match_locality(query: str):
    q = _normalize_locality(query)
    if not q:
        return None
    # Exact or partial match against official localities
    for name in CHENNAI_LOCALITIES.keys():
        n = _normalize_locality(name)
        if q == n or q in n or n in q:
            return name
    return None


def _nearest_locality(lat: float, lon: float):
    best_name = None
    best_d = float("inf")
    for name, (lt, ln) in CHENNAI_LOCALITIES.items():
        d = (lat - lt) ** 2 + (lon - ln) ** 2
        if d < best_d:
            best_d = d
            best_name = name
    return best_name


def _nearest_gcc_zone(lat: float, lon: float):
    best = None
    best_d = float("inf")
    for z in GCC_ZONES:
        lt, ln = z["centroid"]
        d = (lat - lt) ** 2 + (lon - ln) ** 2
        if d < best_d:
            best_d = d
            best = z
    return best


def _traffic_factor_for(hour: int):
    if 7 <= hour <= 10:
        factor = 1.6
        label = "Peak morning traffic"
    elif 17 <= hour <= 20:
        factor = 1.7
        label = "Peak evening traffic"
    elif 11 <= hour <= 16:
        factor = 1.2
        label = "Midday traffic"
    elif hour == 6:
        factor = 1.0
        label = "Early morning traffic"
    else:
        factor = 0.8
        label = "Night traffic"

    reduction = int(round((1 - 1 / factor) * 100)) if factor > 0 else 0
    description = (
        "Traffic expected to be smooth in Chennai"
        if factor <= 1.0
        else "Moderate to heavy congestion expected in Chennai"
    )
    return factor, label, reduction, description


def _required_qualification(incident_type: str):
    it = (incident_type or "").lower()
    if "hazmat" in it:
        return "hazmat"
    if "rescue" in it:
        return "rescue"
    if "aerial" in it:
        return "aerial"
    return None


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) *
         math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return r * 2 * math.asin(math.sqrt(a))


def _cache_get(key: str):
    if not key:
        return None
    return _geocode_cache.get(key)


def _cache_set(key: str, value: dict):
    if not key or value is None:
        return
    if len(_geocode_cache) >= 100:
        oldest = next(iter(_geocode_cache))
        _geocode_cache.pop(oldest, None)
    _geocode_cache[key] = value


def _nominatim_headers():
    return {"User-Agent": "TNFireDispatch/1.0 (SSN College of Engineering, Chennai - Research Prototype)"}


def _tokenize(text: str):
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (text or "").lower()).strip()
    return [t for t in cleaned.split() if t]


def _short_name(display_name: str, fallback: str = None):
    if display_name:
        parts = [p.strip() for p in display_name.split(",") if p.strip()]
        if len(parts) >= 2:
            return f"{parts[0]}, {parts[1]}"
        if parts:
            return parts[0]
    return fallback or "Chennai"


def _precision_from_type(place_type: str):
    t = (place_type or "").lower()
    if t in {"amenity", "shop", "tourism"}:
        return "exact"
    if t in {"highway", "road", "residential", "service", "secondary", "primary", "tertiary",
             "trunk", "motorway", "unclassified", "living_street", "pedestrian", "junction"}:
        return "street"
    return None


def _extract_place_type(result: dict):
    return (result.get("type") or result.get("class") or "unknown").lower()


def _extract_road_type(result: dict):
    rtype = (result.get("type") or "").lower()
    rclass = (result.get("class") or "").lower()
    if rtype == "highway":
        if rclass:
            return rclass
    if rclass == "highway" and rtype:
        return rtype
    addr = result.get("address") or {}
    road = (addr.get("road") or addr.get("pedestrian") or "").lower().strip()
    if road in CHENNAI_MAJOR_ROADS:
        return CHENNAI_MAJOR_ROADS[road]
    return "secondary"


def _score_nominatim_result(result: dict, keywords):
    score = 0
    rtype = (result.get("type") or "").lower()
    display_name = (result.get("display_name") or "").lower()
    if rtype == "amenity":
        score += 10
    elif rtype == "shop":
        score += 8
    elif rtype == "tourism":
        score += 8
    elif rtype == "highway":
        score += 7
    elif rtype == "suburb":
        score += 5
    elif rtype == "neighbourhood":
        score += 3
    elif rtype == "administrative":
        score += 1
    if "chennai" not in display_name:
        score -= 5
    if keywords and any(k in display_name for k in keywords):
        score += 3
    return score


def _pick_best_nominatim(results, keywords):
    best = None
    best_score = float("-inf")
    for r in results or []:
        lat = _safe_float(r.get("lat"), None)
        lon = _safe_float(r.get("lon"), None)
        if lat is None or lon is None or not _in_gcc_bounds(lat, lon):
            continue
        score = _score_nominatim_result(r, keywords)
        if score > best_score:
            best_score = score
            best = r
    return best


def _build_station_distances(lat, lon):
    distances = {}
    for st in STATIONS:
        distances[st["station_id"]] = round(_haversine_km(lat, lon, st["lat"], st["lon"]), 2)
    return distances


def _safe_float(val, default=0.0):
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _outcomes_path():
    return os.path.join(OUTPUTS_DIR, "dispatch_outcomes.json")


def _load_outcomes():
    path = _outcomes_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _write_outcomes(logs):
    path = _outcomes_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2)


def _log_dispatch(dispatch_data: dict, recommendation: dict) -> str:
    """
    Log this dispatch to outputs/dispatch_outcomes.json
    Returns the log_id for reference.
    """
    logs = _load_outcomes()
    log_id = f"LOG{len(logs) + 1:04d}"

    lat = dispatch_data.get("lat")
    lon = dispatch_data.get("lon")
    gcc_zone = dispatch_data.get("gcc_zone")
    if (not gcc_zone) and lat is not None and lon is not None:
        zone = _nearest_gcc_zone(float(lat), float(lon))
        gcc_zone = zone["name"] if zone else "Unknown"

    entry = {
        "log_id": log_id,
        "timestamp": datetime.now().isoformat(),
        "incident_id": dispatch_data.get("incident_id", "INC_WEB"),
        "location_name": dispatch_data.get("location_name", "Unknown"),
        "gcc_zone": gcc_zone or "Unknown",
        "lat": lat,
        "lon": lon,
        "incident_type": dispatch_data.get("incident_type"),
        "severity": dispatch_data.get("severity"),
        "hour": dispatch_data.get("hour"),
        "weather": dispatch_data.get("weather_label", "Unknown"),
        "weather_factor": dispatch_data.get("weather_factor"),
        "station_dispatched": (recommendation.get("recommended_appliances") or ["?"])[0],
        "station_name": recommendation.get("station_name"),
        "predicted_total_seconds": recommendation.get("total_seconds"),
        "predicted_call_seconds": recommendation.get("call_seconds"),
        "predicted_turnout_seconds": recommendation.get("turnout_seconds"),
        "predicted_travel_seconds": recommendation.get("travel_seconds"),
        "actual_total_seconds": None,
        "actual_call_seconds": None,
        "actual_travel_seconds": None,
        "prediction_error_seconds": None,
        "within_8min_target": None,
        "outcome_logged": False,
        "milp_score": recommendation.get("milp_score"),
        "rl_score": recommendation.get("rl_score"),
        "coverage_score_pct": (recommendation.get("coverage_detail", {}) or {}).get("combined_pct"),
    }

    logs.append(entry)
    _write_outcomes(logs)
    return log_id

def make_fleet():
    random.seed(42); np.random.seed(42)
    fleet = []
    for st in STATIONS:
        fleet.append({
            "station_id": st["station_id"],
            "name": st["name"],
            "division": st["division"],
            "gcc_zone": st["gcc_zone"],
            "lat": st["lat"],
            "lon": st["lon"],
            "phone": st["phone"],
            "crew_qualifications": st.get("crew_qualifications", []),
            "available": True,
            "appliance_count": 2,
            "appliance_type": "Fire Station",
        })
    return fleet

FLEET = make_fleet()

# -- HTML -----------------------------------------------------------------------
HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TN Fire Dispatch - Decision Support</title>
<style>
:root{--red:#C0392B;--blue:#2980B9;--green:#27AE60;--orange:#E67E22;
      --dark:#2C3E50;--light:#ECF0F1;--card:#fff;--border:#BDC3C7}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',Arial,sans-serif;background:#f4f6f9;color:var(--dark)}

header{background:var(--red);color:#fff;padding:14px 28px;
       display:flex;align-items:center;gap:14px;
       box-shadow:0 2px 8px rgba(0,0,0,.2)}
header .logo{font-size:26px}
header h1{font-size:18px;font-weight:700}
header p{font-size:11px;opacity:.85}
.dot{width:9px;height:9px;background:#2ECC71;border-radius:50%;
     display:inline-block;margin-right:5px;
     animation:pulse 1.5s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}

.container{display:grid;grid-template-columns:340px 1fr 380px;gap:18px;
           padding:18px 28px;max-width:1600px;margin:0 auto;
           grid-template-areas:'left main map'}
.left-col{grid-area:left}
.main-col{grid-area:main}
.map-col{grid-area:map}

.card{background:var(--card);border-radius:10px;
      box-shadow:0 2px 10px rgba(0,0,0,.08);padding:18px}
.card h2{font-size:12px;font-weight:700;color:var(--red);
         text-transform:uppercase;letter-spacing:.5px;
         margin-bottom:14px;border-bottom:2px solid var(--light);
         padding-bottom:7px}

.form-group{margin-bottom:12px}
label{display:block;font-size:11px;font-weight:700;
      color:#666;margin-bottom:3px;text-transform:uppercase}
select,input{width:100%;padding:8px 11px;border:1px solid var(--border);
             border-radius:6px;font-size:13px;background:#fff;
             transition:border .2s}
select:focus,input:focus{outline:none;border-color:var(--blue)}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:10px}

.btn{width:100%;padding:11px;background:var(--red);color:#fff;
     border:none;border-radius:7px;font-size:14px;font-weight:700;
     cursor:pointer;transition:background .2s;margin-top:6px}
.btn:hover{background:#a93226}
.btn:disabled{background:#c9c9c9;cursor:not-allowed}
.btn2{background:var(--blue);margin-top:5px}
.btn2:hover{background:#1f6fa0}

.h-left{display:flex;align-items:center;gap:12px}
.h-right{margin-left:auto;text-align:right;font-size:11px;line-height:1.2}
#hdr-time{font-size:14px;font-weight:700}
#hdr-date{font-size:11px;opacity:.85}
.h-badge{background:rgba(255,255,255,.18);padding:2px 6px;border-radius:10px;
         font-size:9px;letter-spacing:.5px;margin-top:4px}

.lockfield{width:100%;padding:8px 11px 8px 42px;border:1px solid var(--border);
           border-radius:6px;background:#f0f0f0;color:#666;font-size:13px;position:relative;
           cursor:not-allowed}
.lockfield:before{content:"LOCK";font-size:9px;color:#444;background:#e0e0e0;
                  border-radius:3px;padding:1px 3px;position:absolute;left:8px;top:50%;
                  transform:translateY(-50%)}
.readonly{background:#f3f3f3;color:#777;font-size:12px}
.btn-mini{display:inline-block;margin-top:6px;background:#2E86C1;color:#fff;
          border:none;border-radius:6px;padding:5px 10px;font-size:11px;font-weight:700;
          cursor:pointer}
.btn-mini:hover{background:#2874A6}
.fetch-status{font-size:10px;margin-top:4px;color:#1e8449}
.loc-meta{margin-top:6px;font-size:10px;color:#555}
.loc-line{margin-top:3px}
.precision-dot{display:inline-block;width:7px;height:7px;border-radius:50%;
               margin-right:6px;vertical-align:middle}
.precision-exact{background:#27AE60}
.precision-street{background:#2980B9}
.precision-approx{background:#E67E22}
.loc-muted{color:#888;font-size:9px}
.traffic-info{font-size:10px;margin-top:4px;color:#777}
.input-error{border-color:#E24B4A !important;box-shadow:0 0 0 2px rgba(226,75,74,0.15)}
.input-ok{border-color:#27AE60 !important;box-shadow:0 0 0 2px rgba(39,174,96,0.15)}

.weather-card{display:none;margin-top:8px;padding:8px 10px;border-radius:7px;
              font-size:10px;color:#333}
.weather-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}
.weather-metric{font-size:10px;font-weight:700}
.weather-sub{display:block;font-size:9px;color:#666;font-weight:400}
.weather-summary{margin-top:6px;font-size:10px;color:#555}
.weather-foot{text-align:right;font-size:9px;color:#888;margin-top:4px}
.w-ico{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:4px;
       vertical-align:middle}
.w-temp{background:#E67E22}.w-rain{background:#3498DB}
.w-wind{background:#7F8C8D}.w-vis{background:#8E44AD}

.station-list{display:flex;flex-direction:column;gap:6px}
.station-row{display:flex;align-items:center;justify-content:space-between;
             padding:8px 10px;background:var(--light);border-radius:7px}
.station-name{font-weight:700;font-size:11px}
.station-summary{margin-top:8px;font-size:11px;font-weight:700;text-align:center}
.station-toggle{padding:4px 8px;border-radius:12px;font-size:9px;font-weight:700;
                cursor:pointer}
.station-toggle.av{background:#d5f5e3;color:#1e8449}
.station-toggle.bz{background:#fadbd8;color:#922b21}

.status-tag{margin-top:6px;font-size:9px;font-weight:700;padding:2px 6px;border-radius:10px;
            display:inline-block}
.st-good{background:#d5f5e3;color:#1e8449}
.st-warn{background:#fdebd0;color:#b9770e}
.st-bad{background:#fadbd8;color:#922b21}

.rank-badge{width:22px;height:22px;border-radius:50%;display:flex;align-items:center;
            justify-content:center;font-size:11px;font-weight:700;color:#fff}
.rank-1{background:#D4AF37}.rank-2{background:#C0C0C0}.rank-3{background:#CD7F32}

.type-icon{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;
           vertical-align:middle}
.icon-water{background:#3498DB}
.icon-rescue{background:#E67E22}
.icon-foam{background:#2ECC71}
.icon-aerial{background:#9B59B6}
.icon-hazmat{background:#E74C3C}
.icon-station{background:#34495E}
.icon-generic{background:#7F8C8D}

.reason-card{background:var(--light);border-radius:7px;padding:10px;font-size:11px}
.reason-row{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.reason-row:last-child{margin-bottom:0}
.reason-icon{width:20px;height:20px;border-radius:4px;background:#e0e6ed;
             position:relative;flex-shrink:0}
.reason-icon.gear:before{content:'';position:absolute;inset:4px;border:2px solid #7f8c8d;
                         border-radius:50%}
.reason-icon.brain:before{content:'';position:absolute;left:4px;top:4px;width:12px;height:12px;
                          border-radius:50%;background:#a3c4f3}
.reason-icon.brain:after{content:'';position:absolute;left:9px;top:9px;width:4px;height:4px;
                         border-radius:50%;background:#2e86c1}
.reason-icon.shield:before{content:'';position:absolute;left:5px;top:3px;width:10px;height:12px;
                           border:2px solid #27ae60;border-bottom-left-radius:8px;
                           border-bottom-right-radius:8px;border-top-left-radius:2px;
                           border-top-right-radius:2px}

.cov-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:6px 0}
.cov-card{background:#fff;border-radius:7px;padding:8px;text-align:center}
.cov-card .big{font-size:16px;font-weight:800}
.cov-card .sub{font-size:9px;color:#777}
.cov-warn{margin-top:6px;background:#fdecea;border-left:3px solid #c0392b;border-radius:5px;
          padding:6px 8px;font-size:10px;color:#922b21}

.map-card #dispatch-map{height:520px;width:100%;border-radius:10px;overflow:hidden}
.map-toggle{background:#fff;border:1px solid #ddd;border-radius:6px;padding:4px 8px;
            font-size:10px;margin:4px 4px 0 0;cursor:pointer}
.map-toggle.active{background:#2c3e50;color:#fff;border-color:#2c3e50}
.map-legend{background:#fff;border-radius:6px;padding:6px 8px;font-size:10px;
            box-shadow:0 1px 4px rgba(0,0,0,0.2)}
.map-legend .lg-item{display:flex;align-items:center;gap:6px;margin-top:4px}
.lg-dot{width:8px;height:8px;border-radius:2px;background:#c0392b}
.lg-dot.round{border-radius:50%}
.lg-dot.orange{background:#e67e22}
.lg-line{width:14px;height:2px;background:#c0392b;border-top:2px dashed #c0392b}

.fleet-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:5px}
.unit{padding:5px 6px;border-radius:5px;font-size:10px;text-align:center;
      font-weight:700;cursor:pointer;transition:transform .15s;line-height:1.4}
.unit.av{background:#d5f5e3;color:#1e8449;border:1px solid #82e0aa}
.unit.bz{background:#fadbd8;color:#922b21;border:1px solid #f1948a}
.unit:hover{transform:scale(1.06)}

.tcards{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:16px}
.tc{background:var(--light);border-radius:8px;padding:12px;text-align:center}
.tc .lbl{font-size:10px;color:#666;font-weight:700;text-transform:uppercase;margin-bottom:5px}
.tc .val{font-size:20px;font-weight:800}
.tc .un{font-size:10px;color:#999}
.tc.tot{background:var(--red);color:#fff}
.tc.tot .lbl,.tc.tot .un{color:rgba(255,255,255,.75)}

.ci{background:var(--light);border-radius:7px;padding:12px;margin-bottom:14px}
.ci .lbl{font-size:11px;color:#666;margin-bottom:7px;font-weight:700}
.ci-track{background:#dde;border-radius:20px;height:15px;position:relative;overflow:hidden}
.ci-fill{position:absolute;height:100%;background:linear-gradient(90deg,#5dade2,#2980b9);
         border-radius:20px;display:flex;align-items:center;justify-content:center;
         color:#fff;font-size:9px;font-weight:700}
.ci-ends{display:flex;justify-content:space-between;font-size:10px;color:#888;margin-top:3px}

.rlist{list-style:none}
.ri{display:flex;align-items:center;gap:9px;padding:9px 11px;
    border-radius:7px;margin-bottom:6px;background:var(--light)}
.rk{width:24px;height:24px;border-radius:50%;display:flex;align-items:center;
    justify-content:center;font-weight:800;font-size:11px;color:#fff;flex-shrink:0}
.r1{background:var(--red)}.r2{background:var(--blue)}.r3{background:var(--orange)}
.ri .det{flex:1}
.ri .an{font-weight:700;font-size:12px}
.ri .am{font-size:10px;color:#777}
.ri .rt{font-size:12px;font-weight:700;color:var(--green)}

.cov{background:var(--light);border-radius:7px;padding:12px;margin-bottom:14px}
.mbar{background:#ddd;border-radius:20px;height:18px;overflow:hidden;margin:6px 0}
.mfill{height:100%;border-radius:20px;transition:width .6s;
       display:flex;align-items:center;justify-content:center;
       color:#fff;font-size:10px;font-weight:700}
.exbox{background:#eaf4fb;border-left:4px solid var(--blue);
       border-radius:0 7px 7px 0;padding:11px 13px;
       font-size:11px;line-height:1.65;color:var(--dark)}
.ph{text-align:center;padding:50px 20px;color:#bbb}
.ph .icon{font-size:44px;margin-bottom:10px}
.ph p{font-size:13px}
.alert-ok{background:#d5f5e3;color:#1e8449;padding:9px 13px;
          border-radius:7px;font-size:12px;margin-bottom:13px}
.bdg{display:inline-block;padding:1px 7px;border-radius:10px;
     font-size:9px;font-weight:700;text-transform:uppercase}
.bm{background:#d5f5e3;color:#1e8449}
.br{background:#d6eaf8;color:#1a5276}

.log{background:#1e2a35;color:#a8d8ea;border-radius:7px;padding:11px;
     font-family:monospace;font-size:10px;max-height:140px;overflow-y:auto}
.ll{margin-bottom:2px}
.ts{color:#5577aa}

.session-bar{max-width:1600px;margin:10px auto 0;padding:8px 18px;
             background:#fff;border-radius:10px;box-shadow:0 2px 8px rgba(0,0,0,.06);
             display:grid;grid-template-columns:repeat(4,1fr);gap:10px;font-size:11px}
.session-item{background:var(--light);border-radius:7px;padding:8px 10px;font-weight:700}
.session-item span{display:block;font-size:10px;color:#666;font-weight:400}

.feedback-panel{max-width:1600px;margin:16px auto 0}
.fb-head{margin-bottom:10px}
.fb-title{font-size:14px;font-weight:800;color:#2c3e50}
.fb-sub{font-size:11px;color:#777}
.fb-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:10px}
.fb-col{background:var(--light);border-radius:8px;padding:12px}
.fb-col h4{font-size:12px;margin-bottom:8px}
.fb-form label{font-size:10px}
.fb-form input{margin-bottom:8px}
.fb-note{font-size:10px;color:#777;margin-top:6px}
.fb-status{font-size:10px;color:#1e8449;margin-top:6px}
.fb-stats{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.fb-stat{background:#fff;border-radius:7px;padding:10px;text-align:center}
.fb-stat .num{font-size:16px;font-weight:800}
.fb-stat .lbl{font-size:9px;color:#777}
.fb-table{margin-top:12px}
.fb-table table{width:100%;border-collapse:collapse;font-size:10px}
.fb-table th,.fb-table td{padding:6px;border-bottom:1px solid #eee;text-align:left}
.fb-table-wrap{max-height:200px;overflow-y:auto;border:1px solid #eee;border-radius:6px}
.status-pending{color:#b9770e;font-weight:700}
.status-logged{color:#1e8449;font-weight:700}
.status-fast{color:#1e8449;font-weight:700}
.status-warn{color:#b9770e;font-weight:700}
.status-bad{color:#922b21;font-weight:700}

.fb-chart{margin-top:12px}
.chart-wrap{height:120px;display:flex;align-items:flex-end;gap:8px;border-left:1px solid #ddd;border-bottom:1px solid #ddd;padding:8px}
.chart-group{display:flex;align-items:flex-end;gap:2px}
.bar{width:16px;border-radius:3px 3px 0 0}
.bar.pred{background:#3498db}
.bar.act{background:#e67e22}
.bar:hover{opacity:.85}
.chart-labels{display:flex;gap:8px;margin-top:6px;font-size:9px;color:#777}
.chart-xlabels{display:flex;gap:8px;margin-top:4px;font-size:9px;color:#777}

@media (max-width: 1200px){
  .container{grid-template-columns:340px 1fr;grid-template-areas:'left main' 'map map'}
}
@media (max-width: 768px){
  header{flex-direction:column;align-items:flex-start;gap:6px}
  .h-right{text-align:left}
  .container{grid-template-columns:1fr;grid-template-areas:'left' 'main' 'map';padding:14px}
  .tcards{grid-template-columns:repeat(2,1fr)}
  .session-bar{grid-template-columns:1fr 1fr}
  .fb-grid{grid-template-columns:1fr}
}

footer{text-align:center;padding:18px;font-size:11px;color:#aaa}
</style>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
</head>
<body>

<header>
  <div class="h-left">
    <div class="logo">TNFRS</div>
    <div>
      <h1>GCC Chennai Fire &amp; Rescue - Intelligent Dispatch System</h1>
      <p><span class="dot"></span>Decision Support Active &nbsp;|&nbsp; MILP + Reinforcement Learning Engine &nbsp;</p>
    </div>
  </div>
  <div class="h-right">
    <div id="hdr-time">--:--:--</div>
    <div id="hdr-date">-- --- ----</div>
    <div class="h-badge">GCC CHENNAI MODE</div>
  </div>
</header>

<div class="session-bar">
  <div class="session-item" id="stat-dispatches">Dispatches this session: 0<span>Session only</span></div>
  <div class="session-item" id="stat-mean">Mean response time: -- min<span>Predicted average</span></div>
  <div class="session-item" id="stat-within8">Within 8-min target: --%<span>Predicted</span></div>
  <div class="session-item" id="stat-zones">All zones covered: --<span>From last dispatch</span></div>
</div>

<div class="container">
  <!-- LEFT -->
  <div class="left-col">
    <div class="card" style="margin-bottom:14px">
      <h2>New Incident</h2>
      <div class="form-group">
        <label>Incident Type</label>
        <select id="inc_type">
          <option>Structure Fire</option><option>Vehicle Fire</option>
          <option>Industrial Fire</option><option>Forest Fire</option>
          <option>Rescue Operation</option><option>Hazmat Incident</option>
          <option>False Alarm</option><option>Medical Assist</option>
        </select>
      </div>
      <div class="g2">
        <div class="form-group">
          <label>District</label>
          <div id="district_lock" class="lockfield">Chennai</div>
        </div>
        <div class="form-group">
          <label>Severity (1-4)</label>
          <select id="severity">
            <option value="1">1 - Minor</option>
            <option value="2">2 - Moderate</option>
            <option value="3" selected>3 - Serious</option>
            <option value="4">4 - Critical</option>
          </select>
        </div>
      </div>
      <div class="g2">
        <div class="form-group">
          <label>Hour of Day (0-23)</label>
          <input type="number" id="hour" value="18" min="0" max="23">
          <div id="traffic-info" class="traffic-info">Traffic factor: --</div>
        </div>
        <div class="form-group">
          <label>Distance (km)</label>
          <input type="number" id="distance" value="4.5" min="0.5" step="0.5">
        </div>
      </div>
      <div class="form-group">
        <label>Incident Location</label>
        <input type="text" id="location_input" placeholder="Enter address or coordinates (e.g. Anna Nagar, Chennai or 13.0827, 80.2707)">
        <button class="btn-mini" id="fetch-btn" type="button">Fetch Conditions</button>
        <div id="fetch-status" class="fetch-status"></div>
        <div id="location-meta" class="loc-meta">
          <div id="location-precision" class="loc-line"></div>
          <div id="location-coords" class="loc-line loc-muted"></div>
          <div id="location-nearest" class="loc-line loc-muted"></div>
        </div>
      </div>
      <div class="g2">
        <div class="form-group">
          <label>Latitude</label>
          <input type="text" id="lat_display" class="readonly" readonly>
        </div>
        <div class="form-group">
          <label>Longitude</label>
          <input type="text" id="lon_display" class="readonly" readonly>
        </div>
      </div>
      <div class="form-group">
        <label>Weather</label>
        <select id="weather">
          <option value="1.00">Clear</option>
          <option value="1.15">Light Rain</option>
          <option value="1.45" selected>Heavy Rain</option>
          <option value="1.30">Fog</option>
          <option value="2.00">Cyclone</option>
          <option value="1.05">Extreme Heat</option>
        </select>
        <div id="weather-card" class="weather-card"></div>
      </div>
      <div class="form-group">
        <label>Units Required</label>
        <select id="n_needed">
          <option value="1">1 Unit</option>
          <option value="2" selected>2 Units</option>
          <option value="3">3 Units</option>
        </select>
      </div>
      <button class="btn" id="dispatch-btn" onclick="dispatch()" disabled>DISPATCH - Get Recommendation</button>
      <button class="btn btn2" onclick="randomIncident()">Simulate Random Incident</button>
    </div>

    <div class="card">
      <h2>Fleet Status by Division</h2>
      <div id="fleet-list" class="station-list"></div>
      <div id="fleet-summary" class="station-summary"></div>
    </div>
  </div>

  <!-- RIGHT -->
  <div class="main-col">
    <div class="card" id="results-card">
      <h2>Dispatch Recommendation</h2>
      <div id="results">
        <div class="ph">
          <div class="icon">[MAP]</div>
          <p>Submit an incident to receive AI-powered dispatch recommendations.</p>
        </div>
      </div>
    </div>

    <div class="card" style="margin-top:14px">
      <h2>Dispatch Log</h2>
      <div class="log" id="log">
        <div class="ll"><span class="ts">[SYSTEM]</span> Dispatch support system online.</div>
        <div class="ll"><span class="ts">[SYSTEM]</span> RL agent loaded - Q-table ready.</div>
        <div class="ll"><span class="ts">[SYSTEM]</span> MILP optimiser initialised.</div>
        <div class="ll"><span class="ts">[SYSTEM]</span> Fleet: 20 stations across Chennai (GCC).</div>
      </div>
    </div>
  </div>

  <div class="map-col">
    <div class="card map-card">
      <h2>Live Incident Map</h2>
      <div id="dispatch-map"></div>
    </div>
  </div>
</div>

<div class="feedback-panel">
  <div class="card">
    <div class="fb-head">
      <div class="fb-title">Learning Feedback Loop - Incident Outcomes & Model Accuracy</div>
      <div class="fb-sub">(Section 4.4 - Model Retraining, Fig. 1)</div>
    </div>
    <div class="fb-grid">
      <div class="fb-col">
        <h4>Log Actual Outcome</h4>
        <div id="latest-log">Most recent dispatch: --</div>
        <div class="fb-form">
          <label>Actual total response time (min)</label>
          <input type="number" id="actual_total" min="1" step="0.1">
          <label>Actual call handling time (min)</label>
          <input type="number" id="actual_call" min="0" step="0.1">
          <label>Actual travel time (min)</label>
          <input type="number" id="actual_travel" min="0" step="0.1">
          <button class="btn-mini" id="submit-outcome" type="button">Submit Outcome</button>
          <div id="outcome-status" class="fb-status"></div>
        </div>
        <div class="fb-note">
          In a live deployment, this data would come automatically from the CAD system
          when the truck marks 'arrived on scene'.
        </div>
      </div>
      <div class="fb-col">
        <h4>Model Performance Metrics</h4>
        <div class="fb-stats">
          <div class="fb-stat"><div class="num" id="stat-total">0</div><div class="lbl">Total Dispatches</div></div>
          <div class="fb-stat"><div class="num" id="stat-logged">0</div><div class="lbl">Outcomes Logged</div></div>
          <div class="fb-stat"><div class="num" id="stat-accuracy">--</div><div class="lbl">Model Accuracy</div></div>
          <div class="fb-stat"><div class="num" id="stat-within">--</div><div class="lbl">Within 8-min Target</div></div>
        </div>
        <div class="fb-table">
          <div style="font-size:11px;font-weight:700;margin:10px 0 6px">Last 5 Completed Outcomes</div>
          <div class="fb-table-wrap">
            <table>
              <thead><tr><th>Log ID</th><th>Location</th><th>Type</th><th>Pred</th><th>Actual</th><th>Error</th></tr></thead>
              <tbody id="outcome-table">
                <tr><td colspan="6">No outcomes yet</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <div class="fb-table" style="margin-top:14px">
      <div style="font-size:11px;font-weight:700;margin:10px 0 6px">Dispatch History</div>
      <div class="fb-table-wrap">
        <table>
          <thead><tr><th>Time</th><th>Location</th><th>Type</th><th>Sev</th><th>Station</th><th>Pred ETA</th><th>Status</th></tr></thead>
          <tbody id="history-table">
            <tr><td colspan="7">No dispatches yet - submit an incident to begin</td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="fb-chart">
      <div style="font-size:11px;font-weight:700;margin:10px 0 6px">Prediction vs Actual - Last 10 Outcomes</div>
      <div id="chart-wrap" class="chart-wrap"></div>
      <div id="chart-xlabels" class="chart-xlabels"></div>
      <div class="chart-labels">
        <div><span class="lg-dot" style="background:#3498db"></span> Predicted</div>
        <div><span class="lg-dot orange"></span> Actual</div>
      </div>
    </div>
  </div>
</div>

<footer>Tamil Nadu Fire &amp; Rescue Services - Intelligent Dispatch Framework &nbsp;|&nbsp;
SSN College of Engineering, Chennai &nbsp;|&nbsp; Research Prototype</footer>

<script>
const fleet = {{ fleet_json | safe }};
const localities = {{ localities_json | safe }};
const gccZones = {{ gcc_zones_json | safe }};
const gccBounds = {{ gcc_bounds_json | safe }};
let autoWeatherFactor = null;
let autoWeatherLabel = null;
let autoTodFactor = null;
let autoLat = null;
let autoLon = null;
let autoLocationName = null;
let autoDistrict = null;
let autoGccZone = null;
let autoPrecision = null;
let autoPlaceType = null;
let autoRoadType = null;
let autoShortName = null;
let autoStationDistances = null;
let locationValid = false;
const DISTRICT_VALUE = "Chennai";
let map = null;
let stationLayer = null;
let zoneLayer = null;
let routeLayer = null;
let incidentMarker = null;
let routeLabel = null;
let stationMarkers = {};
let latestLogId = null;
let sessionDispatches = 0;
let sessionPredMinutes = 0;
let sessionWithin8 = 0;
let sessionAllZonesCovered = null;

const weatherLabelToValue = {
  "Clear": "1.00",
  "Light Rain": "1.15",
  "Heavy Rain": "1.45",
  "Fog": "1.30",
  "Cyclone": "2.00",
  "Extreme Heat": "1.05",
};

function setFetchStatus(msg, color){
  const el = document.getElementById('fetch-status');
  if (!el) return;
  el.textContent = msg || '';
  el.style.color = color || '#1e8449';
}

function setDispatchEnabled(enabled){
  const btn = document.getElementById('dispatch-btn');
  if (!btn) return;
  btn.disabled = !enabled;
}

function setLocationState(valid, message){
  locationValid = valid;
  const input = document.getElementById('location_input');
  if (input){
    input.classList.remove('input-error','input-ok');
    if (valid) input.classList.add('input-ok');
    else if (message) input.classList.add('input-error');
  }
  if (!valid){
    clearLocationMeta();
  }
  setDispatchEnabled(valid);
  if (message){
    setFetchStatus(message, valid ? '#1e8449' : '#E24B4A');
  }
}

function haversineKm(lat1, lon1, lat2, lon2){
  const R = 6371;
  const dLat = (lat2-lat1) * Math.PI/180;
  const dLon = (lon2-lon1) * Math.PI/180;
  const a = Math.sin(dLat/2)**2 +
            Math.cos(lat1*Math.PI/180) * Math.cos(lat2*Math.PI/180) * Math.sin(dLon/2)**2;
  return 2 * R * Math.asin(Math.sqrt(a));
}

function nearestGccZone(lat, lon){
  if (!gccZones || !gccZones.length) return null;
  let best = null;
  let bestD = Infinity;
  gccZones.forEach(z => {
    const d = (lat - z.centroid[0]) ** 2 + (lon - z.centroid[1]) ** 2;
    if (d < bestD){
      bestD = d;
      best = z.name;
    }
  });
  return best;
}

function clearLocationMeta(){
  const p = document.getElementById('location-precision');
  const c = document.getElementById('location-coords');
  const n = document.getElementById('location-nearest');
  if (p) p.innerHTML = '';
  if (c) c.textContent = '';
  if (n) n.textContent = '';
}

function precisionInfo(precision){
  if (precision === 'exact') return {cls:'precision-exact', label:'Precise location'};
  if (precision === 'street') return {cls:'precision-street', label:'Street-level accuracy'};
  return {cls:'precision-approx', label:'Area centre (approximate)'};
}

function stationDistanceList(lat, lon, distances){
  const list = fleet.map(st => {
    let d = null;
    if (distances && distances[st.station_id] !== undefined){
      d = Number(distances[st.station_id]);
    }
    if (!Number.isFinite(d)){
      d = haversineKm(lat, lon, st.lat, st.lon);
    }
    return {station_id: st.station_id, name: st.name, distance: d, available: !!st.available};
  });
  list.sort((a,b) => a.distance - b.distance);
  return list;
}

function updateDistanceFromNearestStation(){
  if (autoLat === null || autoLon === null) return;
  const list = stationDistanceList(autoLat, autoLon, autoStationDistances);
  if (!list.length) return;
  const available = list.find(s => s.available) || list[0];
  if (available && Number.isFinite(available.distance)){
    document.getElementById('distance').value = available.distance.toFixed(1);
  }
}

function renderLocationMeta(geo){
  if (!geo) return;
  const p = document.getElementById('location-precision');
  const c = document.getElementById('location-coords');
  const n = document.getElementById('location-nearest');
  if (!p || !c || !n) return;
  const precision = geo.precision || 'zone_centroid';
  const info = precisionInfo(precision);
  const name = geo.short_name || geo.display_name || 'Location';
  const dot = `<span class=\"precision-dot ${info.cls}\"></span>`;
  p.innerHTML = `${dot}${precision === 'exact' ? 'Precise' : precision === 'street' ? 'Street' : 'Approximate'}: ${name}`;
  c.textContent = `${Number(geo.lat).toFixed(4)}° N, ${Number(geo.lon).toFixed(4)}° E`;
  const list = stationDistanceList(Number(geo.lat), Number(geo.lon), geo.station_distances || autoStationDistances);
  const top = list.slice(0, 3);
  if (top.length){
    n.textContent = `Nearest: ${top.map(s => `${s.name} (${s.distance.toFixed(1)} km)`).join(' \u00b7 ')}`;
  } else {
    n.textContent = '';
  }
}

function renderWeatherCard(data){
  const card = document.getElementById('weather-card');
  if (!card) return;
  const label = data.weather_label || 'Clear';
  let bg = '#f2f2f2';
  if (label === 'Extreme Heat') bg = '#fff2e0';
  else if (label === 'Fog') bg = '#eef0f2';
  else if (label.includes('Rain') || label === 'Cyclone') bg = '#e9f4ff';

  const temp = (data.temperature_c ?? null);
  const precip = (data.precipitation_mm ?? null);
  const wind = (data.windspeed_kmh ?? null);
  const vis = (data.visibility_km ?? null);
  const note = data.note ? ` - ${data.note}` : '';

  card.style.background = bg;
  card.style.display = 'block';
  card.innerHTML = `
    <div class="weather-grid">
      <div class="weather-metric"><span class="w-ico w-temp"></span>${temp !== null ? temp.toFixed(1) : '--'} C<span class="weather-sub">Temp</span></div>
      <div class="weather-metric"><span class="w-ico w-rain"></span>${precip !== null ? precip.toFixed(1) : '--'} mm<span class="weather-sub">Rain</span></div>
      <div class="weather-metric"><span class="w-ico w-wind"></span>${wind !== null ? wind.toFixed(1) : '--'} km/h<span class="weather-sub">Wind</span></div>
      <div class="weather-metric"><span class="w-ico w-vis"></span>${vis !== null ? vis.toFixed(1) : '--'} km<span class="weather-sub">Vis</span></div>
    </div>
    <div class="weather-summary">${data.summary || ''}${note}</div>
    <div class="weather-foot">Live via Open-Meteo</div>
  `;
}

function updateTrafficDisplay(t){
  const info = document.getElementById('traffic-info');
  if (!info || !t) return;
  const factor = Number(t.combined_factor ?? t.tod_factor);
  const label = t.traffic_label || 'Traffic';
  info.textContent = `Traffic factor: ${factor.toFixed(2)}x - ${label}`;
  if (factor > 1.3) info.style.color = '#e67e22';
  else if (factor <= 1.1) info.style.color = '#27ae60';
  else info.style.color = '#999';
}

function initMap(){
  if (!document.getElementById('dispatch-map') || typeof L === 'undefined') return;
  map = L.map('dispatch-map').setView([13.0827, 80.2707], 12);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '(c) OpenStreetMap contributors',
    maxZoom: 18
  }).addTo(map);

  const bounds = [[gccBounds.lat_min, gccBounds.lon_min], [gccBounds.lat_max, gccBounds.lon_max]];
  L.rectangle(bounds, {
    color: '#C0392B',
    weight: 2,
    dashArray: '8,4',
    fillOpacity: 0.02
  }).addTo(map).bindPopup('Greater Chennai Corporation limits (426 sq km)');

  stationLayer = L.layerGroup().addTo(map);
  zoneLayer = L.layerGroup().addTo(map);
  routeLayer = L.layerGroup().addTo(map);

  drawZones([]);
  updateStationMarkers();
  addMapControls();
  addMapLegend();
}

function updateStationMarkers(){
  if (!map || !stationLayer) return;
  stationLayer.clearLayers();
  stationMarkers = {};
  fleet.forEach(st => {
    const availCount = st.available ? st.appliance_count : 0;
    const icon = L.divIcon({
      className: '',
      html: '<div style=\"background:#C0392B;width:12px;height:12px;border:2px solid white;border-radius:2px;box-shadow:0 1px 4px rgba(0,0,0,0.4)\"></div>',
      iconAnchor: [6, 6]
    });
    const marker = L.marker([st.lat, st.lon], {icon}).bindPopup(
      `<b>${st.name}</b><br>Division: ${st.division}<br>GCC Zone: ${st.gcc_zone}<br>` +
      `Available units: ${availCount} / ${st.appliance_count}<br>` +
      `Phone: ${st.phone}`
    );
    marker.addTo(stationLayer);
    stationMarkers[st.station_id] = marker;
  });
}

function drawZones(atRiskZones){
  if (!map || !zoneLayer) return;
  zoneLayer.clearLayers();
  const risk = Array.isArray(atRiskZones) ? atRiskZones : [];
  gccZones.forEach(z => {
    const isNorth = ['THIRUVOTTIYUR','MANALI','MADHAVARAM','TONDIARPET','ROYAPURAM'].includes(z.name);
    const isCentral = ['THIRU-VI-KA NAGAR','ANNA NAGAR','TEYNAMPET','KODAMBAKKAM'].includes(z.name);
    const baseColor = isNorth ? '#3498DB' : isCentral ? '#2ECC71' : '#9B59B6';
    const atRisk = risk.includes(z.name);
    const color = atRisk ? '#E74C3C' : baseColor;
    const opacity = atRisk ? 0.40 : 0.10;
    L.circle(z.centroid, {
      radius: 1200,
      color: color,
      fillColor: color,
      fillOpacity: opacity,
      weight: 1
    }).bindPopup(`Zone ${z.number}: ${z.name} (Wards ${z.wards})`).addTo(zoneLayer);
  });
}

function setIncidentMarker(lat, lon, displayName, meta){
  if (!map) return;
  if (incidentMarker) map.removeLayer(incidentMarker);
  const type = document.getElementById('inc_type')?.value || 'Incident';
  const sev = document.getElementById('severity')?.value || '';
  const precision = (meta && meta.precision) || autoPrecision || 'zone_centroid';
  const precisionLabel = precision === 'exact' ? 'Exact (Nominatim)' :
                          precision === 'street' ? 'Street-level' : 'Approximate';
  const coordsText = `${Number(lat).toFixed(4)}, ${Number(lon).toFixed(4)}`;
  const list = stationDistanceList(Number(lat), Number(lon), (meta && meta.station_distances) || autoStationDistances);
  const nearest = list.length ? `${list[0].name} (${list[0].distance.toFixed(1)} km)` : 'Unknown';
  const icon = L.divIcon({
    className: '',
    html: '<div style=\"background:#E67E22;width:16px;height:16px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);border:2px solid white;box-shadow:0 2px 6px rgba(0,0,0,0.5)\"></div>',
    iconAnchor: [8, 16]
  });
  incidentMarker = L.marker([lat, lon], {icon}).addTo(map)
    .bindPopup(
      `<b>Incident Location</b><br>${displayName || ''}` +
      `<br>Precision: ${precisionLabel}` +
      `<br>Coordinates: ${coordsText}` +
      `<br>Type: ${type}${sev ? `<br>Severity: ${sev}` : ''}` +
      `<br>Nearest station: ${nearest}`
    );
  map.setView([lat, lon], 13);
}

function drawRoute(stationId, travelMin){
  if (!map || !routeLayer || !incidentMarker) return;
  routeLayer.clearLayers();
  const st = fleet.find(s => s.station_id === stationId);
  if (!st) return;
  const coords = [[st.lat, st.lon], [autoLat, autoLon]];
  L.polyline(coords, {color:'#C0392B', weight:4, opacity:0.8, dashArray:'10, 5'}).addTo(routeLayer);
  const mid = [(st.lat + autoLat) / 2, (st.lon + autoLon) / 2];
  const labelIcon = L.divIcon({
    className: '',
    html: `<div style=\"background:#fff;padding:2px 6px;border-radius:10px;font-size:10px;box-shadow:0 1px 3px rgba(0,0,0,0.2)\">${travelMin} min travel</div>`
  });
  routeLabel = L.marker(mid, {icon: labelIcon}).addTo(routeLayer);
  map.fitBounds(coords, {padding: [40, 40]});
}

function addMapControls(){
  const control = L.control({position: 'topright'});
  control.onAdd = function(){
    const div = L.DomUtil.create('div', '');
    div.innerHTML = `
      <button id=\"toggle-stations\" class=\"map-toggle active\">Stations</button>
      <button id=\"toggle-zones\" class=\"map-toggle active\">Zones</button>
      <button id=\"toggle-route\" class=\"map-toggle active\">Route</button>`;
    L.DomEvent.disableClickPropagation(div);
    return div;
  };
  control.addTo(map);

  const toggleLayer = (btnId, layer) => {
    const btn = document.getElementById(btnId);
    if (!btn) return;
    btn.addEventListener('click', () => {
      if (map.hasLayer(layer)){
        map.removeLayer(layer);
        btn.classList.remove('active');
      } else {
        map.addLayer(layer);
        btn.classList.add('active');
      }
    });
  };
  toggleLayer('toggle-stations', stationLayer);
  toggleLayer('toggle-zones', zoneLayer);
  toggleLayer('toggle-route', routeLayer);
}

function addMapLegend(){
  const legend = L.control({position: 'bottomleft'});
  legend.onAdd = function(){
    const div = L.DomUtil.create('div', 'map-legend');
    div.innerHTML = `
      <div style="font-weight:700;margin-bottom:4px">Map Legend</div>
      <div class="lg-item"><span class="lg-dot"></span>Fire station</div>
      <div class="lg-item"><span class="lg-dot round"></span>GCC zone circle</div>
      <div class="lg-item"><span class="lg-dot orange"></span>Incident</div>
      <div class="lg-item"><span class="lg-line"></span>Dispatch route</div>`;
    return div;
  };
  legend.addTo(map);
}

function localTrafficFactor(hour){
  let factor = 1.0;
  if (hour >= 7 && hour <= 10) factor = 1.6;
  else if (hour >= 17 && hour <= 20) factor = 1.7;
  else if (hour >= 11 && hour <= 16) factor = 1.2;
  else if (hour === 6) factor = 1.0;
  else factor = 0.8;
  return factor;
}

function renderFleet() {
  const el = document.getElementById('fleet-list');
  if (!el) return;
  const groups = {
    "Chennai North": [],
    "Chennai Central": [],
    "Chennai South": [],
  };
  fleet.forEach((s, i) => {
    if (!groups[s.division]) groups[s.division] = [];
    groups[s.division].push({station: s, idx: i});
  });

  let html = '';
  Object.keys(groups).forEach(div => {
    if (!groups[div].length) return;
    html += `<div style="font-size:11px;font-weight:700;margin:6px 0 4px">${div.toUpperCase()}</div>`;
    groups[div].forEach(({station, idx}) => {
      const status = station.available ? 'AVAILABLE' : 'BUSY';
      html += `
        <div class="station-row">
          <div>
            <div class="station-name">${station.name}</div>
            <div style="font-size:9px;color:#777">${station.gcc_zone} - ${station.phone}</div>
          </div>
          <div class="station-toggle ${station.available ? 'av' : 'bz'}" onclick="toggle(${idx})">
            ${status}
          </div>
        </div>`;
    });
  });
  el.innerHTML = html;

  const avail = fleet.filter(s => s.available).length;
  const summary = document.getElementById('fleet-summary');
  if (summary){
    summary.textContent = `${avail} / ${fleet.length} stations available`;
    summary.style.color = avail > 15 ? '#27AE60' : avail >= 10 ? '#E67E22' : '#C0392B';
  }

  if (typeof updateStationMarkers === 'function') updateStationMarkers();
}

function toggle(i){
  fleet[i].available = !fleet[i].available;
  renderFleet();
  log(`${fleet[i].station_id} -> ${fleet[i].available ? 'AVAILABLE' : 'BUSY'}`);
}

function log(msg){
  const p = document.getElementById('log');
  const t = new Date().toLocaleTimeString();
  p.innerHTML += `<div class="ll"><span class="ts">[${t}]</span> ${msg}</div>`;
  p.scrollTop = p.scrollHeight;
}

function startClock(){
  const timeEl = document.getElementById('hdr-time');
  const dateEl = document.getElementById('hdr-date');
  const tick = () => {
    const now = new Date();
    if (timeEl) timeEl.textContent = now.toLocaleTimeString('en-IN', {hour12:false});
    if (dateEl) dateEl.textContent = now.toLocaleDateString('en-IN', {day:'2-digit', month:'short', year:'numeric'});
  };
  tick();
  setInterval(tick, 1000);
}

function updateSessionBar(){
  const dispatchEl = document.getElementById('stat-dispatches');
  const meanEl = document.getElementById('stat-mean');
  const withinEl = document.getElementById('stat-within8');
  const zoneEl = document.getElementById('stat-zones');
  if (dispatchEl) dispatchEl.innerHTML = `Dispatches this session: ${sessionDispatches}<span>Session only</span>`;
  const mean = sessionDispatches ? (sessionPredMinutes / sessionDispatches) : null;
  if (meanEl) meanEl.innerHTML = `Mean response time: ${mean ? mean.toFixed(1) : '--'} min<span>Predicted average</span>`;
  const withinPct = sessionDispatches ? (sessionWithin8 / sessionDispatches * 100) : null;
  if (withinEl) withinEl.innerHTML = `Within 8-min target: ${withinPct !== null ? withinPct.toFixed(0) : '--'}%<span>Predicted</span>`;
  const zoneVal = sessionAllZonesCovered === null ? '--' : (sessionAllZonesCovered ? 'YES' : 'NO');
  if (zoneEl) zoneEl.innerHTML = `All zones covered: ${zoneVal}<span>From last dispatch</span>`;
}

function updateSessionFromDispatch(data){
  sessionDispatches += 1;
  const predMin = (data.total_seconds || 0) / 60;
  sessionPredMinutes += predMin;
  if (predMin <= 8) sessionWithin8 += 1;
  const cov = data.coverage_detail || {};
  sessionAllZonesCovered = (cov.zones_covered && cov.total_zones) ? (cov.zones_covered === cov.total_zones) : false;
  updateSessionBar();
}

async function loadOutcomes(){
  try{
    const res = await fetch('/get_outcomes');
    const data = await res.json();
    renderOutcomeStats(data.stats || {});
    renderOutcomeTables(data.logs || []);
    renderOutcomeChart(data.logs || []);
    if (!latestLogId && data.logs && data.logs.length){
      latestLogId = data.logs[data.logs.length - 1].log_id;
      const latestEl = document.getElementById('latest-log');
      if (latestEl) latestEl.textContent = `Most recent dispatch: ${latestLogId}`;
    }
  } catch (e){
    // silent fail for offline
  }
}

function renderOutcomeStats(stats){
  const setText = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
  };
  setText('stat-total', stats.total_dispatches ?? 0);
  setText('stat-logged', stats.outcomes_logged ?? 0);
  const acc = stats.model_accuracy_pct;
  const within = stats.within_8min_pct;
  const accEl = document.getElementById('stat-accuracy');
  const withinEl = document.getElementById('stat-within');
  if (accEl){
    accEl.textContent = acc !== null && acc !== undefined ? `${acc}%` : '--';
    accEl.style.color = acc === null || acc === undefined ? '#777'
      : acc >= 75 ? '#27AE60' : acc >= 50 ? '#E67E22' : '#C0392B';
  }
  if (withinEl){
    withinEl.textContent = within !== null && within !== undefined ? `${within}%` : '--';
    withinEl.style.color = within === null || within === undefined ? '#777'
      : within >= 75 ? '#27AE60' : within >= 50 ? '#E67E22' : '#C0392B';
  }
}

function renderOutcomeTables(logs){
  const completed = logs.filter(l => l.outcome_logged);
  const last5 = completed.slice(-5).reverse();
  const table = document.getElementById('outcome-table');
  if (table){
    if (!last5.length){
      table.innerHTML = '<tr><td colspan=\"6\">No outcomes yet</td></tr>';
    } else {
      table.innerHTML = last5.map(l => {
        const pred = (l.predicted_total_seconds || 0) / 60;
        const actual = (l.actual_total_seconds || 0) / 60;
        const err = l.prediction_error_seconds ?? 0;
        const errColor = Math.abs(err) < 60 ? '#27AE60' : Math.abs(err) < 120 ? '#E67E22' : '#C0392B';
        return `<tr>
          <td>${l.log_id}</td>
          <td>${(l.location_name || '').split(',')[0]}</td>
          <td>${l.incident_type || ''}</td>
          <td>${pred.toFixed(1)} min</td>
          <td>${actual.toFixed(1)} min</td>
          <td style=\"color:${errColor}\">${(err/60).toFixed(1)} min</td>
        </tr>`;
      }).join('');
    }
  }

  const history = document.getElementById('history-table');
  if (history){
    if (!logs.length){
      history.innerHTML = '<tr><td colspan=\"7\">No dispatches yet - submit an incident to begin</td></tr>';
    } else {
      history.innerHTML = logs.slice().reverse().map(l => {
        const time = (l.timestamp || '').split('T')[1]?.split('.')[0] || '--';
        const pred = (l.predicted_total_seconds || 0) / 60;
        let statusText = 'Pending';
        let statusClass = 'status-pending';
        if (l.outcome_logged){
          statusText = 'Logged OK';
          statusClass = 'status-logged';
          if (l.within_8min_target) statusText = '< 8 min OK';
        }
        return `<tr>
          <td>${time}</td>
          <td>${(l.location_name || '').split(',')[0]}</td>
          <td>${l.incident_type || ''}</td>
          <td>${l.severity || ''}</td>
          <td>${l.station_name || l.station_dispatched || ''}</td>
          <td>${pred.toFixed(1)} min</td>
          <td class=\"${statusClass}\">${statusText}</td>
        </tr>`;
      }).join('');
    }
  }
}

function renderOutcomeChart(logs){
  const completed = logs.filter(l => l.outcome_logged).slice(-10);
  const chart = document.getElementById('chart-wrap');
  const labels = document.getElementById('chart-xlabels');
  if (!chart) return;
  if (!completed.length){
    chart.innerHTML = '<div style=\"font-size:10px;color:#777\">No outcomes yet</div>';
    if (labels) labels.innerHTML = '';
    return;
  }
  const maxMin = Math.max(...completed.map(l => Math.max((l.predicted_total_seconds||0),(l.actual_total_seconds||0))/60)) + 5;
  chart.innerHTML = completed.map(l => {
    const predMin = (l.predicted_total_seconds || 0) / 60;
    const actMin = (l.actual_total_seconds || 0) / 60;
    const predH = Math.max(2, (predMin / maxMin) * 100);
    const actH = Math.max(2, (actMin / maxMin) * 100);
    return `<div class=\"chart-group\" title=\"${l.log_id}: pred ${predMin.toFixed(1)} min, actual ${actMin.toFixed(1)} min\">
      <div class=\"bar pred\" style=\"height:${predH}%\"></div>
      <div class=\"bar act\" style=\"height:${actH}%\"></div>
    </div>`;
  }).join('');
  if (labels){
    labels.innerHTML = completed.map(l => `<div>${l.log_id}</div>`).join('');
  }
}

async function submitOutcome(){
  if (!latestLogId){
    const status = document.getElementById('outcome-status');
    if (status) status.textContent = 'No recent dispatch to log.';
    return;
  }
  const total = parseFloat(document.getElementById('actual_total').value);
  if (!Number.isFinite(total) || total <= 0){
    const status = document.getElementById('outcome-status');
    if (status) status.textContent = 'Enter actual total response time.';
    return;
  }
  const call = parseFloat(document.getElementById('actual_call').value || 0);
  const travel = parseFloat(document.getElementById('actual_travel').value || 0);
  try{
    const res = await fetch('/log_outcome', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({
        log_id: latestLogId,
        actual_total_minutes: total,
        actual_call_minutes: call,
        actual_travel_minutes: travel
      })
    });
    const data = await res.json();
    const status = document.getElementById('outcome-status');
    if (!data.success){
      if (status) status.textContent = data.error || 'Outcome logging failed.';
      return;
    }
    if (status) status.textContent = `Outcome logged. Prediction error: ${(data.error_seconds/60).toFixed(1)} min`;
    loadOutcomes();
  } catch (e){
    const status = document.getElementById('outcome-status');
    if (status) status.textContent = 'Outcome logging failed.';
  }
}

function randomIncident(){
  autoWeatherFactor = null;
  autoWeatherLabel = null;
  autoTodFactor = null;
  autoLat = null;
  autoLon = null;
  autoLocationName = null;
  autoDistrict = null;
  autoGccZone = null;
  autoGccZone = null;
  autoPrecision = null;
  autoPlaceType = null;
  autoRoadType = null;
  autoShortName = null;
  autoStationDistances = null;
  const card = document.getElementById('weather-card');
  if (card) card.style.display = 'none';
  setFetchStatus('', '#1e8449');
  clearLocationMeta();

  const types = ['Structure Fire','Vehicle Fire','Industrial Fire','Rescue Operation','Hazmat Incident'];
  document.getElementById('inc_type').value  = types[Math.floor(Math.random()*types.length)];
  document.getElementById('severity').value  = (Math.ceil(Math.random()*4)).toString();
  document.getElementById('hour').value      = Math.floor(Math.random()*24);
  document.getElementById('distance').value  = (Math.random()*12+1).toFixed(1);

  const weatherSel = document.getElementById('weather');
  if (weatherSel && weatherSel.options.length > 0){
    const idx = Math.floor(Math.random()*weatherSel.options.length);
    weatherSel.value = weatherSel.options[idx].value;
  }

  const names = Object.keys(localities || {}).filter(name => {
    const coords = localities[name];
    if (!coords || coords.length < 2) return false;
    const lat = coords[0];
    const lon = coords[1];
    return lat >= gccBounds.lat_min && lat <= gccBounds.lat_max && lon >= gccBounds.lon_min && lon <= gccBounds.lon_max;
  });
  if (names.length > 0){
    const name = names[Math.floor(Math.random()*names.length)];
    const coords = localities[name];
    autoLat = coords[0];
    autoLon = coords[1];
    autoLocationName = `${name}, Chennai`;
    autoDistrict = DISTRICT_VALUE;
    autoGccZone = nearestGccZone(autoLat, autoLon);
    autoPrecision = 'zone_centroid';
    autoPlaceType = 'neighbourhood';
    autoRoadType = 'secondary';
    autoShortName = name;
    autoStationDistances = null;
    document.getElementById('location_input').value = name;
    document.getElementById('lat_display').value = autoLat.toFixed(4);
    document.getElementById('lon_display').value = autoLon.toFixed(4);
    setLocationState(true, `Random location: ${name} - GCC`);
    renderLocationMeta({
      lat: autoLat,
      lon: autoLon,
      display_name: autoLocationName,
      short_name: name,
      precision: 'zone_centroid',
      station_distances: null
    });
    setIncidentMarker(autoLat, autoLon, autoLocationName, {
      lat: autoLat,
      lon: autoLon,
      display_name: autoLocationName,
      short_name: name,
      precision: 'zone_centroid',
      station_distances: null
    });
    updateDistanceFromNearestStation();
  } else {
    setLocationState(false, 'No localities available');
  }

  const info = document.getElementById('traffic-info');
  if (info) info.textContent = 'Traffic factor: --';
  dispatch();
}

async function fetchTraffic(hour, district, silent=false, roadType=null, placeType=null){
  if (!Number.isFinite(hour)) return;
  try{
    const res = await fetch('/get_traffic', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({
        hour: hour,
        district: district,
        road_type: roadType || autoRoadType || null,
        place_type: placeType || autoPlaceType || null
      })
    });
    const data = await res.json();
    if (!data.success){
      if (!silent) setFetchStatus(data.error || 'Traffic lookup failed', '#E24B4A');
      return false;
    }
    autoTodFactor = Number(data.combined_factor ?? data.tod_factor);
    updateTrafficDisplay(data);
    return true;
  } catch (e){
    if (!silent) setFetchStatus('Traffic lookup failed. Use manual conditions.', '#E24B4A');
    return false;
  }
}

async function fetchConditions(){
  const loc = document.getElementById('location_input').value.trim();
  if (!loc){
    setLocationState(false, 'Please enter a location');
    return;
  }
  autoWeatherFactor = null;
  autoWeatherLabel = null;
  autoTodFactor = null;
  autoLat = null;
  autoLon = null;
  autoLocationName = null;
  autoDistrict = null;
  autoPrecision = null;
  autoPlaceType = null;
  autoRoadType = null;
  autoShortName = null;
  autoStationDistances = null;
  const card = document.getElementById('weather-card');
  if (card) card.style.display = 'none';
  document.getElementById('lat_display').value = '';
  document.getElementById('lon_display').value = '';
  setLocationState(false, '');
  clearLocationMeta();
  setFetchStatus('Resolving location...', '#666');

  try{
    const geoRes = await fetch('/geocode', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({location: loc})
    });
    const geo = await geoRes.json();
    if (!geo.success){
      setLocationState(false, geo.error || 'Location not found. Try: T Nagar, Chennai');
      return;
    }

    autoLat = Number(geo.lat);
    autoLon = Number(geo.lon);
    autoLocationName = geo.display_name || null;
    autoShortName = geo.short_name || null;
    autoGccZone = geo.gcc_zone || null;
    autoPrecision = geo.precision || null;
    autoPlaceType = geo.place_type || null;
    autoRoadType = geo.road_type || null;
    autoStationDistances = geo.station_distances || null;
    autoDistrict = DISTRICT_VALUE;
    document.getElementById('lat_display').value = autoLat.toFixed(4);
    document.getElementById('lon_display').value = autoLon.toFixed(4);
    setLocationState(true, '');
    setFetchStatus('Location resolved.', '#1e8449');
    renderLocationMeta(geo);
    setIncidentMarker(autoLat, autoLon, geo.display_name, geo);

    setFetchStatus('Getting weather...', '#666');
    const wRes = await fetch('/get_weather', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({lat: geo.lat, lon: geo.lon})
    });
    const w = await wRes.json();
    if (!w.success){
      setFetchStatus(w.error || 'Weather fetch failed. Select manually.', '#E24B4A');
      return;
    }

    const wVal = weatherLabelToValue[w.weather_label] || null;
    if (wVal) document.getElementById('weather').value = wVal;
    autoWeatherFactor = Number(w.weather_factor);
    autoWeatherLabel = w.weather_label || null;
    renderWeatherCard(w);

    setFetchStatus('Getting traffic...', '#666');
    const hour = parseInt(document.getElementById('hour').value);
    const ok = await fetchTraffic(hour, autoDistrict, false, autoRoadType, autoPlaceType);
    if (!ok) return;
    updateDistanceFromNearestStation();

    setFetchStatus('All conditions loaded automatically', '#1e8449');
  } catch (e){
    setLocationState(false, 'No internet connection. Enter weather manually.');
  }
}

async function dispatch(){
  if (!locationValid){
    alert("Please enter and validate a Chennai location first.");
    return;
  }
  const district = DISTRICT_VALUE;
  const hourVal = parseInt(document.getElementById('hour').value);
  const weatherVal = parseFloat(document.getElementById('weather').value);
  const weatherText = document.getElementById('weather').selectedOptions[0]?.text || 'Unknown';
  const computedTod = localTrafficFactor(hourVal);
  const finalWeather = autoWeatherFactor !== null ? autoWeatherFactor : weatherVal;
  const finalTod = autoTodFactor !== null ? autoTodFactor : computedTod;
  const finalWeatherLabel = autoWeatherLabel || weatherText;
  const gccZone = autoGccZone || (autoLat !== null && autoLon !== null ? nearestGccZone(autoLat, autoLon) : null);
  const payload = {
    incident_id   : 'INC_WEB',
    incident_type : document.getElementById('inc_type').value,
    district      : district,
    severity      : parseInt(document.getElementById('severity').value),
    hour          : hourVal,
    distance_km   : parseFloat(document.getElementById('distance').value),
    weather_factor: finalWeather,
    weather_label : finalWeatherLabel,
    tod_factor    : finalTod,
    lat           : autoLat,
    lon           : autoLon,
    location_name : autoLocationName,
    short_name    : autoShortName,
    location_precision: autoPrecision,
    place_type    : autoPlaceType,
    road_type     : autoRoadType,
    station_distances: autoStationDistances,
    gcc_zone      : gccZone,
    n_needed      : parseInt(document.getElementById('n_needed').value),
    fleet         : fleet,
  };
  log(`Incident: ${payload.incident_type} - ${payload.district} (Sev ${payload.severity})`);
  document.getElementById('results').innerHTML =
    '<div style="text-align:center;padding:40px;color:#aaa">... Computing optimal dispatch...</div>';

  const res  = await fetch('/dispatch',{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  const data = await res.json();
  renderResults(data);
  const recList = data.recommended || [];
  if (recList.length){
    log(`-> ${recList.join(', ')} | ETA ${(data.total_seconds/60).toFixed(1)} min`);
  }
  latestLogId = data.log_id || null;
  const latestEl = document.getElementById('latest-log');
  if (latestEl) latestEl.textContent = latestLogId ? `Most recent dispatch: ${latestLogId}` : 'Most recent dispatch: --';
  updateSessionFromDispatch(data);
  loadOutcomes();
}

function statusFor(type, minutes){
  if (type === 'call') return minutes <= 1.5 ? ['Fast','st-good'] : minutes <= 3 ? ['Normal','st-warn'] : ['Slow','st-bad'];
  if (type === 'turnout') return minutes <= 2 ? ['Good','st-good'] : minutes <= 4 ? ['Acceptable','st-warn'] : ['Delayed','st-bad'];
  if (type === 'travel') return minutes <= 5 ? ['Nearby','st-good'] : minutes <= 10 ? ['Moderate','st-warn'] : ['Distant','st-bad'];
  return minutes <= 8 ? ['Within NFPA target','st-good'] : minutes <= 15 ? ['Acceptable','st-warn'] : ['Exceeds 8-min benchmark','st-bad'];
}

function typeIconClass(type){
  if (type === 'Water Tender') return 'icon-water';
  if (type === 'Rescue Van') return 'icon-rescue';
  if (type === 'Foam Tender') return 'icon-foam';
  if (type === 'Aerial Platform') return 'icon-aerial';
  if (type === 'Hazmat Unit') return 'icon-hazmat';
  if (type === 'Fire Station') return 'icon-station';
  return 'icon-generic';
}

function cleanExplanation(txt){
  if (!txt) return 'Coverage-preserving dispatch strategy applied.';
  return txt.replace(/["'\[\]]/g,'').replace(/RL strategy:/i,'').replace(/MILP recommends/i,'').trim();
}

function renderResults(d){
  const eta = (d.total_seconds/60).toFixed(1);
  const lo  = (d.ci_low/60).toFixed(1);
  const hi  = (d.ci_high/60).toFixed(1);
  const spanStart = hi > 0 ? (lo/hi*100) : 0;
  const spanWidth = hi > 0 ? ((hi-lo)/hi*100) : 0;

  const callMin = (d.call_seconds/60);
  const turnoutMin = (d.turnout_seconds/60);
  const travelMin = (d.travel_seconds/60);
  const totalMin = (d.total_seconds/60);

  const [callLbl, callCls] = statusFor('call', callMin);
  const [turnLbl, turnCls] = statusFor('turnout', turnoutMin);
  const [travLbl, travCls] = statusFor('travel', travelMin);
  const [totLbl, totCls] = statusFor('total', totalMin);

  const cov = d.coverage_detail || {};
  const combined = cov.combined_pct ?? Math.round(d.coverage_score*100);
  const covColor = combined >= 80 ? '#27AE60' : combined >= 60 ? '#E67E22' : '#C0392B';
  const atRisk = (cov.at_risk_zones || []).length ?
    `<div class="cov-warn">Uncovered zones: ${cov.at_risk_zones.join(', ')}</div>` : '';

  const recFirst = (d.recommended || [])[0];
  const qualReq = d.qualification_required || null;
  const qualLabel = (q) => {
    if (q === 'hazmat') return 'Hazmat certified';
    if (q === 'rescue') return 'Rescue trained';
    if (q === 'aerial') return 'Aerial certified';
    return 'Qualified';
  };

  const items = (d.top_options || []).slice(0,3).map((o,i)=>{
    const rankCls = i===0 ? 'rank-1' : i===1 ? 'rank-2' : 'rank-3';
    const timeMin = (o.total_seconds/60).toFixed(1);
    const timeCls = timeMin <= 10 ? '#27AE60' : timeMin <= 20 ? '#E67E22' : '#C0392B';
    const recBadge = o.appliance_id === recFirst ? '<span class="bdg bm">RECOMMENDED</span>' : '';
    let qualBadge = '';
    if (qualReq){
      const label = qualLabel(qualReq);
      qualBadge = o.qualification_match ? `<span class="bdg bm">${label}</span>`
        : `<span class="bdg br">Not ${label.toLowerCase()}</span>`;
    }
    return `
      <li class="ri">
        <div class="rank-badge ${rankCls}">${i+1}</div>
        <div class="det">
          <div class="an"><span class="type-icon ${typeIconClass(o.type)}"></span>${o.station_name}</div>
          <div class="am">GCC Zone: ${o.gcc_zone} - ${o.division} - ${o.phone}</div>
          <div class="am">${qualBadge}</div>
        </div>
        <div class="rt" style="color:${timeCls}">${timeMin} min</div>
        ${recBadge}
      </li>`;
  }).join('');

  const recId = recFirst;
  const recOpt = (d.top_options || []).find(o => o.appliance_id === recId) || {};

  document.getElementById('results').innerHTML = `
    <div class="alert-ok">
      Recommended: <strong>${recOpt.station_name || recId}</strong>
      &nbsp;<span class="bdg bm">MILP</span>
      <span class="bdg br">RL</span>
    </div>
    <div class="tcards">
      <div class="tc"><div class="lbl">Call Handling</div>
        <div class="val">${callMin.toFixed(1)}</div><div class="un">min</div>
        <div class="status-tag ${callCls}">${callLbl}</div></div>
      <div class="tc"><div class="lbl">Turnout</div>
        <div class="val">${turnoutMin.toFixed(1)}</div><div class="un">min</div>
        <div class="status-tag ${turnCls}">${turnLbl}</div></div>
      <div class="tc"><div class="lbl">Travel</div>
        <div class="val">${travelMin.toFixed(1)}</div><div class="un">min</div>
        <div class="status-tag ${travCls}">${travLbl}</div></div>
      <div class="tc tot"><div class="lbl">Est. Response</div>
        <div class="val">${eta}</div><div class="un">minutes</div>
        <div class="status-tag ${totCls}">${totLbl}</div></div>
    </div>
    <div class="ci">
      <div class="lbl">90% Confidence Interval</div>
      <div class="ci-track">
        <div class="ci-fill" style="left:${spanStart}%;width:${spanWidth}%">
          ${lo}-${hi} min
        </div>
      </div>
      <div class="ci-ends"><span>Optimistic (${lo} min)</span><span>Cautious (${hi} min)</span></div>
      <div style="font-size:10px;color:#777;margin-top:6px">90% probability the truck arrives within this range.</div>
    </div>
    <div style="margin-bottom:14px">
      <h3 style="font-size:12px;font-weight:700;margin-bottom:8px">Top Station Options</h3>
      <ul class="rlist">${items}</ul>
    </div>
    <div class="cov">
      <div style="font-size:11px;font-weight:700;color:#555">Post-Dispatch Coverage Analysis</div>
      <div class="cov-grid">
        <div class="cov-card"><div class="big">${cov.available_stations || 0} / ${cov.total_stations || 20}</div>
          <div class="sub">Stations Available</div></div>
        <div class="cov-card"><div class="big">${cov.zones_covered || 0} / ${cov.total_zones || 15}</div>
          <div class="sub">GCC Zones Covered</div></div>
      </div>
      <div class="mbar">
        <div class="mfill" style="width:${combined}%;background:${covColor}">${combined}%</div>
      </div>
      <div style="font-size:10px;color:#999">Overall Coverage Score</div>
      ${atRisk}
    </div>
    <div class="reason-card">
      <div class="reason-row"><div class="reason-icon gear"></div>
        <div><strong>Optimization Engine</strong><br>Selected ${recOpt.station_name || recId} - estimated arrival ${eta} min</div></div>
      <div class="reason-row"><div class="reason-icon brain"></div>
        <div><strong>RL Strategy</strong><br>${cleanExplanation(d.explanation)}</div></div>
      <div class="reason-row"><div class="reason-icon shield"></div>
        <div><strong>Coverage</strong><br>${cov.zones_covered || 0}/15 GCC zones covered - ${cov.available_stations || 0} of ${cov.total_stations || 20} stations on standby</div></div>
    </div>`;

  if (cov && cov.at_risk_zones) drawZones(cov.at_risk_zones);
  if (recId && autoLat !== null && autoLon !== null) drawRoute(recId, travelMin.toFixed(1));
}

document.getElementById('fetch-btn').addEventListener('click', fetchConditions);
document.getElementById('location_input').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    e.preventDefault();
    fetchConditions();
  }
});
document.getElementById('submit-outcome').addEventListener('click', submitOutcome);
document.getElementById('hour').addEventListener('change', () => {
  const hour = parseInt(document.getElementById('hour').value);
  fetchTraffic(hour, DISTRICT_VALUE, true, autoRoadType, autoPlaceType);
});

renderFleet();
initMap();
startClock();
fetchTraffic(parseInt(document.getElementById('hour').value), DISTRICT_VALUE, true, autoRoadType, autoPlaceType);
updateSessionBar();
window.addEventListener('load', () => {
  loadOutcomes();
});
</script>
</body>
</html>"""

# -- Routes ---------------------------------------------------------------------
@app.route("/")
def index():
    return render_template_string(
        HTML,
        fleet_json=json.dumps(FLEET),
        gcc_zones_json=json.dumps(GCC_ZONES),
        gcc_bounds_json=json.dumps(GCC_BOUNDS),
        localities_json=json.dumps(CHENNAI_LOCALITIES),
    )


@app.route("/geocode", methods=["POST"])
def geocode_route():
    data = request.json or {}
    location = (data.get("location") or "").strip()
    if not location:
        return jsonify({"success": False, "error": "Please enter a location"})

    cache_key = location.lower().strip()
    cached = _cache_get(cache_key)
    if cached:
        return jsonify(dict(cached))

    m = re.match(r'^\s*(-?\d+\.?\d*)\s*[,\s]\s*(-?\d+\.?\d*)\s*$', location)
    if m:
        lat = float(m.group(1))
        lon = float(m.group(2))
        if not _in_gcc_bounds(lat, lon):
            return jsonify({"success": False, "error": "Outside Greater Chennai Corporation limits"})

        display_name = f"Coordinates {lat:.4f}, {lon:.4f}"
        short_name = display_name
        place_type = "coordinate"
        road_type = "secondary"
        nominatim_used = False
        try:
            rev = requests.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={"lat": lat, "lon": lon, "format": "json", "zoom": 18, "addressdetails": 1},
                headers=_nominatim_headers(),
                timeout=5,
            )
            rev.raise_for_status()
            data_rev = rev.json() or {}
            display_name = data_rev.get("display_name", display_name)
            short_name = _short_name(display_name, short_name)
            place_type = _extract_place_type(data_rev)
            road_type = _extract_road_type(data_rev)
            nominatim_used = True
        except (requests.Timeout, requests.RequestException):
            pass

        zone = _nearest_gcc_zone(lat, lon)
        resp = {
            "success": True,
            "lat": lat,
            "lon": lon,
            "display_name": display_name,
            "short_name": short_name,
            "gcc_zone": zone["name"],
            "gcc_region": zone["region"],
            "precision": "exact",
            "place_type": place_type,
            "road_type": road_type,
            "within_gcc": True,
            "nominatim_used": nominatim_used,
            "station_distances": _build_station_distances(lat, lon),
        }
        _cache_set(cache_key, resp)
        return jsonify(resp)

    keywords = _tokenize(location)
    viewbox = f"{GCC_BOUNDS['lon_min']},{GCC_BOUNDS['lat_min']},{GCC_BOUNDS['lon_max']},{GCC_BOUNDS['lat_max']}"
    results = None
    nominatim_failed = False
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": f"{location}, Chennai, Tamil Nadu, India",
                "format": "json",
                "limit": 5,
                "addressdetails": 1,
                "countrycodes": "in",
                "viewbox": viewbox,
                "bounded": 1,
            },
            headers=_nominatim_headers(),
            timeout=5,
        )
        resp.raise_for_status()
        results = resp.json()
    except requests.Timeout:
        nominatim_failed = True
    except requests.RequestException:
        nominatim_failed = True

    chosen = _pick_best_nominatim(results, keywords) if results else None

    if not chosen and not nominatim_failed:
        time.sleep(1.1)
        try:
            resp2 = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={
                    "q": f"{location}, Tamil Nadu, India",
                    "format": "json",
                    "limit": 5,
                    "addressdetails": 1,
                    "countrycodes": "in",
                    "viewbox": viewbox,
                    "bounded": 1,
                },
                headers=_nominatim_headers(),
                timeout=5,
            )
            resp2.raise_for_status()
            results2 = resp2.json()
            chosen = _pick_best_nominatim(results2, keywords)
        except (requests.Timeout, requests.RequestException):
            nominatim_failed = True

    if chosen:
        lat = float(chosen.get("lat"))
        lon = float(chosen.get("lon"))
        zone = _nearest_gcc_zone(lat, lon)
        display_name = chosen.get("display_name", location)
        place_type = _extract_place_type(chosen)
        precision = _precision_from_type(place_type) or "street"
        road_type = _extract_road_type(chosen)
        resp = {
            "success": True,
            "lat": lat,
            "lon": lon,
            "display_name": display_name,
            "short_name": _short_name(display_name, location),
            "gcc_zone": zone["name"],
            "gcc_region": zone["region"],
            "precision": precision,
            "place_type": place_type,
            "road_type": road_type,
            "within_gcc": True,
            "nominatim_used": True,
            "station_distances": _build_station_distances(lat, lon),
        }
        _cache_set(cache_key, resp)
        return jsonify(resp)

    matched = _match_locality(location)
    if matched:
        lat, lon = CHENNAI_LOCALITIES[matched]
        if not _in_gcc_bounds(lat, lon):
            return jsonify({"success": False, "error": "Outside Greater Chennai Corporation limits"})
        zone = _nearest_gcc_zone(lat, lon)
        resp = {
            "success": True,
            "lat": lat,
            "lon": lon,
            "display_name": f"{matched}, Chennai",
            "short_name": matched,
            "gcc_zone": zone["name"],
            "gcc_region": zone["region"],
            "precision": "zone_centroid",
            "place_type": "neighbourhood",
            "road_type": "secondary",
            "within_gcc": True,
            "nominatim_used": False,
            "station_distances": _build_station_distances(lat, lon),
        }
        _cache_set(cache_key, resp)
        return jsonify(resp)

    if nominatim_failed:
        return jsonify({"success": False, "error": "No internet connection. Enter weather manually."})
    return jsonify({"success": False,
                    "error": "Location not found in Chennai. Try being more specific: 'Saravana Stores, Ranganathan Street, T Nagar' or enter coordinates directly."})


@app.route("/get_weather", methods=["POST"])
def get_weather_route():
    data = request.json or {}
    lat = data.get("lat")
    lon = data.get("lon")
    if lat is None or lon is None:
        return jsonify({"success": False, "error": "Missing coordinates"})

    try:
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,precipitation,weathercode,windspeed_10m,visibility,cloudcover",
                "timezone": "Asia/Kolkata",
            },
            timeout=5,
        )
        resp.raise_for_status()
    except requests.Timeout:
        return jsonify({"success": False, "error": "Weather fetch timed out. Select manually."})
    except requests.RequestException:
        return jsonify({"success": False, "error": "No internet connection. Enter weather manually."})

    payload = resp.json()
    current = payload.get("current")
    if not current:
        return jsonify({"success": False, "error": "Weather unavailable. Select manually."})

    weathercode = int(_safe_float(current.get("weathercode", 0), 0))
    note = None
    if weathercode in [0, 1, 2, 3]:
        label = "Clear"
    elif weathercode in [45, 48]:
        label = "Fog"
    elif weathercode in [51, 53, 55, 61, 63]:
        label = "Light Rain"
    elif weathercode in [65, 80, 81, 82, 95, 96, 99]:
        label = "Heavy Rain"
    else:
        label = "Clear"
        note = "Unknown weather code, defaulting to Clear"

    temperature_c = _safe_float(current.get("temperature_2m", 0.0), 0.0)
    precipitation_mm = _safe_float(current.get("precipitation", 0.0), 0.0)
    windspeed_kmh = _safe_float(current.get("windspeed_10m", 0.0), 0.0)
    visibility_km = _safe_float(current.get("visibility", 0.0), 0.0) / 1000.0

    if windspeed_kmh > 60:
        label = "Cyclone"
    elif temperature_c > 40 and weathercode == 0:
        label = "Extreme Heat"

    factor = WEATHER_FACTOR_MAP[label]
    summary = f"{label} - {temperature_c:.1f} C - Wind {windspeed_kmh:.1f} km/h - Vis {visibility_km:.1f} km"
    location_used = f"{float(lat):.4f}, {float(lon):.4f}"
    note_parts = []
    if note:
        note_parts.append(note)
    note_parts.append("Weather data accurate for this location")
    note = " ".join(note_parts)

    return jsonify({
        "success": True,
        "weather_label": label,
        "weather_factor": factor,
        "temperature_c": temperature_c,
        "precipitation_mm": precipitation_mm,
        "windspeed_kmh": windspeed_kmh,
        "visibility_km": visibility_km,
        "weathercode": weathercode,
        "summary": summary,
        "location_used": location_used,
        "grid_resolution_km": 1.0,
        "note": note,
    })


@app.route("/get_traffic", methods=["POST"])
def get_traffic_route():
    data = request.json or {}
    hour = int(data.get("hour", 0))
    factor, base_label, _, _ = _traffic_factor_for(hour)
    road_type = (data.get("road_type") or "secondary").lower()
    road_map = {
        "motorway": 0.85,
        "trunk": 0.90,
        "primary": 1.00,
        "secondary": 1.10,
        "tertiary": 1.20,
        "residential": 1.30,
        "service": 1.40,
        "unclassified": 1.15,
    }
    if road_type not in road_map:
        road_type = "secondary"
    road_mult = road_map[road_type]
    combined = factor * road_mult
    reduction = int(round((1 - 1 / combined) * 100)) if combined > 0 else 0
    label = f"{base_label} - {road_type} road"
    speed_kmh = round(45 / max(combined, 0.1), 1)
    description = (
        f"{base_label} on {road_type} road in Chennai - combined factor {combined:.2f}x"
    )
    return jsonify({
        "success": True,
        "tod_factor": round(factor, 2),
        "road_type": road_type,
        "road_type_multiplier": round(road_mult, 2),
        "combined_factor": round(combined, 2),
        "traffic_label": label,
        "speed_reduction_pct": reduction,
        "speed_kmh": speed_kmh,
        "description": description,
    })


@app.route("/dispatch", methods=["POST"])
def dispatch_route():
    data = request.json

    # Rebuild appliances from fleet state sent by browser
    appliances = [
        Appliance(
            appliance_id   = u["station_id"],
            station_id     = u["station_id"],
            district       = "Chennai",
            appliance_type = u.get("appliance_type", "Fire Station"),
            is_urban       = True,
            available      = u["available"],
            latitude       = u.get("lat", 13.0827),
            longitude      = u.get("lon", 80.2707),
        )
        for u in data["fleet"]
    ]

    station_meta = {s["station_id"]: s for s in data["fleet"]}
    desired_qual = _required_qualification(data.get("incident_type"))

    def _has_qual(station_id, qual):
        if not qual:
            return False
        quals = station_meta.get(station_id, {}).get("crew_qualifications", [])
        return qual in quals

    lat = data.get("lat")
    lon = data.get("lon")
    if lat is None or lon is None:
        lat = 13.0827
        lon = 80.2707
    station_distances = data.get("station_distances") or {}
    if isinstance(station_distances, dict):
        station_distances = {
            k: _safe_float(v, None) for k, v in station_distances.items()
            if v is not None
        }
    else:
        station_distances = {}

    tod_factor = data.get("tod_factor")
    if tod_factor is None:
        tod_factor, _, _, _ = _traffic_factor_for(data["hour"])

    inc = Incident(
        incident_id     = "INC_WEB",
        district        = "Chennai",
        incident_type   = data["incident_type"],
        severity        = data["severity"],
        appliances_needed = data["n_needed"],
        required_types  = ["Fire Station"],
        latitude        = float(lat),
        longitude       = float(lon),
        is_urban        = True,
        is_industrial   = False,
        incident_hour   = data["hour"],
        weather_factor  = data["weather_factor"],
        tod_factor      = float(tod_factor),
    )
    setattr(inc, "station_distances", station_distances)

    rec = optimizer.recommend(inc, appliances)

    # Build top-options list from MILP scores
    avail = [a for a in appliances if a.available]
    top   = milp.optimize(inc, appliances)

    recommended_list = list(rec.recommended_appliances or [])
    if desired_qual and recommended_list:
        first = recommended_list[0]
        if not _has_qual(first, desired_qual):
            candidate = None
            for item in (top or []):
                sid = item.get("appliance_id") or item.get("station_id")
                if sid and _has_qual(sid, desired_qual):
                    candidate = sid
                    break
            if candidate:
                if candidate in recommended_list:
                    recommended_list.remove(candidate)
                recommended_list = [candidate] + recommended_list

    # Normalise top - handle both single and multi-unit cases
    top_options = []
    for item in (top[:5] if top else []):
        if "appliance_id" in item:
            meta = station_meta.get(item["appliance_id"], {})
            qual_match = _has_qual(item["appliance_id"], desired_qual) if desired_qual else None
            top_options.append({
                "appliance_id": item["appliance_id"],
                "station_id":   item.get("station_id", item["appliance_id"]),
                "district":     "Chennai",
                "type":         meta.get("appliance_type", "Fire Station"),
                "station_name": meta.get("name", item["appliance_id"]),
                "division":     meta.get("division", "Chennai"),
                "gcc_zone":     meta.get("gcc_zone", "UNKNOWN"),
                "phone":        meta.get("phone", "101"),
                "qualification_match": qual_match,
                "total_seconds":item["total_seconds"],
            })

    # Decompose total into sub-components (estimated)
    total = rec.predicted_response_time
    call_s    = round(total * 0.17, 1)
    turnout_s = round(total * 0.23, 1)
    travel_s  = round(total - call_s - turnout_s, 1)

    # GCC zone coverage after dispatch
    total_stations = len(data["fleet"])
    dispatched = set(recommended_list)
    zone_counts = {z["name"]: 0 for z in GCC_ZONES}
    available_after = 0
    for st in data["fleet"]:
        is_avail = st["available"] and st["station_id"] not in dispatched
        if is_avail:
            available_after += 1
            zone = st.get("gcc_zone")
            if zone in zone_counts:
                zone_counts[zone] += 1

    zones_covered = sum(1 for z, c in zone_counts.items() if c > 0)
    zone_ratio = zones_covered / max(len(zone_counts), 1)
    unit_ratio = available_after / max(total_stations, 1)
    coverage_score = (0.60 * zone_ratio) + (0.40 * unit_ratio)
    at_risk_zones = [z for z, c in zone_counts.items() if c == 0]

    coverage_detail = {
        "available_stations": available_after,
        "total_stations": total_stations,
        "zones_covered": zones_covered,
        "total_zones": len(zone_counts),
        "zone_coverage_pct": round(zone_ratio * 100, 1),
        "unit_ratio_pct": round(unit_ratio * 100, 1),
        "combined_pct": round(coverage_score * 100, 1),
        "at_risk_zones": at_risk_zones,
    }

    rec_station_name = station_meta.get(recommended_list[0], {}).get("name") if recommended_list else None
    log_id = _log_dispatch(
        data,
        {
            "recommended_appliances": recommended_list,
            "total_seconds": total,
            "call_seconds": call_s,
            "turnout_seconds": turnout_s,
            "travel_seconds": travel_s,
            "milp_score": rec.milp_score,
            "rl_score": rec.rl_score,
            "coverage_detail": coverage_detail,
            "station_name": rec_station_name,
        },
    )

    return jsonify({
        "recommended":    recommended_list,
        "total_seconds":  total,
        "call_seconds":   call_s,
        "turnout_seconds":turnout_s,
        "travel_seconds": travel_s,
        "ci_low":         rec.confidence_interval[0],
        "ci_high":        rec.confidence_interval[1],
        "coverage_score": coverage_score,
        "coverage_detail": coverage_detail,
        "milp_score":     rec.milp_score,
        "rl_score":       rec.rl_score,
        "explanation":    rec.explanation,
        "top_options":    top_options,
        "qualification_required": desired_qual,
        "log_id":        log_id,
    })


@app.route("/log_outcome", methods=["POST"])
def log_outcome():
    """
    Dispatcher enters actual arrival time after incident.
    Updates the log entry with real data and computes error.
    """
    data = request.json or {}
    log_id = data.get("log_id")
    if not log_id:
        return jsonify({"success": False, "error": "Missing log_id"})

    actual_total_minutes = _safe_float(data.get("actual_total_minutes"), None)
    if actual_total_minutes is None:
        return jsonify({"success": False, "error": "Missing actual_total_minutes"})

    actual_call_minutes = _safe_float(data.get("actual_call_minutes"), 0.0)
    actual_travel_minutes = _safe_float(data.get("actual_travel_minutes"), 0.0)

    logs = _load_outcomes()
    updated = None
    for entry in logs:
        if entry.get("log_id") == log_id:
            actual_s = actual_total_minutes * 60
            predicted_s = entry.get("predicted_total_seconds") or 0
            entry["actual_total_seconds"] = actual_s
            entry["actual_call_seconds"] = actual_call_minutes * 60
            entry["actual_travel_seconds"] = actual_travel_minutes * 60
            entry["prediction_error_seconds"] = round(actual_s - predicted_s, 1)
            entry["within_8min_target"] = actual_s <= 480
            entry["outcome_logged"] = True
            updated = entry
            break

    if not updated:
        return jsonify({"success": False, "error": "Log ID not found"})

    _write_outcomes(logs)
    return jsonify({
        "success": True,
        "log_id": log_id,
        "error_seconds": updated.get("prediction_error_seconds"),
    })


@app.route("/get_outcomes", methods=["GET"])
def get_outcomes():
    """Return all logged outcomes for dashboard display."""
    logs = _load_outcomes()
    completed = [l for l in logs if l.get("outcome_logged")]
    errors = [abs(l.get("prediction_error_seconds", 0))
              for l in completed if l.get("prediction_error_seconds") is not None]
    within8 = [l for l in completed if l.get("within_8min_target")]

    stats = {
        "total_dispatches": len(logs),
        "outcomes_logged": len(completed),
        "mean_abs_error_seconds": round(sum(errors) / len(errors), 1) if errors else None,
        "mean_abs_error_minutes": round(sum(errors) / len(errors) / 60, 2) if errors else None,
        "within_8min_pct": round(len(within8) / len(completed) * 100, 1) if completed else None,
        "model_accuracy_pct": None,
    }

    if errors:
        within_2min = sum(1 for e in errors if e <= 120)
        stats["model_accuracy_pct"] = round(within_2min / len(errors) * 100, 1)

    return jsonify({"logs": logs, "stats": stats})


if __name__ == "__main__":
    print("\n" + "="*55)
    print("  Tamil Nadu Fire Dispatch - Web Interface")
    print("  Open: http://localhost:5000")
    print("="*55 + "\n")
    app.run(debug=False, port=5000)
