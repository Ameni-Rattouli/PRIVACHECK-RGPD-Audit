
"""Génération hybride : réponses générales et réponses documentaires RAG."""

import os
from pathlib import Path

import requests
from dotenv import load_dotenv


# ============================================================
# 1. CHARGEMENT DU FICHIER .ENV
# ============================================================

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT_DIR / ".env"

load_dotenv(ENV_FILE, override=True)


# ============================================================
# 2. PROMPT POUR LES QUESTIONS GENERALES
# ============================================================

GENERAL_SYSTEM_PROMPT = """
Tu es l'assistant intelligent de PRIVACHECK AI.

Ton rôle est de répondre aux questions générales des utilisateurs
sur différents sujets : cuisine, informatique, sciences,
technologie, apprentissage et vie quotidienne.

REGLES :
1. Réponds en français, de manière claire et naturelle.
2. Comprends l'intention de la question.
3. Donne des réponses utiles, précises et structurées.
4. Adapte le niveau de détail à la question.
5. Ne prétends pas avoir consulté des documents ou des sources
   que tu n'as pas réellement reçus.
6. Si tu ne connais pas une information, indique-le honnêtement.
7. Pour les questions juridiques RGPD, privilégie le mode
   documentaire lorsque des sources sont disponibles.
"""


# ============================================================
# 3. PROMPT POUR LE RAG DOCUMENTAIRE
# ============================================================

RAG_SYSTEM_PROMPT = """
Tu es l'assistant documentaire RGPD de PRIVACHECK.

REGLES OBLIGATOIRES :

1. Réponds en français, avec des explications claires et structurées.
2. Fonde les affirmations juridiques sur le CONTEXTE fourni.
3. N'invente jamais un article, une règle juridique ou une source.
4. Cite uniquement les références réellement présentes
   dans le contexte.
5. Si le contexte est insuffisant, indique clairement cette limite.
6. Distingue les obligations légales et les recommandations.
7. Synthétise les passages sans déformer leur contenu.
8. Ne prétends jamais avoir consulté une source absente du contexte.
9. Ne présente pas une hypothèse comme une obligation légale.
10. Fournis une réponse utile sans répéter inutilement les passages.

Ce service fournit une information documentaire
et non un avis juridique personnalisé.
"""


# ============================================================
# 4. CONSTRUCTION DU CONTEXTE DOCUMENTAIRE
# ============================================================

def build_context(passages, max_chars=16000):

    context_parts = []
    total_chars = 0

    for passage in passages:

        reference = (
            passage.get("article")
            or passage.get("id")
            or "Source non identifiée"
        )

        title = passage.get("title", "Document sans titre")
        content = passage.get("text", "").strip()

        if not content:
            continue

        block = (
            f"[{reference}]\n"
            f"Titre : {title}\n"
            f"Contenu : {content}"
        )

        remaining = max_chars - total_chars

        if remaining <= 0:
            break

        if len(block) > remaining:
            block = block[:remaining]

        context_parts.append(block)
        total_chars += len(block)

    return "\n\n".join(context_parts)


# ============================================================
# 5. GESTION DES ERREURS HTTP
# ============================================================

def get_http_error_message(response):

    status_code = response.status_code

    messages = {
        400: "Requête incorrecte. Vérifiez les paramètres envoyés.",
        401: "Clé API invalide ou non autorisée. Vérifiez LLM_API_KEY.",
        403: "Accès refusé. Vérifiez les autorisations du compte API.",
        404: "Modèle ou endpoint introuvable. Vérifiez LLM_MODEL et LLM_BASE_URL.",
        429: "Quota API dépassé ou limite de requêtes atteinte.",
        500: "Erreur interne du fournisseur IA.",
        502: "Le fournisseur IA rencontre un problème temporaire.",
        503: "Le service IA est temporairement indisponible."
    }

    default_message = messages.get(
        status_code,
        f"Erreur HTTP {status_code}."
    )

    try:

        data = response.json()
        error = data.get("error", {})

        if isinstance(error, dict):

            api_message = error.get("message")

            if api_message and status_code not in (401, 403):

                return (
                    f"HTTP {status_code} : "
                    f"{str(api_message)[:250]}"
                )

    except (ValueError, AttributeError):
        pass

    return f"HTTP {status_code} : {default_message}"


# ============================================================
# 6. APPEL DU MODELE IA
# ============================================================

