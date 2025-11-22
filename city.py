import json
import networkx as nx
import matplotlib.pyplot as plt

# === Load city data ===
with open("city.json", "r") as f:
    city_data = json.load(f)

nodes = city_data["intersections"]
edges = city_data["roads"]
busStops = city_data["bus_stops"]

# === Build the graph ===
G = nx.Graph()

# Add nodes with coordinates as attributes
for node in nodes:
    G.add_node(node["id"], pos=(node["coords"][0], node["coords"][1]))

# Add edges
for edge in edges:
    G.add_edge(edge["from"], edge["to"], id=edge["id"])

# Add bus stops as special nodes
# for stop in busStops:
#     G.add_node(stop["id"], pos=(stop["coords"][0], stop["coords"][1]), bus_stop=True)

# === Get positions for plotting ===
pos = nx.get_node_attributes(G, "pos")

# === Draw ===
plt.figure(figsize=(14, 10))
nx.draw_networkx_edges(G, pos, edge_color="#999999", width=1.5)

# --- Node Coloring Logic ---
intersection_nodes = [n for n, data in G.nodes(data=True) if 'bus_stop' not in data]
bus_stop_nodes = [n for n, data in G.nodes(data=True) if 'bus_stop' in data]

# Draw Intersections (e.g., Blue)
nx.draw_networkx_nodes(G, pos, nodelist=intersection_nodes, 
                       node_size=80, node_color="#1f77b4", label="Intersections")

# Draw Bus Stops (e.g., Red)
nx.draw_networkx_nodes(G, pos, nodelist=bus_stop_nodes, 
                       node_size=120, node_color="#dc3912", label="Bus Stops", 
                       node_shape='s') # Using 's' (square) for better visibility

# --- End Node Coloring Logic ---

# Draw Labels (for all nodes)
nx.draw_networkx_labels(G, pos, labels={n: n for n in G.nodes()}, font_size=7)

plt.title("Metropolis Bus Network", fontsize=16)
plt.axis("on")
plt.tight_layout()
plt.show()
