
"""Validation des références citées dans les réponses PRIVACHECK."""

import re
import unicodedata


def normalize_reference(value):

    if not value:
        return ""

    value = str(value).strip().lower()

    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    value = re.sub(r"\s+", " ", value)

    value = re.sub(r"[^\w\s.-]", "", value)

    return value.strip()


def validate_citations(answer, passages):

    answer = answer or ""

    allowed = set()

    for passage in passages:

        values = [
            passage.get("article"),
            passage.get("id"),
            passage.get("title")
        ]

        for value in values:

            normalized = normalize_reference(value)

            if normalized:
                allowed.add(normalized)

    cited = re.findall(
        r"\[([^\]]{2,100})\]",
        answer
    )

    invalid = []
    valid = []

    for citation in cited:

        normalized = normalize_reference(citation)

        if normalized in allowed:
            valid.append(citation)
        else:
            invalid.append(citation)

    if invalid:

        warning = (
            "\n\n**Note de vérification :** "
            "certaines références citées ne correspondent "
            "pas exactement aux références des sources récupérées : "
            + ", ".join(invalid)
            + ". Vérifiez-les dans les documents originaux."
        )

        answer += warning

    return answer, {
        "checked": len(cited),
        "invalid": invalid,
        "valid": len(valid)
    }
