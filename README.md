# 🛡️ PRIVACHECK

### AI-Powered GDPR Compliance Audit & Assistance Platform

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" alt="Python" />   \<img src="[https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge\&logo=fastapi\&logoColor=white)" alt="FastAPI" />   \<img src="[https://img.shields.io/badge/Hybrid_RAG-AI_Powered-6C63FF?style=for-the-badge](https://img.shields.io/badge/Hybrid_RAG-AI_Powered-6C63FF?style=for-the-badge)" alt="Hybrid RAG" />   \<img src="[https://img.shields.io/badge/GDPR-Compliance-2563EB?style=for-the-badge](https://img.shields.io/badge/GDPR-Compliance-2563EB?style=for-the-badge)" alt="GDPR" /> \</p>

\<p align="center">   An intelligent platform that helps analyze privacy policies, identify potential GDPR compliance issues, and answer regulatory questions using Retrieval-Augmented Generation (RAG). \</p>

---

## ✨ Overview

**PRIVACHECK** is an AI-powered platform designed to facilitate GDPR (General Data Protection Regulation) analysis and understanding.

The application combines document analysis, hybrid information retrieval, and Large Language Models (LLMs) to provide contextual answers and assist users in identifying potential privacy compliance issues.

Its main objective is to make GDPR-related information more accessible through an interactive and intelligent interface.

## 🚀 Key Features

| **Feature**                  | **Description**                                                      |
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

---

\<div align="center">   \<h2>🧠 Technical Architecture\</h2> \</div>

PRIVACHECK uses an **Advanced Hybrid RAG architecture** to improve the relevance and reliability of retrieved information.

### RAG Pipeline

```mermaid
flowchart TD
    A["User Question"] --> B["Query Processing"]
    B --> C["BM25 Retrieval"]
    B --> D["Dense Retrieval"]
    C --> E["Reciprocal Rank Fusion (RRF)"]
    D --> E
    E --> F["Cross-Encoder Reranking"]
    F --> G["Relevant Context"]
    G --> H["LLM Generation"]
    H --> I["Citation Validation"]
    I --> J["Final Answer"]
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

---

## 🖥️ Application Screenshots

### 1. Dashboard

\<p align="center">   \<img src="./docs/screenshots/dashboard.png" alt="PRIVACHECK Dashboard" width="90%" /> \</p>

### 2. Audits

\<p align="center">   \<img src="./docs/screenshots/audits.png" alt="PRIVACHECK Audits" width="90%" /> \</p>

### 3. Audit Details

\<p align="center">   \<img src="./docs/screenshots/%2Baudits.png" alt="PRIVACHECK Audit Details" width="90%" /> \</p>

### 4. GDPR Chatbot

\<p align="center">
&#x20; \<img src="./docs/screenshots/chatbot.png" alt="PRIVACHECK GDPR Chatbot" width="90%" />
\</p>

### 5. Regulatory Corpus

\<p align="center">
&#x20; \<img src="./docs/screenshots/corpus.png" alt="PRIVACHECK Regulatory Corpus" width="90%" />
\</p>

---

## 🛠️ Technology Stack

| **Category**         | **Technologies**                      |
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
├── docs/
│   └── screenshots/
│       ├── dashboard.png
│       ├── audits.png
│       ├── +audits.png
│       ├── chatbot.png
│       └── corpus.png
│
├── requirements.txt
├── .env.example
└── README.md
```

## 🎯 Project Objectives

- Explore practical applications of Generative AI.
- Implement an advanced Hybrid RAG pipeline.
- Improve information retrieval through ranking and reranking techniques.
- Facilitate access to GDPR regulatory information.
- Build an integrated AI-powered document analysis platform.

---

## 👩‍💻 Author

\<p align="center">   \<strong>Ameni Rattouli\</strong> \</p>

\<p align="center">   Data Science & Software Development Student \</p>

\<p align="center">   \<a href="[https://github.com/Ameni-Rattouli](https://github.com/Ameni-Rattouli)">     \<img src="[https://img.shields.io/badge/GitHub-Ameni--Rattouli-181717?style=for-the-badge&logo=github&logoColor=white](https://img.shields.io/badge/GitHub-Ameni--Rattouli-181717?style=for-the-badge\&logo=github\&logoColor=white)" alt="GitHub Profile" />   \</a>   \<a href="[https://www.linkedin.com/in/ameni-rattouli-168b07278/](https://www.linkedin.com/in/ameni-rattouli-168b07278/)">     \<img src="[https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge\&logo=linkedin\&logoColor=white)" alt="LinkedIn Profile" />   \</a> \</p>

---

\<p align="center">
&#x20; \<strong>PRIVACHECK\</strong>\<br />
&#x20; Making GDPR understanding smarter with AI.
\</p>
