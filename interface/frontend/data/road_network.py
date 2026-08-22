"""
data/road_network.py
---------------------
OSMnx road network routing for Tamil Nadu/Chennai fire response.
Downloads, caches, and query shortest path travel times.
"""

import os
import pickle
import math
from pathlib import Path
import networkx as nx

# Delay importing osmnx until needed to prevent startup slow-down
ox = None

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_PATH = BASE_DIR / "data" / "tamil_nadu_road_graph.graphml"
MOCK_CACHE_PATH = BASE_DIR / "data" / "road_graph_mock.pkl"

_ROAD_GRAPH = None

def load_osmnx():
    global ox
    if ox is None:
        import osmnx as ox
        # Configure OSMnx
        ox.settings.use_cache = True
        ox.settings.log_console = False
    return ox

def get_road_graph():
    global _ROAD_GRAPH
    if _ROAD_GRAPH is not None:
        return _ROAD_GRAPH

    # Check for pickled graph first for rapid loading
    PKL_PATH = CACHE_PATH.with_suffix(".pkl")
    if PKL_PATH.exists():
        try:
            print(f"[road_network] Loading cached pickled graph from {PKL_PATH}...")
            with open(PKL_PATH, "rb") as f:
                _ROAD_GRAPH = pickle.load(f)
            print("[road_network] Pickled graph loaded successfully.")
            return _ROAD_GRAPH
        except Exception as e:
            print(f"[road_network] Error loading pickled graph: {e}. Falling back to GraphML...")

    load_osmnx()

    # Create directories if they don't exist
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)

    if CACHE_PATH.exists():
        try:
            print(f"[road_network] Loading cached graph from {CACHE_PATH} (this may take a minute for the first time)...")
            _ROAD_GRAPH = ox.load_graphml(CACHE_PATH)
            
            # Save pickled version for rapid loads next time
            try:
                print(f"[road_network] Saving pickled graph to {PKL_PATH} for future fast loads...")
                with open(PKL_PATH, "wb") as f:
                    pickle.dump(_ROAD_GRAPH, f, protocol=pickle.HIGHEST_PROTOCOL)
                print("[road_network] Pickled graph saved successfully.")
            except Exception as pe:
                print(f"[road_network] Warning: Failed to pickle graph: {pe}")
                
            return _ROAD_GRAPH
        except Exception as e:
            print(f"[road_network] Error loading cache: {e}. Re-downloading...")

    # Download graph
    try:
        print("[road_network] Downloading road graph for Chennai, Tamil Nadu, India...")
        # Chennai, Tamil Nadu is downloaded to keep graph size reasonable and ensure quick downloads
        _ROAD_GRAPH = ox.graph_from_place("Chennai, Tamil Nadu, India", network_type="drive")
        
        # Save to cache
        print(f"[road_network] Saving graph to cache at {CACHE_PATH}...")
        ox.save_graphml(_ROAD_GRAPH, CACHE_PATH)
        return _ROAD_GRAPH
    except Exception as e:
        print(f"[road_network] Download failed: {e}. Falling back to generating a realistic synthetic graph...")
        # Create a fallback synthetic networkx graph using Chennai coordinates to prevent failure
        _ROAD_GRAPH = create_fallback_graph()
        return _ROAD_GRAPH

def create_fallback_graph():
    """Create a high-quality simulated NetworkX graph centered in Chennai to guarantee runtime safety."""
    print("[road_network] Creating synthetic fallback road graph...")
    G = nx.DiGraph()
    # Let's generate a grid of nodes around Chennai coordinates (12.90 to 13.25 Lat, 80.10 to 80.35 Lon)
    # We will generate a 10x10 grid of nodes
    node_id = 0
    lats = [12.90 + i * 0.04 for i in range(10)]
    lons = [80.10 + j * 0.03 for j in range(10)]
    
    nodes_grid = {}
    for i, lat in enumerate(lats):
        for j, lon in enumerate(lons):
            n_name = node_id
            G.add_node(n_name, y=lat, x=lon)
            nodes_grid[(i, j)] = n_name
            node_id += 1

    # Connect adjacent nodes
    for i in range(10):
        for j in range(10):
            u = nodes_grid[(i, j)]
            for di, dj in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                ni, nj = i + di, j + dj
                if 0 <= ni < 10 and 0 <= nj < 10:
                    v = nodes_grid[(ni, nj)]
                    # Haversine distance
                    lat1, lon1 = G.nodes[u]["y"], G.nodes[u]["x"]
                    lat2, lon2 = G.nodes[v]["y"], G.nodes[v]["x"]
                    dist = haversine_distance_km(lat1, lon1, lat2, lon2) * 1000.0 # meters
                    G.add_edge(u, v, length=dist, highway="secondary")

    return G

