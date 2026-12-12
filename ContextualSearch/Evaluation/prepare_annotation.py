
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

# ==========================================
# 1. Paths and settings
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
EVAL_DIR = BASE_DIR / "Evaluation"
DATASET_PATH = BASE_DIR / "Dataset" / "news_dataset.json"

TOP_K = 10
SEED = 42


# ==========================================
# 2. Helper functions
# ==========================================

def read_csv(path):
    with open(
        path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


def normalize_text(text):
    return " ".join(str(text).split()).casefold()


# ==========================================
# 3. Main evaluation preparation
# ==========================================

def main():

    # Load original dataset
    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8-sig"
    ) as file:
        messages = json.load(file)

    text_by_id = {
        int(message["Id"]): str(
            message.get("Text") or ""
        )
        for message in messages
    }

    # Group identical texts
    ids_by_text = defaultdict(list)

    for doc_id, text in text_by_id.items():
        key = normalize_text(text)
        ids_by_text[key].append(doc_id)

    # Load search results
    results = read_csv(
        EVAL_DIR / "search_results.csv"
    )

    # Group by query and method
    rankings = defaultdict(list)

    for row in results:
        key = (
            row["query_id"],
            row["method"]
        )
        rankings[key].append(row)

    selected_rows = []
    annotation_pool = {}

    # ======================================
    # 4. Select top-10 unique results
    # ======================================

    for (query_id, method), rows in rankings.items():

        rows.sort(
            key=lambda row: int(row["rank"])
        )

        seen_texts = set()
        unique_rank = 0

        for row in rows:

            doc_id = int(row["document_id"])

            text = text_by_id[doc_id]
            text_key = normalize_text(text)

            # Exclude TF-IDF results with zero score
            if method == "TF-IDF":
                if float(row["similarity"]) <= 0:
                    continue

            # Skip identical messages
            if text_key in seen_texts:
                continue

            seen_texts.add(text_key)
            unique_rank += 1

            if unique_rank > TOP_K:
                break

            selected_rows.append({
                "query_id": query_id,
                "query": row["query"],
                "method": method,
                "rank": unique_rank,
                "document_id": doc_id,
                "similarity": row["similarity"],
                "search_time_ms": row["search_time_ms"]
            })

            # One relevance label per unique text
            pool_key = (query_id, text_key)

            if pool_key not in annotation_pool:
                annotation_pool[pool_key] = {
                    "query_id": query_id,
                    "query": row["query"],
                    "document_id": doc_id,
                    "text": text,
                    "relevance": ""
                }

    # ======================================
    # 5. Shuffle rows for blind annotation
    # ======================================

    annotation_rows = list(
        annotation_pool.values()
    )

    random.Random(SEED).shuffle(
        annotation_rows
    )

    # ======================================
    # 6. Save evaluation rankings
    # ======================================

    ranking_path = (
        EVAL_DIR / "evaluation_rankings.csv"
    )

    with open(
        ranking_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "query_id",
                "query",
                "method",
                "rank",
                "document_id",
                "similarity",
                "search_time_ms"
            ]
        )

        writer.writeheader()
        writer.writerows(selected_rows)

    # ======================================
    # 7. Save annotation table
    # ======================================

    annotation_path = (
        EVAL_DIR / "annotation_top10.csv"
    )

    with open(
        annotation_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "query_id",
                "query",
                "document_id",
                "text",
                "relevance"
            ]
        )

        writer.writeheader()
        writer.writerows(annotation_rows)

    # ======================================
    # 8. Save duplicate groups
    # ======================================

    duplicate_path = (
        EVAL_DIR / "duplicate_groups.json"
    )

    with open(
        duplicate_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            dict(ids_by_text),
            file,
            ensure_ascii=False,
            indent=2
        )

    # ======================================
    # 9. Print summary
    # ======================================

    print("\nDONE!")
    print(
        f"Ranked results: {len(selected_rows)}"
    )
    print(
        f"Documents to annotate: "
        f"{len(annotation_rows)}"
    )
    print(
        f"Saved: {ranking_path.name}"
    )
    print(
        f"Saved: {annotation_path.name}"
    )
    print(
        f"Saved: {duplicate_path.name}"
    )


if __name__ == "__main__":
    main()
