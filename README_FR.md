# PRIVACHECK AI — Application d'assistance documentaire et de pré-audit RGPD

## Démarrage sous Windows
1. Décompressez le ZIP dans un dossier sans accents, par exemple `C:\\PRIVACHECK`.
2. Installez Python 3.10 ou 3.11 (64 bits), puis cochez **Add Python to PATH**.
3. Double-cliquez sur `DEMARRER_PRIVACHECK.bat`.
4. Au premier lancement, les dépendances Python sont installées. Le téléchargement des modèles multilingues peut prendre du temps.
5. Ouvrez `http://127.0.0.1:8000`. Documentation API : `http://127.0.0.1:8000/docs`.

## Fonctions disponibles
- Interface web française avec dashboard, audit, historique, chatbot et corpus.
- Pré-audit documentaire sur texte collé ou fichier PDF, DOCX, TXT.
- Rapport PDF téléchargeable pour chaque pré-audit.
- Chatbot RAG avec recherche BM25 + embeddings multilingues (si le modèle est disponible), fusion RRF, reranking Cross-Encoder facultatif et réponse ancrée dans les passages récupérés.
- Ajout de documents PDF/DOCX/TXT au corpus local ; ils sont convertis en texte et indexés lors de la prochaine question.
- Correction prudente de quelques erreurs de frappe RGPD fréquentes et réécriture facultative par LLM.
- Résumé structuré d'un texte ; résumé LLM si l'API est configurée, sinon résumé extractif clairement indiqué.
- Recherche Web institutionnelle facultative sur CNIL, EUR-Lex et EDPB via Tavily.
- Endpoints de statut, corpus, historique, audit, résumé et documents.

## Configurer les API facultatives
Le fichier `.env.example` est copié automatiquement vers `.env` au premier lancement. Ouvrez `.env` et renseignez les clés nécessaires :
- `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` : génération de réponses et résumés via une API compatible OpenAI.
- `TAVILY_API_KEY` : recherche Web institutionnelle. Sans cette clé, le chatbot utilise le corpus local seulement.

Ne partagez jamais votre fichier `.env` et ne publiez aucune clé dans Git.

## Corpus
Le projet contient un petit corpus RGPD de démonstration généré au premier démarrage (articles sélectionnés sous forme d'extraits/paraphrases). Il ne remplace pas le texte intégral et à jour du RGPD, les lignes directrices EDPB ni les guides CNIL. Ajoutez les documents institutionnels que vous avez le droit d'utiliser via l'onglet **Corpus réglementaire**.

## Architecture
- `static/index.html` : interface web.
- `app.py` : API FastAPI, audit, historique, documents et rapports.
- `rag/indexer.py` : chargement et découpage du corpus.
- `rag/retrieval.py` : recherche sparse BM25 et dense Sentence Transformers, puis RRF.
- `rag/reranker.py` : Cross-Encoder facultatif.
- `rag/query_processing.py` : normalisation et réécriture de requête.
- `rag/web_sources.py` : recherche Web Tavily filtrée sur les domaines institutionnels.
- `rag/generator.py` : génération LLM ancrée dans les extraits ou fallback extractif.
- `rag/summarizer.py` : résumé LLM hiérarchique ou extractif.
- `rag/pipeline.py` : orchestration RAG.

## API principale
- `POST /api/chat` : `{ "question": "...", "use_local_database": true, "use_web_search": false }`
- `POST /api/audit/text` et `POST /api/audit/upload`
- `POST /api/summarize` et `POST /api/summarize/upload`
- `POST /api/documents/upload`, `GET /api/documents`
- `GET /api/audits`, `GET /api/references`, `GET /api/rag/status`, `GET /api/health`
- `GET /api/report/{audit_id}`

## Limites à connaître
- Le corpus inclus est un corpus de démonstration limité. La qualité des réponses dépend directement de la qualité, de la couverture et de la date des documents indexés.
- Les embeddings et le Cross-Encoder reposent sur des modèles téléchargés au premier lancement. Si le téléchargement ou le chargement échoue, le système doit utiliser le mode lexical et le signaler dans le statut.
- Sans clé LLM, le chatbot ne prétend pas produire une réponse générative : il restitue les passages récupérés.
- La recherche Web n'est activée que si `TAVILY_API_KEY` est renseignée ; les résultats sont filtrés sur CNIL, EUR-Lex et EDPB. Vérifiez toujours le document officiel lié.
- Le pré-audit repère des mentions textuelles. Une mention détectée ne prouve pas la conformité ; une mention non repérée ne prouve pas une violation. Il ne s'agit pas d'une certification ni d'un avis juridique.
- Cette application est une base académique locale. Avant une mise en production : authentification, contrôle d'accès, chiffrement, journalisation, gestion sécurisée des fichiers, tests, sauvegardes et revue juridique sont nécessaires.

---

## Améliorations du chatbot (version optimisée)

Cette version conserve l'architecture existante et améliore le traitement des questions :

- **Routage RGPD / général** : les questions relatives à la protection des données passent par le pipeline documentaire ; les autres questions sont envoyées directement au LLM.
- **Correction orthographique française** : `pyspellchecker` corrige les fautes courantes, avec un vocabulaire juridique/technique protégé ; des variantes contextuelles connues sont également traitées (par exemple « soroa » devient « droit » dans une question sur les données personnelles).
- **Réécriture prudente** : le LLM n'est sollicité pour reformuler la question que lorsqu'une correction locale a été détectée. Cela évite un appel API supplémentaire sur chaque question RGPD correctement écrite.
- **Chargement différé des modèles** : les modèles d'embeddings et le Cross-Encoder ne sont plus chargés simplement parce qu'une question générale est posée. Ils sont initialisés à la première recherche documentaire qui en a besoin.
- **Interface de chargement améliorée** : indicateur animé, message plus clair et identifiant de chargement indépendant pour chaque conversation.
- **Transparence** : lorsque la question est corrigée, l'interface affiche la formulation comprise par le chatbot.

### Installation / démarrage

1. Créer un environnement virtuel : `python -m venv .venv`
2. L'activer sous Windows : `.venv\\Scripts\\activate`
3. Installer les dépendances : `pip install -r requirements.txt`
4. Copier `.env.example` vers `.env` et renseigner `LLM_API_KEY`, `LLM_BASE_URL` et `LLM_MODEL`.
5. Démarrer avec `DEMARRER_PRIVACHECK.bat` ou `uvicorn app:app --reload`.

**Note sur la première recherche RGPD :** les modèles multilingues peuvent nécessiter un téléchargement initial depuis Hugging Face. Les recherches suivantes réutilisent les modèles chargés en mémoire. Les questions générales n'ont pas besoin de charger ces modèles.

**Limite de correction :** les corrections automatiques couvrent les variantes connues. Une faute très éloignée du mot voulu ne peut pas toujours être devinée sans contexte ; dans ce cas, le chatbot doit demander une précision plutôt que modifier arbitrairement le sens.

### Documents réellement indexés

Le chargeur RAG lit maintenant :
- le corpus réglementaire `data/gdpr_corpus.json` ;
- les fichiers TXT de `data/documents/` ;
- les PDF de `data/documents/`, page par page ;
- les fichiers DOCX de `data/documents/`.

Les pages PDF sont conservées dans les métadonnées et peuvent être affichées dans les références du chatbot. Les PDF scannés sans couche texte nécessitent un OCR : ils ne sont pas interprétés automatiquement dans cette version.

Les embeddings calculés sont conservés dans `.cache/`. Cette cache est automatiquement invalidée lorsque le contenu des documents ou le modèle d'embedding change.
