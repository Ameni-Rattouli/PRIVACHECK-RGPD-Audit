
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from pathlib import Path
from datetime import datetime
from collections import Counter
from functools import lru_cache

import re
import json
import uuid
import math
import io
import os
import html


# ============================================================
# 1. CONFIGURATION GENERALE
# ============================================================

ROOT = Path(__file__).resolve().parent

# Charger le fichier .env avant les modules RAG
try:
    from dotenv import load_dotenv

    ENV_FILE = ROOT / ".env"

    if ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE, override=True)
        print("[PRIVACHECK] Fichier .env chargé :", ENV_FILE)
    else:
        print("[PRIVACHECK] ATTENTION : fichier .env introuvable")

except ImportError:
    print("[PRIVACHECK] python-dotenv n'est pas installé")

# Diagnostic sans afficher la clé secrète
print("========== CONFIGURATION LLM ==========")
print("Fichier .env :", (ROOT / ".env").exists())
print("API KEY :", "CONFIGUREE" if os.getenv("LLM_API_KEY") else "ABSENTE")
print("MODEL :", os.getenv("LLM_MODEL") or "ABSENT")
print("BASE URL :", os.getenv("LLM_BASE_URL") or "ABSENTE")
print("=======================================")

# Importations internes après chargement du .env
from rag.summarizer import summarize_text
from rag.pipeline import RAGPipeline


DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)

DOCUMENTS_DIR = DATA / "documents"
DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

STATIC_DIR = ROOT / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

HISTORY_FILE = DATA / "audits.json"
CORPUS_FILE = DATA / "gdpr_corpus.json"


# ============================================================
# 2. CORPUS RGPD PAR DEFAUT
# ============================================================

DEFAULT_CORPUS = [
    {
        "id": "RGPD Art. 5",
        "title": "Article 5 — Principes relatifs au traitement",
        "text": "Les données à caractère personnel doivent être traitées de manière licite, loyale et transparente. Elles doivent être collectées pour des finalités déterminées, explicites et légitimes, adéquates, pertinentes et limitées à ce qui est nécessaire. Elles doivent être exactes, conservées pendant une durée n'excédant pas celle nécessaire et protégées par des mesures appropriées."
    },
    {
        "id": "RGPD Art. 6",
        "title": "Article 6 — Licéité du traitement",
        "text": "Le traitement n'est licite que si, et dans la mesure où, au moins une base juridique s'applique : consentement, exécution d'un contrat, obligation légale, intérêts vitaux, mission d'intérêt public ou intérêts légitimes, sous réserve des conditions prévues par le règlement."
    },
    {
        "id": "RGPD Art. 7",
        "title": "Article 7 — Conditions applicables au consentement",
        "text": "Lorsque le traitement est fondé sur le consentement, le responsable du traitement doit être en mesure de démontrer que la personne concernée a donné son consentement. La demande de consentement doit être présentée sous une forme compréhensible et aisément accessible, en termes clairs et simples. La personne a le droit de retirer son consentement à tout moment."
    },
    {
        "id": "RGPD Art. 12",
        "title": "Article 12 — Transparence et modalités",
        "text": "Le responsable du traitement prend des mesures appropriées pour fournir les informations visées aux articles 13 et 14 et procéder à toute communication au titre des articles 15 à 22 de façon concise, transparente, compréhensible et aisément accessible, en des termes clairs et simples."
    },
    {
        "id": "RGPD Art. 13",
        "title": "Article 13 — Informations à fournir lorsque les données sont collectées auprès de la personne",
        "text": "Lorsque des données personnelles sont collectées auprès de la personne concernée, le responsable fournit notamment son identité et ses coordonnées, les finalités et la base juridique du traitement, les destinataires, la durée de conservation ou les critères utilisés, les droits de la personne et le droit d'introduire une réclamation auprès d'une autorité de contrôle."
    },
    {
        "id": "RGPD Art. 15",
        "title": "Article 15 — Droit d'accès",
        "text": "La personne concernée a le droit d'obtenir du responsable du traitement la confirmation que des données personnelles la concernant sont ou ne sont pas traitées et, lorsqu'elles le sont, l'accès à ces données ainsi qu'aux informations prévues par le règlement."
    },
    {
        "id": "RGPD Art. 16",
        "title": "Article 16 — Droit de rectification",
        "text": "La personne concernée a le droit d'obtenir du responsable du traitement, dans les meilleurs délais, la rectification des données à caractère personnel inexactes la concernant."
    },
    {
        "id": "RGPD Art. 17",
        "title": "Article 17 — Droit à l'effacement",
        "text": "La personne concernée a le droit d'obtenir du responsable du traitement l'effacement, dans les meilleurs délais, de données à caractère personnel la concernant dans les conditions prévues par le règlement."
    },
    {
        "id": "RGPD Art. 30",
        "title": "Article 30 — Registre des activités de traitement",
        "text": "Chaque responsable du traitement et, le cas échéant, son représentant tient un registre des activités de traitement effectuées sous sa responsabilité, comprenant les informations prévues par le règlement."
    },
    {
        "id": "RGPD Art. 32",
        "title": "Article 32 — Sécurité du traitement",
        "text": "Compte tenu de l'état des connaissances, des coûts de mise en œuvre et de la nature, de la portée, du contexte et des finalités du traitement, le responsable et le sous-traitant mettent en œuvre des mesures techniques et organisationnelles appropriées afin de garantir un niveau de sécurité adapté au risque."
    }
]


