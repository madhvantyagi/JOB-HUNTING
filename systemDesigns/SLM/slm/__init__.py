"""Small Language Model — an educational, from-scratch decoder-only Transformer."""

from .config import SLMConfig
from .model import SLM

__all__ = ["SLM", "SLMConfig"]
