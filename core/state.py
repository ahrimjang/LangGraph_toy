"""
LangGraph Agent 상태 정의
"""
from typing import TypedDict, Annotated, List
from langchain_core.messages import BaseMessage
from langchain_core.documents import Document
import operator


class AgentState(TypedDict):
    """Agent의 상태를 정의"""
    query: str                                          # 사용자 질문
    context: List[Document]                             # 검색된 문서들
    chat_history: Annotated[List[BaseMessage], operator.add]  # 대화 히스토리 (누적)
    answer: str                                         # 최종 답변
    needs_search: bool                                  # 검색 필요 여부
    search_count: int                                   # 검색 횟수 (무한루프 방지)
    query_type: str                                     # 질문 유형: "search", "list_docs", "legal", "general"