# ============================================================
# 3. GESTION DU CORPUS ET DE L'HISTORIQUE
# ============================================================

def load_corpus():
    if not CORPUS_FILE.exists():
        CORPUS_FILE.write_text(
            json.dumps(DEFAULT_CORPUS, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    try:
        data = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else DEFAULT_CORPUS
    except Exception:
        return DEFAULT_CORPUS


def load_history():
    if not HISTORY_FILE.exists():
        return []

    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(rows):
    HISTORY_FILE.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


# ============================================================
# 4. RECHERCHE DOCUMENTAIRE POUR LE PRE-AUDIT
# ============================================================

STOP = set(
    "les des une un dans pour par avec sur est sont cette ces "
    "aux du de la le et ou en au d l a".split()
)


def tokens(text):
    return [
        token
        for token in re.findall(
            r"[a-zA-ZÀ-ÿ0-9]{2,}",
            (text or "").lower()
        )
        if token not in STOP
    ]


def bm25_score(query, doc):
    query_tokens = tokens(query)
    document_tokens = tokens(doc)

    if not query_tokens or not document_tokens:
        return 0.0

    counts = Counter(document_tokens)
    document_length = len(document_tokens)
    average_length = max(document_length, 1)

    score = 0.0

    for term in set(query_tokens):
        frequency = counts[term]

        if frequency:
            score += (
                frequency * 2.2
            ) / (
                frequency + 1.2 * (
                    0.25 + 0.75 * document_length / average_length
                )
            )

    return score


def tfidf_vectors(query, docs):
    all_tokens = [tokens(document) for document in docs]
    vocabulary = set(tokens(query))

    for document_tokens in all_tokens:
        vocabulary.update(document_tokens)

    if not vocabulary:
        return [0.0] * len(docs)

    document_frequency = {
        term: sum(
            1
            for document_tokens in all_tokens
            if term in set(document_tokens)
        )
        for term in vocabulary
    }

    query_tokens = tokens(query)

    def vectorize(document_tokens):
        counts = Counter(document_tokens)
        length = max(len(document_tokens), 1)

        return {
            term: (counts[term] / length) * (
                math.log(
                    (1 + len(docs)) /
                    (1 + document_frequency.get(term, 0))
                ) + 1
            )
            for term in vocabulary
            if counts[term]
        }

    query_vector = vectorize(query_tokens)
    query_norm = math.sqrt(
        sum(value ** 2 for value in query_vector.values())
    ) or 1

    scores = []

    for document_tokens in all_tokens:
        document_vector = vectorize(document_tokens)
        document_norm = math.sqrt(
            sum(value ** 2 for value in document_vector.values())
        ) or 1

        dot_product = sum(
            query_vector.get(term, 0) *
            document_vector.get(term, 0)
            for term in vocabulary
        )

        scores.append(dot_product / (query_norm * document_norm))

    return scores


def retrieve(query, k=4):
    corpus = load_corpus()

    docs = [
        item["title"] + " " + item["text"]
        for item in corpus
    ]

    if not docs:
        return []

    bm25_scores = [
        bm25_score(query, document)
        for document in docs
    ]

    tfidf_scores = tfidf_vectors(query, docs)

    bm25_ranks = {
        index: rank + 1
        for rank, index in enumerate(
            sorted(
                range(len(docs)),
                key=lambda i: bm25_scores[i],
                reverse=True
            )
        )
    }

    tfidf_ranks = {
        index: rank + 1
        for rank, index in enumerate(
            sorted(
                range(len(docs)),
                key=lambda i: tfidf_scores[i],
                reverse=True
            )
        )
    }

    fused = sorted(
        range(len(docs)),
        key=lambda i: (
            1 / (60 + bm25_ranks[i]) +
            1 / (60 + tfidf_ranks[i])
        ),
        reverse=True
    )

    return [corpus[index] for index in fused[:k]]


# ============================================================
# 5. ANALYSE AUTOMATIQUE RGPD
# ============================================================

def analyse_text(text):
    content = (text or "").strip()

    if len(content) < 30:
        raise HTTPException(
            400,
            "Le texte est trop court pour une analyse utile."
        )

    low = content.lower()

    checks = [
        ("Finalités du traitement", [
            "finalité", "finalités", "objectif", "aux fins de", "afin de"
        ]),
        ("Base légale", [
            "base légale", "base juridique", "consentement",
            "intérêt légitime", "obligation légale", "contrat"
        ]),
        ("Durée de conservation", [
            "durée de conservation", "conservé", "conservation",
            "pendant une durée", "effacement"
        ]),
        ("Destinataires", [
            "destinataire", "partenaire", "sous-traitant", "tiers"
        ]),
        ("Droits des personnes", [
            "droit d'accès", "droit de rectification",
            "droit à l'effacement", "droit d'opposition", "droits"
        ]),
        ("Contact du responsable", [
            "responsable du traitement", "dpo",
            "délégué à la protection", "contact"
        ])
    ]

    findings = []

    for label, terms in checks:
        found = any(term in low for term in terms)

        findings.append({
            "criterion": label,
            "status": (
                "Mention repérée"
                if found else "Information non repérée"
            ),
            "level": "ok" if found else "review",
            "explanation": (
                "Des termes liés à ce critère apparaissent dans le document."
                if found else
                "Aucune mention claire n'a été repérée automatiquement ; une vérification humaine est nécessaire."
            )
        })

    present = sum(
        1 for item in findings
        if item["level"] == "ok"
    )

    score = round(present / len(findings) * 100)

    references = retrieve(
        " ".join(
            item["criterion"]
            for item in findings
            if item["level"] == "review"
        ) + " " + content[:600],
        4
    )

    return {
        "score": score,
        "findings": findings,
        "references": references,
        "summary": (
            f"{present} critères sur {len(findings)} "
            "présentent une mention détectable dans le texte fourni."
        ),
        "caution": (
            "Ce résultat est un pré-diagnostic automatique. "
            "Une mention détectée ne prouve pas la conformité "
            "et une information non repérée ne prouve pas une violation. "
            "Une revue humaine du contexte complet est indispensable."
        )
    }


# ============================================================
# 6. MODELES DE REQUETES API
# ============================================================

class TextRequest(BaseModel):
    text: str


class ChatRequest(BaseModel):
    question: str
    use_local_database: bool = True
    use_web_search: bool = False


class SummaryRequest(BaseModel):
    text: str
    style: str = "structured"


# ============================================================
# 7. INITIALISATION FASTAPI
# ============================================================

app = FastAPI(
    title="PRIVACHECK API",
    version="1.0.0",
    description=(
        "Prototype local de pré-audit RGPD "
        "avec recherche documentaire hybride."
    )
)

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


@app.on_event("startup")
def initialize_local_data():
    load_corpus()
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 8. PAGE D'ACCUEIL
# ============================================================

@app.get("/", response_class=HTMLResponse)
def home():
    index_file = STATIC_DIR / "index.html"

    if not index_file.exists():
        raise HTTPException(
            404,
            "Le fichier static/index.html est introuvable."
        )

    return index_file.read_text(encoding="utf-8")


# ============================================================
# 9. ETAT DE L'APPLICATION
# ============================================================

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": "PRIVACHECK",
        "mode": "local-first",
        "web_search_configured": bool(os.getenv("TAVILY_API_KEY")),
        "llm_configured": bool(
            os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL")
        )
    }


# ============================================================
# 10. AUDIT A PARTIR D'UN TEXTE
# ============================================================

@app.post("/api/audit/text")
def audit_text(req: TextRequest):
    result = analyse_text(req.text)

    row = {
        "id": str(uuid.uuid4())[:8],
        "name": "Analyse de texte",
        "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "score": result["score"],
        "status": "À vérifier",
        "summary": result["summary"],
        "result": result
    }

    rows = load_history()
    rows.insert(0, row)
    save_history(rows[:50])

    return row


# ============================================================
# 11. AUDIT A PARTIR D'UN FICHIER
# ============================================================

@app.post("/api/audit/upload")
async def audit_upload(file: UploadFile = File(...)):
    name = file.filename or "document"

    raw = await file.read()
    content = extract_uploaded_text(name, raw).strip()

    result = analyse_text(content)

    row = {
        "id": str(uuid.uuid4())[:8],
        "name": name,
        "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "score": result["score"],
        "status": "À vérifier",
        "summary": result["summary"],
        "result": result
    }

    rows = load_history()
    rows.insert(0, row)
    save_history(rows[:50])

    return row


# ============================================================
# 12. PIPELINE RAG AVEC CACHE
# ============================================================

@lru_cache(maxsize=1)
def get_rag_pipeline():
    return RAGPipeline()


# ============================================================
# 13. CHATBOT
# ============================================================

@app.post("/api/chat")
def chat(req: ChatRequest):
    question = (req.question or "").strip()

    if len(question) < 3:
        raise HTTPException(
            400,
            "Veuillez saisir une question plus précise."
        )

    try:
        pipeline = get_rag_pipeline()

        result = pipeline.ask(
            question,
            use_local=req.use_local_database,
            use_web=req.use_web_search
        )

        return result

    except HTTPException:
        raise

    except Exception as exc:
        print(
            "[PRIVACHECK] Erreur chatbot :",
            type(exc).__name__,
            str(exc)
        )

        raise HTTPException(
            500,
            f"Erreur du pipeline RAG : {type(exc).__name__}: {exc}"
        )


# ============================================================
# 14. ETAT DU RAG
# ============================================================

@app.get("/api/rag/status")
def rag_status():
    try:
        pipeline = get_rag_pipeline()

        return {
            "status": "ready",
            "documents": len(pipeline.chunks),
            "dense_embeddings": pipeline.retriever.dense_available,
            "cross_encoder": pipeline.reranker.available,
            "llm_configured": bool(
                os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL")
            )
        }

    except Exception as exc:
        return {
            "status": "error",
            "detail": str(exc)
        }


# ============================================================
# 15. HISTORIQUE DES AUDITS
# ============================================================

@app.get("/api/audits")
def audits():
    return load_history()


# ============================================================
# 16. REFERENCES DU CORPUS PAR DEFAUT
# ============================================================

@app.get("/api/references")
def references():
    return load_corpus()


# ============================================================
# 17. EXTRACTION DU TEXTE PDF / DOCX / TXT
# ============================================================

def extract_uploaded_text(name, raw):
    ext = Path(name).suffix.lower()

    if ext == ".txt":
        return raw.decode("utf-8-sig", errors="replace")

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise HTTPException(
                500,
                "La bibliothèque pypdf est absente. Installez-la avec pip install pypdf."
            )

        reader = PdfReader(io.BytesIO(raw))

        return "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    if ext == ".docx":
        try:
            from docx import Document
        except ImportError:
            raise HTTPException(
                500,
                "La bibliothèque python-docx est absente. Installez-la avec pip install python-docx."
            )

        doc = Document(io.BytesIO(raw))

        return "\n".join(
            paragraph.text
            for paragraph in doc.paragraphs
        )

    raise HTTPException(
        400,
        "Formats acceptés : PDF, DOCX et TXT."
    )


# ============================================================
# 18. AJOUT D'UN DOCUMENT AU CORPUS RAG
# ============================================================

@app.post("/api/documents/upload")
async def upload_knowledge_document(file: UploadFile = File(...)):
    name = Path(file.filename or "document.txt").name
    raw = await file.read()

    content = extract_uploaded_text(name, raw).strip()

    if len(content) < 40:
        raise HTTPException(
            400,
            "Aucun texte exploitable trouvé dans le document."
        )

    safe = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        Path(name).stem
    )[:60] or "document"

    target = DOCUMENTS_DIR / (safe + ".txt")

    if target.exists():
        target = target.with_name(
            safe + "_" + uuid.uuid4().hex[:6] + ".txt"
        )

    target.write_text(content, encoding="utf-8")

    get_rag_pipeline.cache_clear()

    return {
        "status": "indexed_on_next_chat",
        "name": name,
        "stored_as": target.name,
        "characters": len(content),
        "message": (
            "Document ajouté au corpus local. "
            "Il sera indexé à la prochaine question."
        )
    }


