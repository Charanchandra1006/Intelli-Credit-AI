import logging
from typing import List

logger = logging.getLogger(__name__)

class EmbeddingGenerator:
    def __init__(self, model_name: str = "BAAI/bge-large-en"):
        logger.info(f"Initializing Embedding Generator with model: {model_name}...")
        self.model_loaded = False
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
            self.model_loaded = True
            logger.info("BGE-large model loaded successfully.")
        except Exception as e:
            logger.warning(f"Failed to load sentence-transformers (falling back to mock): {e}")

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Convert document chunks into vector embeddings.
        """
        logger.info(f"Generating embeddings for {len(texts)} texts...")
        if not self.model_loaded:
            return [[0.01, -0.02, 0.05] * 256 for _ in texts]
            
        try:
            embeddings = self.model.encode(texts, normalize_embeddings=True)
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return [[0.0] * 768 for _ in texts]
