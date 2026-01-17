"""
Phase 3: Semantic Validator
Role: Distinguish harmful ideological echo chambers from benign clusters
Method: Sentiment consensus + subjectivity using VADER
"""
from pathlib import Path
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd
# -----------------------------
# TOPIC FILTER (LEVEL 2)
# -----------------------------
SENSITIVE_TOPICS = [
    "politics", "religion", "vaccine", "war",
    "conspiracy", "hate", "extremism"
]

def contains_sensitive_topic(texts):
    full_text = " ".join(texts).lower()
    return any(topic in full_text for topic in SENSITIVE_TOPICS)

def run_validation():
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = BASE_DIR / "output"

    INPUT_FILE = DATA_DIR / "sbert_dataset.csv"
    OUTPUT_FILE = DATA_DIR / "validated_clusters.csv"
    # -----------------------------
    # CONFIGURATION
    # -----------------------------
    CONSENSUS_THRESHOLD = 0.9
    SUBJECTIVITY_THRESHOLD = 0.6


    # -----------------------------
    # LOAD DATA
    # -----------------------------
    # Change path if needed (recommended to read directly from output/)
    df = pd.read_csv(INPUT_FILE)
    # -----------------------------
    # SENTIMENT ANALYSIS
    # -----------------------------
    analyzer = SentimentIntensityAnalyzer()
    results = []

    for cluster_id, group in df.groupby("cluster"):
        sentiments = []

        for text in group["title"]:
            if pd.isna(text):  # safety check
                continue
            score = analyzer.polarity_scores(str(text))["compound"]
            sentiments.append(score)

        # Avoid division by zero
        if len(sentiments) == 0:
            avg_subjectivity = 0
            consensus = 0
        else:
            # Subjectivity proxy: emotional intensity
            avg_subjectivity = sum(abs(s) for s in sentiments) / len(sentiments)

            # Consensus: agreement in sentiment direction
            dominant_direction = 1 if sum(sentiments) >= 0 else -1
            matching = [s for s in sentiments if (s * dominant_direction) > 0.3]
            consensus = len(matching) / len(sentiments)

        texts = group["title"].dropna().tolist()

        if (
            contains_sensitive_topic(texts)
            and consensus >= 0.9
            and avg_subjectivity >= 0.6
        ):
            label = "Radicalization Node"

        elif consensus >= 0.9:
            label = "Echo Chamber"

        else:
            label = "Benign Cluster"


        results.append({
            "cluster_id": cluster_id,
            "consensus": round(consensus, 2),
            "subjectivity": round(avg_subjectivity, 2),
            "label": label
        })

    # -----------------------------
    # OUTPUT
    # -----------------------------
    output_df = pd.DataFrame(results)
    print(output_df)

    # Save for Phase 4
    output_df.to_csv(OUTPUT_FILE, index=False)
    # -----------------------------
    # HANDOFF NOTES
    # -----------------------------
    # Clusters labeled "Radicalization Node" are target nodes for ECI simulation
    # Thresholds:
    #   consensus >= 0.7
    #   subjectivity >= 0.5

    return output_df

if __name__ == "__main__":
    run_validation()