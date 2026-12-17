from rag.pipeline import RAGPipeline
p=RAGPipeline()
print({"chunks":len(p.chunks),"dense":p.retriever.dense_available,"reranker":p.reranker.available})
print(p.ask("Quelles informations doivent figurer dans une politique de confidentialité ?"))