# ============================================================
# 19. LISTE DES DOCUMENTS DU CORPUS
# ============================================================

@app.get("/api/documents")
def list_knowledge_documents():
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    documents = []

    for path in sorted(DOCUMENTS_DIR.glob("*.txt")):
        documents.append({
            "name": path.name,
            "characters": len(
                path.read_text(
                    encoding="utf-8",
                    errors="ignore"
                )
            )
        })

    return documents


# ============================================================
# 20. RESUME D'UN TEXTE
# ============================================================

@app.post("/api/summarize")
def summarize_document(req: SummaryRequest):
    try:
        return summarize_text(req.text, req.style)

    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ============================================================
# 21. RESUME D'UN DOCUMENT IMPORTE
# ============================================================

@app.post("/api/summarize/upload")
async def summarize_uploaded_document(file: UploadFile = File(...)):
    name = Path(file.filename or "document").name

    content = extract_uploaded_text(
        name,
        await file.read()
    ).strip()

    try:
        result = summarize_text(content, "structured")

        if isinstance(result, dict):
            result["document_name"] = name

        return result

    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ============================================================
# 22. ROUTE ALTERNATIVE POUR AUDIT
# ============================================================

@app.post("/api/audit")
def audit_alias(req: TextRequest):
    return audit_text(req)


