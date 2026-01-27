"""
계약서 RAG Agent - FastAPI REST API
"""
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
import json
import os
import shutil

from core import (
    run_agent,
    run_agent_with_trace,
    create_rag_agent,
    generate_session_id,
    get_chat_history,
    memory,
    Config,
)
from database.ingest import run_ingestion
from database.manager import (
    get_collection_info,
    list_collections,
    delete_collection,
    reset_database,
)

app = FastAPI(
    title="계약서 RAG Agent API",
    description="LangGraph 기반 계약서 질의응답 시스템",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============== Request/Response 모델 ==============
class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None  # 세션 ID (대화 내역 유지용)
    verbose: bool = False

class QueryResponse(BaseModel):
    question: str
    answer: str
    session_id: Optional[str] = None
    search_count: Optional[int] = None
    sources: Optional[List[str]] = None

class SessionResponse(BaseModel):
    session_id: str

class ChatHistoryResponse(BaseModel):
    session_id: str
    history: List[dict]

class IngestRequest(BaseModel):
    data_dir: str = "./data"
    db_path: str = "./db/chroma_db"


# ============== 세션 API ==============
@app.post("/session", response_model=SessionResponse)
async def create_session():
    """
    새 대화 세션 생성
    """
    session_id = generate_session_id()
    return SessionResponse(session_id=session_id)


@app.get("/session/{session_id}/history", response_model=ChatHistoryResponse)
async def get_session_history(session_id: str):
    """
    세션의 대화 내역 조회
    """
    history = get_chat_history(session_id)
    return ChatHistoryResponse(session_id=session_id, history=history)


# ============== 채팅/질의 API ==============
@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    단일 질문에 대한 답변 반환

    - session_id를 제공하면 대화 내역이 유지됩니다.
    - session_id가 없으면 일회성 질문으로 처리됩니다.
    """
    try:
        if request.verbose:
            result = run_agent_with_trace(request.question, session_id=request.session_id)
            return QueryResponse(
                question=request.question,
                answer=result["answer"],
                session_id=request.session_id,
                search_count=result.get("search_count", 0),
                sources=[doc.metadata.get("file_name", "") for doc in result.get("context", [])]
            )
        else:
            answer = run_agent(request.question, session_id=request.session_id)
            return QueryResponse(
                question=request.question,
                answer=answer,
                session_id=request.session_id
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/stream")
async def chat_stream(request: QueryRequest):
    """
    스트리밍 응답 (각 노드 실행 단계별 반환)

    - session_id를 제공하면 대화 내역이 유지됩니다.
    """
    def generate():
        use_memory = request.session_id is not None
        agent = create_rag_agent(checkpointer=memory if use_memory else None)

        initial_state = {
            "query": request.question,
            "context": [],
            "chat_history": [],
            "answer": "",
            "needs_search": True,
            "search_count": 0
        }

        config = {"configurable": {"thread_id": request.session_id}} if use_memory else None

        for step in agent.stream(initial_state, config=config):
            node_name = list(step.keys())[0]
            node_state = step[node_name]

            event = {
                "node": node_name,
                "session_id": request.session_id,
                "data": {}
            }

            if node_name == "retrieve":
                event["data"]["doc_count"] = len(node_state.get("context", []))
            elif node_name in ["generate", "direct_answer"]:
                event["data"]["answer"] = node_state.get("answer", "")
            elif node_name == "evaluate":
                event["data"]["needs_search"] = node_state.get("needs_search", False)

            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


# ============== 인제스트 API ==============
UPLOAD_DIR = Config.UPLOAD_DIR


@app.post("/upload")
async def upload_and_ingest(file: UploadFile = File(...)):
    """
    PDF 파일 업로드 후 자동 인제스트

    - PDF 파일만 허용
    - 업로드 후 자동으로 벡터 DB에 저장
    """
    # PDF 파일 검증
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="PDF 파일만 업로드 가능합니다")

    try:
        # 업로드 디렉토리 생성
        os.makedirs(UPLOAD_DIR, exist_ok=True)

        # 파일 저장
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # 인제스트 실행
        index = run_ingestion(data_dir=UPLOAD_DIR)

        return {
            "status": "success",
            "message": f"'{file.filename}' 업로드 및 인덱싱 완료",
            "file_name": file.filename
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload/multiple")
async def upload_multiple_files(files: List[UploadFile] = File(...)):
    """
    여러 PDF 파일 업로드 후 자동 인제스트
    """
    uploaded_files = []
    errors = []

    # 업로드 디렉토리 생성
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            errors.append(f"'{file.filename}': PDF 파일이 아닙니다")
            continue

        try:
            file_path = os.path.join(UPLOAD_DIR, file.filename)
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            uploaded_files.append(file.filename)
        except Exception as e:
            errors.append(f"'{file.filename}': {str(e)}")

    # 업로드된 파일이 있으면 인제스트 실행
    if uploaded_files:
        try:
            run_ingestion(data_dir=UPLOAD_DIR)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"인제스트 실패: {str(e)}")

    return {
        "status": "success" if uploaded_files else "error",
        "uploaded": uploaded_files,
        "errors": errors,
        "message": f"{len(uploaded_files)}개 파일 업로드 및 인덱싱 완료"
    }


@app.get("/files")
async def list_uploaded_files():
    """
    업로드된 PDF 파일 목록 조회
    """
    if not os.path.exists(UPLOAD_DIR):
        return {"files": []}

    files = [f for f in os.listdir(UPLOAD_DIR) if f.lower().endswith(".pdf")]
    return {"files": files, "count": len(files)}


@app.delete("/files/{filename}")
async def delete_file(filename: str):
    """
    업로드된 파일 삭제 (DB 재인덱싱 필요)
    """
    file_path = os.path.join(UPLOAD_DIR, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="파일을 찾을 수 없습니다")

    try:
        os.remove(file_path)
        return {
            "status": "success",
            "message": f"'{filename}' 삭제 완료. DB 재인덱싱이 필요할 수 있습니다."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/ingest")
async def ingest(request: IngestRequest):
    """
    PDF 문서를 벡터 DB에 인제스트 (기존 파일 대상)
    """
    try:
        index = run_ingestion(data_dir=request.data_dir, db_path=request.db_path)
        if index:
            return {"status": "success", "message": "인제스트 완료"}
        else:
            return {"status": "warning", "message": "유효한 PDF 문서가 없습니다"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============== DB 관리 API ==============
@app.get("/db/info")
async def db_info():
    """
    현재 컬렉션 정보 조회
    """
    try:
        info = get_collection_info()
        return info or {"error": "컬렉션을 찾을 수 없습니다"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/db/collections")
async def db_collections():
    """
    모든 컬렉션 목록 조회
    """
    try:
        collections = list_collections()
        return {"collections": [col.name for col in collections]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# /db/search 엔드포인트 제거됨 (보안: 계약서 내용 직접 검색 방지)


@app.delete("/db/collection")
async def db_delete():
    """
    컬렉션 삭제
    """
    try:
        success = delete_collection()
        if success:
            return {"status": "success", "message": "컬렉션이 삭제되었습니다"}
        else:
            return {"status": "error", "message": "삭제 실패"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/db/reset")
async def db_reset():
    """
    전체 DB 초기화
    """
    try:
        reset_database()
        return {"status": "success", "message": "DB가 초기화되었습니다"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============== 상태 확인 API ==============
@app.get("/health")
async def health_check():
    """
    서버 상태 확인
    """
    return {"status": "healthy"}


@app.get("/graph")
async def get_graph():
    """
    LangGraph 구조를 Mermaid 형식으로 반환
    """
    try:
        agent = create_rag_agent()
        graph = agent.get_graph()
        return {"mermaid": graph.draw_mermaid()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
