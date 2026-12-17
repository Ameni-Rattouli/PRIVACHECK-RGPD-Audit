# 🛡️ PRIVACHECK

### AI-Powered GDPR Compliance Audit & Assistance Platform

<p align="center">
&#x20; <img src="[https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" >
&#x20; <img src="[https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" >
&#x20; <img src="[https://img.shields.io/badge/RAG-AI%20Powered-6C63FF?style=for-the-badge](https://img.shields.io/badge/RAG-AI%20Powered-6C63FF?style=for-the-badge)" >
&#x20; <img src="[https://img.shields.io/badge/GDPR-Compliance-2563EB?style=for-the-badge](https://img.shields.io/badge/GDPR-Compliance-2563EB?style=for-the-badge)" >
<p>

<p align="center">
&#x20; An intelligent platform that helps analyze privacy policies, identify potential GDPR compliance issues, and answer regulatory questions using Retrieval-Augmented Generation (RAG).
<p>


## ✨ Overview

**PRIVACHECK** is an AI-powered platform designed to facilitate GDPR (General Data Protection Regulation) analysis and understanding.

The application combines document analysis, hybrid information retrieval, and Large Language Models (LLMs) to provide contextual answers and assist users in identifying potential privacy compliance issues.

Its main objective is to make GDPR-related information more accessible through an interactive and intelligent interface.

## 🚀 Key Features

| Feature                      | Description                                                          |
| ---------------------------- | -------------------------------------------------------------------- |
| 📄 Document Analysis         | Upload and analyze privacy policy documents.                         |
| 🔍 GDPR Auditing             | Identify potential compliance issues using predefined GDPR criteria. |
| 🤖 AI Chatbot                | Ask questions about GDPR and receive contextual answers.             |
| 🧠 Hybrid RAG                | Combine keyword-based and semantic retrieval.                        |
| ⚡ RRF Fusion                 | Merge retrieval rankings using Reciprocal Rank Fusion.               |
| 🎯 Cross-Encoder Reranking   | Improve the relevance of retrieved passages.                         |
| 📚 Regulatory Knowledge Base | Retrieve information from GDPR regulatory documents.                 |
| 📝 PDF Reports               | Generate structured reports containing audit findings.               |
| 📌 Source Citations          | Provide references supporting generated answers.                     |

## 🧠 Technical Architecture

PRIVACHECK uses an **Advanced Hybrid RAG architecture** to improve the relevance and reliability of retrieved information.

### RAG Pipeline

```mermaid
flowchart TD
    A[User Question] --> B[Query Processing]
    B --> C[Hybrid Retrieval]

    C --> D[BM25 Retrieval]
    C --> E[Dense Vector Retrieval]

    D --> F[RRF Fusion]
    E --> F

    F --> G[Cross-Encoder Reranking]
    G --> H[Relevant Context]
    H --> I[LLM Generation]
    I --> J[Citation Validation]
    J --> K[Final Answer]
```

### Main Components

- **Query Processing:** Prepares and processes user queries.
- **BM25:** Retrieves relevant passages using keyword-based search.
- **Dense Retrieval:** Uses multilingual embeddings to identify semantically relevant passages.
- **Reciprocal Rank Fusion (RRF):** Combines rankings from different retrieval methods.
- **Cross-Encoder:** Re-evaluates retrieved passages to improve relevance.
- **LLM Generation:** Generates contextual responses using retrieved information.
- **Citation Validation:** Checks references against the available retrieved sources.

## 🏗️ Application Modules

### 1. GDPR Audit Module

- Upload privacy policy documents.
- Analyze document content.
- Identify potential GDPR-related issues.
- Generate an audit report.

### 2. GDPR Assistant

- Ask natural-language questions.
- Retrieve relevant regulatory passages.
- Generate answers with supporting references.

### 3. Regulatory Knowledge Base

- Store GDPR-related documents.
- Extract and process document content.
- Prepare information for retrieval.


Application Screenshots

1. Dashboard

<p align="center">   <img src="docs/screenshots/dashboard.png" alt="PRIVACHECK Dashboard" width="100%" > <p>

2. Audits

<p align="center">   <img src="docs/screenshots/audits.png" alt="PRIVACHECK Audits" width="100%" > <p>

3. Audit Details

<p align="center">   <img src="docs/screenshots/%2Baudits.png" alt="PRIVACHECK Audit Details" width="100%" > <p>

4. GDPR Chatbot

<p align="center">   <img src="docs/screenshots/chatbot.png" alt="PRIVACHECK GDPR Chatbot" width="100%" > <p>

5. Regulatory Corpus

<p align="center">
  <img src="docs/screenshots/corpus.png" alt="PRIVACHECK Regulatory Corpus" width="100%" >
<p>


## 🛠️ Technology Stack

| Category             | Technologies                          |
| -------------------- | ------------------------------------- |
| Programming Language | Python                                |
| Backend              | FastAPI                               |
| Frontend             | HTML, CSS, JavaScript                 |
| AI / NLP             | Sentence Transformers, LLMs           |
| Retrieval            | BM25, Dense Retrieval                 |
| Ranking              | Reciprocal Rank Fusion, Cross-Encoder |
| Architecture         | Advanced Hybrid RAG                   |
| Data Processing      | PDF / DOCX / TXT extraction           |
| Reporting            | PDF Generation                        |

## 📂 Project Structure

```text
PRIVACHECK/
│
├── app.py
│
├── rag/
│   ├── config.py
│   ├── indexer.py
│   ├── query_processing.py
│   ├── retrieval.py
│   ├── reranker.py
│   ├── pipeline.py
│   ├── generator.py
│   ├── citation_validator.py
│   ├── summarizer.py
│   └── web_sources.py
│
├── data/
│   ├── documents/
│   ├── gdpr_corpus.json
│   └── audits.json
│
├── static/
│   └── index.html
│
├── requirements.txt
├── .env.example
└── README.md
```


## 🖥️ Application Preview

Add screenshots of your actual application in the `docs/screenshots/` directory.

| Dashboard                        | GDPR Audit                           |
| -------------------------------- | ------------------------------------ |
| `docs/screenshots/dashboard.png` | `docs/screenshots/audit-results.png` |

| AI Chatbot                     | Generated Report                    |
| ------------------------------ | ----------------------------------- |
| `docs/screenshots/chatbot.png` | `docs/screenshots/audit-report.png` |

## 🎯 Project Objectives

- Explore practical applications of Generative AI.
- Implement an advanced Hybrid RAG pipeline.
- Improve information retrieval through ranking and reranking techniques.
- Facilitate access to GDPR regulatory information.
- Build an integrated AI-powered document analysis platform.



**Ameni Rattouli**

Data Science & Software Development Student





---

\<p align="center">   \<b>PRIVACHECK\</b> · Making GDPR understanding smarter with AI. \</p>
