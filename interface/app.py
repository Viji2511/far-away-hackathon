"""
interface/app.py
-----------------
Tamil Nadu Fire Dispatch - FastAPI Backend
Supports REST endpoints and WebSockets for real-time simulation visualization.
"""

import os
import sys
import json
import random
import time
import math
import asyncio
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Tuple, Optional
from pydantic import BaseModel

from fastapi import FastAPI, Request, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from optimization.dispatch_optimizer import (
    Appliance, Incident, MILPDispatcher,
    QLearningAgent, DispatchOptimizer, GCC_ZONES,
)
from models.response_time_predictor import ResponseTimePredictor

app = FastAPI(title="Tamil Nadu Fire Dispatch API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent.parent if "__file__" in locals() else Path(".")
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)
OVERRIDES_PATH = LOGS_DIR / "overrides.jsonl"
HANDOFFS_PATH = LOGS_DIR / "handoffs.jsonl"
ai_dispatch_log = []

# -- Lazy-loaded singletons (initialised on first request, not at startup) ------
# This keeps cold-start RAM under 512 MB so the app runs on free-tier hosts.
_predictor = None
_optimizer  = None

def get_predictor():
    global _predictor
    if _predictor is None:
        p = ResponseTimePredictor()
        try:
            p._load()
            print("[app] ML ResponseTimePredictor loaded.")
        except Exception as e:
            print(f"[app] Warning: could not load predictor pkl ({e}). Using untrained predictor.")
        _predictor = p
    return _predictor

def get_optimizer():
    global _optimizer
    if _optimizer is None:
        p = get_predictor()
        try:
            rl_agent = QLearningAgent.load()
            print("[app] RL agent loaded from disk.")
        except Exception:
            print("[app] RL pkl not found — using lightweight fallback (50 episodes).")
            from optimization.dispatch_optimizer import FireDispatchEnv
            env = FireDispatchEnv(20)
            rl_agent = QLearningAgent(env)
            rl_agent.train(n_episodes=50)   # 50 instead of 500 — fast & low RAM
        milp = MILPDispatcher(predictor=p)
        _optimizer = DispatchOptimizer(milp, rl_agent)
    return _optimizer

# OSMnx road graph is NOT pre-loaded — it is fetched lazily inside road_network.py
# when the first routing request arrives. This saves ~400 MB at startup.

