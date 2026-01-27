"""
LLM 및 임베딩 서비스
Ollama 기반 LLM/임베딩 모델 관리
"""
from langchain_ollama import ChatOllama, OllamaEmbeddings
from core.config import Config


def get_llm(temperature: float = 0):
    """Ollama LLM 인스턴스 생성"""
    return ChatOllama(model=Config.LLM_MODEL, temperature=temperature)


def get_embeddings():
    """Ollama 임베딩 모델 인스턴스 생성"""
    return OllamaEmbeddings(model=Config.EMBEDDING_MODEL)
