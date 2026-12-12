
import json
import time
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "Dataset" / "news_dataset.json"
OUTPUT_DIR = BASE_DIR / "Embeddings"
OUTPUT_DIR.mkdir(exist_ok=True)

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDINGS_PATH = OUTPUT_DIR / "minilm_embeddings.npy"
IDS_PATH = OUTPUT_DIR / "message_ids.npy"

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    messages = json.load(file)

texts = [message["Text"] for message in messages]
ids = np.array([message["Id"] for message in messages], dtype=np.int64)

print(f"Loaded {len(messages)} messages.", flush=True)

model = SentenceTransformer(MODEL_NAME)

if EMBEDDINGS_PATH.exists() and IDS_PATH.exists():
    saved_ids = np.load(IDS_PATH)

    if np.array_equal(saved_ids, ids):
        embeddings = np.load(EMBEDDINGS_PATH)
        if embeddings.shape[0] != len(ids):
            raise ValueError("Saved embeddings count does not match dataset.")
        print("Using saved embeddings.", flush=True)
    else:
        raise ValueError(
            "Dataset IDs changed. Remove old embeddings before rebuilding."
        )
else:
    print("Generating embeddings...", flush=True)
    start = time.perf_counter()

    embeddings = model.encode(
        texts,
        batch_size=16,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True,
    )

    np.save(EMBEDDINGS_PATH, embeddings)
    np.save(IDS_PATH, ids)

    elapsed = time.perf_counter() - start
    print(f"Embeddings created in {elapsed:.2f} seconds.", flush=True)

print(f"Embedding matrix shape: {embeddings.shape}", flush=True)

query = input("\nEnter search query (Ukrainian): ").strip()

if query:
    query_embedding = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )[0]

    scores = embeddings @ query_embedding
    top_indices = np.argsort(scores)[::-1][:5]

    print("\nTop 5 semantic search results:\n")

    for rank, index in enumerate(top_indices, start=1):
        message = messages[int(index)]

        print(f"{rank}. ID: {message['Id']}")
        print(f"   Source: {message['Source']}")
        print(f"   Similarity: {scores[index]:.4f}")
        print(f"   Text: {message['Text'][:350]}")
        print("-" * 60)