# ============================================================
# 23. GENERATION DU RAPPORT PDF
# ============================================================

@app.get("/api/report/{audit_id}")
def report(audit_id: str):
    row = next(
        (
            item for item in load_history()
            if item.get("id") == audit_id
        ),
        None
    )

    if not row:
        raise HTTPException(
            404,
            "Audit introuvable."
        )

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer
        )
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm

        path = DATA / f"rapport_{audit_id}.pdf"

        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            rightMargin=1.8 * cm,
            leftMargin=1.8 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm
        )

        styles = getSampleStyleSheet()

        story = [
            Paragraph(
                "PRIVACHECK — Rapport de pré-audit RGPD",
                styles["Title"]
            ),
            Spacer(1, 12),
            Paragraph(
                "Document : " + html.escape(str(row.get("name", ""))),
                styles["Normal"]
            ),
            Paragraph(
                "Date : " + html.escape(str(row.get("date", ""))) +
                " | Indicateur exploratoire : " +
                str(row.get("score", 0)) + "%",
                styles["Normal"]
            ),
            Spacer(1, 12),
            Paragraph(
                html.escape(str(row.get("summary", ""))),
                styles["Heading2"]
            )
        ]

        result = row.get("result", {})
        
        for finding in result.get("findings", []):
            story.append(
                Paragraph(
                    "<b>" +
                    html.escape(str(finding.get("criterion", ""))) +
                    "</b> — " +
                    html.escape(str(finding.get("status", ""))),
                    styles["Normal"]
                )
            )

            story.append(
                Paragraph(
                    html.escape(str(finding.get("explanation", ""))),
                    styles["Normal"]
                )
            )

            story.append(Spacer(1, 5))

        story.extend([
            Spacer(1, 12),
            Paragraph(
                html.escape(str(result.get("caution", ""))),
                styles["Italic"]
            )
        ])

        doc.build(story)

        return FileResponse(
            path,
            media_type="application/pdf",
            filename=path.name
        )

    except ImportError:
        raise HTTPException(
            500,
            "Installez reportlab avec : pip install reportlab"
        )

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from pathlib import Path
from datetime import datetime
from collections import Counter
from functools import lru_cache

