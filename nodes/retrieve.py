"""
문서 검색 노드
벡터 DB에서 관련 문서를 검색합니다.
"""
from core.state import AgentState
from database.vectorstore import get_vectorstore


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
