"""
중앙화된 설정 관리
모든 설정값을 한 곳에서 관리합니다.
"""
import os


class Config:
    """애플리케이션 설정"""

    # 데이터베이스 경로
    DB_PATH = "./db/chroma_db"
    CHAT_DB_PATH = "./db/chat_history.db"

    # ChromaDB 설정
    COLLECTION_NAME = "contracts_docs"

    # 모델 설정
    EMBEDDING_MODEL = "mxbai-embed-large"
    LLM_MODEL = "llama3"
    OLLAMA_BASE_URL = "http://localhost:11434"

    # Agent 설정
    MAX_SEARCH_COUNT = 3

    # 파일 경로
    DATA_DIR = "./data"
    UPLOAD_DIR = "./data"

    @classmethod
    def ensure_directories(cls):
        """필요한 디렉토리 생성"""
        os.makedirs(os.path.dirname(cls.DB_PATH), exist_ok=True)
        os.makedirs(os.path.dirname(cls.CHAT_DB_PATH), exist_ok=True)
        os.makedirs(cls.DATA_DIR, exist_ok=True)