import re
import json
import uuid
import math
import io
import os
import html


# ============================================================
# 1. CONFIGURATION GENERALE
# ============================================================

ROOT = Path(__file__).resolve().parent

# Charger le fichier .env avant les modules RAG
try:
    from dotenv import load_dotenv

    ENV_FILE = ROOT / ".env"

    if ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE, override=True)
        print("[PRIVACHECK] Fichier .env chargé :", ENV_FILE)
    else:
        print("[PRIVACHECK] ATTENTION : fichier .env introuvable")

except ImportError:
    print("[PRIVACHECK] python-dotenv n'est pas installé")

# Diagnostic sans afficher la clé secrète
print("========== CONFIGURATION LLM ==========")
print("Fichier .env :", (ROOT / ".env").exists())
print("API KEY :", "CONFIGUREE" if os.getenv("LLM_API_KEY") else "ABSENTE")
print("MODEL :", os.getenv("LLM_MODEL") or "ABSENT")
print("BASE URL :", os.getenv("LLM_BASE_URL") or "ABSENTE")
print("=======================================")

# Importations internes après chargement du .env
from rag.summarizer import summarize_text
from rag.pipeline import RAGPipeline


DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)

DOCUMENTS_DIR = DATA / "documents"
DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

STATIC_DIR = ROOT / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

HISTORY_FILE = DATA / "audits.json"
CORPUS_FILE = DATA / "gdpr_corpus.json"


# ============================================================
# 2. CORPUS RGPD PAR DEFAUT
# ============================================================

DEFAULT_CORPUS = [
    {
        "id": "RGPD Art. 5",
        "title": "Article 5 — Principes relatifs au traitement",
        "text": "Les données à caractère personnel doivent être traitées de manière licite, loyale et transparente. Elles doivent être collectées pour des finalités déterminées, explicites et légitimes, adéquates, pertinentes et limitées à ce qui est nécessaire. Elles doivent être exactes, conservées pendant une durée n'excédant pas celle nécessaire et protégées par des mesures appropriées."
    },
    {
        "id": "RGPD Art. 6",
        "title": "Article 6 — Licéité du traitement",
        "text": "Le traitement n'est licite que si, et dans la mesure où, au moins une base juridique s'applique : consentement, exécution d'un contrat, obligation légale, intérêts vitaux, mission d'intérêt public ou intérêts légitimes, sous réserve des conditions prévues par le règlement."
    },
    {
        "id": "RGPD Art. 7",
        "title": "Article 7 — Conditions applicables au consentement",
        "text": "Lorsque le traitement est fondé sur le consentement, le responsable du traitement doit être en mesure de démontrer que la personne concernée a donné son consentement. La demande de consentement doit être présentée sous une forme compréhensible et aisément accessible, en termes clairs et simples. La personne a le droit de retirer son consentement à tout moment."
    },
    {
        "id": "RGPD Art. 12",
        "title": "Article 12 — Transparence et modalités",
        "text": "Le responsable du traitement prend des mesures appropriées pour fournir les informations visées aux articles 13 et 14 et procéder à toute communication au titre des articles 15 à 22 de façon concise, transparente, compréhensible et aisément accessible, en des termes clairs et simples."
    },
    {
        "id": "RGPD Art. 13",
        "title": "Article 13 — Informations à fournir lorsque les données sont collectées auprès de la personne",
        "text": "Lorsque des données personnelles sont collectées auprès de la personne concernée, le responsable fournit notamment son identité et ses coordonnées, les finalités et la base juridique du traitement, les destinataires, la durée de conservation ou les critères utilisés, les droits de la personne et le droit d'introduire une réclamation auprès d'une autorité de contrôle."
    },
    {
        "id": "RGPD Art. 15",
        "title": "Article 15 — Droit d'accès",
        "text": "La personne concernée a le droit d'obtenir du responsable du traitement la confirmation que des données personnelles la concernant sont ou ne sont pas traitées et, lorsqu'elles le sont, l'accès à ces données ainsi qu'aux informations prévues par le règlement."
    },
    {
        "id": "RGPD Art. 16",
        "title": "Article 16 — Droit de rectification",
        "text": "La personne concernée a le droit d'obtenir du responsable du traitement, dans les meilleurs délais, la rectification des données à caractère personnel inexactes la concernant."
    },
    {
        "id": "RGPD Art. 17",
        "title": "Article 17 — Droit à l'effacement",
        "text": "La personne concernée a le droit d'obtenir du responsable du traitement l'effacement, dans les meilleurs délais, de données à caractère personnel la concernant dans les conditions prévues par le règlement."
    },
    {
        "id": "RGPD Art. 30",
        "title": "Article 30 — Registre des activités de traitement",
        "text": "Chaque responsable du traitement et, le cas échéant, son représentant tient un registre des activités de traitement effectuées sous sa responsabilité, comprenant les informations prévues par le règlement."
    },
    {
        "id": "RGPD Art. 32",
        "title": "Article 32 — Sécurité du traitement",
        "text": "Compte tenu de l'état des connaissances, des coûts de mise en œuvre et de la nature, de la portée, du contexte et des finalités du traitement, le responsable et le sous-traitant mettent en œuvre des mesures techniques et organisationnelles appropriées afin de garantir un niveau de sécurité adapté au risque."
    }
]


