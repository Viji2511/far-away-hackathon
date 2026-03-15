"""
graph/road_network.py
---------------------
Synthetic road network graph for Tamil Nadu fire response.
Implements weighted directed graph, dynamic edge weights, Dijkstra,
coverage zones, and visualization utilities.
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import heapq
import math
import random
import os

RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

DISTRICTS = {
    "Chennai":     {"center": (13.0827, 80.2707), "is_urban": True},
    "Coimbatore":  {"center": (11.0168, 76.9558), "is_urban": True},
    "Madurai":     {"center": (9.9252, 78.1198),  "is_urban": True},
    "Manali":      {"center": (13.1605, 80.2703), "is_urban": False},
    "Cuddalore":   {"center": (11.7480, 79.7714), "is_urban": False},
    "Trichy":      {"center": (10.7905, 78.7047), "is_urban": True},
    "Salem":       {"center": (11.6643, 78.1460), "is_urban": False},
    "Tirunelveli": {"center": (8.7139, 77.7567),  "is_urban": False},
}

ROAD_SPEEDS = {
    "arterial": 60.0,
    "collector": 40.0,
    "local": 25.0,
}

WEATHER_FACTORS = {
    "Clear": 1.0,
    "Light Rain": 1.15,
    "Heavy Rain": 1.45,
    "Fog": 1.30,
    "Cyclone": 2.0,
    "Extreme Heat": 1.05,
}

_NETWORK = None


def _traffic_factor(hour):
    if 7 <= hour <= 10 or 17 <= hour <= 20:
        return 1.6
    if 11 <= hour <= 16:
        return 1.2
    if hour >= 22 or hour <= 5:
        return 0.8
    return 1.0


def _weather_factor(weather):
    if isinstance(weather, (int, float)):
        return float(weather)
    if weather is None:
        return 1.0
    return WEATHER_FACTORS.get(str(weather), 1.0)


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _choose_road_type(is_urban):
    if is_urban:
        return random.choices(["arterial", "collector", "local"], weights=[3, 5, 2])[0]
    return random.choices(["arterial", "collector", "local"], weights=[1, 3, 6])[0]


def _add_edge(graph, edge_info, nodes, u, v):
    if u == v:
        return
    lat1, lon1 = nodes[u]["latitude"], nodes[u]["longitude"]
    lat2, lon2 = nodes[v]["latitude"], nodes[v]["longitude"]
    dist_km = _haversine_km(lat1, lon1, lat2, lon2)
    if dist_km <= 0:
        return
    road_type = _choose_road_type(nodes[u]["is_urban"])
    base_speed = ROAD_SPEEDS[road_type]
    dir_factor = random.uniform(0.85, 1.15)
    base_speed_dir = base_speed * dir_factor
    weight = (dist_km / base_speed_dir) * 3600.0
    graph[u].append((v, weight))
    edge_info[(u, v)] = {
        "distance_km": dist_km,
        "road_type": road_type,
        "base_speed_kmh": base_speed_dir,
    }


def build_road_network():
    nodes = {}
    graph = {}
    edge_info = {}
    district_nodes = {}

    node_idx = 0
    for district, info in DISTRICTS.items():
        n_nodes = random.randint(10, 15)
        is_urban = info["is_urban"]
        lat_c, lon_c = info["center"]
        spread = 0.15 if is_urban else 0.30

        district_nodes[district] = []
        for _ in range(n_nodes):
            lat = lat_c + random.uniform(-spread, spread)
            lon = lon_c + random.uniform(-spread, spread)
            node_id = f"N{node_idx:03d}"
            road_type = _choose_road_type(is_urban)
            nodes[node_id] = {
                "node_id": node_id,
                "district": district,
                "latitude": round(lat, 5),
                "longitude": round(lon, 5),
                "is_urban": bool(is_urban),
                "is_intersection": True,
                "road_type": road_type,
            }
            graph[node_id] = []
            district_nodes[district].append(node_id)
            node_idx += 1

    # Intra-district connectivity
    for district, nodelist in district_nodes.items():
        is_urban = DISTRICTS[district]["is_urban"]
        k_neigh = 5 if is_urban else 3
        threshold_km = 8.0 if is_urban else 12.0
        for u in nodelist:
            dist_list = []
            for v in nodelist:
                if u == v:
                    continue
                d = _haversine_km(nodes[u]["latitude"], nodes[u]["longitude"],
                                 nodes[v]["latitude"], nodes[v]["longitude"])
                dist_list.append((d, v))
            dist_list.sort(key=lambda x: x[0])
            close = [v for d, v in dist_list if d <= threshold_km]
            if len(close) < k_neigh:
                close = [v for _, v in dist_list[:k_neigh]]
            for v in close:
                _add_edge(graph, edge_info, nodes, u, v)
                _add_edge(graph, edge_info, nodes, v, u)

    # Inter-district connectivity
    district_names = list(DISTRICTS.keys())
    centers = {d: DISTRICTS[d]["center"] for d in district_names}
    for d in district_names:
        lat_d, lon_d = centers[d]
        others = []
        for od in district_names:
            if od == d:
                continue
            lat_o, lon_o = centers[od]
            dist = _haversine_km(lat_d, lon_d, lat_o, lon_o)
            others.append((dist, od))
        others.sort(key=lambda x: x[0])
        # Connect to nearest two districts
        for _, od in others[:2]:
            # pick closest nodes between districts
            best_pairs = []
            for u in district_nodes[d]:
                for v in district_nodes[od]:
                    dist_uv = _haversine_km(nodes[u]["latitude"], nodes[u]["longitude"],
                                            nodes[v]["latitude"], nodes[v]["longitude"])
                    best_pairs.append((dist_uv, u, v))
            best_pairs.sort(key=lambda x: x[0])
            for _, u, v in best_pairs[:2]:
                _add_edge(graph, edge_info, nodes, u, v)
                _add_edge(graph, edge_info, nodes, v, u)

    return {
        "nodes": nodes,
        "graph": graph,
        "edge_info": edge_info,
        "district_nodes": district_nodes,
    }


def get_network():
    global _NETWORK
    if _NETWORK is None:
        _NETWORK = build_road_network()
    return _NETWORK


def get_edge_weight(u, v, hour, weather):
    net = get_network()
    info = net["edge_info"].get((u, v))
    if info is None:
        return math.inf
    traffic = _traffic_factor(int(hour))
    weather_f = _weather_factor(weather)
    base_speed = info["base_speed_kmh"]
    speed = base_speed / (traffic * weather_f)
    if speed <= 0:
        return math.inf
    return (info["distance_km"] / speed) * 3600.0


def dijkstra(graph, source_node, target_node, hour, weather):
    if source_node not in graph or target_node not in graph:
        return math.inf, [], []

    dist = {source_node: 0.0}
    prev = {}
    heap = [(0.0, source_node)]
    visited = set()

    while heap:
        cur_dist, u = heapq.heappop(heap)
        if u in visited:
            continue
        visited.add(u)
        if u == target_node:
            break

        for v, _ in graph.get(u, []):
            w = get_edge_weight(u, v, hour, weather)
            if math.isinf(w):
                continue
            nd = cur_dist + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = (u, w)
                heapq.heappush(heap, (nd, v))

    if target_node not in dist:
        return math.inf, [], []

    path_nodes = [target_node]
    path_edges = []
    cur = target_node
    while cur != source_node:
        if cur not in prev:
            return math.inf, [], []
        pu, w = prev[cur]
        path_edges.append((pu, cur, w))
        cur = pu
        path_nodes.append(cur)

    path_nodes.reverse()
    path_edges.reverse()
    return dist[target_node], path_nodes, path_edges


def dijkstra_all_sources(graph, source_node, hour, weather):
    if source_node not in graph:
        return {}

    dist = {source_node: 0.0}
    prev = {}
    heap = [(0.0, source_node)]

    while heap:
        cur_dist, u = heapq.heappop(heap)
        if cur_dist > dist.get(u, math.inf):
            continue
        for v, _ in graph.get(u, []):
            w = get_edge_weight(u, v, hour, weather)
            if math.isinf(w):
                continue
            nd = cur_dist + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = (u, w)
                heapq.heappush(heap, (nd, v))

    def _reconstruct_path(node):
        if node == source_node:
            return [source_node]
        if node not in prev:
            return []
        path = [node]
        cur = node
        while cur != source_node:
            if cur not in prev:
                return []
            cur = prev[cur][0]
            path.append(cur)
        path.reverse()
        return path

    out = {}
    for node_id in graph.keys():
        if node_id in dist:
            out[node_id] = (dist[node_id], _reconstruct_path(node_id))
        else:
            out[node_id] = (math.inf, [])
    return out


def compute_coverage_zone(station_node, max_time_seconds, hour, weather):
    net = get_network()
    all_paths = dijkstra_all_sources(net["graph"], station_node, hour, weather)
    return {n for n, (d, _) in all_paths.items() if d <= max_time_seconds}


def check_coverage_gap(stations, hour, weather):
    net = get_network()
    all_nodes = set(net["nodes"].keys())
    covered = set()
    for station in stations:
        covered |= compute_coverage_zone(station, 15 * 60, hour, weather)
    gaps = sorted(list(all_nodes - covered))
    return gaps


def find_nearest_station(incident_node, available_stations, hour, weather):
    net = get_network()
    best_station = None
    best_time = math.inf
    best_path = []
    for station in available_stations:
        dist, path_nodes, _ = dijkstra(net["graph"], station, incident_node, hour, weather)
        if dist < best_time:
            best_time = dist
            best_station = station
            best_path = path_nodes
    return best_station, best_time, best_path


def find_nearest_node(lat, lon):
    net = get_network()
    best_node = None
    best_dist = math.inf
    for node_id, info in net["nodes"].items():
        d = _haversine_km(lat, lon, info["latitude"], info["longitude"])
        if d < best_dist:
            best_dist = d
            best_node = node_id
    return best_node


def get_travel_time(origin_lat, origin_lon, dest_lat, dest_lon, hour, weather):
    net = get_network()
    u = find_nearest_node(origin_lat, origin_lon)
    v = find_nearest_node(dest_lat, dest_lon)
    if u is None or v is None:
        return math.inf
    dist, _, _ = dijkstra(net["graph"], u, v, hour, weather)
    return dist


def plot_road_network(highlight_path=None, highlight_stations=None, save_path=None):
    net = get_network()
    nodes = net["nodes"]
    graph = net["graph"]

    district_colors = {
        "Chennai": "#C0392B",
        "Coimbatore": "#2980B9",
        "Madurai": "#27AE60",
        "Manali": "#E67E22",
        "Cuddalore": "#8E44AD",
        "Trichy": "#16A085",
        "Salem": "#7F8C8D",
        "Tirunelveli": "#2C3E50",
    }
    road_type_colors = {
        "arterial": "#34495E",
        "collector": "#7F8C8D",
        "local": "#BDC3C7",
    }

    plt.figure(figsize=(11, 8))

    # edges
    for u, neighbors in graph.items():
        u_lat = nodes[u]["latitude"]
        u_lon = nodes[u]["longitude"]
        for v, _ in neighbors:
            v_lat = nodes[v]["latitude"]
            v_lon = nodes[v]["longitude"]
            plt.plot([u_lon, v_lon], [u_lat, v_lat], color="#cccccc", linewidth=0.6, zorder=1)

    # nodes by district
    for district, color in district_colors.items():
        xs = [nodes[n]["longitude"] for n in nodes if nodes[n]["district"] == district]
        ys = [nodes[n]["latitude"] for n in nodes if nodes[n]["district"] == district]
        plt.scatter(xs, ys, s=18, color=color, zorder=2, alpha=0.9)

    # highlight path
    if highlight_path:
        path_coords = [(nodes[n]["longitude"], nodes[n]["latitude"]) for n in highlight_path]
        for i in range(len(path_coords) - 1):
            x1, y1 = path_coords[i]
            x2, y2 = path_coords[i + 1]
            plt.annotate("", xy=(x2, y2), xytext=(x1, y1),
                         arrowprops=dict(arrowstyle="->", color="red", lw=1.5))

    # highlight stations
    if highlight_stations:
        sx = [nodes[n]["longitude"] for n in highlight_stations]
        sy = [nodes[n]["latitude"] for n in highlight_stations]
        plt.scatter(sx, sy, s=70, color="red", marker="s", zorder=3)

    plt.title("Tamil Nadu Synthetic Road Network")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    # Legend: districts + road types + stations
    handles = []
    for district, color in district_colors.items():
        handles.append(mpatches.Patch(color=color, label=district))
    for rtype, color in road_type_colors.items():
        handles.append(mpatches.Patch(color=color, label=f"{rtype.title()} road"))
    handles.append(mpatches.Patch(color="red", label="Fire Station"))
    plt.legend(handles=handles, loc="best", fontsize=8, ncol=2)
    plt.grid(True, alpha=0.3)

    if save_path is None:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        out_dir = os.path.join(base_dir, "outputs")
        os.makedirs(out_dir, exist_ok=True)
        save_path = os.path.join(out_dir, "08_road_network_graph.png")

    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close()
    return save_path


def plot_coverage_zones(stations, hour, weather, save_path=None):
    net = get_network()
    nodes = net["nodes"]
    graph = net["graph"]

    # compute distances from each station to all nodes
    station_dists = {}
    for st in stations:
        station_dists[st] = dijkstra_all_sources(graph, st, hour, weather)

    station_list = list(stations)
    colors = ["#C0392B", "#2980B9", "#27AE60", "#E67E22", "#8E44AD", "#16A085"]

    plt.figure(figsize=(11, 8))
    # edges
    for u, neighbors in graph.items():
        u_lat = nodes[u]["latitude"]
        u_lon = nodes[u]["longitude"]
        for v, _ in neighbors:
            v_lat = nodes[v]["latitude"]
            v_lon = nodes[v]["longitude"]
            plt.plot([u_lon, v_lon], [u_lat, v_lat], color="#dddddd", linewidth=0.5, zorder=1)

    # assign each node to nearest station by graph distance
    for node_id in nodes:
        best_station = None
        best_dist = math.inf
        for st in station_list:
            dist = station_dists[st][node_id][0]
            if dist < best_dist:
                best_dist = dist
                best_station = st
        if best_station is None:
            color = "#999999"
        else:
            idx = station_list.index(best_station) % len(colors)
            color = colors[idx]
        plt.scatter(nodes[node_id]["longitude"], nodes[node_id]["latitude"], s=18, color=color, zorder=2)

    # plot station markers
    sx = [nodes[n]["longitude"] for n in station_list]
    sy = [nodes[n]["latitude"] for n in station_list]
    plt.scatter(sx, sy, s=80, color="red", marker="s", label="Stations", zorder=3)

    # legend for stations
    handles = []
    for idx, st in enumerate(station_list):
        handles.append(mpatches.Patch(color=colors[idx % len(colors)], label=f"{st}"))
    handles.append(mpatches.Patch(color="red", label="Station Location"))
    plt.legend(handles=handles, fontsize=8, loc="best", ncol=2)

    plt.title("Coverage Zones by Nearest Station (Graph Distance)")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.grid(True, alpha=0.3)

    if save_path is None:
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        out_dir = os.path.join(base_dir, "outputs")
        os.makedirs(out_dir, exist_ok=True)
        save_path = os.path.join(out_dir, "09_coverage_zones.png")

    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close()
    return save_path


def _average_shortest_path_length(sample_pairs, hour, weather):
    net = get_network()
    graph = net["graph"]
    total = 0.0
    count = 0
    for u, v in sample_pairs:
        dist, _, _ = dijkstra(graph, u, v, hour, weather)
        if not math.isinf(dist):
            total += dist
            count += 1
    if count == 0:
        return math.inf
    return total / count


if __name__ == "__main__":
    net = get_network()
    nodes = net["nodes"]
    graph = net["graph"]
    district_nodes = net["district_nodes"]

    n_nodes = len(nodes)
    n_edges = sum(len(v) for v in graph.values())
    avg_degree = n_edges / max(n_nodes, 1)

    print("Road Network Summary:")
    print(f"  Nodes : {n_nodes} (across {len(DISTRICTS)} districts)")
    print(f"  Edges : {n_edges} (directed)")
    print(f"  Avg degree : {avg_degree:.2f} edges per node")

    # Dijkstra demo between two districts
    station_map = {
        "STN001": district_nodes["Chennai"][0],
        "STN005": district_nodes["Coimbatore"][0],
        "STN009": district_nodes["Madurai"][0],
    }
    incident_node = district_nodes["Madurai"][3]

    dist_clear, path_nodes, _ = dijkstra(graph, station_map["STN001"], incident_node, 10, "Clear")
    dist_rain, _, _ = dijkstra(graph, station_map["STN001"], incident_node, 8, "Heavy Rain")

    print("\nDijkstra demo (Chennai STN001 -> Madurai INC042):")
    print(f"  Shortest path : {len(path_nodes)} nodes")
    print(f"  Travel time   : {dist_clear / 60:.1f} min (Clear, 10am)")
    print(f"  Travel time   : {dist_rain / 60:.1f} min (Heavy Rain, 8am peak)")

    # Coverage zones for 3 stations
    stations = list(station_map.values())
    print("\nCoverage zones (8-min threshold, Clear, 10am):")
    for st_id, st_node in station_map.items():
        covered = compute_coverage_zone(st_node, 8 * 60, 10, "Clear")
        print(f"  Station {st_id} covers {len(covered)} nodes")

    gaps = check_coverage_gap(stations, 10, "Clear")
    print(f"  Uncovered nodes: {len(gaps)}")

    # Visualizations
    path_png = plot_road_network(highlight_path=path_nodes, highlight_stations=stations)
    cov_png = plot_coverage_zones(stations, 10, "Clear")
    print(f"\nSaved: {path_png}")
    print(f"Saved: {cov_png}")

    # Average shortest path length between random pairs
    node_ids = list(nodes.keys())
    pairs = []
    for _ in range(25):
        u = random.choice(node_ids)
        v = random.choice(node_ids)
        if u != v:
            pairs.append((u, v))
    avg_len = _average_shortest_path_length(pairs, 10, "Clear")
    if math.isinf(avg_len):
        print("\nAverage shortest path length: inf (disconnected)")
    else:
        print(f"\nAverage shortest path length: {avg_len / 60:.1f} min (sampled pairs)")
