"""
LangGraph 기반 계약서 RAG Agent
- 계약서 PDF에서 추출된 정보를 기반으로 질의응답
- ReAct 패턴을 적용한 Agent 구현
"""
from typing import TypedDict, Annotated, List, Literal
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.documents import Document
import operator


# ============== State 정의 ==============
class AgentState(TypedDict):
    """Agent의 상태를 정의"""
    query: str                                          # 사용자 질문
    context: List[Document]                             # 검색된 문서들
    messages: Annotated[List, operator.add]             # 대화 히스토리
    answer: str                                         # 최종 답변
    needs_search: bool                                  # 검색 필요 여부
    search_count: int                                   # 검색 횟수 (무한루프 방지)


# ============== 설정 ==============
DB_PATH = "./db/chroma_db"
COLLECTION_NAME = "contracts_docs"
EMBEDDING_MODEL = "mxbai-embed-large"
LLM_MODEL = "llama3"
MAX_SEARCH_COUNT = 3


def get_vectorstore():
    """ChromaDB 벡터스토어 연결"""
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL)
    vectorstore = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory=DB_PATH,
        embedding_function=embeddings
    )
    return vectorstore


def get_llm():
    """Ollama LLM 인스턴스 생성"""
    return ChatOllama(model=LLM_MODEL, temperature=0)


# ============== Node 함수들 ==============
def analyze_query(state: AgentState) -> AgentState:
    """
    질문 분석 노드: 검색이 필요한 질문인지 판단
    """
    llm = get_llm()

    system_prompt = """당신은 계약서 분석 전문가입니다.
        사용자의 질문이 계약서 내용 검색이 필요한지 판단해주세요.

        다음 경우 검색이 필요합니다:
        - 계약 조건, 금액, 날짜 등 구체적인 정보 질문
        - 계약 당사자, 의무, 권리에 대한 질문
        - 특정 조항이나 내용에 대한 질문

        다음 경우 검색이 불필요합니다:
        - 일반적인 인사말
        - 계약서와 무관한 질문

        "SEARCH_NEEDED" 또는 "NO_SEARCH" 로만 답변하세요."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"질문: {state['query']}")
    ]

    response = llm.invoke(messages)
    needs_search = "SEARCH_NEEDED" in response.content.upper()

    return {
        **state,
        "needs_search": needs_search,
        "messages": [HumanMessage(content=state['query'])]
    }


def retrieve_documents(state: AgentState) -> AgentState:
    """
    문서 검색 노드: 벡터 DB에서 관련 문서 검색
    """
    vectorstore = get_vectorstore()
    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4}
    )

    docs = retriever.invoke(state['query'])

    return {
        **state,
        "context": docs,
        "search_count": state.get("search_count", 0) + 1
    }


def generate_answer(state: AgentState) -> AgentState:
    """
    답변 생성 노드: 검색된 문서를 기반으로 답변 생성
    """
    llm = get_llm()

    # 컨텍스트 구성
    context_text = "\n\n---\n\n".join([
        f"[문서 {i+1}] (출처: {doc.metadata.get('file_name', '알 수 없음')})\n{doc.page_content}"
        for i, doc in enumerate(state.get('context', []))
    ])

    system_prompt = f"""당신은 계약서 분석 전문 AI 어시스턴트입니다.
        아래 제공된 계약서 문서를 참고하여 사용자의 질문에 정확하게 답변해주세요.

        **답변 규칙:**
        1. 반드시 제공된 문서 내용만을 기반으로 답변하세요
        2. 문서에 없는 정보는 "문서에서 해당 정보를 찾을 수 없습니다"라고 답변하세요
        3. 관련 조항이나 내용을 인용할 때는 출처를 명시하세요
        4. 답변은 한국어로 명확하고 간결하게 작성하세요

        **참고 문서:**
        {context_text}
        """

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state['query'])
    ]

    response = llm.invoke(messages)

    return {
        **state,
        "answer": response.content,
        "messages": [AIMessage(content=response.content)]
    }


def generate_direct_answer(state: AgentState) -> AgentState:
    """
    직접 답변 노드: 검색 없이 바로 답변 (일반 대화)
    """
    llm = get_llm()

    system_prompt = """당신은 계약서 분석 AI 어시스턴트입니다.
        일반적인 대화에 친절하게 응답해주세요.
        계약서 관련 질문을 하시면 도움을 드릴 수 있습니다."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=state['query'])
    ]

    response = llm.invoke(messages)

    return {
        **state,
        "answer": response.content,
        "messages": [AIMessage(content=response.content)]
    }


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
    if state.get("search_count", 0) >= MAX_SEARCH_COUNT:
        is_sufficient = True  # 최대 검색 횟수 도달 시 강제 종료

    return {
        **state,
        "needs_search": not is_sufficient
    }


