import os
import fitz  # PyMuPDF
import chromadb
from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.vector_stores.chroma import ChromaVectorStore

# LLM 및 임베딩 모델
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama

def extract_text_from_pdf(pdf_path):
    """
    PDF 파일에서 텍스트를 추출합니다.
    """
    text = ""
    try:
        # PDF 문서 열기
        with fitz.open(pdf_path) as doc:
            for page in doc:
                # 페이지별로 텍스트 추출 (표 구조를 어느 정도 유지함)
                text += page.get_text("text") + "\n"
    except Exception as e:
        print(f"Error reading {pdf_path}: {e}")
    return text

def get_vector_index(documents, db_path="./db/chroma_db"):
    """
    추출 및 마스킹된 문서를 ChromaDB에 저장하고 인덱스 생성
    """
    if not os.path.exists(os.path.dirname(db_path)):
        os.makedirs(os.path.dirname(db_path))

    # 1. ChromaDB 설정
    db = chromadb.PersistentClient(path=db_path)
    chroma_collection = db.get_or_create_collection(name="contracts_docs")

    # 2. Vector Store 연결
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # 3. 로컬 임베딩 모델 설정 (한국어 지원 모델)
    embed_model = OllamaEmbedding(
        model_name="mxbai-embed-large",
        base_url="http://localhost:11434", # Ollama 기본 주소
    )

    # 2. LLM 설정
    llm = Ollama(model="llama3", request_timeout=120.0)

    # 4. 인덱스 생성 및 저장
    index = VectorStoreIndex.from_documents(
        documents, 
        storage_context=storage_context, 
        embed_model=embed_model)
    return index


def run_ingestion(data_dir="./data", db_path="./db/chroma_db"):
    """
    전체 인제스트 프로세스 실행
    데이터 디렉토리에서 PDF 파일을 읽고 인덱스를 생성합니다.
    """
    # DB 초기화
    conn = init_db()
    cursor = conn.cursor()

    raw_documents = []
    for filename in os.listdir(data_dir):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(data_dir, filename)
            content = extract_text_from_pdf(pdf_path)

            # Todo: 마스킹 함수 호출
            # masked_content = mask_pii(content)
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
    run_ingestion()

    # # 1. 저장된 DB 경로 연결
    # client = chromadb.PersistentClient(path="./db/chroma_db")

    # # 2. 컬렉션 가져오기
    # collection = client.get_collection("contracts_docs")

    # # 3. 데이터 상위 5개 조회 (텍스트와 메타데이터 확인)
    # results = collection.peek(limit=5)

    # print("--- 저장된 데이터 확인 ---")
    # print(f"IDs: {results['ids']}")
    # print(f"Metadata: {results['metadatas']}")
    # print(f"Documents: {results['documents']}") # 마스킹된 텍스트가 여기 나옵니다.