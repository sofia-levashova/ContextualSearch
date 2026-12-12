
import csv
import json
import random
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

BASE_DIR = Path(__file__).resolve().parent.parent
EVAL_DIR = BASE_DIR / "Evaluation"
API_URL = "http://127.0.0.1:8000/search"

METHODS = [
    "TF-IDF",
    "MiniLM",
    "E5-small",
    "E5-base",
    "BGE-M3"
]

TOP_K = 40


def search(query, method):
    payload = json.dumps({
        "query": query,
        "method": method,
        "top_k": TOP_K,
        "evaluation_mode": True
    }).encode("utf-8")

    request = Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urlopen(request, timeout=180) as response:
        return json.load(response)


def normalize_text(text):
    return " ".join(str(text).split()).casefold()


def main():
    EVAL_DIR.mkdir(exist_ok=True)

    with open(EVAL_DIR / "queries.json", encoding="utf-8-sig") as f:
        queries = json.load(f)

    with open(
        BASE_DIR / "Dataset" / "news_dataset.json",
        encoding="utf-8"
    ) as f:
        messages = json.load(f)

    message_by_id = {
        int(message["Id"]): message
        for message in messages
    }

    all_results = []
    annotation_rows = []
    seen_pairs = set()

    # Warm up models before collecting results.
    print("Warming up models...", flush=True)

    for method in METHODS:
        search(queries[0]["query"], method)
        print(f"Ready: {method}", flush=True)

    print("\nCollecting search results...", flush=True)

    for query_item in queries:
        query_id = query_item["id"]
        query_text = query_item["query"]

        print(f"\n{query_id}: {query_text}", flush=True)

        for method in METHODS:
            response = search(query_text, method)

            for rank, result in enumerate(
                response["results"], start=1
            ):
                doc_id = int(result["id"])

                all_results.append({
                    "query_id": query_id,
                    "query": query_text,
                    "method": method,
                    "rank": rank,
                    "document_id": doc_id,
                    "similarity": result["similarity"],
                    "search_time_ms": response["search_time_ms"]
                })

                message = message_by_id[doc_id]
                text = message.get("Text") or ""
                text_key = normalize_text(text)

                # Avoid repeated annotation of identical text
                pair = (query_id, text_key)

                if pair not in seen_pairs:
                    seen_pairs.add(pair)

                    annotation_rows.append({
                        "query_id": query_id,
                        "query": query_text,
                        "document_id": doc_id,
                        "text": text,
                        "relevance": ""
                    })

            print(
                f"  {method}: "
                f"{len(response['results'])} results",
                flush=True
            )

    # Shuffle annotation rows without model names
    random.Random(42).shuffle(annotation_rows)

    with open(
        EVAL_DIR / "search_results.csv",
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "query_id", "query", "method",
                "rank", "document_id",
                "similarity", "search_time_ms"
            ]
        )
        writer.writeheader()
        writer.writerows(all_results)

    with open(
        EVAL_DIR / "relevance_annotation.csv",
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "query_id", "query",
                "document_id", "text", "relevance"
            ]
        )
        writer.writeheader()
        writer.writerows(annotation_rows)

    print("\nDONE!", flush=True)
    print(
        f"Search results: {len(all_results)}",
        flush=True
    )
    print(
        f"Unique documents to annotate: "
        f"{len(annotation_rows)}",
        flush=True
    )
    print(
        f"Files saved in: {EVAL_DIR}",
        flush=True
    )


if __name__ == "__main__":
    try:
        main()
    except (URLError, HTTPError) as error:
        print(f"\nAPI connection error: {error}")
    except Exception as error:
        print(f"\nERROR: {error}")
        raise
