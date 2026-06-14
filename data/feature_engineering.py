"""
data/feature_engineering.py
---------------------------
Data Processing & Feature Engineering layer.
"""

from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass
class FeatureConfig:
    encode_location: bool = True
    map_traffic: bool = True
    map_weather: bool = True
    add_station_workload: bool = True


def build_features(
    cad_df: pd.DataFrame,
    stations_df: Optional[pd.DataFrame] = None,
    traffic_df: Optional[pd.DataFrame] = None,
    weather_df: Optional[pd.DataFrame] = None,
    road_df: Optional[pd.DataFrame] = None,
    config: FeatureConfig | None = None,
) -> pd.DataFrame:
    """
    Transform raw CAD data into model-ready features.
    Adds: incident location encoding, traffic/weather mapping, station workload metrics.
    """
    config = config or FeatureConfig()
    df = cad_df.copy()

    if config.encode_location and "incident_location_enc" not in df and "district" in df:
        df["incident_location_enc"] = df["district"].astype("category").cat.codes

    if config.map_traffic and "tod_factor" not in df and traffic_df is not None:
        if "incident_hour" in df and "hour" in traffic_df and "traffic_factor" in traffic_df:
            traffic_map = traffic_df.set_index("hour")["traffic_factor"].to_dict()
            df["tod_factor"] = df["incident_hour"].map(traffic_map).fillna(1.0)

    if config.map_weather and "weather_factor" not in df and weather_df is not None:
        if "weather" in df and "weather_factor" in weather_df:
            weather_map = weather_df.set_index("weather")["weather_factor"].to_dict()
            df["weather_factor"] = df["weather"].map(weather_map).fillna(1.0)

    if config.add_station_workload and "station_workload" not in df:
        if stations_df is not None and "district" in stations_df and "workload" in stations_df:
            workload_map = stations_df.groupby("district")["workload"].mean().to_dict()
            df["station_workload"] = df["district"].map(workload_map).fillna(
                stations_df["workload"].mean()
            )
        else:
            df["station_workload"] = 0

    # Optional road network context for downstream models
    if road_df is not None and "avg_speed_kmh" in road_df and "district" in df:
        road_map = road_df.set_index("district")["avg_speed_kmh"].to_dict()
        if "road_speed_kmh" not in df:
            df["road_speed_kmh"] = df["district"].map(road_map).fillna(45.0)

    # Calculate travel time using OSMnx if coordinates are present
    if "origin_lat" in df and "origin_lon" in df and "dest_lat" in df and "dest_lon" in df:
        from data.road_network import get_travel_time
        df["travel_time_osmnx"] = df.apply(
            lambda r: get_travel_time(
                r["origin_lat"], r["origin_lon"], r["dest_lat"], r["dest_lon"],
                r.get("tod_factor", 1.0) * r.get("weather_factor", 1.0)
            ),
            axis=1
        )

    return df
