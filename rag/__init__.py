"""techdoc-rag: retrieval-augmented question answering over technical documents."""
from .config import Settings
from .pipeline import RAGPipeline

__all__ = ["Settings", "RAGPipeline"]
__version__ = "1.0.0"
