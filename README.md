# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

LangGraph 기반 계약서 RAG (Retrieval-Augmented Generation) Agent 프로젝트. PDF 계약서를 파싱하여 ChromaDB에 벡터 인덱싱하고, LangGraph를 사용한 AI Agent로 질의응답 시스템을 구현. 세션 기반 대화 내역을 SQLite에 영구 저장. 법률 정보 웹 검색 기능 포함.

## Prerequisites

- Ollama 실행 필요 (`http://localhost:11434`)
- 필요 모델: `llama3` (LLM), `mxbai-embed-large` (임베딩)
- PDF 파일은 `./data/` 디렉토리에 위치

## Commands

```bash
# 의존성 설치
pip install -r requirements.txt

# PDF 인제스트 (벡터 DB 저장)
python main.py ingest

# 대화형 채팅 모드
python main.py chat
python main.py chat -v  # verbose 모드

# 단일 질문
python main.py query -q "계약 기간은?"

# 그래프 구조 시각화
python main.py visualize

# API 서버 실행
python api.py
# 또는: uvicorn api:app --reload --port 8000

# API 테스트
python tests/test_api.py

# DB 관리
python -m database.manager info          # 컬렉션 정보
python -m database.manager peek 5        # 문서 미리보기
python -m database.manager search "쿼리"  # 유사도 검색
python -m database.manager reset         # DB 초기화
```

## Architecture

### LangGraph Agent 흐름 (`core/graph.py`)

```
[analyze] → query_type 분석
    ├── list_docs → [list_documents] → END (문서 목록/검색)
    ├── legal → [search_legal_info] → END (법률 웹 검색)
    ├── search → [retrieve] → [generate] → [evaluate] → 충분?
    │                                          ├── No → [retrieve] (재검색, 최대 3회)
    │                                          └── Yes → END
    └── general → [direct_answer] → END
```

### 모듈 구조

```
langGraph/
├── main.py                    # CLI 진입점
├── api.py                     # FastAPI REST API 서버
│
├── core/                      # 핵심 로직
│   ├── __init__.py            # 모듈 export
│   ├── config.py              # 설정 중앙화
│   ├── state.py               # AgentState 정의
│   ├── graph.py               # 그래프 구성 + 라우팅
│   └── runner.py              # 실행 함수 (run_agent 등)
│
├── nodes/                     # LangGraph 노드
│   ├── __init__.py
│   ├── analyze.py             # analyze_query
│   ├── retrieve.py            # retrieve_documents
│   ├── generate.py            # generate_answer, direct_answer
│   ├── evaluate.py            # evaluate_answer
│   ├── list_docs.py           # list_documents
│   └── legal_search.py        # search_legal_info
│
├── database/                  # DB 관련
│   ├── __init__.py
│   ├── vectorstore.py         # ChromaDB 연결
│   ├── manager.py             # DB 관리 유틸리티
│   └── ingest.py              # PDF 인제스트
│
├── services/                  # 외부 서비스
│   ├── __init__.py
│   ├── llm.py                 # Ollama LLM/Embedding
│   └── web_search.py          # DuckDuckGo 검색
│
├── data/                      # PDF 저장
├── db/                        # 데이터베이스
│   ├── chroma_db/             # ChromaDB 벡터 저장소
│   └── chat_history.db        # 대화 내역 SQLite
├── docs/
│   ├── API_SPECIFICATION.md   # API 상세 명세서
│   └── WEB_SERVICE_GUIDE.md   # 웹 서비스 개발 가이드
├── frontend/
│   └── index.html             # 샘플 웹 프론트엔드 (프로토타입)
├── contract-rag-frontend/     # React 프론트엔드 (TypeScript + React Compiler)
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── services/
│   │   └── App.tsx
│   └── package.json
├── tests/
│   └── test_api.py            # API 테스트 스크립트
└── requirements.txt           # Python 의존성
```

### 핵심 컴포넌트

| 모듈 | 설명 |
|------|------|
| `core/config.py` | 중앙화된 설정 (DB 경로, 모델 이름 등) |
| `core/state.py` | AgentState TypedDict 정의 |
| `core/graph.py` | LangGraph 그래프 구성 및 라우팅 |
| `core/runner.py` | Agent 실행 함수 (run_agent, run_agent_with_trace) |
| `nodes/*` | 개별 노드 함수 (analyze, retrieve, generate 등) |
| `database/vectorstore.py` | ChromaDB 벡터스토어 연결 |
| `database/ingest.py` | PDF 텍스트 추출 및 인덱싱 |
| `database/manager.py` | DB 관리 CLI 유틸리티 |
| `services/llm.py` | Ollama LLM/임베딩 인스턴스 |
| `services/web_search.py` | DuckDuckGo 법률 검색 |

### AgentState 필드

| 필드 | 타입 | 설명 |
|------|------|------|
| `query` | str | 사용자 질문 |
| `context` | List[Document] | 검색된 문서들 |
| `chat_history` | List[BaseMessage] | 대화 히스토리 (누적) |
| `answer` | str | 최종 답변 |
| `needs_search` | bool | 검색 필요 여부 |
| `search_count` | int | 검색 횟수 (무한루프 방지) |
| `query_type` | str | 질문 유형 (search, list_docs, legal, general) |

### REST API 엔드포인트 (`api.py`)