# ============== 라우팅 함수 ==============
def route_by_search_need(state: AgentState) -> Literal["retrieve", "direct_answer"]:
    """검색 필요 여부에 따라 분기"""
    if state.get("needs_search", True):
        return "retrieve"
    return "direct_answer"


def route_after_evaluation(state: AgentState) -> Literal["retrieve", "end"]:
    """평가 결과에 따라 재검색 또는 종료"""
    if state.get("needs_search", False):
        return "retrieve"
    return "end"


# ============== Graph 구성 ==============
def create_rag_agent():
    """LangGraph RAG Agent 생성"""

    # 그래프 생성
    workflow = StateGraph(AgentState)

    # 노드 추가
    workflow.add_node("analyze", analyze_query)
    workflow.add_node("retrieve", retrieve_documents)
    workflow.add_node("generate", generate_answer)
    workflow.add_node("direct_answer", generate_direct_answer)
    workflow.add_node("evaluate", evaluate_answer)

    # 엣지 연결
    workflow.set_entry_point("analyze")

    # 분석 후 검색 필요 여부에 따라 분기
    workflow.add_conditional_edges(
        "analyze",
        route_by_search_need,
        {
            "retrieve": "retrieve",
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

    # 그래프 컴파일
    return workflow.compile()


# ============== 실행 함수 ==============
def run_agent(query: str) -> str:
    """
    RAG Agent 실행

    Args:
        query: 사용자 질문

    Returns:
        AI 답변
    """
    agent = create_rag_agent()

    initial_state = {
        "query": query,
        "context": [],
        "messages": [],
        "answer": "",
        "needs_search": True,
        "search_count": 0
    }

    # Agent 실행
    result = agent.invoke(initial_state)

    return result["answer"]


def run_agent_with_trace(query: str) -> dict:
    """
    RAG Agent 실행 (상세 추적 포함)

    Args:
        query: 사용자 질문

    Returns:
        전체 상태 정보
    """
    agent = create_rag_agent()

    initial_state = {
        "query": query,
        "context": [],
        "messages": [],
        "answer": "",
        "needs_search": True,
        "search_count": 0
    }

    # Agent 실행 (스트리밍으로 각 단계 확인)
    print("\n" + "="*50)
    print("Agent 실행 시작")
    print("="*50)

    for step in agent.stream(initial_state):
        node_name = list(step.keys())[0]
        print(f"\n>> 노드: {node_name}")

        if node_name == "retrieve":
            docs = step[node_name].get("context", [])
            print(f"   검색된 문서 수: {len(docs)}")
        elif node_name == "generate" or node_name == "direct_answer":
            answer = step[node_name].get("answer", "")
            print(f"   생성된 답변 미리보기: {answer[:100]}...")

    # 최종 결과 반환
    result = agent.invoke(initial_state)

    print("\n" + "="*50)
    print("Agent 실행 완료")
    print("="*50)

    return result


if __name__ == "__main__":
    # 테스트 실행
    test_query = "계약서의 주요 내용이 무엇인가요?"

    print("\n[테스트 질문]:", test_query)
    print("\n[Agent 답변]:")

    result = run_agent_with_trace(test_query)
    print("\n" + "-"*50)
    print(result["answer"])
