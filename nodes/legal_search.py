"""
법률 정보 검색 노드
웹에서 관련 법률/판례를 검색합니다.
"""
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from core.state import AgentState
from services.llm import get_llm
from services.web_search import search_web


def search_legal_info(state: AgentState) -> AgentState:
    """
    법률 정보 검색 노드: 웹에서 관련 법률/판례 검색
    """
    llm = get_llm()
    query = state.get("query", "")

    # 검색 키워드 추출
    keyword_prompt = """사용자의 질문에서 법률 검색에 적합한 키워드를 추출해주세요.
계약 관련 법률, 판례, 규정을 찾기 위한 검색어를 만들어주세요.

예시:
- "위약금 30%가 법적으로 유효해?" → "계약 위약금 상한 판례"
- "계약 해지 통보 기간" → "계약 해지 통보 기간 민법"

검색 키워드만 출력하세요."""

    messages = [
        SystemMessage(content=keyword_prompt),
        HumanMessage(content=f"질문: {query}")
    ]

    keyword_response = llm.invoke(messages)
    search_keyword = keyword_response.content.strip()

    # 웹 검색 수행
    search_results = search_web(f"{search_keyword} 법률 판례", max_results=5)

    # 검색 결과 정리
    if search_results and "error" not in search_results[0]:
        results_text = "\n\n".join([
            f"**[{i+1}] {r.get('title', '제목없음')}**\n{r.get('body', '')}\n출처: {r.get('href', '')}"
            for i, r in enumerate(search_results)
        ])

        # LLM으로 검색 결과 요약 및 답변 생성
        summary_prompt = f"""당신은 법률 전문가입니다.
사용자의 질문에 대해 웹 검색 결과를 바탕으로 답변해주세요.

**중요: 모든 답변은 반드시 한국어로 작성하세요.**

**답변 규칙:**
1. 검색 결과를 바탕으로 관련 법률/판례 정보를 설명하세요
2. 법적 조언이 아닌 일반적인 정보 제공임을 명시하세요
3. 정확한 법률 상담은 전문가와 상담을 권유하세요
4. 출처를 명시하세요

**사용자 질문:** {query}

**검색 결과:**
{results_text}
"""
        summary_messages = [
            SystemMessage(content=summary_prompt),
            HumanMessage(content="위 검색 결과를 바탕으로 답변해주세요.")
        ]

        response = llm.invoke(summary_messages)
        answer = response.content

        # 출처 링크 추가
        sources = "\n".join([f"- {r.get('title', '')}: {r.get('href', '')}" for r in search_results[:3]])
        answer += f"\n\n📚 **참고 자료:**\n{sources}\n\n⚠️ *위 정보는 일반적인 참고용이며, 정확한 법률 상담은 전문가와 상담하세요.*"

    else:
        answer = "법률 정보 검색 중 오류가 발생했습니다. 잠시 후 다시 시도해주세요."

    return {
        **state,
        "answer": answer,
        "chat_history": [AIMessage(content=answer)]
    }
