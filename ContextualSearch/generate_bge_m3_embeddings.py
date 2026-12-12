
import json
import time
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "Dataset" / "news_dataset.json"
OUTPUT_DIR = BASE_DIR / "Embeddings"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("Loading dataset...", flush=True)

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    messages = json.load(file)

texts = [str(message["Text"] or "") for message in messages]
ids = np.array([message["Id"] for message in messages], dtype=np.int64)

print(f"Loaded {len(messages)} messages.", flush=True)

print("Loading BGE-M3 model...", flush=True)

model = SentenceTransformer("BAAI/bge-m3")

print("Generating BGE-M3 embeddings...", flush=True)

start = time.perf_counter()

embeddings = model.encode(
    texts,
    batch_size=4,
    show_progress_bar=True,
    normalize_embeddings=True,
    convert_to_numpy=True
)

elapsed = time.perf_counter() - start

np.save(OUTPUT_DIR / "bge_m3_embeddings.npy", embeddings)
np.save(OUTPUT_DIR / "bge_m3_message_ids.npy", ids)

print(f"Embeddings created in {elapsed:.2f} seconds.")
print(f"Embedding matrix shape: {embeddings.shape}")
print("BGE-M3 embeddings are ready!")
