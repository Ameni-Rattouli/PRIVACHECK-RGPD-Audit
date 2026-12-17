
"""Recherche hybride : BM25 + Dense Retrieval + Reciprocal Rank Fusion."""

import os
import re
import math
import hashlib
from pathlib import Path
import numpy as np

from collections import Counter, defaultdict
from .config import (
    EMBEDDING_MODEL,
    TOP_K_DENSE,
    TOP_K_SPARSE,
    RRF_K
)

STOP = set("""
les des une un dans pour par avec sur est sont cette ces aux du de la
le et ou en au d l a the of and to in for on an is are this that
""".split())

DENSE_MIN_SCORE = float(os.getenv("RAG_DENSE_MIN_SCORE", "0.35"))


def tokenize(text):
    tokens = re.findall(
        r"[a-zA-ZÀ-ÿ0-9]{2,}",
        (text or "").lower()
    )
    return [token for token in tokens if token not in STOP]


class HybridRetriever:

    def __init__(self, chunks):

        self.chunks = chunks
        self._model = None
        self._embeddings = None

        # Préparation de l'index lexical une seule fois.
        self.tokenized_docs = [
            tokenize(item.get("title", "") + " " + item.get("text", ""))
            for item in self.chunks
        ]

        self.doc_lengths = [
            len(doc) for doc in self.tokenized_docs
        ]

        self.n_docs = len(self.tokenized_docs)

        self.avg_doc_length = (
            sum(self.doc_lengths) / self.n_docs
            if self.n_docs else 0
        )

        self.document_frequency = Counter(
            token
            for doc in self.tokenized_docs
            for token in set(doc)
        )

        self.dense_available = False
        self.dense_error = None
        self._dense_initialized = False

        # Le modèle dense est chargé à la demande : les questions générales
        # n'ont donc pas à attendre le téléchargement/chargement des embeddings.

    def _prepare_dense(self):

        if self._dense_initialized:
            return
        self._dense_initialized = True

        if not self.chunks:
            return

        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(EMBEDDING_MODEL)

            # Cache persistant : évite de recalculer les vecteurs de plus de
            # 300 pages à chaque redémarrage de l'application.
            fingerprint = hashlib.sha256()
            fingerprint.update(EMBEDDING_MODEL.encode("utf-8"))
            for item in self.chunks:
                fingerprint.update(item.get("chunk_id", "").encode("utf-8"))
                fingerprint.update(item.get("text", "").encode("utf-8"))
            cache_dir = Path(__file__).resolve().parents[1] / ".cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file = cache_dir / f"embeddings_{fingerprint.hexdigest()[:20]}.npy"

            if cache_file.exists():
                self._embeddings = np.load(cache_file, mmap_mode=None)
            else:
                vectors = self._model.encode(
                    [item["text"] for item in self.chunks],
                    normalize_embeddings=True,
                    show_progress_bar=False,
                    batch_size=64
                )
                self._embeddings = np.asarray(vectors, dtype=np.float32)
                np.save(cache_file, self._embeddings)

            self._embeddings = np.asarray(self._embeddings, dtype=np.float32)
            self.dense_available = True

        except Exception as exc:
            self.dense_available = False
            self.dense_error = str(exc)

    def sparse_search(self, query, k=TOP_K_SPARSE):

        query_tokens = set(tokenize(query))
        scored = []

        if not query_tokens or not self.n_docs:
            return []

        for index, doc in enumerate(self.tokenized_docs):

            term_frequency = Counter(doc)
            doc_length = self.doc_lengths[index]
            score = 0.0

            for term in query_tokens:

                frequency = term_frequency[term]

                if frequency == 0:
                    continue

                df = self.document_frequency[term]

                idf = math.log(
                    1 + (
                        self.n_docs - df + 0.5
                    ) / (
                        df + 0.5
                    )
                )

                denominator = (
                    frequency
                    + 1.2 * (
                        0.25
                        + 0.75 * doc_length / max(
                            self.avg_doc_length, 1
                        )
                    )
                )

                score += idf * (
                    frequency * 2.2
                ) / denominator

            if score > 0:
                scored.append((index, score))

        scored.sort(
            key=lambda item: item[1],
            reverse=True
        )

        return [
            self.chunks[index] | {
                "sparse_score": round(score, 5)
            }
            for index, score in scored[:k]
        ]

    def dense_search(self, query, k=TOP_K_DENSE):

        if not self._dense_initialized:
            self._prepare_dense()

        if not self.dense_available or not query.strip():
            return []

        query_embedding = self._model.encode(
            [query],
            normalize_embeddings=True,
            show_progress_bar=False
        )[0]

        scores = self._embeddings @ query_embedding

        # Ne conserver que les passages ayant une similarité suffisante.
        indices = np.argsort(scores)[::-1]

        results = []

        for index in indices:

            score = float(scores[index])

            if score < DENSE_MIN_SCORE:
                break

            results.append(
                self.chunks[int(index)] | {
                    "dense_score": round(score, 5)
                }
            )

            if len(results) >= k:
                break

        return results

    def retrieve(self, query, k=4):

        sparse_results = self.sparse_search(query)
        dense_results = self.dense_search(query)

        # Si le modèle dense est indisponible, conserver BM25.
        if not self.dense_available:
            dense_results = []

        ranks = defaultdict(float)
        documents_by_id = {}

        # Reciprocal Rank Fusion.
        for results in (sparse_results, dense_results):

            for rank, item in enumerate(results, start=1):

                chunk_id = item["chunk_id"]

                ranks[chunk_id] += 1 / (RRF_K + rank)

                if chunk_id in documents_by_id:
                    documents_by_id[chunk_id].update(item)
                else:
                    documents_by_id[chunk_id] = item.copy()

        ordered_ids = sorted(
            ranks,
            key=lambda chunk_id: ranks[chunk_id],
            reverse=True
        )

        selected = [
            documents_by_id[chunk_id] | {
                "rrf_score": round(ranks[chunk_id], 6)
            }
            for chunk_id in ordered_ids[:max(k, 8)]
        ]

        return selected, self.dense_available
