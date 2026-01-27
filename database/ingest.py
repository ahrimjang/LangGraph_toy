"""
PDF 인제스트 모듈
PDF 파일에서 텍스트를 추출하고 벡터 DB에 저장
"""
import os
import fitz  # PyMuPDF
import chromadb
from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama
from core.config import Config


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    PDF 파일에서 텍스트를 추출합니다.

    Args:
        pdf_path: PDF 파일 경로

    Returns:
        추출된 텍스트
    """
    text = ""
    try:
        with fitz.open(pdf_path) as doc:
            for page in doc:
                text += page.get_text("text") + "\n"
    except Exception as e:
        print(f"Error reading {pdf_path}: {e}")
    return text


def get_vector_index(documents, db_path: str = None):
    """
    추출된 문서를 ChromaDB에 저장하고 인덱스 생성

    Args:
        documents: LlamaIndex Document 리스트
        db_path: ChromaDB 저장 경로

    Returns:
        VectorStoreIndex 인스턴스
    """
    if db_path is None:
        db_path = Config.DB_PATH

    if not os.path.exists(os.path.dirname(db_path)):
        os.makedirs(os.path.dirname(db_path))

    # ChromaDB 설정
    db = chromadb.PersistentClient(path=db_path)
    chroma_collection = db.get_or_create_collection(name=Config.COLLECTION_NAME)

    # Vector Store 연결
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # 로컬 임베딩 모델 설정
    embed_model = OllamaEmbedding(
        model_name=Config.EMBEDDING_MODEL,
        base_url=Config.OLLAMA_BASE_URL,
    )

    # LLM 설정
    llm = Ollama(model=Config.LLM_MODEL, request_timeout=120.0)

    # 인덱스 생성 및 저장
    index = VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        embed_model=embed_model
    )
    return index


def run_ingestion(data_dir: str = None, db_path: str = None):
    """
    전체 인제스트 프로세스 실행

    Args:
        data_dir: PDF 파일이 있는 디렉토리
        db_path: ChromaDB 저장 경로

    Returns:
        VectorStoreIndex 인스턴스 또는 None
    """
    if data_dir is None:
        data_dir = Config.DATA_DIR
    if db_path is None:
        db_path = Config.DB_PATH

    raw_documents = []
    for filename in os.listdir(data_dir):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(data_dir, filename)
            content = extract_text_from_pdf(pdf_path)

            # Todo: 마스킹 함수 호출
            masked_content = content  # 현재는 마스킹 없이 원본 사용

            if content:
                doc = Document(
                    text=masked_content,
                    metadata={"file_name": filename}
                )
                raw_documents.append(doc)

    if raw_documents:
        index = get_vector_index(raw_documents, db_path=db_path)
        print(f"인덱스가 성공적으로 생성되었습니다. 총 문서 수: {len(raw_documents)}")
        return index
    else:
        print("데이터 디렉토리에 유효한 PDF 문서가 없습니다.")
        return None


if __name__ == "__main__":
    # 테스트 실행
    run_ingestion()