# ============================================================
# 3. GESTION DU CORPUS ET DE L'HISTORIQUE
# ============================================================

def load_corpus():
    if not CORPUS_FILE.exists():
        CORPUS_FILE.write_text(
            json.dumps(DEFAULT_CORPUS, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    try:
        data = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else DEFAULT_CORPUS
    except Exception:
        return DEFAULT_CORPUS


def load_history():
    if not HISTORY_FILE.exists():
        return []

    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(rows):
    HISTORY_FILE.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


# ============================================================
# 4. RECHERCHE DOCUMENTAIRE POUR LE PRE-AUDIT
# ============================================================

STOP = set(
    "les des une un dans pour par avec sur est sont cette ces "
    "aux du de la le et ou en au d l a".split()
)


def tokens(text):
    return [
        token
        for token in re.findall(
            r"[a-zA-ZÀ-ÿ0-9]{2,}",
            (text or "").lower()
        )
        if token not in STOP
    ]


def bm25_score(query, doc):
    query_tokens = tokens(query)
    document_tokens = tokens(doc)

    if not query_tokens or not document_tokens:
        return 0.0

    counts = Counter(document_tokens)
    document_length = len(document_tokens)
    average_length = max(document_length, 1)

    score = 0.0

    for term in set(query_tokens):
        frequency = counts[term]

        if frequency:
            score += (
                frequency * 2.2
            ) / (
                frequency + 1.2 * (
                    0.25 + 0.75 * document_length / average_length
                )
            )

    return score


def tfidf_vectors(query, docs):
    all_tokens = [tokens(document) for document in docs]
    vocabulary = set(tokens(query))

    for document_tokens in all_tokens:
        vocabulary.update(document_tokens)

    if not vocabulary:
        return [0.0] * len(docs)

    document_frequency = {
        term: sum(
            1
            for document_tokens in all_tokens
            if term in set(document_tokens)
        )
        for term in vocabulary
    }

    query_tokens = tokens(query)

    def vectorize(document_tokens):
        counts = Counter(document_tokens)
        length = max(len(document_tokens), 1)

        return {
            term: (counts[term] / length) * (
                math.log(
                    (1 + len(docs)) /
                    (1 + document_frequency.get(term, 0))
                ) + 1
            )
            for term in vocabulary
            if counts[term]
        }

    query_vector = vectorize(query_tokens)
    query_norm = math.sqrt(
        sum(value ** 2 for value in query_vector.values())
    ) or 1

    scores = []

    for document_tokens in all_tokens:
        document_vector = vectorize(document_tokens)
        document_norm = math.sqrt(
            sum(value ** 2 for value in document_vector.values())
        ) or 1

        dot_product = sum(
            query_vector.get(term, 0) *
            document_vector.get(term, 0)
            for term in vocabulary
        )

        scores.append(dot_product / (query_norm * document_norm))

    return scores


def retrieve(query, k=4):
    corpus = load_corpus()

    docs = [
        item["title"] + " " + item["text"]
        for item in corpus
    ]

    if not docs:
        return []

    bm25_scores = [
        bm25_score(query, document)
        for document in docs
    ]

    tfidf_scores = tfidf_vectors(query, docs)

    bm25_ranks = {
        index: rank + 1
        for rank, index in enumerate(
            sorted(
                range(len(docs)),
                key=lambda i: bm25_scores[i],
                reverse=True
            )
        )
    }

    tfidf_ranks = {
        index: rank + 1
        for rank, index in enumerate(
            sorted(
                range(len(docs)),
                key=lambda i: tfidf_scores[i],
                reverse=True
            )
        )
    }

    fused = sorted(
        range(len(docs)),
        key=lambda i: (
            1 / (60 + bm25_ranks[i]) +
            1 / (60 + tfidf_ranks[i])
        ),
        reverse=True
    )

    return [corpus[index] for index in fused[:k]]


# ============================================================
# 5. ANALYSE AUTOMATIQUE RGPD
# ============================================================

def analyse_text(text):
    content = (text or "").strip()

    if len(content) < 30:
        raise HTTPException(
            400,
            "Le texte est trop court pour une analyse utile."
        )

    low = content.lower()

    checks = [
        ("Finalités du traitement", [
            "finalité", "finalités", "objectif", "aux fins de", "afin de"
        ]),
        ("Base légale", [
            "base légale", "base juridique", "consentement",
            "intérêt légitime", "obligation légale", "contrat"
        ]),
        ("Durée de conservation", [
            "durée de conservation", "conservé", "conservation",
            "pendant une durée", "effacement"
        ]),
        ("Destinataires", [
            "destinataire", "partenaire", "sous-traitant", "tiers"
        ]),
        ("Droits des personnes", [
            "droit d'accès", "droit de rectification",
            "droit à l'effacement", "droit d'opposition", "droits"
        ]),
        ("Contact du responsable", [
            "responsable du traitement", "dpo",
            "délégué à la protection", "contact"
        ])
    ]

    findings = []

    for label, terms in checks:
        found = any(term in low for term in terms)

        findings.append({
            "criterion": label,
            "status": (
                "Mention repérée"
                if found else "Information non repérée"
            ),
            "level": "ok" if found else "review",
            "explanation": (
                "Des termes liés à ce critère apparaissent dans le document."
                if found else
                "Aucune mention claire n'a été repérée automatiquement ; une vérification humaine est nécessaire."
            )
        })

    present = sum(
        1 for item in findings
        if item["level"] == "ok"
    )

    score = round(present / len(findings) * 100)

    references = retrieve(
        " ".join(
            item["criterion"]
            for item in findings
            if item["level"] == "review"
        ) + " " + content[:600],
        4
    )

    return {
        "score": score,
        "findings": findings,
        "references": references,
        "summary": (
            f"{present} critères sur {len(findings)} "
            "présentent une mention détectable dans le texte fourni."
        ),
        "caution": (
            "Ce résultat est un pré-diagnostic automatique. "
            "Une mention détectée ne prouve pas la conformité "
            "et une information non repérée ne prouve pas une violation. "
            "Une revue humaine du contexte complet est indispensable."
        )
    }


# ============================================================
# 6. MODELES DE REQUETES API
# ============================================================

class TextRequest(BaseModel):
    text: str


class ChatRequest(BaseModel):
    question: str
    use_local_database: bool = True
    use_web_search: bool = False


class SummaryRequest(BaseModel):
    text: str
    style: str = "structured"


# ============================================================
# 7. INITIALISATION FASTAPI
# ============================================================

app = FastAPI(
    title="PRIVACHECK API",
    version="1.0.0",
    description=(
        "Prototype local de pré-audit RGPD "
        "avec recherche documentaire hybride."
    )
)

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


@app.on_event("startup")
def initialize_local_data():
    load_corpus()
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 8. PAGE D'ACCUEIL
# ============================================================

@app.get("/", response_class=HTMLResponse)
def home():
    index_file = STATIC_DIR / "index.html"

    if not index_file.exists():
        raise HTTPException(
            404,
            "Le fichier static/index.html est introuvable."
        )

    return index_file.read_text(encoding="utf-8")


# ============================================================
# 9. ETAT DE L'APPLICATION
# ============================================================

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": "PRIVACHECK",
        "mode": "local-first",
        "web_search_configured": bool(os.getenv("TAVILY_API_KEY")),
        "llm_configured": bool(
            os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL")
        )
    }


# ============================================================
# 10. AUDIT A PARTIR D'UN TEXTE
# ============================================================

@app.post("/api/audit/text")
def audit_text(req: TextRequest):
    result = analyse_text(req.text)

    row = {
        "id": str(uuid.uuid4())[:8],
        "name": "Analyse de texte",
        "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "score": result["score"],
        "status": "À vérifier",
        "summary": result["summary"],
        "result": result
    }

    rows = load_history()
    rows.insert(0, row)
    save_history(rows[:50])

    return row


# ============================================================
# 11. AUDIT A PARTIR D'UN FICHIER
# ============================================================

@app.post("/api/audit/upload")
async def audit_upload(file: UploadFile = File(...)):
    name = file.filename or "document"

    raw = await file.read()
    content = extract_uploaded_text(name, raw).strip()

    result = analyse_text(content)

    row = {
        "id": str(uuid.uuid4())[:8],
        "name": name,
        "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "score": result["score"],
        "status": "À vérifier",
        "summary": result["summary"],
        "result": result
    }

    rows = load_history()
    rows.insert(0, row)
    save_history(rows[:50])

    return row


# ============================================================
# 12. PIPELINE RAG AVEC CACHE
# ============================================================

@lru_cache(maxsize=1)
def get_rag_pipeline():
    return RAGPipeline()


# ============================================================
# 13. CHATBOT
# ============================================================

@app.post("/api/chat")
def chat(req: ChatRequest):
    question = (req.question or "").strip()

    if len(question) < 3:
        raise HTTPException(
            400,
            "Veuillez saisir une question plus précise."
        )

    try:
        pipeline = get_rag_pipeline()

        result = pipeline.ask(
            question,
            use_local=req.use_local_database,
            use_web=req.use_web_search
        )

        return result

    except HTTPException:
        raise

    except Exception as exc:
        print(
            "[PRIVACHECK] Erreur chatbot :",
            type(exc).__name__,
            str(exc)
        )

        raise HTTPException(
            500,
            f"Erreur du pipeline RAG : {type(exc).__name__}: {exc}"
        )


# ============================================================
# 14. ETAT DU RAG
# ============================================================

@app.get("/api/rag/status")
def rag_status():
    try:
        pipeline = get_rag_pipeline()

        return {
            "status": "ready",
            "documents": len(pipeline.chunks),
            "dense_embeddings": pipeline.retriever.dense_available,
            "cross_encoder": pipeline.reranker.available,
            "llm_configured": bool(
                os.getenv("LLM_API_KEY") and os.getenv("LLM_MODEL")
            )
        }

    except Exception as exc:
        return {
            "status": "error",
            "detail": str(exc)
        }


# ============================================================
# 15. HISTORIQUE DES AUDITS
# ============================================================

@app.get("/api/audits")
def audits():
    return load_history()


# ============================================================
# 16. REFERENCES DU CORPUS PAR DEFAUT
# ============================================================

@app.get("/api/references")
def references():
    return load_corpus()


# ============================================================
# 17. EXTRACTION DU TEXTE PDF / DOCX / TXT
# ============================================================

def extract_uploaded_text(name, raw):
    ext = Path(name).suffix.lower()

    if ext == ".txt":
        return raw.decode("utf-8-sig", errors="replace")

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise HTTPException(
                500,
                "La bibliothèque pypdf est absente. Installez-la avec pip install pypdf."
            )

        reader = PdfReader(io.BytesIO(raw))

        return "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    if ext == ".docx":
        try:
            from docx import Document
        except ImportError:
            raise HTTPException(
                500,
                "La bibliothèque python-docx est absente. Installez-la avec pip install python-docx."
            )

        doc = Document(io.BytesIO(raw))

        return "\n".join(
            paragraph.text
            for paragraph in doc.paragraphs
        )

    raise HTTPException(
        400,
        "Formats acceptés : PDF, DOCX et TXT."
    )


# ============================================================
# 18. AJOUT D'UN DOCUMENT AU CORPUS RAG
# ============================================================

@app.post("/api/documents/upload")
async def upload_knowledge_document(file: UploadFile = File(...)):
    name = Path(file.filename or "document.txt").name
    raw = await file.read()

    content = extract_uploaded_text(name, raw).strip()

    if len(content) < 40:
        raise HTTPException(
            400,
            "Aucun texte exploitable trouvé dans le document."
        )

    safe = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        Path(name).stem
    )[:60] or "document"

    target = DOCUMENTS_DIR / (safe + ".txt")

    if target.exists():
        target = target.with_name(
            safe + "_" + uuid.uuid4().hex[:6] + ".txt"
        )

    target.write_text(content, encoding="utf-8")

    get_rag_pipeline.cache_clear()

    return {
        "status": "indexed_on_next_chat",
        "name": name,
        "stored_as": target.name,
        "characters": len(content),
        "message": (
            "Document ajouté au corpus local. "
            "Il sera indexé à la prochaine question."
        )
    }


