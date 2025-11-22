import json
import networkx as nx
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# ============================
# Load city network
# ============================
with open("city.json", "r") as f:
    city_data = json.load(f)

nodes = city_data["intersections"]
edges = city_data["roads"]

# ============================
# Load road events
# ============================
with open("traffic_events.json", "r") as f:
    events = json.load(f)

def parse(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))

# Normalize events
normalized = []

for e in events:
    road_id = e["road_id"]
    evt_type = e["event_type"]

    if evt_type == "BLOCKED":
        start = parse(e["block_details"]["start_timestamp"])
        end = parse(e["block_details"]["estimated_end_timestamp"])
        normalized.append(("BLOCKED", road_id, start, end))

    elif evt_type == "UNBLOCKED":
        t = parse(e["timestamp"])
        normalized.append(("UNBLOCKED", road_id, t, t))

# Sort by time
normalized.sort(key=lambda x: x[2])

start_time = min(e[2] for e in normalized)
end_time   = max(e[3] for e in normalized)

# ============================
# Build graph
# ============================
G = nx.Graph()

for n in nodes:
    G.add_node(n["id"], pos=(n["coords"][0], n["coords"][1]))
for r in edges:
    G.add_edge(r["from"], r["to"], id=r["id"])

pos = nx.get_node_attributes(G, "pos")

blocked_roads = {}

def update_block_state(current_time):
    for evt_type, road_id, start, end in normalized:
        if evt_type == "BLOCKED":
            if start <= current_time <= end:
                blocked_roads[road_id] = True
        elif evt_type == "UNBLOCKED":
            if current_time >= start:
                blocked_roads[road_id] = False

# ============================
# Single persistent window
# ============================
plt.ion()
plt.figure(figsize=(16, 10))

current_time = start_time
step = timedelta(minutes=1)

while current_time <= end_time:

    update_block_state(current_time)

    edge_colors = [
        "red" if blocked_roads.get(G.edges[u, v]["id"], False) else "#999999"
        for u, v in G.edges()
    ]

    plt.clf()
    nx.draw(
        G,
        pos,
        node_size=20,
        node_color="blue",
        edge_color=edge_colors,
        width=4             # << THICK LINES
    )

    # Big timestamp overlay
    plt.text(
        0.02, 0.97,
        current_time.strftime("%Y-%m-%d %H:%M"),
        transform=plt.gca().transAxes,
        fontsize=16,
        fontweight='bold',
        bbox=dict(facecolor="white", alpha=0.8, edgecolor="black")
    )

    plt.title("Road Block Simulation", fontsize=18)
    plt.pause(0.01)

    current_time += step

plt.ioff()
plt.show()
