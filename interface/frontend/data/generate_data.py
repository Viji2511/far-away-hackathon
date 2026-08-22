"""
generate_data.py
-----------------
Generates synthetic CAD records for Tamil Nadu Fire & Rescue Services.
Run:  python3 generate_data.py
Output: cad_records.csv  and  stations.csv  in the same folder.
"""

import numpy as np
import pandas as pd
import random
import os
from datetime import datetime, timedelta

# ── Reproducibility ────────────────────────────────────────────────────────────
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)

# ── Tamil Nadu districts ───────────────────────────────────────────────────────
DISTRICTS = {
    "Chennai":      {"urban": True,  "industrial": False, "stations": 40, "rate": 5.0},
    "Coimbatore":   {"urban": True,  "industrial": False, "stations": 18, "rate": 2.5},
    "Madurai":      {"urban": True,  "industrial": False, "stations": 15, "rate": 2.0},
    "Manali":       {"urban": False, "industrial": True,  "stations": 8,  "rate": 3.0},
    "Cuddalore":    {"urban": False, "industrial": True,  "stations": 10, "rate": 2.8},
    "Trichy":       {"urban": True,  "industrial": False, "stations": 12, "rate": 1.8},
    "Salem":        {"urban": False, "industrial": False, "stations": 10, "rate": 1.5},
    "Tirunelveli":  {"urban": False, "industrial": False, "stations": 8,  "rate": 1.2},
    "Nagapattinam": {"urban": False, "industrial": False, "stations": 6,  "rate": 1.0},
    "Dharmapuri":   {"urban": False, "industrial": False, "stations": 5,  "rate": 0.8},
}

INCIDENT_TYPES = {
    "Structure Fire":   {"severity": 3, "appliances": 2, "call_mean": 90},
    "Vehicle Fire":     {"severity": 2, "appliances": 1, "call_mean": 60},
    "Industrial Fire":  {"severity": 4, "appliances": 3, "call_mean": 120},
    "Forest Fire":      {"severity": 3, "appliances": 2, "call_mean": 100},
    "Rescue Operation": {"severity": 3, "appliances": 2, "call_mean": 80},
    "Hazmat Incident":  {"severity": 4, "appliances": 3, "call_mean": 150},
    "False Alarm":      {"severity": 1, "appliances": 1, "call_mean": 45},
    "Medical Assist":   {"severity": 2, "appliances": 1, "call_mean": 55},
}

WEATHER_CONDITIONS  = ["Clear", "Light Rain", "Heavy Rain", "Fog", "Cyclone", "Extreme Heat"]
WEATHER_FACTORS     = {"Clear": 1.0, "Light Rain": 1.15, "Heavy Rain": 1.45,
                        "Fog": 1.30, "Cyclone": 2.00,  "Extreme Heat": 1.05}

# ── Hour distribution (realistic TN incident pattern) ─────────────────────────
HOUR_WEIGHTS = [0.5, 0.4, 0.3, 0.3, 0.3, 0.4,
                0.7, 1.0, 1.2, 1.1, 1.0, 1.0,
                1.1, 1.0, 1.0, 1.0, 1.1, 1.3,
                1.2, 1.0, 0.9, 0.8, 0.7, 0.6]
_total = sum(HOUR_WEIGHTS)
HOUR_PROBS = [w / _total for w in HOUR_WEIGHTS]


def traffic_factor(hour: int) -> float:
    """Traffic speed multiplier for given hour (Chennai-style peaks)."""
    if 7 <= hour <= 10 or 17 <= hour <= 20:
        return float(np.random.uniform(1.4, 1.8))
    elif 11 <= hour <= 16:
        return float(np.random.uniform(1.1, 1.3))
    elif hour >= 21 or hour <= 5:
        return float(np.random.uniform(0.7, 0.9))
    else:
        return float(np.random.uniform(1.0, 1.2))


