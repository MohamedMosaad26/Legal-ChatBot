import faiss
import numpy as np
import pandas as pd
from pyarabic import araby
from sentence_transformers import SentenceTransformer

from src import config


class LegalRetriever:
    def __init__(self):
        self.articles = pd.read_csv(config.ARTICLES_CSV).to_dict("records")
        self.index = faiss.read_index(str(config.FAISS_INDEX))
        try:
            self.embedder = SentenceTransformer(config.EMBEDDING_MODEL, local_files_only=True)
        except Exception:
            self.embedder = SentenceTransformer(config.EMBEDDING_MODEL)

    def search(self, question, top_k=config.TOP_K):
        question = araby.normalize_alef(araby.strip_tatweel(araby.strip_tashkeel(question)))
        query_vector = self.embedder.encode(
            ["query: " + question],
            normalize_embeddings=True,
        )
        query_vector = np.asarray(query_vector, dtype="float32")
        _, indices = self.index.search(query_vector, top_k)
        return [self.articles[i] for i in indices[0] if i >= 0]