| Method | Endpoint | 설명 |
|--------|----------|------|
| GET | `/health` | 서버 상태 |
| POST | `/session` | 새 세션 생성 |
| GET | `/session/{id}/history` | 대화 내역 조회 |
| POST | `/query` | 질문 (session_id로 대화 유지) |
| POST | `/chat/stream` | 스트리밍 응답 (SSE) |
| POST | `/upload` | 단일 파일 업로드 및 인덱싱 |
| POST | `/upload/multiple` | 여러 파일 업로드 |
| GET | `/files` | 업로드된 파일 목록 |
| DELETE | `/files/{filename}` | 파일 삭제 |
| POST | `/ingest` | data 폴더 전체 인제스트 |
| GET | `/db/info` | DB 정보 |
| DELETE | `/db/reset` | DB 초기화 |
| GET | `/graph` | LangGraph 구조 (Mermaid) |

Swagger UI: `http://localhost:8000/docs`

### 질문 유형별 동작

| 질문 유형 | 예시 | 처리 노드 |
|-----------|------|-----------|
| 문서 목록 | "계약서 뭐 있어?" | list_documents |
| 내용 검색 | "위약금 관련 계약서?" | list_documents (유사도 검색) |
| 계약 내용 | "계약 기간은?" | retrieve → generate |
| 법률 정보 | "이거 법적으로 문제없어?" | search_legal_info |
| 일반 대화 | "안녕" | direct_answer |

### 설정값 (`core/config.py`)

| 설정 | 값 |
|------|-----|
| DB_PATH | `./db/chroma_db` |
| CHAT_DB_PATH | `./db/chat_history.db` |
| COLLECTION_NAME | `contracts_docs` |
| EMBEDDING_MODEL | `mxbai-embed-large` |
| LLM_MODEL | `llama3` |
| MAX_SEARCH_COUNT | 3 |
| OLLAMA_BASE_URL | `http://localhost:11434` |

## Key Dependencies

- **LangGraph + langgraph-checkpoint-sqlite**: Agent 워크플로우 및 상태 영구 저장
- **LangChain + langchain-ollama**: LLM/임베딩 통합
- **ChromaDB + langchain-chroma**: 벡터 스토어
- **LlamaIndex**: PDF 인제스트 시 Document 처리
- **PyMuPDF (fitz)**: PDF 텍스트 추출
- **DuckDuckGo-search**: 법률 정보 웹 검색
- **FastAPI + uvicorn**: REST API 서버
- **python-multipart**: 파일 업로드 처리

## Documentation

- **API 명세서**: `docs/API_SPECIFICATION.md` - 모든 엔드포인트 상세 설명 및 예시
- **웹 서비스 가이드**: `docs/WEB_SERVICE_GUIDE.md` - 아키텍처, React 예시, Docker 배포
- **샘플 프론트엔드**: `frontend/index.html` - 파일 업로드, 채팅 UI 프로토타입

## Frontend (React)

```bash
cd contract-rag-frontend
npm install
npm run dev
```

- **Tech Stack**: React + TypeScript + React Compiler + Vite
- **API Base URL**: `http://localhost:8000` (api.py 서버)

## Production Database Migration (PostgreSQL + pgvector)

현재 로컬 개발용 DB (ChromaDB + SQLite)를 프로덕션 환경으로 마이그레이션할 때 참고.

### 현재 vs 프로덕션 DB 구성

| 용도 | 현재 (로컬) | 프로덕션 권장 |
|------|------------|--------------|
| 벡터 저장소 | ChromaDB (파일 기반) | **pgvector** (PostgreSQL 확장) |
| 대화 내역 | SQLite | **PostgreSQL** |

### pgvector 선택 이유

- 별도 벡터 DB 서비스 불필요 (인프라 단순화)
- 벡터 검색 + 대화 내역을 하나의 DB에서 관리
- 백업/복구가 기존 PostgreSQL 운영과 동일
- LangChain `PGVector`, LangGraph `PostgresSaver` 공식 지원

### 필요한 의존성

```bash
pip install pgvector psycopg2-binary langgraph-checkpoint-postgres langchain-postgres
```

### config.py 변경 예시

```python
class Config:
    # PostgreSQL 연결
    POSTGRES_URL = "postgresql://user:password@host:5432/contract_rag"

    # 벡터 저장소 (pgvector)
    COLLECTION_NAME = "contracts_docs"

    # 모델 설정 (동일)
    EMBEDDING_MODEL = "mxbai-embed-large"
    LLM_MODEL = "llama3"
```

### 수정 필요 파일

| 파일 | 변경 내용 |
|------|----------|
| `database/vectorstore.py` | `Chroma` → `PGVector` |
| `database/ingest.py` | ChromaDB → pgvector 저장 로직 |
| `database/manager.py` | ChromaDB 클라이언트 → psycopg2 |
| `core/runner.py` | `SqliteSaver` → `PostgresSaver` |

### vectorstore.py 변경 예시

```python
from langchain_postgres import PGVector
from core.config import Config

def get_vectorstore():
    return PGVector(
        embeddings=get_embeddings(),
        collection_name=Config.COLLECTION_NAME,
        connection=Config.POSTGRES_URL,
        use_jsonb=True,
    )
```

### runner.py 변경 예시

```python
from langgraph.checkpoint.postgres import PostgresSaver
from core.config import Config

# PostgreSQL 연결
conn = psycopg2.connect(Config.POSTGRES_URL)
memory = PostgresSaver(conn)
```

### PostgreSQL 설정

```sql
-- pgvector 확장 설치 (DB에서 1회 실행)
CREATE EXTENSION IF NOT EXISTS vector;

-- 필요시 테이블 자동 생성됨 (LangChain이 처리)
```
