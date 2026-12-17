"""Normalisation, correction prudente et routage des questions PRIVACHECK."""
import os
import re
import unicodedata
import requests

# Variantes fréquentes rencontrées dans les questions en français.
# Les corrections sont volontairement limitées aux erreurs connues.
ALIASES = {
    "rgpd": ["rgpf", "rgpdg", "rgpdd"],
    "gdpr": ["gdrp"],
    "dpo": ["dpô", "dpoo"],
    "cnil": ["cnill"],
    "droit": ["droi", "drois", "soroa"],
    "données personnelles": [
        "donnees personelles", "données personelles", "donnees personnelles",
        "donnée personnelle", "donnee personelle"
    ],
    "sous-traitant": ["sous traitant", "sous-traitans", "sous traitans"],
    "consentement": ["consentemant", "consentementt", "consentemnt"],
    "effacement": ["éffacement", "effacment"],
    "confidentialité": ["confidentialite", "confidencialité"],
}

STRONG_DOMAIN_TERMS = [
    "rgpd", "gdpr", "cnil", "dpo", "délégué à la protection des données",
    "donnees personnelles", "données personnelles", "vie privée",
    "protection des données", "privacy policy", "politique de confidentialité",
    "base légale", "base juridique", "responsable du traitement", "sous-traitant",
    "droit à l'effacement", "droit d'accès", "droit de rectification",
    "droit d'opposition", "droit à la portabilité", "consentement au traitement",
    "registre des traitements", "violation de données", "notification de violation",
    "durée de conservation", "finalité du traitement", "article du rgpd",
    "droit des données", "droit sur les données", "droit à la vie privée"
]

CONTEXT_TERMS = {
    "donnée", "données", "personnelle", "personnelles", "traitement", "traitements",
    "consentement", "effacement", "rectification", "opposition", "portabilité",
    "conservation", "collecte", "confidentialité", "licéité", "transparence",
    "notification", "cookies", "registre", "responsable", "utilisateur", "finalité",
    "sécurité", "accès", "protection", "droit", "droits", "juridique", "article"
}

LEGAL_CONTEXT_TERMS = {
    "entreprise", "organisation", "client", "employé", "utilisateur", "personne",
    "information", "droit", "droits", "légal", "juridique", "article", "traitement",
    "collecte", "conserver", "supprimer", "utiliser", "consentement", "personnel",
    "personnelle", "personnelles", "donnée", "données", "vie", "privée"
}

PROTECTED_TERMS = {
    "rgpd", "gdpr", "cnil", "dpo", "bm25", "llm", "rag", "api", "cookies",
    "chroma", "fastapi", "données", "donnée", "personnelles", "personnelle",
    "traitement", "sous-traitant", "consentement", "effacement", "portabilité",
    "rectification", "opposition", "licéité", "finalité", "confidentialité",
    "reranker", "crossencoder", "embedding", "embeddings", "privacheck"
}
_spellchecker = None


def _spell_correct_french(text):
    """Correction locale de fautes françaises courantes (sans toucher au vocabulaire protégé)."""
    global _spellchecker
    try:
        if _spellchecker is None:
            from spellchecker import SpellChecker
            _spellchecker = SpellChecker(language="fr", distance=2)
    except Exception:
        return text, []

    changes = []
    pattern = re.compile(r"(?<![\w])([A-Za-zÀ-ÿ]{4,})(?![\w])")

    def replace(match):
        token = match.group(1)
        lower = token.lower()
        if lower in PROTECTED_TERMS or token.isupper():
            return token
        if lower in _spellchecker:
            return token
        suggestion = _spellchecker.correction(lower)
        if not suggestion or suggestion == lower:
            return token
        # Éviter les corrections hasardeuses de mots longs ou spécialisés.
        if abs(len(suggestion) - len(lower)) > 2:
            return token
        changes.append({"from": token, "to": suggestion})
        return suggestion.capitalize() if token[0].isupper() else suggestion

    return pattern.sub(replace, text), changes


def normalize_text(text):
    text = (text or "").lower().strip()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s'-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def correct_domain_typos(question):
    corrected = re.sub(r"\s+", " ", (question or "")).strip()
    changes = []
    for target, variants in ALIASES.items():
        for variant in variants:
            pattern = re.compile(r"(?<!\w)" + re.escape(variant) + r"(?!\w)", re.IGNORECASE)
            if pattern.search(corrected):
                corrected = pattern.sub(target, corrected)
                changes.append({"from": variant, "to": target})
    corrected, spell_changes = _spell_correct_french(corrected)
    changes.extend(spell_changes)
    return corrected, changes


def is_rgpd_related(question):
    q = normalize_text(question)
    if not q:
        return False
    for term in STRONG_DOMAIN_TERMS:
        t = normalize_text(term)
        if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", q):
            return True
    words = set(q.split())
    return bool(words.intersection(CONTEXT_TERMS) and words.intersection(LEGAL_CONTEXT_TERMS))


def rewrite_query(question):
    """Corrige localement; n'appelle le LLM que si une correction est nécessaire.

    Cette stratégie évite un appel API supplémentaire pour chaque question RGPD
    correctement formulée, ce qui réduit la latence.
    """
    q, changes = correct_domain_typos(question)
    if not q:
        return q, "normalisation locale", changes

    if not changes or os.getenv("RAG_LLM_QUERY_REWRITE", "true").lower() not in {"1", "true", "yes", "oui"}:
        return q, "normalisation locale (sans appel LLM supplémentaire)", changes

    key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()
    base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    if not key or not model:
        return q, "correction locale", changes

    try:
        response = requests.post(
            base + "/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0,
                "max_tokens": 120,
                "messages": [
                    {"role": "system", "content": (
                        "Corrige les fautes évidentes et reformule cette question en une requête "
                        "documentaire courte en français. Préserve strictement le sens et les "
                        "termes juridiques. Ne réponds pas. Retourne uniquement la requête corrigée. "
                        "Si un mot est ambigu, conserve-le plutôt que d'inventer."
                    )},
                    {"role": "user", "content": q}
                ]
            },
            timeout=(3, 8)
        )
        response.raise_for_status()
        rewritten = response.json()["choices"][0]["message"]["content"].strip()
        if rewritten:
            return rewritten, "correction contextuelle + réécriture LLM", changes
    except Exception:
        pass
    return q, "correction locale (LLM indisponible)", changes