# -- State management -----------------------------------------------------------
STATIONS_INFO = [
    {"station_id": "ESPLANADE", "gcc_zone": "ROYAPURAM", "lat": 13.0900, "lon": 80.2867, "name": "Esplanade Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["rescue", "water", "foam"]},
    {"station_id": "KORUKKUPET", "gcc_zone": "TONDIARPET", "lat": 13.1010, "lon": 80.2870, "name": "Korukkupet Fire Station", "type": "Fire Station", "phone": "044-25544662", "crew_qualifications": ["water", "foam"]},
    {"station_id": "ROYAPURAM", "gcc_zone": "ROYAPURAM", "lat": 13.1087, "lon": 80.2946, "name": "Royapuram Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "rescue"]},
    {"station_id": "SEMBIUM", "gcc_zone": "THIRU-VI-KA NAGAR", "lat": 13.1000, "lon": 80.2500, "name": "Sembium Fire Station", "type": "Fire Station", "phone": "044-25370101", "crew_qualifications": ["water", "foam"]},
    {"station_id": "TONDIARPET", "gcc_zone": "TONDIARPET", "lat": 13.1167, "lon": 80.2833, "name": "Tondiarpet Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "foam", "rescue"]},
    {"station_id": "VOCNAGAR", "gcc_zone": "ROYAPURAM", "lat": 13.0950, "lon": 80.2750, "name": "V.O.C Nagar Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "rescue"]},
    {"station_id": "VYASARPADI", "gcc_zone": "THIRU-VI-KA NAGAR", "lat": 13.1000, "lon": 80.2500, "name": "Vyasarpadi Fire Station", "type": "Fire Station", "phone": "044-25520101", "crew_qualifications": ["water", "rescue"]},
    {"station_id": "WASHERMANPET", "gcc_zone": "TONDIARPET", "lat": 13.1100, "lon": 80.2900, "name": "Washermanpet Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "foam"]},
    {"station_id": "KILPAUK", "gcc_zone": "ANNA NAGAR", "lat": 13.0833, "lon": 80.2333, "name": "Kilpauk Fire Station", "type": "Fire Station", "phone": "044-26428544", "crew_qualifications": ["water", "foam", "aerial"]},
    {"station_id": "VEPERY", "gcc_zone": "THIRU-VI-KA NAGAR", "lat": 13.0862, "lon": 80.2629, "name": "Vepery Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "foam", "rescue"]},
    {"station_id": "KOYAMBEDU", "gcc_zone": "KODAMBAKKAM", "lat": 13.0696, "lon": 80.1952, "name": "Koyambedu Fire Station", "type": "Fire Station", "phone": "044-24792610", "crew_qualifications": ["water", "foam", "hazmat"]},
    {"station_id": "ASHOKNAGAR", "gcc_zone": "KODAMBAKKAM", "lat": 13.0333, "lon": 80.2167, "name": "Ashok Nagar Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "rescue"]},
    {"station_id": "TNAGAR", "gcc_zone": "TEYNAMPET", "lat": 13.0418, "lon": 80.2341, "name": "T Nagar Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "foam", "rescue"]},
    {"station_id": "TEYNAMPET", "gcc_zone": "TEYNAMPET", "lat": 13.0400, "lon": 80.2467, "name": "Teynampet Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "foam"]},
    {"station_id": "MYLAPORE", "gcc_zone": "ADYAR", "lat": 13.0432, "lon": 80.2776, "name": "Mylapore Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "rescue", "hazmat"]},
    {"station_id": "SAIDAPET", "gcc_zone": "ALANDUR", "lat": 13.0200, "lon": 80.2283, "name": "Saidapet Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "foam"]},
    {"station_id": "RAJBHAVAN", "gcc_zone": "TEYNAMPET", "lat": 13.0500, "lon": 80.2350, "name": "Raj Bhavan Fire Station", "type": "Fire Station", "phone": "044-22354835", "crew_qualifications": ["water", "foam", "aerial"]},
    {"station_id": "GUINDY", "gcc_zone": "ALANDUR", "lat": 13.0067, "lon": 80.2206, "name": "Guindy Fire Station", "type": "Fire Station", "phone": "101", "crew_qualifications": ["water", "foam", "hazmat"]},
    {"station_id": "THIRUVANMIYUR", "gcc_zone": "ADYAR", "lat": 12.9833, "lon": 80.2667, "name": "Thiruvanmiyur Fire Station", "type": "Fire Station", "phone": "044-24401213", "crew_qualifications": ["water", "rescue"]},
    {"station_id": "TAMBARAM", "gcc_zone": "SHOLINGANALLUR", "lat": 12.9236, "lon": 80.1156, "name": "Tambaram Fire Station", "type": "Fire Station", "phone": "044-22382204", "crew_qualifications": ["water", "foam", "rescue"]},
]

def make_fleet_list():
    random.seed(42)
    fleet = []
    appliance_types = ["Water Tender", "Foam Tender", "Rescue Van", "Aerial Platform", "Hazmat Unit"]
    for i in range(20):
        st = STATIONS_INFO[i % len(STATIONS_INFO)]
        fleet.append(Appliance(
            appliance_id=f"APP{i:02d}",
            station_id=st["station_id"],
            district=st["gcc_zone"],
            appliance_type=appliance_types[i % len(appliance_types)],
            is_urban=True,
            available=True,
            eta_return=0.0,
            latitude=st["lat"],
            longitude=st["lon"]
        ))
    return fleet

FLEET = make_fleet_list()
ACTIVE_INCIDENTS = []

# -- Helper functions -----------------------------------------------------------

def haversine_distance_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlon / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))

def make_square_polygon(lat, lon, size=0.012):
    return [[
        [lon - size, lat - size],
        [lon + size, lat - size],
        [lon + size, lat + size],
        [lon - size, lat + size],
        [lon - size, lat - size]
    ]]

# -- API Models -----------------------------------------------------------------

class IncidentRequest(BaseModel):
    lat: float
    lon: float
    incident_type: str
    severity: int
    appliances_needed: Optional[int] = None

class OverrideRequest(BaseModel):
    unit_id: str
    incident_id: str
    approved_by: str
    trigger_type: Optional[str] = None

class HandoffNoteRequest(BaseModel):
    incident_id: str
    prepared_by: str
    handoff_to: Optional[str] = None
    unresolved_follow_up: Optional[str] = None
    due_by: Optional[str] = None
    incident_snapshot: Optional[Dict] = None

# -- Routes ---------------------------------------------------------------------

@app.post("/incident")
def create_incident(req: IncidentRequest):
    # Determine appliances needed if not provided
    n_needed = req.appliances_needed
    if n_needed is None:
        type_map = {
            "Structure Fire": 2,
            "Vehicle Fire": 1,
            "Industrial Fire": 3,
            "Forest Fire": 2,
            "Rescue Operation": 2,
            "Hazmat Incident": 3,
            "False Alarm": 1,
            "Medical Assist": 1
        }
        n_needed = type_map.get(req.incident_type, 1)

    required_types_map = {
        "Structure Fire": ["Water Tender", "Rescue Van"],
        "Vehicle Fire": ["Water Tender"],
        "Industrial Fire": ["Water Tender", "Foam Tender"],
        "Forest Fire": ["Water Tender"],
        "Rescue Operation": ["Rescue Van"],
        "Hazmat Incident": ["Hazmat Unit"],
        "False Alarm": ["Water Tender"],
        "Medical Assist": ["Rescue Van"]
    }
    req_types = required_types_map.get(req.incident_type, ["Water Tender"])

    # Create Incident object
    inc_id = f"INC{len(ACTIVE_INCIDENTS) + 1:04d}"
    incident = Incident(
        incident_id=inc_id,
        district="Chennai",
        incident_type=req.incident_type,
        severity=req.severity,
        appliances_needed=n_needed,
        required_types=req_types,
        latitude=req.lat,
        longitude=req.lon,
        is_urban=True,
        is_industrial=int("industrial" in req.incident_type.lower() or "hazmat" in req.incident_type.lower()),
        incident_hour=datetime.now().hour,
        weather_factor=1.0,
        tod_factor=1.0,
    )

    # Run dispatch recommendation
    rec = get_optimizer().recommend(incident, FLEET)

    # Calculate Conformal Intervals for the selected best appliance
    y_pred, y_pred_lower, y_pred_upper = 300.0, 180.0, 480.0 # defaults
    if rec.recommended_appliances:
        best_unit_id = rec.recommended_appliances[0]
        app = next((a for a in FLEET if a.appliance_id == best_unit_id), None)
        if app:
            dist_km = haversine_distance_km(app.latitude, app.longitude, req.lat, req.lon)
            sample = {
                "incident_type": req.incident_type,
                "incident_type_enc": 0,
                "severity": req.severity,
                "appliances_needed": n_needed,
                "incident_hour": incident.incident_hour,
                "incident_dayofweek": datetime.now().weekday(),
                "incident_month": datetime.now().month,
                "is_weekend": int(datetime.now().weekday() >= 5),
                "is_peak_hour": int(7 <= incident.incident_hour <= 10 or 17 <= incident.incident_hour <= 20),
                "is_night": int(incident.incident_hour >= 22 or incident.incident_hour <= 5),
                "station_workload": 2,
                "is_urban": 1,
                "is_industrial": incident.is_industrial,
                "distance_km": dist_km,
                "tod_factor": 1.0,
                "weather_factor": 1.0,
            }
            try:
                pred_result = get_predictor().predict_single(sample)
                y_pred = pred_result["y_pred"]
                y_pred_lower = pred_result["y_pred_lower"]
                y_pred_upper = pred_result["y_pred_upper"]
            except Exception as e:
                print(f"[app] Predictor model prediction failed: {e}")

    # Set active incident details
    inc_details = {
        "incident_id": inc_id,
        "lat": req.lat,
        "lon": req.lon,
        "type": req.incident_type,
        "severity": req.severity,
        "status": "pending",
        "recommended_units": rec.recommended_appliances,
        "predicted_rt": round(y_pred / 60, 1),
        "ci_lower": round(y_pred_lower / 60, 1),
        "ci_upper": round(y_pred_upper / 60, 1),
        "should_escalate": rec.should_escalate,
        "escalation_trigger": rec.escalation_trigger,
        "escalation_reason": rec.escalation_reason
    }
    ACTIVE_INCIDENTS.append(inc_details)

    # Dispatched units become committed
    if not rec.should_escalate:
        for unit_id in rec.recommended_appliances:
            for u in FLEET:
                if u.appliance_id == unit_id:
                    u.available = False
                    u.eta_return = y_pred + 1200 # Scene duration 20 mins

    return inc_details

@app.get("/units")
def get_units():
    return [
        {
            "unit_id": u.appliance_id,
            "station_id": u.station_id,
            "appliance_type": u.appliance_type,
            "available": u.available,
            "eta_return": round(u.eta_return / 60, 1) if u.eta_return > 0 else 0,
            "lat": u.latitude,
            "lon": u.longitude
        }
        for u in FLEET
    ]

@app.get("/audit/log")
def get_audit_log():
    human_overrides = []
    if OVERRIDES_PATH.exists():
        with open(OVERRIDES_PATH, "r") as f:
            human_overrides = [json.loads(line) for line in f if line.strip()]

    return {
        "ai_decisions": ai_dispatch_log,
        "human_overrides": human_overrides,
        "total": len(ai_dispatch_log) + len(human_overrides)
    }

@app.get("/coverage")
def get_coverage():
    features = []
    zones = [z["name"] for z in GCC_ZONES]
    for zone in GCC_ZONES:
        # Check active incidents in zone
        active_cnt = sum(1 for inc in ACTIVE_INCIDENTS if inc.get("status") != "resolved" and get_zone_name(inc["lat"], inc["lon"]) == zone["name"])
        
        # Check units in zone
        has_avail_unit = any(u.available and u.district == zone["name"] for u in FLEET)
        
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": make_square_polygon(zone["centroid"][0], zone["centroid"][1])
            },
            "properties": {
                "zone_name": zone["name"],
                "coverage": 1.0 if has_avail_unit else 0.0,
                "active_incidents": active_cnt
            }
        })
    return {"type": "FeatureCollection", "features": features}

def get_zone_name(lat, lon):
    best_zone = "ROYAPURAM"
    best_dist = math.inf
    for zone in GCC_ZONES:
        d = (zone["centroid"][0] - lat) ** 2 + (zone["centroid"][1] - lon) ** 2
        if d < best_dist:
            best_dist = d
            best_zone = zone["name"]
    return best_zone

@app.post("/override")
def override_dispatch(req: OverrideRequest):
    # Log the override
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "incident_id": req.incident_id,
        "agent_recommendation": "AUTO_DISPATCH",
        "dispatcher_decision": req.unit_id,
        "approved_by": req.approved_by,
        "trigger_type": req.trigger_type or "MANUAL_OVERRIDE"
    }

    try:
        with open(OVERRIDES_PATH, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to log override: {e}")

    # Commit the chosen unit and free previous recommended units
    # Find active incident
    inc = next((i for i in ACTIVE_INCIDENTS if i["incident_id"] == req.incident_id), None)
    if inc:
        # Free recommendation units
        for u_id in inc["recommended_units"]:
            for u in FLEET:
                if u.appliance_id == u_id:
                    u.available = True
                    u.eta_return = 0.0

        # Commit overridden unit
        for u in FLEET:
            if u.appliance_id == req.unit_id:
                u.available = False
                u.eta_return = 1800.0 # 30 min duration
        inc["recommended_units"] = [req.unit_id]
        inc["status"] = "dispatched"

    return {"success": True, "message": "Override logged successfully."}


@app.post("/handoff-note")
def create_handoff_note(req: HandoffNoteRequest):
    """Create an auditable closure note without silently dropping unresolved work."""
    incident = next((i for i in ACTIVE_INCIDENTS if i["incident_id"] == req.incident_id), None)
    incident = incident or req.incident_snapshot or {"incident_id": req.incident_id}

    recipient = (req.handoff_to or "").strip()
    follow_up = (req.unresolved_follow_up or "").strip()
    due_by = (req.due_by or "").strip()
    prepared_by = req.prepared_by.strip() or "Unidentified dispatcher"
    units = ", ".join(incident.get("recommended_units", [])) or "No unit recorded"
    incident_type = incident.get("type", "Incident details unavailable")
    location = "Unknown location"
    if incident.get("lat") is not None and incident.get("lon") is not None:
        location = f"{incident['lat']:.4f}, {incident['lon']:.4f}"

    exceptions = []
    if follow_up and not recipient:
        exceptions.append("Unresolved follow-up has no accountable recipient.")
    if follow_up and not due_by:
        exceptions.append("Unresolved follow-up has no due time.")
    if not follow_up:
        follow_up = "None recorded; receiving role to confirm final scene clearance."

    handoff_status = "BLOCKED - ACTION REQUIRED" if exceptions else "READY FOR HANDOFF"
    exception_text = "\n".join(f"- {item}" for item in exceptions) or "- None"
    note = f"""CLEAN CLOSURE / HANDOFF NOTE
Incident: {req.incident_id} | {incident_type}
Status: {handoff_status}
Prepared by: {prepared_by} at {datetime.now().strftime('%Y-%m-%d %H:%M')}

CURRENT STATE
- Location: {location}
- Incident status: {incident.get('status', 'unknown')}
- Assigned units: {units}

UNRESOLVED FOLLOW-UP
- Action: {follow_up}
- Owner: {recipient or 'UNASSIGNED'}
- Due by: {due_by or 'NOT SET'}

EXCEPTIONS / ESCALATION
{exception_text}

HANDOFF ACCEPTANCE
Recipient: {recipient or 'UNASSIGNED'}
Acceptance: Pending acknowledgement
"""
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "incident_id": req.incident_id,
        "prepared_by": prepared_by,
        "handoff_to": recipient or None,
        "unresolved_follow_up": follow_up,
        "due_by": due_by or None,
        "status": handoff_status,
        "exceptions": exceptions,
    }
    try:
        with open(HANDOFFS_PATH, "a") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to log handoff note: {e}")

    return {
        "success": True,
        "handoff_status": handoff_status,
        "requires_attention": bool(exceptions),
        "exceptions": exceptions,
        "note": note,
    }


# -- WebSocket Simulation Server ------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("[WS] Client connected.")
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "start_simulation":
                scenario = msg.get("scenario", "normal")
                print(f"[WS] Starting scenario: {scenario}")
                await run_simulation_loop(websocket, scenario)
    except WebSocketDisconnect:
        print("[WS] Client disconnected.")
    except Exception as e:
        print(f"[WS] Connection error: {e}")
        try:
            await websocket.send_text(json.dumps({
                "type": "simulation_error",
                "message": str(e)
            }))
        except Exception:
            pass  # socket may already be dead — ignore send failure

async def run_simulation_loop(websocket: WebSocket, scenario: str):
    # Initialize variables for the simulation
    random.seed(42)
    
    # Setup fleet according to scenario
    sim_fleet = make_fleet_list()
    
    # 40% unavailability for cyclone scenario
    if scenario == "cyclone":
        indices = list(range(len(sim_fleet)))
        random.shuffle(indices)
        for idx in indices[:8]: # 40% of 20 units is 8 units
            sim_fleet[idx].available = False
            sim_fleet[idx].eta_return = 99999.0 # unavailable for the duration
            
    sim_incidents = []
    
    # Add initial incidents for concurrent surge
    if scenario == "surge":
        for i in range(6):
            zone = GCC_ZONES[i % len(GCC_ZONES)]
            sim_incidents.append({
                "incident_id": f"INC_SURGE_{i}",
                "lat": zone["centroid"][0] + random.uniform(-0.005, 0.005),
                "lon": zone["centroid"][1] + random.uniform(-0.005, 0.005),
                "type": random.choice(["Structure Fire", "Rescue Operation", "Industrial Fire"]),
                "severity": random.choice([3, 4]),
                "status": "pending"
            })

    clock = 0.0
    # Run 20 simulation steps
    for step in range(30):
        clock += 300.0 # 5 min increments
        
        # Free units if simulation return time passed
        for u in sim_fleet:
            if not u.available and u.eta_return < 99999.0:
                u.eta_return -= 300.0
                if u.eta_return <= 0:
                    u.available = True
                    u.eta_return = 0.0

        # Generate new random incidents
        # Higher rate for surge
        inc_prob = 0.4 if scenario == "surge" else 0.15
        if random.random() < inc_prob:
            zone_idx = random.randint(0, len(GCC_ZONES)-1)
            # Coastal district for cyclone
            if scenario == "cyclone":
                # Coastal zones centroid: Thiruvottiyur (0), Tondiarpet (3), Royapuram (4), Adyar (12), Perungudi (13), Sholinganallur (14)
                zone_idx = random.choice([0, 3, 4, 12, 13, 14])
            zone = GCC_ZONES[zone_idx]
            sim_incidents.append({
                "incident_id": f"INC_SIM_{step}_{random.randint(10, 99)}",
                "lat": zone["centroid"][0] + random.uniform(-0.008, 0.008),
                "lon": zone["centroid"][1] + random.uniform(-0.008, 0.008),
                "type": random.choice(["Structure Fire", "Hazmat Incident", "Rescue Operation"]),
                "severity": random.choices([1, 2, 3, 4], weights=[2, 3, 3, 1])[0],
                "status": "pending"
            })

        # Step the optimization for pending incidents
        for inc in sim_incidents:
            if inc["status"] == "pending":
                try:
                    # Run optimizer recommendation
                    n_needed = 2 if inc["severity"] >= 3 else 1
                    req_types = ["Hazmat Unit"] if "Hazmat" in inc["type"] else ["Water Tender"]
                    
                    # Degraded road network for cyclone increases travel times
                    weather_factor = 2.0 if scenario == "cyclone" else 1.0
                    tod_factor = 1.8 if scenario == "cyclone" else 1.0
                    
                    sim_inc_obj = Incident(
                        incident_id=inc["incident_id"],
                        district="Chennai",
                        incident_type=inc["type"],
                        severity=inc["severity"],
                        appliances_needed=n_needed,
                        required_types=req_types,
                        latitude=inc["lat"],
                        longitude=inc["lon"],
                        is_urban=True,
                        is_industrial=int("industrial" in inc["type"].lower() or "hazmat" in inc["type"].lower()),
                        incident_hour=18,
                        weather_factor=weather_factor,
                        tod_factor=tod_factor
                    )
                    
                    rec = get_optimizer().recommend(sim_inc_obj, sim_fleet)
                    
                    # Attach travel time estimates and confidence intervals to incident
                    inc["predicted_rt"] = round(rec.predicted_response_time / 60, 1)
                    inc["ci_lower"] = round(rec.confidence_interval[0] / 60, 1)
                    inc["ci_upper"] = round(rec.confidence_interval[1] / 60, 1)
                    
                    # Check for escalation
                    if rec.should_escalate:
                        inc["status"] = "escalated"
                        inc["reason"] = rec.escalation_reason
                        inc["trigger_type"] = rec.escalation_trigger
                        inc["recommended_units"] = rec.recommended_appliances
                        ai_dispatch_log.append({
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "incident_id": inc["incident_id"],
                            "decision_type": "AI_ESCALATION",
                            "dispatcher_decision": f"Escalated — {inc.get('reason', 'Unknown reason')}",
                            "approved_by": "AI System",
                            "trigger_type": inc.get("trigger_type", "UNKNOWN")
                        })
                    elif not rec.recommended_appliances:
                        # No units available to dispatch
                        inc["status"] = "no_unit_available"
                        ai_dispatch_log.append({
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "incident_id": inc["incident_id"],
                            "decision_type": "NO_UNIT",
                            "dispatcher_decision": "No unit available — manual intervention required",
                            "approved_by": "AI System",
                            "trigger_type": "FLEET_EXHAUSTED"
                        })
                        inc["recommended_units"] = []
                    else:
                        # Dispatch
                        inc["status"] = "dispatched"
                        inc["recommended_units"] = rec.recommended_appliances
                        ai_dispatch_log.append({
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                            "incident_id": inc["incident_id"],
                            "decision_type": "AI_DISPATCH",
                            "dispatcher_decision": f"Auto-dispatched to {inc['recommended_units']}",
                            "approved_by": "AI System",
                            "trigger_type": "AUTO"
                        })
                        for unit_id in rec.recommended_appliances:
                            for u in sim_fleet:
                                if u.appliance_id == unit_id:
                                    u.available = False
                                    u.eta_return = rec.predicted_response_time + 3600.0
                                    # Keep marker positions stable until route progress is modeled.

                except Exception as e:
                    print(f"[SIM] Optimizer failed for {inc['incident_id']}: {e}")
                    inc["status"] = "pending"
                    inc["predicted_rt"] = None
                    continue


        # Build GeoJSON coverage map for simulation
        features = []
        for zone in GCC_ZONES:
            has_avail_unit = any(u.available and u.district == zone["name"] for u in sim_fleet)
            active_cnt = sum(1 for inc in sim_incidents if inc["status"] != "resolved" and get_zone_name(inc["lat"], inc["lon"]) == zone["name"])
            
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": make_square_polygon(zone["centroid"][0], zone["centroid"][1])
                },
                "properties": {
                    "zone_name": zone["name"],
                    "coverage": 1.0 if has_avail_unit else 0.0,
                    "active_incidents": active_cnt
                }
            })
        coverage_geojson = {"type": "FeatureCollection", "features": features}

        # Send packet
        payload = {
            "type": "simulation_step",
            "step": step,
            "clock": clock,
            "units": [
                {
                    "unit_id": u.appliance_id,
                    "station_id": u.station_id,
                    "appliance_type": u.appliance_type,
                    "available": u.available,
                    "eta_return": round(u.eta_return / 60, 1) if u.eta_return > 0 else 0,
                    "lat": u.latitude,
                    "lon": u.longitude
                }
                for u in sim_fleet
            ],
            "incidents": sim_incidents,
            "coverage": coverage_geojson
        }
        await websocket.send_json(payload)
        
        # Instead of a flat sleep, wait for potential client override messages for 2.0s
        try:
            data = await asyncio.wait_for(websocket.receive_text(), timeout=2.0)
            msg = json.loads(data)
            if msg.get("type") == "override_dispatch":
                inc_id = msg.get("incident_id")
                unit_id = msg.get("unit_id")
                approved_by = msg.get("approved_by", "V. Raman")
                t_type = msg.get("trigger_type", "MANUAL_OVERRIDE")
                
                # Update incident state in simulation
                for inc in sim_incidents:
                    if inc["incident_id"] == inc_id:
                        inc["status"] = "dispatched"
                        inc["recommended_units"] = [unit_id]
                
                # Commit the chosen vehicle and move it
                for u in sim_fleet:
                    if u.appliance_id == unit_id:
                        u.available = False
                        u.eta_return = 1800.0 # 30 min duration
                        # Move to target incident
                        target_inc = next((i for i in sim_incidents if i["incident_id"] == inc_id), None)
                        if target_inc:
                            u.latitude = target_inc["lat"]
                            u.longitude = target_inc["lon"]

                # Log override to file
                log_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "incident_id": inc_id,
                    "agent_recommendation": "AUTO_DISPATCH",
                    "dispatcher_decision": unit_id,
                    "approved_by": approved_by,
                    "trigger_type": t_type
                }
                try:
                    with open(OVERRIDES_PATH, "a") as f:
                        f.write(json.dumps(log_entry) + "\n")
                except Exception as log_err:
                    print(f"[WS] Failed to log override: {log_err}")

                # Send an immediate updated state packet so the UI closes the modal instantly
                new_features = []
                for zone in GCC_ZONES:
                    has_avail = any(u.available and u.district == zone["name"] for u in sim_fleet)
                    act_cnt = sum(1 for inc in sim_incidents if inc["status"] != "resolved" and get_zone_name(inc["lat"], inc["lon"]) == zone["name"])
                    new_features.append({
                        "type": "Feature",
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": make_square_polygon(zone["centroid"][0], zone["centroid"][1])
                        },
                        "properties": {
                            "zone_name": zone["name"],
                            "coverage": 1.0 if has_avail else 0.0,
                            "active_incidents": act_cnt
                        }
                    })
                new_coverage = {"type": "FeatureCollection", "features": new_features}
                
                payload["incidents"] = sim_incidents
                payload["coverage"] = new_coverage
                payload["units"] = [
                    {
                        "unit_id": u.appliance_id,
                        "station_id": u.station_id,
                        "appliance_type": u.appliance_type,
                        "available": u.available,
                        "eta_return": round(u.eta_return / 60, 1) if u.eta_return > 0 else 0,
                        "lat": u.latitude,
                        "lon": u.longitude
                    }
                    for u in sim_fleet
                ]
                await websocket.send_json(payload)
        except asyncio.TimeoutError:
            # Normal simulation timeout, proceed to next step
            pass
        except Exception as e:
            print(f"[WS] Error reading client message: {e}")

# Serve React Frontend Static Files (from /dist folder)
frontend_dist_path = Path(__file__).resolve().parent / "frontend" / "dist"
if frontend_dist_path.exists():
    app.mount("/", StaticFiles(directory=frontend_dist_path, html=True), name="frontend")
    print(f"[app] Static frontend files mounted from {frontend_dist_path}")

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc: Exception):
        return FileResponse(frontend_dist_path / "index.html")
else:
    print(f"[app] Warning: Frontend build directory not found at {frontend_dist_path}. Run 'npm run build' first.")

# -- Entry point ----------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("interface.app:app", host="0.0.0.0", port=8000, reload=False)
