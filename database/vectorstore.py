"""
벡터 스토어 연결 및 관리
ChromaDB 벡터 데이터베이스 연결
"""
import chromadb
from langchain_chroma import Chroma
from core.config import Config
from services.llm import get_embeddings


def get_vectorstore():
    """ChromaDB 벡터스토어 연결"""
    embeddings = get_embeddings()
    vectorstore = Chroma(
        collection_name=Config.COLLECTION_NAME,
        persist_directory=Config.DB_PATH,
        embedding_function=embeddings
    )
    return vectorstore


def get_stored_documents_info() -> dict:
    """저장된 문서 정보 조회

    Returns:
        문서 정보 딕셔너리 (total_chunks, files, file_count)
    """
    try:
        client = chromadb.PersistentClient(path=Config.DB_PATH)
        collection = client.get_collection(Config.COLLECTION_NAME)

        # 모든 문서의 메타데이터 조회
        results = collection.get(include=["metadatas"])

        # 파일명 추출 (중복 제거)
        file_names = set()
        for metadata in results.get("metadatas", []):
            if metadata and "file_name" in metadata:
                file_names.add(metadata["file_name"])

        return {
            "total_chunks": collection.count(),
            "files": sorted(list(file_names)),
            "file_count": len(file_names)
        }
    except Exception as e:
        return {
            "total_chunks": 0,
            "files": [],
            "file_count": 0,
            "error": str(e)
        }