# ============================================================
# 19. LISTE DES DOCUMENTS DU CORPUS
# ============================================================

@app.get("/api/documents")
def list_knowledge_documents():
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)

    documents = []

    for path in sorted(DOCUMENTS_DIR.glob("*.txt")):
        documents.append({
            "name": path.name,
            "characters": len(
                path.read_text(
                    encoding="utf-8",
                    errors="ignore"
                )
            )
        })

    return documents


# ============================================================
# 20. RESUME D'UN TEXTE
# ============================================================

@app.post("/api/summarize")
def summarize_document(req: SummaryRequest):
    try:
        return summarize_text(req.text, req.style)

    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ============================================================
# 21. RESUME D'UN DOCUMENT IMPORTE
# ============================================================

@app.post("/api/summarize/upload")
async def summarize_uploaded_document(file: UploadFile = File(...)):
    name = Path(file.filename or "document").name

    content = extract_uploaded_text(
        name,
        await file.read()
    ).strip()

    try:
        result = summarize_text(content, "structured")

        if isinstance(result, dict):
            result["document_name"] = name

        return result

    except ValueError as exc:
        raise HTTPException(400, str(exc))


# ============================================================
# 22. ROUTE ALTERNATIVE POUR AUDIT
# ============================================================

@app.post("/api/audit")
def audit_alias(req: TextRequest):
    return audit_text(req)


