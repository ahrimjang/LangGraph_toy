"""
LangGraph 그래프 구성
Agent 워크플로우 정의 및 라우팅 로직
"""
from typing import Literal
from langgraph.graph import StateGraph, END
from core.state import AgentState
from nodes import (
    analyze_query,
    retrieve_documents,
    generate_answer,
    generate_direct_answer,
    evaluate_answer,
    list_documents,
    search_legal_info,
)


def route_by_query_type(state: AgentState) -> Literal["retrieve", "list_documents", "search_legal", "direct_answer"]:
    """질문 유형에 따라 분기"""
    query_type = state.get("query_type", "general")

    if query_type == "list_docs":
        return "list_documents"
    elif query_type == "legal":
        return "search_legal"
    elif query_type == "search":
        return "retrieve"
    else:
        return "direct_answer"


def route_after_evaluation(state: AgentState) -> Literal["retrieve", "end"]:
    """평가 결과에 따라 재검색 또는 종료"""
    if state.get("needs_search", False):
        return "retrieve"
    return "end"


def create_rag_agent(checkpointer=None):
    """LangGraph RAG Agent 생성

    Args:
        checkpointer: 대화 내역 저장용 체크포인터 (None이면 메모리 사용 안함)

    Returns:
        컴파일된 LangGraph Agent
    """
    # 그래프 생성
    workflow = StateGraph(AgentState)

    # 노드 추가
    workflow.add_node("analyze", analyze_query)
    workflow.add_node("retrieve", retrieve_documents)
    workflow.add_node("generate", generate_answer)
    workflow.add_node("direct_answer", generate_direct_answer)
    workflow.add_node("list_documents", list_documents)
    workflow.add_node("search_legal", search_legal_info)
    workflow.add_node("evaluate", evaluate_answer)

    # 엣지 연결
    workflow.set_entry_point("analyze")

    # 분석 후 질문 유형에 따라 분기
    workflow.add_conditional_edges(
        "analyze",
        route_by_query_type,
        {
            "retrieve": "retrieve",
            "list_documents": "list_documents",
            "search_legal": "search_legal",
            "direct_answer": "direct_answer"
        }
    )

    # 검색 후 답변 생성
    workflow.add_edge("retrieve", "generate")

    # 답변 생성 후 평가
    workflow.add_edge("generate", "evaluate")

    # 평가 후 재검색 또는 종료
    workflow.add_conditional_edges(
        "evaluate",
        route_after_evaluation,
        {
            "retrieve": "retrieve",
            "end": END
        }
    )

    # 직접 답변 후 종료
    workflow.add_edge("direct_answer", END)

    # 문서 목록 답변 후 종료
    workflow.add_edge("list_documents", END)

    # 법률 검색 후 종료
    workflow.add_edge("search_legal", END)

    # 그래프 컴파일 (체크포인터 옵션)
    return workflow.compile(checkpointer=checkpointer)
