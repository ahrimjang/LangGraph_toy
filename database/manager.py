"""
ChromaDB 관리 유틸리티
벡터 DB 조회, 삭제, 관리 기능 제공
"""
import shutil
import os
import chromadb
from langchain_chroma import Chroma
from core.config import Config
from services.llm import get_embeddings


def get_client():
    """ChromaDB 클라이언트 반환"""
    return chromadb.PersistentClient(path=Config.DB_PATH)


def get_vectorstore():
    """LangChain 벡터스토어 반환"""
    embeddings = get_embeddings()
    return Chroma(
        collection_name=Config.COLLECTION_NAME,
        persist_directory=Config.DB_PATH,
        embedding_function=embeddings
    )


def list_collections():
    """모든 컬렉션 목록 조회"""
    client = get_client()
    collections = client.list_collections()

    print("\n[저장된 컬렉션 목록]")
    print("-" * 40)

    if not collections:
        print("저장된 컬렉션이 없습니다.")
        return []

    for col in collections:
        print(f"  - {col.name}")

    return collections


def get_collection_info(collection_name: str = None):
    """컬렉션 상세 정보 조회"""
    if collection_name is None:
        collection_name = Config.COLLECTION_NAME

    client = get_client()

    try:
        collection = client.get_collection(collection_name)
        count = collection.count()

        print(f"\n[컬렉션: {collection_name}]")
        print("-" * 40)
        print(f"  문서 수: {count}")

        return {"name": collection_name, "count": count}

    except Exception as e:
        print(f"컬렉션 조회 실패: {e}")
        return None


def peek_documents(limit: int = 5, collection_name: str = None):
    """저장된 문서 미리보기"""
    if collection_name is None:
        collection_name = Config.COLLECTION_NAME

    client = get_client()

    try:
        collection = client.get_collection(collection_name)
        results = collection.peek(limit=limit)

        print(f"\n[문서 미리보기 (상위 {limit}개)]")
        print("=" * 50)

        for i, (doc_id, metadata, document) in enumerate(zip(
            results['ids'],
            results['metadatas'],
            results['documents']
        )):
            print(f"\n[문서 {i+1}]")
            print(f"  ID: {doc_id}")
            print(f"  메타데이터: {metadata}")
            print(f"  내용 미리보기: {document[:200]}...")
            print("-" * 40)

        return results

    except Exception as e:
        print(f"문서 조회 실패: {e}")
        return None


def search_documents(query: str, k: int = 4):
    """유사도 검색 테스트"""
    vectorstore = get_vectorstore()

    print(f"\n[검색 쿼리]: {query}")
    print(f"[검색 결과 수]: {k}")
    print("=" * 50)

    results = vectorstore.similarity_search_with_score(query, k=k)

    for i, (doc, score) in enumerate(results):
        print(f"\n[결과 {i+1}] (유사도 점수: {score:.4f})")
        print(f"  출처: {doc.metadata.get('file_name', '알 수 없음')}")
        print(f"  내용: {doc.page_content[:300]}...")
        print("-" * 40)

    return results


def delete_collection(collection_name: str = None):
    """컬렉션 삭제"""
    if collection_name is None:
        collection_name = Config.COLLECTION_NAME

    client = get_client()

    try:
        client.delete_collection(collection_name)
        print(f"컬렉션 '{collection_name}'이 삭제되었습니다.")
        return True

    except Exception as e:
        print(f"컬렉션 삭제 실패: {e}")
        return False


def reset_database():
    """전체 데이터베이스 초기화"""
    if os.path.exists(Config.DB_PATH):
        shutil.rmtree(Config.DB_PATH)
        print(f"데이터베이스가 초기화되었습니다: {Config.DB_PATH}")
    else:
        print("초기화할 데이터베이스가 없습니다.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("""
ChromaDB 관리 도구

사용법:
  python -m database.manager list          - 컬렉션 목록
  python -m database.manager info          - 컬렉션 정보
  python -m database.manager peek [N]      - 문서 미리보기 (N개)
  python -m database.manager search "쿼리"  - 유사도 검색
  python -m database.manager delete        - 컬렉션 삭제
  python -m database.manager reset         - DB 전체 초기화
        """)
        sys.exit(0)

    command = sys.argv[1]

    if command == "list":
        list_collections()

    elif command == "info":
        get_collection_info()

    elif command == "peek":
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        peek_documents(limit)

    elif command == "search":
        if len(sys.argv) < 3:
            print("검색어를 입력해주세요.")
        else:
            query = sys.argv[2]
            search_documents(query)

    elif command == "delete":
        confirm = input("정말 삭제하시겠습니까? (yes/no): ")
        if confirm.lower() == "yes":
            delete_collection()

    elif command == "reset":
        confirm = input("전체 DB를 초기화하시겠습니까? (yes/no): ")
        if confirm.lower() == "yes":
            reset_database()

    else:
        print(f"알 수 없는 명령: {command}")
