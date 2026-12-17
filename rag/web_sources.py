
"""Recherche Web facultative limitée aux sources institutionnelles."""

import os
import requests

from urllib.parse import urlparse


ALLOWED_DOMAINS = (
    "cnil.fr",
    "eur-lex.europa.eu",
    "edpb.europa.eu"
)


def is_official_url(url):

    try:
        parsed = urlparse(url)

        if parsed.scheme != "https":
            return False

        host = (parsed.hostname or "").lower()

        return any(
            host == domain or host.endswith("." + domain)
            for domain in ALLOWED_DOMAINS
        )

    except Exception:
        return False


def search_official_sources(query, max_results=5):

    key = os.getenv("TAVILY_API_KEY", "").strip()

    if not key:
        return [], (
            "Recherche Web non configurée "
            "(clé TAVILY_API_KEY absente)."
        )

    if not query or not query.strip():
        return [], "Recherche Web ignorée : question vide."

    max_results = max(1, min(int(max_results), 5))

    try:

        response = requests.post(
            "https://api.tavily.com/search",

            json={
                "api_key": key,
                "query": query,
                "search_depth": "basic",
                "max_results": max_results,
                "include_domains": list(ALLOWED_DOMAINS),
                "include_answer": False
            },

            timeout=(5, 15)
        )

        response.raise_for_status()

        results = response.json().get("results", [])

        output = []
        seen_urls = set()

        for item in results:

            url = item.get("url", "").strip()

            if not is_official_url(url):
                continue

            if url in seen_urls:
                continue

            content = item.get("content", "").strip()

            if not content:
                continue

            seen_urls.add(url)

            index = len(output) + 1

            output.append({
                "id": f"WEB-{index}",
                "chunk_id": f"WEB-{index}",
                "title": (
                    item.get("title")
                    or "Source institutionnelle"
                ),
                "text": content[:3500],
                "source": url,
                "article": "",
                "url": url,
                "source_type": "web"
            })

        if not output:
            return [], (
                "Aucun résultat institutionnel pertinent "
                "n'a été retourné."
            )

        return output, (
            "Recherche Web : sources institutionnelles filtrées."
        )

    except requests.exceptions.Timeout:

        return [], "Recherche Web interrompue : délai dépassé."

    except requests.exceptions.RequestException:

        return [], "Recherche Web indisponible : erreur réseau ou API."

    except Exception as exc:

        return [], (
            "Erreur pendant la recherche Web "
            f"({type(exc).__name__})."
        )
