
"""Classement des passages avec un Cross-Encoder multilingue."""

from .config import RERANKER_MODEL


class CrossEncoderReranker:

    def __init__(self):
        self.model = None
        self.available = False
        self.error = None
        self._initialized = False

    def _load_model(self):
        if self._initialized:
            return
        self._initialized = True
        try:
            from sentence_transformers import CrossEncoder
            self.model = CrossEncoder(RERANKER_MODEL)
            self.available = True
        except Exception as exc:
            self.error = str(exc)
            self.available = False

    def rerank(self, query, candidates, top_k=4):

        if not candidates:
            return []

        # Le Cross-Encoder n'est chargé que pour une vraie recherche RGPD.
        self._load_model()

        if not self.available:
            # Repli sur le classement hybride RRF.
            ranked = sorted(
                candidates,
                key=lambda item: item.get("rrf_score", 0),
                reverse=True
            )

            return ranked[:top_k]

        try:
            pairs = [
                (query, item["text"])
                for item in candidates
            ]

            scores = self.model.predict(pairs)

            ranked = sorted(
                zip(candidates, scores),
                key=lambda pair: float(pair[1]),
                reverse=True
            )

            return [
                item | {
                    "rerank_score": round(float(score), 5)
                }
                for item, score in ranked[:top_k]
            ]

        except Exception as exc:
            self.error = str(exc)

            # Si le classement échoue, utiliser RRF.
            ranked = sorted(
                candidates,
                key=lambda item: item.get("rrf_score", 0),
                reverse=True
            )

            return ranked[:top_k]
