"""
Services module - 외부 서비스 통합
"""
from .llm import get_llm, get_embeddings
from .web_search import search_web

__all__ = [
    "get_llm",
    "get_embeddings",
    "search_web",
]