# ============================================================
# 23. GENERATION DU RAPPORT PDF
# ============================================================

@app.get("/api/report/{audit_id}")
def report(audit_id: str):
    row = next(
        (
            item for item in load_history()
            if item.get("id") == audit_id
        ),
        None
    )

    if not row:
        raise HTTPException(
            404,
            "Audit introuvable."
        )

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer
        )
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm

        path = DATA / f"rapport_{audit_id}.pdf"

        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            rightMargin=1.8 * cm,
            leftMargin=1.8 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm
        )

        styles = getSampleStyleSheet()

        story = [
            Paragraph(
                "PRIVACHECK — Rapport de pré-audit RGPD",
                styles["Title"]
            ),
            Spacer(1, 12),
            Paragraph(
                "Document : " + html.escape(str(row.get("name", ""))),
                styles["Normal"]
            ),
            Paragraph(
                "Date : " + html.escape(str(row.get("date", ""))) +
                " | Indicateur exploratoire : " +
                str(row.get("score", 0)) + "%",
                styles["Normal"]
            ),
            Spacer(1, 12),
            Paragraph(
                html.escape(str(row.get("summary", ""))),
                styles["Heading2"]
            )
        ]

        result = row.get("result", {})
        
        for finding in result.get("findings", []):
            story.append(
                Paragraph(
                    "<b>" +
                    html.escape(str(finding.get("criterion", ""))) +
                    "</b> — " +
                    html.escape(str(finding.get("status", ""))),
                    styles["Normal"]
                )
            )

            story.append(
                Paragraph(
                    html.escape(str(finding.get("explanation", ""))),
                    styles["Normal"]
                )
            )

            story.append(Spacer(1, 5))

        story.extend([
            Spacer(1, 12),
            Paragraph(
                html.escape(str(result.get("caution", ""))),
                styles["Italic"]
            )
        ])

        doc.build(story)

        return FileResponse(
            path,
            media_type="application/pdf",
            filename=path.name
        )

    except ImportError:
        raise HTTPException(
            500,
            "Installez reportlab avec : pip install reportlab"
        )
