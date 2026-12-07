"""
utils/device.py — Centralized hardware device configuration.

Automatically detects GPU (CUDA) availability and falls back to CPU.
Import DEVICE from here in all model files for consistent hardware usage.
"""
# Windows OpenMP & HuggingFace Hub fixes — must be set before torch/transformers imports
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import logging

logger = logging.getLogger(__name__)


def get_device():
    """
    Returns the best available torch device.
    Priority: CUDA (GPU) → CPU
    """
    try:
        import torch
        if torch.cuda.is_available():
            device = torch.device("cuda")
            gpu_name = torch.cuda.get_device_name(0)
            vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
            logger.info(f"GPU detected: {gpu_name} ({vram_gb:.1f} GB VRAM) — using CUDA")
            print(f"[Device] GPU: {gpu_name} ({vram_gb:.1f} GB VRAM) — CUDA enabled ✅")
            return device
        else:
            logger.info("No GPU detected — using CPU")
            print("[Device] No GPU detected — running on CPU")
            return torch.device("cpu")
    except ImportError:
        logger.warning("PyTorch not installed. Device detection unavailable.")
        return None


# Singleton device — imported by all model modules
DEVICE = get_device()
