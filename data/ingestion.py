"""
data/ingestion.py
-----------------
Data Ingestion Layer for CAD, traffic, weather, and road network data.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict

import pandas as pd

from .generate_data import (
    DISTRICTS,
    WEATHER_FACTORS,
    generate_cad_records,
    generate_stations,
)

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class IngestionConfig:
    cad_records_path: Path = DATA_DIR / "cad_records.csv"
    stations_path: Path = DATA_DIR / "stations.csv"
    traffic_path: Path = DATA_DIR / "traffic_data.csv"
    weather_path: Path = DATA_DIR / "weather_data.csv"
    road_network_path: Path = DATA_DIR / "road_network.csv"
    cad_records_n: int = 5000
    stations_n: int = 30


def _default_traffic_profile() -> pd.DataFrame:
    rows = []
    for hour in range(24):
        if 7 <= hour <= 10 or 17 <= hour <= 20:
            factor = 1.6
        elif 11 <= hour <= 16:
            factor = 1.2
        elif hour >= 22 or hour <= 5:
            factor = 0.8
        else:
            factor = 1.0
        rows.append({"hour": hour, "traffic_factor": factor})
    return pd.DataFrame(rows)


def _default_weather_profile() -> pd.DataFrame:
    rows = []
    for weather, factor in WEATHER_FACTORS.items():
        rows.append({"weather": weather, "weather_factor": factor})
    return pd.DataFrame(rows)


def _default_road_network() -> pd.DataFrame:
    rows = []
    for district, info in DISTRICTS.items():
        if info["is_urban"]:
            avg_speed = 38.0
            road_density = 1.4
        else:
            avg_speed = 50.0
            road_density = 0.8
        if info["is_industrial"]:
            avg_speed -= 4.0
            road_density += 0.2
        rows.append({
            "district": district,
            "avg_speed_kmh": avg_speed,
            "road_density_km": road_density,
            "is_urban": int(info["is_urban"]),
            "is_industrial": int(info["is_industrial"]),
        })
    return pd.DataFrame(rows)


def load_cad_records(config: IngestionConfig) -> pd.DataFrame:
    if config.cad_records_path.exists():
        return pd.read_csv(config.cad_records_path)
    df = generate_cad_records(config.cad_records_n)
    df.to_csv(config.cad_records_path, index=False)
    return df


def load_stations(config: IngestionConfig) -> pd.DataFrame:
    if config.stations_path.exists():
        return pd.read_csv(config.stations_path)
    df = generate_stations(config.stations_n)
    df.to_csv(config.stations_path, index=False)
    return df


def load_traffic_data(config: IngestionConfig) -> pd.DataFrame:
    if config.traffic_path.exists():
        return pd.read_csv(config.traffic_path)
    df = _default_traffic_profile()
    df.to_csv(config.traffic_path, index=False)
    return df


def load_weather_data(config: IngestionConfig) -> pd.DataFrame:
    if config.weather_path.exists():
        return pd.read_csv(config.weather_path)
    df = _default_weather_profile()
    df.to_csv(config.weather_path, index=False)
    return df


def load_road_network(config: IngestionConfig) -> pd.DataFrame:
    if config.road_network_path.exists():
        return pd.read_csv(config.road_network_path)
    df = _default_road_network()
    df.to_csv(config.road_network_path, index=False)
    return df


def ingest_all(config: IngestionConfig | None = None) -> Dict[str, pd.DataFrame]:
    config = config or IngestionConfig()
    return {
        "cad_records": load_cad_records(config),
        "stations": load_stations(config),
        "traffic": load_traffic_data(config),
        "weather": load_weather_data(config),
        "road_network": load_road_network(config),
    }
