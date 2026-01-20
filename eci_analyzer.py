import networkx as nx
import random
import numpy as np


# -----------------------------
# RANDOM WALK UNTIL DANGER
# -----------------------------
def random_walk_until_danger(G, start, danger_nodes, max_steps=100):
    """
    Performs a random walk until hitting a danger node.
    Returns: number of steps taken, or None if max_steps reached
    """
    current = start
    for step in range(max_steps):
        if current in danger_nodes:
            return step
        
        neighbors = list(G.successors(current))
        if not neighbors:
            return None  # Dead end
        
        current = random.choice(neighbors)
    
    return None  # Didn't reach danger within max_steps


# -----------------------------
# MEAN HITTING TIME (MHT)
# -----------------------------
def compute_mht(G, danger_nodes, trials=500):
    """
    Calculates the average number of steps to reach ANY danger node
    from a random safe starting point.
    
    Lower MHT = danger is closer = HIGHER RISK
    Higher MHT = danger is farther = LOWER RISK
    """
    if not danger_nodes:
        return float("inf")  # No danger = infinite safety
    
    safe_nodes = [n for n in G.nodes() if n not in danger_nodes]
    
    if not safe_nodes:
        return 0.0  # Everything is dangerous
    
    steps = []
    
    for _ in range(trials):
        start = random.choice(safe_nodes)
        result = random_walk_until_danger(G, start, danger_nodes)
        
        if result is not None:
            steps.append(result)
    
    if not steps:
        return float("inf")  # Never reached danger
    
    return np.mean(steps)
# -----------------------------
# PARTITION GRAPH BY CLUSTER
# -----------------------------
def partition_graph_by_cluster(G):
    """
    Partition nodes into two sets based on cluster ID parity.
    This approximates opposing semantic regions.
    """
    cluster_map = nx.get_node_attributes(G, "cluster")

    if not cluster_map:
        raise ValueError("Graph nodes do not contain 'cluster' attribute")

    partition_A = {n for n, c in cluster_map.items() if c % 2 == 0}
    partition_B = set(G.nodes()) - partition_A

    return partition_A, partition_B

# -----------------------------
# RANDOM WALK CONTROVERSY (RWC)
# -----------------------------
def compute_rwc(G, A, B, trials=500, walk_length=20):
    """
    Paper-style RWC:
    Probability that a random walk starting in A
    ends in B after N steps.
    """
    cross = 0
    stay = 0

    if not A or not B:
        return 0.0

    for _ in range(trials):
        current = random.choice(list(A))

        for _ in range(walk_length):
            neighbors = list(G.successors(current))
            if not neighbors:
                break
            current = random.choice(neighbors)

        if current in B:
            cross += 1
        else:
            stay += 1

    if cross + stay == 0:
        return 0.0

    return cross / (cross + stay)


# -----------------------------
# ECHO CHAMBER INDEX (ECI)
# -----------------------------
def compute_eci(mht, rwc, normalize_mht=True, max_mht=50):
    """
    Combines MHT and RWC into a unified risk score.
    
    ECI = 0.5 * MHT_risk + 0.5 * RWC
    
    Where:
    - MHT_risk = how quickly you can reach danger (normalized)
    - RWC = how likely you get trapped in danger
    
    Returns: ECI score between 0 (safe) and 1 (maximum risk)
    """
    # Handle edge cases
    if mht == float("inf"):
        mht_risk = 0.0  # Can't reach danger = no risk
    else:
        if normalize_mht:
            # Invert and normalize: lower MHT = higher risk
            # MHT=1 → risk=1.0, MHT=50 → risk≈0
            mht_risk = 1 - min(mht / max_mht, 1.0)
        else:
            # Simple inversion (can produce large values)
            mht_risk = 1 / (1 + mht)
    
    # Combine with equal weights (adjust as needed)
    eci = 0.5 * mht_risk + 0.5 * rwc
    
    return eci


# -----------------------------
# ALTERNATIVE: WEIGHTED ECI
# -----------------------------
def compute_eci_weighted(mht, rwc, graph_density=None, alpha=0.4, beta=0.4, gamma=0.2):
    """
    Optional: Use graph density as a third factor
    
    ECI = α * MHT_risk + β * RWC + γ * density
    """
    # MHT component
    if mht == float("inf"):
        mht_risk = 0.0
    else:
        mht_risk = 1 - min(mht / 50, 1.0)
    
    # Normalize weights if density not provided
    if graph_density is None:
        alpha_norm = alpha / (alpha + beta)
        beta_norm = beta / (alpha + beta)
        return alpha_norm * mht_risk + beta_norm * rwc
    
    # Full weighted combination
    return alpha * mht_risk + beta * rwc + gamma * graph_density


# -----------------------------
# DIAGNOSTIC FUNCTION
# -----------------------------
def analyze_echo_chamber(G, danger_nodes, verbose=True):
    """
    Complete analysis with debugging output
    """
    mht = compute_mht(G, danger_nodes)
    rwc = compute_rwc(G, danger_nodes)
    eci = compute_eci(mht, rwc)
    
    if verbose:
        print(f"\n{'='*50}")
        print(f"ECHO CHAMBER ANALYSIS")
        print(f"{'='*50}")
        print(f"Total nodes: {G.number_of_nodes()}")
        print(f"Total edges: {G.number_of_edges()}")
        print(f"Danger nodes: {len(danger_nodes)}")
        print(f"\nMean Hitting Time (MHT): {mht:.2f}")
        print(f"  → Lower = danger closer (bad)")
        print(f"  → Current: {'CLOSE' if mht < 10 else 'FAR' if mht > 30 else 'MEDIUM'}")
        print(f"\nRandom Walk Controversy (RWC): {rwc:.2f}")
        print(f"  → Higher = more trapped (bad)")
        print(f"  → Current: {'HIGH' if rwc > 0.5 else 'LOW'}")
        print(f"\nEcho Chamber Index (ECI): {eci:.2f}")
        print(f"  → Risk Level: {get_risk_level(eci)}")
        print(f"{'='*50}\n")
    
    return {
        "mht": mht,
        "rwc": rwc,
        "eci": eci,
        "risk_level": get_risk_level(eci)
    }


def get_risk_level(eci):
    """Convert ECI to risk category"""
    if eci > 0.6:
        return "HIGH"
    elif eci > 0.3:
        return "MEDIUM"
    else:
        return "LOW"