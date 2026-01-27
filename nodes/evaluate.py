"""
답변 평가 노드
답변의 품질을 평가하고 재검색 필요 여부를 결정합니다.
"""
from langchain_core.messages import HumanMessage, SystemMessage
from core.state import AgentState
from core.config import Config
from services.llm import get_llm


def evaluate_answer(state: AgentState) -> AgentState:
    """
    답변 평가 노드: 답변의 품질을 평가하고 재검색 필요 여부 결정
    """
    llm = get_llm()

    system_prompt = """당신은 답변 품질 평가 전문가입니다.
주어진 질문과 답변을 보고 답변이 충분한지 평가해주세요.

평가 기준:
- 질문에 대한 직접적인 답변이 있는가?
- 구체적인 정보(날짜, 금액, 이름 등)가 필요한 경우 제공되었는가?
- "정보를 찾을 수 없다"는 답변도 유효한 답변임

"SUFFICIENT" (충분함) 또는 "INSUFFICIENT" (불충분함) 으로만 답변하세요."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"질문: {state['query']}\n\n답변: {state['answer']}")
    ]

    response = llm.invoke(messages)
    is_sufficient = "SUFFICIENT" in response.content.upper()

    # 검색 횟수 제한 확인
    if state.get("search_count", 0) >= Config.MAX_SEARCH_COUNT:
        is_sufficient = True  # 최대 검색 횟수 도달 시 강제 종료

    return {
        **state,
        "needs_search": not is_sufficient
    }
