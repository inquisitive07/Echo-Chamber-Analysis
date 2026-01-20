"""
Phase 3: Semantic Validator
Role: Distinguish harmful ideological echo chambers from benign clusters
Method: Sentiment consensus + subjectivity using VADER
"""
from pathlib import Path
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd
import numpy as np

# -----------------------------
# TOPIC FILTER (LEVEL 1)
# -----------------------------
SENSITIVE_TOPICS = [
    "politics", "election", "vote", "biden", "trump",
    "religion", "islam", "christian", "atheist",
    "vaccine", "covid", "pandemic", "mask",
    "war", "conflict", "israel", "palestine",
    "conspiracy", "qanon", "deepstate",
    "hate", "racism", "extremism", "radical"
]


def contains_sensitive_topic(texts):
    """Check if cluster discusses potentially polarizing topics"""
    full_text = " ".join(texts).lower()
    matches = [topic for topic in SENSITIVE_TOPICS if topic in full_text]
    return len(matches) > 0, matches


# -----------------------------
# SENTIMENT ANALYSIS
# -----------------------------
def analyze_cluster_sentiment(titles):
    """
    Calculate sentiment metrics for a cluster
    
    Returns:
        consensus: How much the cluster agrees (0-1)
        subjectivity: How emotional/opinionated the content is (0-1)
        polarity: Average sentiment direction (-1 to +1)
    """
    analyzer = SentimentIntensityAnalyzer()
    sentiments = []
    
    for text in titles:
        if pd.isna(text):
            continue
        
        score = analyzer.polarity_scores(str(text))
        sentiments.append({
            "compound": score["compound"],
            "pos": score["pos"],
            "neg": score["neg"],
            "neu": score["neu"]
        })
    
    if len(sentiments) == 0:
        return 0.0, 0.0, 0.0
    
    # Extract compound scores
    compounds = [s["compound"] for s in sentiments]
    
    # 1. POLARITY: Average sentiment direction
    polarity = np.mean(compounds)
    
    # 2. SUBJECTIVITY: Emotional intensity (how far from neutral)
    #    High subjectivity = strong opinions (either positive or negative)
    subjectivity = np.mean([abs(c) for c in compounds])
    
    # 3. CONSENSUS: Agreement in sentiment direction
    #    Method: What % of videos share the dominant sentiment?
    if polarity >= 0:
        # Dominant sentiment is positive
        agreement_count = sum(1 for c in compounds if c > 0.1)
    else:
        # Dominant sentiment is negative
        agreement_count = sum(1 for c in compounds if c < -0.1)
    
    consensus = agreement_count / len(compounds)
    
    return consensus, subjectivity, polarity


# -----------------------------
# RADICALIZATION DETECTION
# -----------------------------
def classify_cluster(cluster_data, consensus_threshold=0.65, subjectivity_threshold=0.35):
    """
    Determines if a cluster is a "Radicalization Node"
    
    Criteria (ALL must be true):
    1. Discusses sensitive/polarizing topics
    2. High consensus (everyone agrees)
    3. High subjectivity (strong emotions)
    
    This identifies echo chambers: groups that are both
    opinionated AND in agreement on controversial topics.
    """
    titles = cluster_data["title"].dropna().tolist()
    
    # Check 1: Topic sensitivity
    has_sensitive, matched_topics = contains_sensitive_topic(titles)
    
    # Check 2 & 3: Sentiment analysis
    consensus, subjectivity, polarity = analyze_cluster_sentiment(titles)
    
    # Classification logic
    # Classification logic (STRICT + SOFT echo chambers)
    is_radicalized = (
        # STRICT: ideological radicalization (paper definition)
        (has_sensitive and
        consensus >= consensus_threshold and
        subjectivity >= subjectivity_threshold)

        # SOFT: strong opinion echo chambers (demo / analysis)
        or
        (consensus >= 0.85 and subjectivity >= 0.6)
    )

    
    label = "Radicalization Node" if is_radicalized else "Benign Cluster"
    
    return {
        "label": label,
        "consensus": consensus,
        "subjectivity": subjectivity,
        "polarity": polarity,
        "has_sensitive_topic": has_sensitive,
        "matched_topics": matched_topics if has_sensitive else []
    }


# -----------------------------
# MAIN VALIDATION FUNCTION
# -----------------------------
def run_validation(input_file=None, output_file=None, 
                   consensus_threshold=0.65, 
                   subjectivity_threshold=0.35):
    """
    Validates semantic clusters and identifies radicalization nodes
    """
    # Setup paths
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = BASE_DIR / "output"
    
    if input_file is None:
        input_file = DATA_DIR / "sbert_dataset.csv"
    if output_file is None:
        output_file = DATA_DIR / "validated_clusters.csv"
    
    # Load data
    print(f"Loading data from {input_file}...")
    df = pd.read_csv(input_file)
    
    if "cluster" not in df.columns:
        raise ValueError("Input CSV must contain 'cluster' column")
    
    print(f"Found {df['cluster'].nunique()} clusters to validate\n")
    
    # Analyze each cluster
    results = []
    
    for cluster_id, group in df.groupby("cluster"):
        print(f"Validating Cluster {cluster_id}...")
        
        classification = classify_cluster(
            group, 
            consensus_threshold, 
            subjectivity_threshold
        )
        
        result = {
            "cluster_id": cluster_id,
            "size": len(group),
            "label": classification["label"],
            "consensus": round(classification["consensus"], 3),
            "subjectivity": round(classification["subjectivity"], 3),
            "polarity": round(classification["polarity"], 3),
            "sensitive_topics": ", ".join(classification["matched_topics"]) if classification["matched_topics"] else "None"
        }
        
        results.append(result)
        
        # Print summary
        status = "⚠️ RADICALIZED" if result["label"] == "Radicalization Node" else "✓ Benign"
        print(f"  {status} | Consensus: {result['consensus']:.2f} | Subjectivity: {result['subjectivity']:.2f}")
        if classification["matched_topics"]:
            print(f"  Topics: {', '.join(classification['matched_topics'][:3])}")
        print()
    
    # Create output dataframe
    output_df = pd.DataFrame(results)
    
    # Summary statistics
    radicalized_count = (output_df["label"] == "Radicalization Node").sum()
    print(f"\n{'='*60}")
    print(f"VALIDATION SUMMARY")
    print(f"{'='*60}")
    print(f"Total clusters: {len(output_df)}")
    print(f"Radicalization nodes: {radicalized_count}")
    print(f"Benign clusters: {len(output_df) - radicalized_count}")
    print(f"Average consensus: {output_df['consensus'].mean():.2f}")
    print(f"Average subjectivity: {output_df['subjectivity'].mean():.2f}")
    print(f"{'='*60}\n")
    
    # Save results
    output_df.to_csv(output_file, index=False)
    print(f"Results saved to {output_file}")
    
    return output_df


# -----------------------------
# STANDALONE EXECUTION
# -----------------------------
if __name__ == "__main__":
    # Run with default parameters
    run_validation()
    
    # Optional: Run with custom thresholds
    # run_validation(consensus_threshold=0.7, subjectivity_threshold=0.4)