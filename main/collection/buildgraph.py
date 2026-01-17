import os
import pandas as pd
import networkx as nx

def build_graph():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_ROOT = os.path.dirname(BASE_DIR)

    CSV_FILE = os.path.join(PROJECT_ROOT, "output", "recommendation_walk.csv")
    OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output")
    GRAPH_FILE = os.path.join(OUTPUT_DIR, "recommendation_graph.gexf")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Loading recommendation walk CSV...")
    print("CSV path:", CSV_FILE)

    df = pd.read_csv(CSV_FILE)
    print("Total rows:", len(df))

    df = df.sort_values("step").reset_index(drop=True)

    G = nx.DiGraph()

    print("Adding nodes...")
    for _, row in df.iterrows():
        if not G.has_node(row["url"]):
            G.add_node(row["url"], title=row["title"], step=int(row["step"]))

    print("Adding edges...")
    for i in range(len(df) - 1):
        G.add_edge(df.iloc[i]["url"], df.iloc[i + 1]["url"], step=int(df.iloc[i]["step"]))

    nx.write_gexf(G, GRAPH_FILE)

    print("\nGraph created successfully!")
    print("Total nodes:", G.number_of_nodes())
    print("Total edges:", G.number_of_edges())

    return G

if __name__ == "__main__":
    build_graph()