def generate_cad_records(n: int = 5000) -> pd.DataFrame:
    """
    Generate n synthetic CAD incident records.
    Returns a pandas DataFrame.
    """
    district_names = list(DISTRICTS.keys())
    district_rates = [DISTRICTS[d]["rate"] for d in district_names]
    inc_type_names = list(INCIDENT_TYPES.keys())

    start_date = datetime(2021, 1, 1)
    records = []

    for i in range(n):
        # ── District ──────────────────────────────────────────────────────────
        district = random.choices(district_names, weights=district_rates)[0]
        info     = DISTRICTS[district]

        # ── Timestamp ─────────────────────────────────────────────────────────
        days   = random.randint(0, 3 * 365)
        hour   = int(np.random.choice(range(24), p=HOUR_PROBS))
        minute = random.randint(0, 59)
        dt     = start_date + timedelta(days=days, hours=hour, minutes=minute)

        # ── Incident type ──────────────────────────────────────────────────────
        if info["industrial"]:
            w = [1, 1, 4, 1, 2, 3, 1, 1]
        elif not info["urban"]:
            w = [2, 1, 1, 3, 2, 1, 1, 1]
        else:
            w = [3, 2, 1, 1, 2, 1, 2, 2]
        inc_type = random.choices(inc_type_names, weights=w)[0]
        inc_info = INCIDENT_TYPES[inc_type]

        # ── Weather ────────────────────────────────────────────────────────────
        month = dt.month
        if 6 <= month <= 11:   # monsoon
            weather = random.choices(WEATHER_CONDITIONS,
                                     weights=[4, 3, 2, 1, 0.2, 0.5])[0]
        else:
            weather = random.choices(WEATHER_CONDITIONS,
                                     weights=[6, 1, 0.5, 0.5, 0.1, 1])[0]
        w_factor = WEATHER_FACTORS[weather]

        # ── Station workload ───────────────────────────────────────────────────
        workload = int(np.random.randint(0, 5))

        # ── Call handling time (seconds) ───────────────────────────────────────
        base_call = inc_info["call_mean"]
        call_t    = float(max(20.0, np.random.normal(base_call, base_call * 0.2)))

        # ── Turnout time (seconds) ─────────────────────────────────────────────
        night_mult = 0.85 if (hour >= 20 or hour <= 6) else 1.0
        turnout_t  = float(max(30.0, np.random.normal(
            180.0 * night_mult + workload * 15.0, 40.0
        )))

        # ── Travel time (seconds) ──────────────────────────────────────────────
        if info["urban"]:
            dist_km = float(np.random.exponential(3.5))
        else:
            dist_km = float(np.random.exponential(8.0))

        tod = traffic_factor(hour)
        eff_speed = 45.0 / (tod * w_factor)          # km/h
        travel_t  = float((dist_km / eff_speed) * 3600.0)

        # ── Total ──────────────────────────────────────────────────────────────
        total_t = call_t + turnout_t + travel_t

        records.append({
            "incident_id":         f"INC{i:05d}",
            "district":            district,
            "incident_type":       inc_type,
            "severity":            int(inc_info["severity"]),
            "appliances_needed":   int(inc_info["appliances"]),
            "incident_hour":       hour,
            "incident_dayofweek":  int(dt.weekday()),
            "incident_month":      int(dt.month),
            "is_weekend":          int(dt.weekday() >= 5),
            "is_peak_hour":        int(7 <= hour <= 10 or 17 <= hour <= 20),
            "is_night":            int(hour >= 22 or hour <= 5),
            "weather":             weather,
            "is_urban":            int(info["urban"]),
            "is_industrial":       int(info["industrial"]),
            "station_workload":    workload,
            "distance_km":         round(dist_km, 2),
            "tod_factor":          round(tod, 3),
            "weather_factor":      round(w_factor, 3),
            "call_handling_time":  round(call_t, 1),
            "turnout_time":        round(turnout_t, 1),
            "travel_time":         round(travel_t, 1),
            "total_response_time": round(total_t, 1),
        })

    return pd.DataFrame(records)


def generate_stations(n: int = 30) -> pd.DataFrame:
    """Generate n fire station records across Tamil Nadu districts."""
    district_names = list(DISTRICTS.keys())
    records = []
    sid = 0
    per_district = max(1, n // len(district_names))

    for district, info in DISTRICTS.items():
        count = min(info["stations"], per_district)
        for _ in range(count):
            records.append({
                "station_id":    f"STN{sid:03d}",
                "district":      district,
                "is_urban":      int(info["urban"]),
                "is_industrial": int(info["industrial"]),
                "latitude":      round(float(np.random.uniform(8.0, 13.5)), 4),
                "longitude":     round(float(np.random.uniform(76.9, 80.3)), 4),
                "n_appliances":  random.randint(2, 6),
                "workload":      random.randint(0, 3),
            })
            sid += 1

    return pd.DataFrame(records)


# ── Main ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Save in same folder as this script
    out_dir = os.path.dirname(os.path.abspath(__file__))

    print("=" * 50)
    print("  Tamil Nadu Fire Service — Data Generator")
    print("=" * 50)

    print("\n[1/2] Generating 5,000 CAD records...")
    df_cad = generate_cad_records(5000)
    cad_path = os.path.join(out_dir, "cad_records.csv")
    df_cad.to_csv(cad_path, index=False)
    print(f"      Saved → {cad_path}")
    print(f"      Shape : {df_cad.shape[0]} rows × {df_cad.shape[1]} columns")

    print("\n[2/2] Generating 30 fire stations...")
    df_st = generate_stations(30)
    st_path = os.path.join(out_dir, "stations.csv")
    df_st.to_csv(st_path, index=False)
    print(f"      Saved → {st_path}")
    print(f"      Shape : {df_st.shape[0]} rows × {df_st.shape[1]} columns")

    print("\n── Sample CAD records (first 3) ────────────────")
    print(df_cad[["incident_id","district","incident_type",
                   "severity","total_response_time"]].head(3).to_string(index=False))

    print("\n── Response time summary (minutes) ─────────────")
    rt = df_cad["total_response_time"] / 60
    print(f"  Mean   : {rt.mean():.1f} min")
    print(f"  Median : {rt.median():.1f} min")
    print(f"  P90    : {rt.quantile(0.90):.1f} min")
    print(f"  Min    : {rt.min():.1f} min")
    print(f"  Max    : {rt.max():.1f} min")

    print("\n── Incident count by district ───────────────────")
    print(df_cad["district"].value_counts().to_string())

    print("\nDone.\n")