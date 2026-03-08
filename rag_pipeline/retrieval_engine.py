import logging
from typing import List, Dict, Any
from embeddings.embedding_generator import EmbeddingGenerator
from rag_pipeline.vector_store import VectorStore

class RetrievalEngine:
    def __init__(self):
        logging.info("Initializing Adv. Multi-Chunk Retrieval Engine...")
        self.embedder = EmbeddingGenerator()
        self.vector_store = VectorStore()

    def ingest_document(self, document_id: str, chunks: List[Dict[str, Any]]):
        """
        Generates embeddings and stores in Pinecone.
        Skips entirely if Pinecone is offline — avoids wasting 3-4 min of CPU embedding.
        """
        if not chunks:
            return

        if not self.vector_store.connected:
            logging.warning("Pinecone offline — skipping BGE embedding to save time.")
            print(f"[Retrieval] Pinecone offline. Skipping embedding for {len(chunks)} chunks.")
            return

        logging.info(f"Ingesting {len(chunks)} chunks for {document_id}")
        texts = [chunk["chunk_text"] for chunk in chunks]
        embeddings = self.embedder.generate_embeddings(texts)

        metadata = [
            {
                "chunk_text": chunk["chunk_text"],
                "page_number": chunk.get("page_number", 1),
                "document_id": document_id
            }
            for chunk in chunks
        ]

        self.vector_store.store_embeddings(embeddings, metadata)
        print(f"[Retrieval] Embeddings stored: {len(chunks)}")

    def retrieve_multi_chunks(self, document_id: str, queries: List[str], top_k: int = 20) -> List[Dict[str, Any]]:
        """
        Query Pinecone for relevant chunks. Returns empty list if offline.
        """
        if not self.vector_store.connected:
            logging.warning("Pinecone offline. Skipping RAG retrieval.")
            return []

        logging.info(f"Retrieving top {top_k} chunks across {len(queries)} queries...")
        all_retrieved = []
        seen_chunks = set()
        k_per_query = max(2, top_k // len(queries)) + 1

        for q in queries:
            query_emb = self.embedder.generate_embeddings([q])[0]
            results = self.vector_store.search(
                query_emb,
                top_k=k_per_query,
                filter_meta={"document_id": document_id}
            )
            for r in results:
                chunk_id = r.get("id", r.get("chunk_text", "")[:50])
                if chunk_id not in seen_chunks:
                    seen_chunks.add(chunk_id)
                    all_retrieved.append(r)

        all_retrieved.sort(key=lambda x: x.get("score", 0), reverse=True)
        return all_retrieved[:top_k]