def haversine_distance_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))

from functools import lru_cache

@lru_cache(maxsize=1024)
def _get_nearest_node_cached(lat_rounded, lon_rounded):
    G = get_road_graph()
    load_osmnx()
    if ox and hasattr(ox, "distance") and hasattr(ox.distance, "nearest_nodes"):
        return ox.distance.nearest_nodes(G, X=lon_rounded, Y=lat_rounded)
    else:
        return find_nearest_node_manual(G, lat_rounded, lon_rounded)

@lru_cache(maxsize=8192)
def _get_shortest_path_cached(u, v, traffic_factor_rounded):
    G = get_road_graph()
    
    def get_custom_weight(u_node, v_node, edge_data):
        if isinstance(edge_data, list):
            data = edge_data[0]
        else:
            data = edge_data

        length = data.get("length", 1000.0) # meters
        highway = data.get("highway", "secondary")
        
        if isinstance(highway, list):
            highway = highway[0]
            
        speed_kph = 40.0
        if highway in ["motorway", "trunk"]:
            speed_kph = 60.0
        elif highway in ["primary", "secondary"]:
            speed_kph = 45.0
        elif highway in ["tertiary", "residential"]:
            speed_kph = 30.0

        speed_mps = (speed_kph / 3.6) / max(traffic_factor_rounded, 0.1)
        return length / speed_mps

    try:
        if isinstance(G, nx.MultiDiGraph) or isinstance(G, nx.MultiGraph):
            def weight_func(u_, v_, d):
                weights = [get_custom_weight(u_, v_, data) for key, data in d.items()]
                return min(weights) if weights else math.inf
        else:
            def weight_func(u_, v_, d):
                return get_custom_weight(u_, v_, d)

        return nx.shortest_path_length(G, source=u, target=v, weight=weight_func)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None

def get_travel_time(origin_lat, origin_lon, dest_lat, dest_lon, traffic_factor=1.0):
    """
    Calculate travel time in seconds between two points using Dijkstra's shortest path with LRU caching.
    """
    # Round inputs to 4 decimal places (~11 meters) to optimize cache hits
    lat1_r = round(origin_lat, 4)
    lon1_r = round(origin_lon, 4)
    lat2_r = round(dest_lat, 4)
    lon2_r = round(dest_lon, 4)
    tf_r = round(traffic_factor, 2)

    u = _get_nearest_node_cached(lat1_r, lon1_r)
    v = _get_nearest_node_cached(lat2_r, lon2_r)

    if u is None or v is None:
        dist_km = haversine_distance_km(origin_lat, origin_lon, dest_lat, dest_lon)
        speed_kph = 40.0 / max(traffic_factor, 0.1)
        return (dist_km / speed_kph) * 3600.0

    travel_time = _get_shortest_path_cached(u, v, tf_r)
    if travel_time is None:
        dist_km = haversine_distance_km(origin_lat, origin_lon, dest_lat, dest_lon)
        speed_kph = 40.0 / max(traffic_factor, 0.1)
        return (dist_km / speed_kph) * 3600.0

    return travel_time

def find_nearest_node_manual(G, lat, lon):
    best_node = None
    best_dist = math.inf
    for node, data in G.nodes(data=True):
        n_lat = data.get("y") or data.get("latitude")
        n_lon = data.get("x") or data.get("longitude")
        if n_lat is not None and n_lon is not None:
            d = (n_lat - lat) ** 2 + (n_lon - lon) ** 2
            if d < best_dist:
                best_dist = d
                best_node = node
    return best_node
