import logging
from typing import List, Dict, Any
from embeddings.embedding_generator import EmbeddingGenerator
from rag_pipeline.vector_store import VectorStore

class RetrievalEngine:
    def __init__(self):
        logging.info("Initializing Retrieval Engine...")
        self.embedder = EmbeddingGenerator()
        self.vector_store = VectorStore()

    def retrieve_context(self, query: str) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents for queries.
        Pass retrieved context to LLM.
        """
        logging.info(f"Retrieving context for query: {query}...")
        query_emb = self.embedder.generate_embeddings([query])[0]
        results = self.vector_store.search(query_emb)
        return results
