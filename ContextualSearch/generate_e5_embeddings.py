
import json
import time
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "Dataset" / "news_dataset.json"
OUTPUT_DIR = BASE_DIR / "Embeddings"
OUTPUT_DIR.mkdir(exist_ok=True)

EMBEDDINGS_PATH = OUTPUT_DIR / "e5_small_embeddings.npy"
IDS_PATH = OUTPUT_DIR / "e5_small_message_ids.npy"

MODEL_NAME = "intfloat/multilingual-e5-small"

print("Loading dataset...", flush=True)

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    messages = json.load(file)

texts = [
    "passage: " + message["Text"]
    for message in messages
]

ids = np.array(
    [message["Id"] for message in messages],
    dtype=np.int64
)

print(f"Loaded {len(messages)} messages.", flush=True)

print("Loading E5-small model...", flush=True)

model = SentenceTransformer(MODEL_NAME)

if EMBEDDINGS_PATH.exists() and IDS_PATH.exists():
    saved_ids = np.load(IDS_PATH)

    if np.array_equal(saved_ids, ids):
        embeddings = np.load(EMBEDDINGS_PATH)

        if embeddings.shape[0] != len(ids):
            raise ValueError(
                "Saved embeddings count does not match dataset."
            )

        print("Using saved E5-small embeddings.", flush=True)
    else:
        raise ValueError(
            "Dataset IDs changed. Remove old E5-small embeddings before rebuilding."
        )
else:
    print("Generating E5-small embeddings...", flush=True)

    start = time.perf_counter()

    embeddings = model.encode(
        texts,
        batch_size=16,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    np.save(EMBEDDINGS_PATH, embeddings)
    np.save(IDS_PATH, ids)

    elapsed = time.perf_counter() - start

    print(
        f"E5-small embeddings created in {elapsed:.2f} seconds.",
        flush=True
    )

print(
    f"Embedding matrix shape: {embeddings.shape}",
    flush=True
)

print("E5-small embeddings are ready!", flush=True)
