
"""Pipeline hybride PRIVACHECK : RAG documentaire et réponses générales."""

from .indexer import load_documents, chunk_documents
from .retrieval import HybridRetriever
from .reranker import CrossEncoderReranker
from .generator import generate_answer
from .config import TOP_K_FINAL
from .query_processing import rewrite_query, is_rgpd_related, correct_domain_typos
from .citation_validator import validate_citations
from .web_sources import search_official_sources


class RAGPipeline:

    def __init__(self):
        self.documents = load_documents()
        self.chunks = chunk_documents(self.documents)
        self.retriever = HybridRetriever(self.chunks)
        self.reranker = CrossEncoderReranker()

    def ask(self, question, use_local=True, use_web=False):

        question = (question or "").strip()

        if not question:
            return {
                "answer": "Veuillez saisir une question.",
                "references": [],
                "sources_count": 0,
                "mode": "empty-query",
                "retrieval": "Non exécutée",
                "reranker": "Non exécuté",
                "query_rewriting": "Non exécutée",
                "corrections": [],
                "corrected_question": "",
                "web_status": "Non exécutée",
                "citation_check": {
                    "checked": 0,
                    "invalid": [],
                    "valid": 0
                },
                "query": ""
            }

        # 1. Corriger d'abord les variantes connues, puis router la question.
        # Cela permet de reconnaître une question RGPD même si un terme-clé est mal saisi.
        pre_corrected, pre_corrections = correct_domain_typos(question)

        # 2. Identifier le type de question après correction locale.
        if not is_rgpd_related(pre_corrected):

            # 2. Question générale : LLM sans contexte documentaire
            answer, mode = generate_answer(pre_corrected, [])

            return {
                "answer": answer,
                "references": [],
                "sources_count": 0,
                "mode": "general-llm" if mode != "no-context" else mode,
                "retrieval": "Non exécutée (question générale)",
                "reranker": "Non exécuté",
                "query_rewriting": "Non exécutée",
                "corrections": pre_corrections,
                "corrected_question": pre_corrected if pre_corrections else "",
                "web_status": "Non exécutée",
                "citation_check": {
                    "checked": 0,
                    "invalid": [],
                    "valid": 0
                },
                "query": question
            }

        # 3. Question RGPD : normaliser et reformuler seulement si nécessaire
        normalized, rewrite_mode, corrections = rewrite_query(pre_corrected)
        corrections = pre_corrections + [c for c in corrections if c not in pre_corrections]

        candidates = []
        dense_enabled = False

        # 4. Recherche documentaire locale
        if use_local and self.chunks:
            candidates, dense_enabled = self.retriever.retrieve(
                normalized,
                k=TOP_K_FINAL
            )

        # 5. Recherche Web institutionnelle facultative
        web_status = "Recherche Web désactivée"

        if use_web:
            web_items, web_status = search_official_sources(normalized)
            candidates.extend(web_items)

        # 6. Classement des passages
        selected = (
            self.reranker.rerank(
                normalized,
                candidates,
                top_k=TOP_K_FINAL
            )
            if candidates else []
        )

        # 7. Génération de la réponse documentaire
        if not selected:

            answer = (
                "Je n'ai pas trouvé de passage suffisamment pertinent "
                "dans les documents disponibles pour répondre avec fiabilité. "
                "Ajoutez un document pertinent ou activez la recherche "
                "dans les sources institutionnelles."
            )

            mode = "no-context"

            citation_check = {
                "checked": 0,
                "invalid": [],
                "valid": 0
            }

        else:

            answer, mode = generate_answer(question, selected)

            answer, citation_check = validate_citations(
                answer,
                selected
            )

        # 8. Préparer les références
        refs = []

        for item in selected:
            refs.append({
                "id": item.get("id"),
                "chunk_id": item.get("chunk_id"),
                "title": item.get("title"),
                "source": item.get("source", "Corpus RGPD local"),
                "article": item.get("article", ""),
                "page": item.get("page", ""),
                "url": item.get("url", ""),
                "source_type": item.get("source_type", "local")
            })

        return {
            "answer": answer,
            "references": refs,
            "sources_count": len(refs),
            "mode": mode,
            "retrieval": (
                "BM25 + Dense + RRF"
                if dense_enabled
                else "BM25 + RRF (mode lexical)"
            ),
            "reranker": (
                "Cross-Encoder"
                if self.reranker.available
                else "classement RRF"
            ),
            "query_rewriting": rewrite_mode,
            "corrections": corrections,
            "corrected_question": normalized if corrections else "",
            "web_status": web_status,
            "citation_check": citation_check,
            "query": normalized
        }
