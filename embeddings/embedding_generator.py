"""
EmbeddingGenerator — GPU/CPU adaptive.
Uses centralized DEVICE from utils/device.py.
BGE-large-en embeddings with:
  - GPU acceleration when available (RTX 3050: batch_size=16)
  - CPU fallback with smaller batch size (batch_size=4)
  - torch.no_grad() for memory safety
"""
import logging
from typing import List

logger = logging.getLogger(__name__)

# Safe batch sizes per hardware tier
GPU_BATCH_SIZE = 16   # RTX 3050 6GB VRAM — safe limit
CPU_BATCH_SIZE = 4    # CPU — smaller to avoid memory pressure


class EmbeddingGenerator:
    def __init__(self, model_name: str = "BAAI/bge-large-en"):
        logger.info(f"Initializing Embedding Generator: {model_name}")
        self.model_loaded = False
        self.model = None
        self.batch_size = CPU_BATCH_SIZE
        self.device_label = "CPU"

        try:
            from sentence_transformers import SentenceTransformer
            from utils.device import DEVICE

            self.model = SentenceTransformer(model_name)

            if DEVICE is not None and DEVICE.type == "cuda":
                self.model = self.model.to(DEVICE)
                self.batch_size = GPU_BATCH_SIZE
                self.device_label = f"GPU ({DEVICE})"
            else:
                self.batch_size = CPU_BATCH_SIZE
                self.device_label = "CPU"

            self.model_loaded = True
            logger.info(
                f"BGE-large-en loaded on {self.device_label} | "
                f"batch_size={self.batch_size}"
            )
            print(f"[Embeddings] Running on {self.device_label} | batch_size={self.batch_size}")

        except Exception as e:
            logger.warning(f"Failed to load SentenceTransformer: {e}")

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generates normalized BGE embeddings.
        Uses appropriate batch size for the detected hardware.
        Runs under torch.no_grad() for memory safety.
        """
        if not self.model_loaded or not self.model:
            # Return zero vectors of correct BGE-large dimensionality (1024)
            return [[0.0] * 1024 for _ in texts]

        try:
            import torch
            logger.info(
                f"Generating {len(texts)} embeddings on {self.device_label} "
                f"(batch_size={self.batch_size})..."
            )

            with torch.no_grad():
                embeddings = self.model.encode(
                    texts,
                    batch_size=self.batch_size,
                    normalize_embeddings=True,
                    show_progress_bar=False
                )

            return embeddings.tolist()

        except Exception as e:
            logger.error(f"Embedding generation error: {e}")
            return [[0.0] * 1024 for _ in texts]
