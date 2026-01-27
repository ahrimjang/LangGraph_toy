"""
답변 생성 노드
검색된 문서를 기반으로 답변을 생성합니다.
"""
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from core.state import AgentState
from services.llm import get_llm


def generate_answer(state: AgentState) -> AgentState:
    """
    답변 생성 노드: 검색된 문서를 기반으로 답변 생성
    """
    llm = get_llm()

    # 검색된 문서와 출처 정보 수집
    context_docs = state.get('context', [])
    source_files = set()

    # 컨텍스트 구성
    context_text = "\n\n---\n\n".join([
        f"[문서 {i+1}] (출처: {doc.metadata.get('file_name', '알 수 없음')})\n{doc.page_content}"
        for i, doc in enumerate(context_docs)
    ])

    # 출처 파일 목록 수집
    for doc in context_docs:
        file_name = doc.metadata.get('file_name')
        if file_name:
            source_files.add(file_name)

    # 대화 히스토리 구성 (현재 질문 제외, 최근 10개)
    chat_history = state.get("chat_history", [])[:-1][-10:]
    history_text = ""
    if chat_history:
        history_text = "\n\n**이전 대화:**\n" + "\n".join([
            f"{'사용자' if isinstance(m, HumanMessage) else 'AI'}: {m.content}"
            for m in chat_history
        ])

    system_prompt = f"""당신은 계약서 분석 전문 AI 어시스턴트입니다.
        아래 제공된 계약서 문서를 참고하여 사용자의 질문에 정확하게 답변해주세요.

        **중요: 모든 답변은 반드시 한국어로 작성하세요.**

        **답변 규칙:**
        1. 반드시 제공된 문서 내용만을 기반으로 답변하세요
        2. 문서에 없는 정보는 "문서에서 해당 정보를 찾을 수 없습니다"라고 답변하세요
        3. 답변은 명확하고 간결하게 작성하세요
        4. 이전 대화 맥락이 있다면 참고하여 자연스럽게 답변하세요
        5. 출처는 답변 마지막에 별도로 표시되므로 본문에서는 생략해도 됩니다
        {history_text}

        **참고 문서:**
        {context_text}
        """

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state['query'])
    ]

    response = llm.invoke(messages)

    # 답변에 출처 정보 자동 추가
    answer_with_sources = response.content
    if source_files:
        sources_text = ", ".join(sorted(source_files))
        answer_with_sources += f"\n\n📄 **참조 문서:** {sources_text}"

    return {
        **state,
        "answer": answer_with_sources,
        "chat_history": [AIMessage(content=answer_with_sources)]
    }


def generate_direct_answer(state: AgentState) -> AgentState:
    """
    직접 답변 노드: 검색 없이 바로 답변 (일반 대화)
    """
    llm = get_llm()

    # 대화 히스토리 구성 (현재 질문 제외, 최근 10개)
    chat_history = state.get("chat_history", [])[:-1][-10:]
    history_text = ""
    if chat_history:
        history_text = "\n\n이전 대화:\n" + "\n".join([
            f"{'사용자' if isinstance(m, HumanMessage) else 'AI'}: {m.content}"
            for m in chat_history
        ])

    system_prompt = f"""당신은 계약서 분석 AI 어시스턴트입니다.

**중요: 모든 답변은 반드시 한국어로 작성하세요.**

일반적인 대화에 친절하게 응답해주세요.
계약서 관련 질문을 하시면 도움을 드릴 수 있습니다.
이전 대화 맥락이 있다면 참고하세요.
{history_text}"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state['query'])
    ]

    response = llm.invoke(messages)

    return {
        **state,
        "answer": response.content,
        "chat_history": [AIMessage(content=response.content)]
    }