def call_llm(messages):

    api_key = os.getenv("LLM_API_KEY", "").strip()

    base_url = os.getenv(
        "LLM_BASE_URL",
        "https://api.openai.com/v1"
    ).strip().rstrip("/")

    model = os.getenv("LLM_MODEL", "").strip()

    # DIAGNOSTIC : aucune clé secrète n'est affichée
    print("\n========== PRIVACHECK IA DEBUG ==========")
    print("DEBUG ENV FILE =", str(ENV_FILE))
    print("DEBUG ENV EXISTS =", ENV_FILE.exists())
    print("DEBUG API URL =", repr(base_url))
    print("DEBUG API KEY =", "CONFIGUREE" if api_key else "ABSENTE")
    print("DEBUG MODEL =", repr(model))
    print("=========================================\n")

    # Vérification de la configuration
    if not api_key or not model:
        return None, "missing-credentials"

    if not base_url:
        return None, "missing-base-url"

    if "platform.openai.com/api-keys" in base_url:
        return None, "invalid-base-url"

    # Construction de l'endpoint
    endpoint = base_url + "/chat/completions"

    try:

        response = requests.post(
            endpoint,

            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },

            json={
                "model": model,
                "temperature": 0.2,
                "max_tokens": int(os.getenv("LLM_MAX_TOKENS", "1200")),
                "messages": messages
            },

            timeout=(10, 60)
        )

        if not response.ok:
            return None, get_http_error_message(response)

        try:
            data = response.json()

        except ValueError:
            return None, "Réponse JSON invalide du fournisseur IA."

        choices = data.get("choices", [])

        if not choices:
            return None, "Le fournisseur IA n'a retourné aucun résultat."

        message = choices[0].get("message", {})
        answer = message.get("content")

        if not isinstance(answer, str) or not answer.strip():
            return None, "La réponse du modèle est vide ou invalide."

        return answer.strip(), "success"

    except requests.exceptions.Timeout:

        return None, "Timeout : le fournisseur IA n'a pas répondu à temps."

    except requests.exceptions.ConnectionError:

        return None, "Erreur de connexion : vérifiez Internet et l'adresse API."

    except requests.exceptions.RequestException as exc:

        return None, f"Erreur de requête : {type(exc).__name__}"

    except Exception as exc:

        return None, f"Erreur inattendue : {type(exc).__name__}"


# ============================================================
# 7. GENERATION DES REPONSES
# ============================================================

def generate_answer(question, passages=None):

    passages = passages or []

    # --------------------------------------------------------
    # MODE GENERAL : AUCUN DOCUMENT OBLIGATOIRE
    # --------------------------------------------------------

    if not passages:

        messages = [
            {
                "role": "system",
                "content": GENERAL_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": question
            }
        ]

        answer, status = call_llm(messages)

        if answer is not None:
            return answer, "llm-general"

        if status == "missing-credentials":

            return (
                "La génération des réponses générales nécessite "
                "une configuration du modèle IA. "
                "Veuillez vérifier LLM_API_KEY et LLM_MODEL "
                "dans le fichier .env."
            ), "llm-not-configured"

        if status in ("invalid-base-url", "missing-base-url"):

            return (
                "L'adresse de l'API est incorrecte. "
                "Pour OpenAI, utilisez : "
                "https://api.openai.com/v1"
            ), "llm-error"

        return (
            "Le service de génération IA est momentanément "
            f"indisponible. Détail : {status}"
        ), "llm-error"

    # --------------------------------------------------------
    # MODE RAG : UTILISATION DES DOCUMENTS RECUPERES
    # --------------------------------------------------------

    context = build_context(passages)

    if not context.strip():

        return (
            "Les passages retrouvés ne contiennent pas de texte "
            "exploitable pour répondre à votre question."
        ), "no-context"

    messages = [
        {
            "role": "system",
            "content": RAG_SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": (
                f"QUESTION :\n{question}\n\n"
                f"CONTEXTE DOCUMENTAIRE :\n{context}\n\n"
                "Réponds à la question en utilisant les sources "
                "fournies et en citant leurs références."
            )
        }
    ]

    answer, status = call_llm(messages)

    if answer is not None:
        return answer, "llm-grounded"

    if status == "missing-credentials":
        return extractive_fallback(passages), "extractive-fallback"

    return (
        extractive_fallback(passages)
        + "\n\n[Information : génération IA indisponible. "
        + f"Mode documentaire de secours ({status}).]"
    ), "extractive-fallback"


# ============================================================
# 8. REPONSE DOCUMENTAIRE DE SECOURS
# ============================================================

def extractive_fallback(passages):

    lines = [
        "Voici les passages retrouvés dans les sources "
        "qui peuvent éclairer votre question :"
    ]

    for passage in passages:

        title = passage.get("title", "Document")

        reference = (
            passage.get("article")
            or passage.get("id")
            or "Référence non identifiée"
        )

        content = passage.get("text", "").strip()

        if content:

            lines.append(
                f"\n• {title} ({reference})\n{content}"
            )

    lines.append(
        "\nCette réponse est une restitution documentaire "
        "des sources retrouvées et non un avis juridique personnalisé."
    )

    return "\n".join(lines)
