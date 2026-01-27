"""
질문 분석 노드
사용자 질문의 유형을 판단합니다.
"""
from langchain_core.messages import HumanMessage, SystemMessage
from core.state import AgentState
from services.llm import get_llm


def analyze_query(state: AgentState) -> AgentState:
    """
    질문 분석 노드: 질문 유형 판단 (문서목록/검색/법률/일반대화)
    """
    llm = get_llm()

    # 대화 히스토리 요약 (최근 6개 메시지만)
    history_summary = ""
    recent_history = state.get("chat_history", [])[-6:]
    if recent_history:
        history_summary = "\n최근 대화:\n" + "\n".join([
            f"{'사용자' if isinstance(m, HumanMessage) else 'AI'}: {m.content[:100]}"
            for m in recent_history
        ])

    system_prompt = f"""당신은 계약서 분석 전문가입니다.
사용자의 질문 유형을 판단해주세요.

**질문 유형:**

1. LIST_DOCS - 저장된 문서 목록을 묻는 경우:
   - "어떤 계약서 있어?", "문서 목록 보여줘", "저장된 파일이 뭐야?"
   - "계약서 몇 개야?", "어떤 문서들이 있나요?"

2. SEARCH - 계약서 내용 검색이 필요한 경우:
   - 계약 조건, 금액, 날짜 등 구체적인 정보 질문
   - 계약 당사자, 의무, 권리에 대한 질문
   - 특정 조항이나 내용에 대한 질문

3. LEGAL - 법률 정보 검색이 필요한 경우:
   - "이거 법적으로 문제 없어?", "관련 법률이 뭐야?"
   - "판례 찾아줘", "법적 효력", "위반 시 처벌"
   - 계약서 내용과 관련된 법률/판례 질문

4. GENERAL - 일반 대화 (검색 불필요):
   - 일반적인 인사말
   - 계약서와 무관한 질문
{history_summary}

"LIST_DOCS", "SEARCH", "LEGAL", "GENERAL" 중 하나로만 답변하세요."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"질문: {state['query']}")
    ]

    response = llm.invoke(messages)
    response_upper = response.content.upper()

    # 질문 유형 판단
    if "LIST_DOCS" in response_upper:
        query_type = "list_docs"
    elif "LEGAL" in response_upper:
        query_type = "legal"
    elif "SEARCH" in response_upper:
        query_type = "search"
    else:
        query_type = "general"

    return {
        **state,
        "query_type": query_type,
        "needs_search": query_type == "search",
        "chat_history": [HumanMessage(content=state['query'])]
    }
