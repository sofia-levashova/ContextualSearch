
import json
import time
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "Dataset" / "news_dataset.json"
EMBEDDINGS_DIR = BASE_DIR / "Embeddings"

EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)

print("Loading dataset...", flush=True)

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    messages = json.load(file)

ids = np.array(
    [message["Id"] for message in messages],
    dtype=np.int64
)

texts = [
    "passage: " + str(message.get("Text") or "")
    for message in messages
]

print(f"Loaded {len(messages)} messages.", flush=True)

print("Loading E5-base model...", flush=True)

model = SentenceTransformer(
    "intfloat/multilingual-e5-base"
)

print("Generating E5-base embeddings...", flush=True)

start = time.perf_counter()

embeddings = model.encode(
    texts,
    batch_size=8,
    show_progress_bar=True,
    normalize_embeddings=True,
    convert_to_numpy=True
)

elapsed = time.perf_counter() - start

np.save(
    EMBEDDINGS_DIR / "e5_base_embeddings.npy",
    embeddings
)

np.save(
    EMBEDDINGS_DIR / "e5_base_message_ids.npy",
    ids
)

print(f"E5-base embeddings created in {elapsed:.2f} seconds.")
print(f"Embedding matrix shape: {embeddings.shape}")
print("E5-base embeddings are ready!")
