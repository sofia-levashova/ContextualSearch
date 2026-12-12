
import json
import pickle
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "Dataset" / "news_dataset.json"
OUTPUT_DIR = BASE_DIR / "Embeddings"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("Loading dataset...", flush=True)

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    messages = json.load(file)

texts = [
    (message.get("Text") or "").strip()
    for message in messages
]

ids = [int(message["Id"]) for message in messages]

print(f"Loaded {len(texts)} messages.", flush=True)
print("Generating TF-IDF representations...", flush=True)

vectorizer = TfidfVectorizer(
    lowercase=True,
    analyzer="char",
    ngram_range=(3, 5),
    min_df=2,
    max_features=100000,
    sublinear_tf=True,
    norm="l2"
)

matrix = vectorizer.fit_transform(texts)

with open(OUTPUT_DIR / "tfidf_vectorizer.pkl", "wb") as file:
    pickle.dump(vectorizer, file)

with open(OUTPUT_DIR / "tfidf_matrix.pkl", "wb") as file:
    pickle.dump(matrix, file)

with open(OUTPUT_DIR / "tfidf_ids.json", "w", encoding="utf-8") as file:
    json.dump(ids, file)

print("TF-IDF representations created successfully!")
print(f"Matrix shape: {matrix.shape}")
print("TF-IDF files saved in Embeddings folder.")
