
import json
import pickle
import time

from pathlib import Path
from threading import Lock

import numpy as np

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "Dataset" / "news_dataset.json"

EMBEDDINGS_DIR = BASE_DIR / "Embeddings"


MODEL_CONFIGS = {
    "MiniLM": {
        "model_name": (
            "sentence-transformers/"
            "paraphrase-multilingual-MiniLM-L12-v2"
        ),
        "embeddings_file": "minilm_embeddings.npy",
        "ids_file": "message_ids.npy",
        "query_prefix": ""
    },

    "E5-small": {
        "model_name": "intfloat/multilingual-e5-small",
        "embeddings_file": "e5_small_embeddings.npy",
        "ids_file": "e5_small_message_ids.npy",
        "query_prefix": "query: "
    },

    "E5-base": {
        "model_name": "intfloat/multilingual-e5-base",
        "embeddings_file": "e5_base_embeddings.npy",
        "ids_file": "e5_base_message_ids.npy",
        "query_prefix": "query: "
    },

    "BGE-M3": {
        "model_name": "BAAI/bge-m3",
        "embeddings_file": "bge_m3_embeddings.npy",
        "ids_file": "bge_m3_message_ids.npy",
        "query_prefix": ""
    }
}



app = FastAPI(
    title="Contextual Search API",
    description=(
        "Сервіс семантичного та лексичного пошуку "
        "інформаційних повідомлень"
    ),
    version="1.0.0"
)



with open(DATASET_PATH, "r", encoding="utf-8") as file:
    messages = json.load(file)

dataset_ids = np.array(
    [message["Id"] for message in messages],
    dtype=np.int64
)



loaded_models = {}

model_lock = Lock()

for method, config in MODEL_CONFIGS.items():

    embeddings_path = (
        EMBEDDINGS_DIR / config["embeddings_file"]
    )

    ids_path = (
        EMBEDDINGS_DIR / config["ids_file"]
    )

    if not embeddings_path.exists():
        raise RuntimeError(
            f"Embeddings file not found: {embeddings_path}"
        )

    if not ids_path.exists():
        raise RuntimeError(
            f"Message IDs file not found: {ids_path}"
        )

    embeddings = np.load(embeddings_path)

    saved_ids = np.load(ids_path)

    if not np.array_equal(dataset_ids, saved_ids):
        raise RuntimeError(
            f"Dataset IDs mismatch for {method}."
        )
    
    if embeddings.ndim != 2:
        raise RuntimeError(
            f"Invalid embeddings dimensions for {method}."
        )

    if embeddings.shape[0] != len(messages):
        raise RuntimeError(
            f"Embeddings count mismatch for {method}."
        )

    loaded_models[method] = {
        "model": None,
        "embeddings": embeddings,
        "config": config
    }



with open(
    EMBEDDINGS_DIR / "tfidf_vectorizer.pkl",
    "rb"
) as file:

    tfidf_vectorizer = pickle.load(file)


with open(
    EMBEDDINGS_DIR / "tfidf_matrix.pkl",
    "rb"
) as file:

    tfidf_matrix = pickle.load(file)


with open(
    EMBEDDINGS_DIR / "tfidf_ids.json",
    "r",
    encoding="utf-8"
) as file:

    tfidf_ids = np.array(
        json.load(file),
        dtype=np.int64
    )



if not np.array_equal(dataset_ids, tfidf_ids):
    raise RuntimeError(
        "Dataset IDs mismatch for TF-IDF."
    )


if tfidf_matrix.shape[0] != len(messages):
    raise RuntimeError(
        "TF-IDF matrix rows count mismatch."
    )


available_methods = list(loaded_models.keys()) + ["TF-IDF"]

print(
    f"Search API ready: {len(messages)} messages, "
    f"methods: {available_methods}",
    flush=True
)



class SearchRequest(BaseModel):

    query: str = Field(min_length=1)

    top_k: int = Field(
        default=10,
        ge=1,
        le=100
    )

    method: str = "E5-base"

    allowed_ids: list[int] | None = None

    evaluation_mode: bool = False


@app.get("/health")
def health():

    return {
        "status": "ok",
        "messages": len(messages),
        "methods": available_methods
    }



@app.post("/search")
def search(request: SearchRequest):

    query = request.query.strip()


    if not query:
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )


    if request.method not in available_methods:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported search method: "
                f"{request.method}"
            )
        )

    start = time.perf_counter()


    if request.method == "TF-IDF":

        query_vector = tfidf_vectorizer.transform(
            [query]
        )

        scores = (
            tfidf_matrix @ query_vector.T
        ).toarray().ravel()

        min_similarity = 0.0


    else:

        selected = loaded_models[request.method]

        config = selected["config"]


        with model_lock:

            if selected["model"] is None:

                selected["model"] = SentenceTransformer(
                    config["model_name"]
                )

            model = selected["model"]


            prepared_query = (
                config["query_prefix"] + query
            )


            query_embedding = model.encode(
                [prepared_query],
                normalize_embeddings=True,
                convert_to_numpy=True
            )[0]

        embeddings = selected["embeddings"]


        if embeddings.shape[1] != query_embedding.shape[0]:

            raise HTTPException(
                status_code=500,
                detail=(
                    f"Embedding dimension mismatch "
                    f"for {request.method}."
                )
            )


        scores = embeddings @ query_embedding


        min_similarity = None

    if request.allowed_ids is not None:

        candidate_indices = np.flatnonzero(
            np.isin(
                dataset_ids,
                request.allowed_ids
            )
        )

    else:

        candidate_indices = np.arange(
            len(dataset_ids)
        )

    top_indices = candidate_indices[
        np.argsort(
            scores[candidate_indices]
        )[::-1]
    ]


    results = []

    for index in top_indices:

        similarity = float(scores[index])

       
        if not request.evaluation_mode:

            if (
                request.method == "TF-IDF"
                and similarity <= 0
            ):
                break

        results.append({
            "id": int(dataset_ids[index]),
            "similarity": round(similarity, 4)
        })

        if len(results) >= request.top_k:
            break


    elapsed_ms = (
        time.perf_counter() - start
    ) * 1000


    return {
        "method": request.method,

        "search_time_ms": round(
            elapsed_ms,
            2
        ),

        "min_similarity": (
            None
            if request.evaluation_mode
            else min_similarity
        ),

        "evaluation_mode": request.evaluation_mode,

        "results": results
    }
