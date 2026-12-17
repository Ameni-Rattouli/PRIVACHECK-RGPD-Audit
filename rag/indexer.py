"""Chargement et découpage du corpus RGPD avec conservation des sources."""
import json
import re
from pathlib import Path
from .config import CORPUS_FILE, DOCS_DIR


def _base_record(doc_id, title, text, source, article="", language="fr", **extra):
    return {
        "id": str(doc_id),
        "title": str(title),
        "text": (text or "").strip(),
        "source": str(source),
        "article": str(article or ""),
        "language": language,
        **extra,
    }


def load_documents():
    """Charge le corpus JSON et les fichiers locaux PDF/DOCX/TXT.

    Les PDF sont conservés page par page afin de pouvoir identifier la page
    d'origine dans les métadonnées des passages récupérés.
    """
    CORPUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not CORPUS_FILE.exists():
        raise FileNotFoundError(f"Corpus introuvable : {CORPUS_FILE}")

    raw = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
    docs = []
    for i, item in enumerate(raw):
        body = (item.get("text") or "").strip()
        if not body:
            continue
        docs.append(_base_record(
            item.get("id", f"DOC-{i+1}"),
            item.get("title", item.get("id", f"Document {i+1}")),
            body,
            item.get("source", "Corpus RGPD local"),
            item.get("article", item.get("id", "")),
            item.get("language", "fr"),
        ))

    if not DOCS_DIR.exists():
        return docs

    # TXT
    for path in sorted(DOCS_DIR.rglob("*.txt")):
        if path.name.lower().startswith("readme"):
            continue
        body = path.read_text(encoding="utf-8", errors="ignore").strip()
        if body:
            docs.append(_base_record(
                f"FILE-{path.stem}", path.stem.replace("_", " "), body,
                str(path.relative_to(DOCS_DIR)),
            ))

    # PDF : extraction page par page (les PDF scannés sans couche texte
    # nécessitent un OCR et sont ignorés ici plutôt que d'inventer du texte).
    for path in sorted(DOCS_DIR.rglob("*.pdf")):
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(path))
            for page_number, page in enumerate(reader.pages, start=1):
                body = (page.extract_text() or "").strip()
                if body:
                    docs.append(_base_record(
                        f"FILE-{path.stem}-P{page_number}",
                        f"{path.stem.replace('_', ' ')} — page {page_number}",
                        body,
                        str(path.relative_to(DOCS_DIR)),
                        page=page_number,
                    ))
        except Exception as exc:
            print(f"[PRIVACHECK] PDF ignoré ({path.name}) : {type(exc).__name__}")

    # DOCX
    for path in sorted(DOCS_DIR.rglob("*.docx")):
        try:
            from docx import Document as DocxDocument
            document = DocxDocument(str(path))
            body = "\n".join(p.text for p in document.paragraphs if p.text.strip()).strip()
            if body:
                docs.append(_base_record(
                    f"FILE-{path.stem}", path.stem.replace("_", " "), body,
                    str(path.relative_to(DOCS_DIR)),
                ))
        except Exception as exc:
            print(f"[PRIVACHECK] DOCX ignoré ({path.name}) : {type(exc).__name__}")

    return docs


def chunk_documents(documents, max_chars=1100, overlap=140):
    chunks = []
    for doc in documents:
        text = re.sub(r"\s+", " ", doc["text"]).strip()
        start = 0
        part = 1
        while start < len(text):
            end = min(len(text), start + max_chars)
            if end < len(text):
                cut = text.rfind(". ", start, end)
                if cut > start + max_chars // 2:
                    end = cut + 1
            piece = text[start:end].strip()
            if piece:
                chunks.append({
                    **doc,
                    "chunk_id": f"{doc['id']}-C{part}",
                    "text": piece,
                })
                part += 1
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
