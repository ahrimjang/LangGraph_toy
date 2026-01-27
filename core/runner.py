"""
Agent 실행 함수
RAG Agent 실행 및 세션 관리
"""
import uuid
import sqlite3
from typing import List
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import HumanMessage
from core.config import Config

# DB 디렉토리 생성
Config.ensure_directories()

# SQLite 연결
conn = sqlite3.connect(Config.CHAT_DB_PATH, check_same_thread=False)
memory = SqliteSaver(conn)


def generate_session_id() -> str:
    """새 세션 ID 생성"""
    return str(uuid.uuid4())


def run_agent(query: str, session_id: str = None) -> str:
    """
    RAG Agent 실행

    Args:
        query: 사용자 질문
        session_id: 세션 ID (대화 내역 유지용, None이면 새 세션)

    Returns:
        AI 답변
    """
    # 지연 import로 순환 참조 방지
    from core.graph import create_rag_agent

    # 세션 ID가 있으면 메모리 체크포인터 사용
    use_memory = session_id is not None
    agent = create_rag_agent(checkpointer=memory if use_memory else None)

    initial_state = {
        "query": query,
        "context": [],
        "chat_history": [],
        "answer": "",
        "needs_search": True,
        "search_count": 0,
        "query_type": ""
    }

    # Agent 실행
    if use_memory:
        config = {"configurable": {"thread_id": session_id}}
        result = agent.invoke(initial_state, config=config)
    else:
        result = agent.invoke(initial_state)

    return result["answer"]


def run_agent_with_trace(query: str, session_id: str = None) -> dict:
    """
    RAG Agent 실행 (상세 추적 포함)

    Args:
        query: 사용자 질문
        session_id: 세션 ID (대화 내역 유지용, None이면 새 세션)

    Returns:
        전체 상태 정보
    """
    # 지연 import로 순환 참조 방지
    from core.graph import create_rag_agent

    # 세션 ID가 있으면 메모리 체크포인터 사용
    use_memory = session_id is not None
    agent = create_rag_agent(checkpointer=memory if use_memory else None)

    initial_state = {
        "query": query,
        "context": [],
        "chat_history": [],
        "answer": "",
        "needs_search": True,
        "search_count": 0,
        "query_type": ""
    }

    config = {"configurable": {"thread_id": session_id}} if use_memory else None

    # Agent 실행 (스트리밍으로 각 단계 확인)
    print("\n" + "="*50)
    print(f"Agent 실행 시작 (세션: {session_id or '없음'})")
    print("="*50)

    for step in agent.stream(initial_state, config=config):
        node_name = list(step.keys())[0]
        print(f"\n>> 노드: {node_name}")

        if node_name == "analyze":
            query_type = step[node_name].get("query_type", "")
            print(f"   질문 유형: {query_type}")
        elif node_name == "retrieve":
            docs = step[node_name].get("context", [])
            print(f"   검색된 문서 수: {len(docs)}")
        elif node_name == "list_documents":
            print(f"   문서 목록 조회 완료")
        elif node_name == "search_legal":
            print(f"   법률 정보 검색 완료")
        elif node_name == "generate" or node_name == "direct_answer":
            answer = step[node_name].get("answer", "")
            print(f"   생성된 답변 미리보기: {answer[:100]}...")

    # 최종 결과 반환
    if use_memory:
        result = agent.invoke(initial_state, config=config)
    else:
        result = agent.invoke(initial_state)

    print("\n" + "="*50)
    print("Agent 실행 완료")
    print("="*50)

    return result


def get_chat_history(session_id: str) -> List[dict]:
    """
    세션의 대화 내역 조회

    Args:
        session_id: 세션 ID

    Returns:
        대화 내역 리스트
    """
    # 지연 import로 순환 참조 방지
    from core.graph import create_rag_agent

    agent = create_rag_agent(checkpointer=memory)
    config = {"configurable": {"thread_id": session_id}}

    try:
        state = agent.get_state(config)
        history = state.values.get("chat_history", [])
        return [
            {
                "role": "user" if isinstance(m, HumanMessage) else "assistant",
                "content": m.content
            }
            for m in history
        ]
    except Exception:
        return []
