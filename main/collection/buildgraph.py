import os
import pandas as pd
import networkx as nx

def build_graph():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.dirname(BASE_DIR)

    OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output")

    WALK_FILE = os.path.join(OUTPUT_DIR, "recommendation_walk.csv")
    SBERT_FILE = os.path.join(OUTPUT_DIR, "sbert_dataset.csv")
    GRAPH_FILE = os.path.join(OUTPUT_DIR, "recommendation_graph.gexf")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Loading recommendation walk CSV...")
    walk_df = pd.read_csv(WALK_FILE).sort_values("step")

    print("Loading SBERT dataset...")
    sbert_df = pd.read_csv(SBERT_FILE)

    # Map URL → cluster
    cluster_map = dict(zip(sbert_df["url"], sbert_df["cluster"]))

    G = nx.DiGraph()

    print("Adding nodes with cluster labels...")
    for _, row in walk_df.iterrows():
        url = row["url"]
        if not G.has_node(url):
            G.add_node(
                url,
                title=row["title"],
                step=int(row["step"]),
                cluster=int(cluster_map.get(url, -1))  # -1 if missing
            )

    print("Adding edges...")
    for i in range(len(walk_df) - 1):
        G.add_edge(
            walk_df.iloc[i]["url"],
            walk_df.iloc[i + 1]["url"],
            step=int(walk_df.iloc[i]["step"])
        )

    nx.write_gexf(G, GRAPH_FILE)

    print("\nGraph created successfully!")
    print("Total nodes:", G.number_of_nodes())
    print("Total edges:", G.number_of_edges())
    print("Clusters on nodes:", set(nx.get_node_attributes(G, "cluster").values()))

    return G

if __name__ == "__main__":
    build_graph()
