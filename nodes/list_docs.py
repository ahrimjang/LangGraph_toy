"""
문서 목록 노드
저장된 계약서 목록을 조회하고 내용 기반 검색을 수행합니다.
"""
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from core.state import AgentState
from database.vectorstore import get_vectorstore, get_stored_documents_info
from services.llm import get_llm


def list_documents(state: AgentState) -> AgentState:
    """
    문서 목록 노드: 저장된 계약서 목록 조회 및 내용 기반 검색
    """
    query = state.get("query", "")
    llm = get_llm()

    # 단순 목록 요청인지, 내용 기반 검색인지 판단
    check_prompt = """사용자의 질문을 분석해주세요.

1. SIMPLE_LIST - 단순히 저장된 문서 목록을 요청:
   - "계약서 뭐 있어?", "문서 목록", "저장된 파일"

2. CONTENT_SEARCH - 특정 내용/키워드가 포함된 문서를 찾는 요청:
   - "위약금 관련 계약서 뭐 있어?"
   - "2024년 계약서는?"
   - "임대 관련 문서 있어?"

"SIMPLE_LIST" 또는 "CONTENT_SEARCH:검색키워드" 형식으로 답변하세요.
예: "CONTENT_SEARCH:위약금" 또는 "SIMPLE_LIST"
"""

    messages = [
        SystemMessage(content=check_prompt),
        HumanMessage(content=f"질문: {query}")
    ]

    response = llm.invoke(messages)
    response_text = response.content.strip()

    # 내용 기반 검색인 경우
    if "CONTENT_SEARCH:" in response_text.upper():
        # 검색 키워드 추출
        keyword = response_text.split(":", 1)[-1].strip()
        if not keyword:
            keyword = query  # 키워드 추출 실패 시 원본 쿼리 사용

        # 벡터 검색 수행
        try:
            vectorstore = get_vectorstore()
            results = vectorstore.similarity_search_with_score(keyword, k=10)

            # 파일별로 관련도 점수 집계
            file_scores = {}
            for doc, score in results:
                file_name = doc.metadata.get("file_name", "알 수 없음")
                if file_name not in file_scores:
                    file_scores[file_name] = {"score": score, "count": 1}
                else:
                    file_scores[file_name]["count"] += 1
                    # 더 낮은 점수(더 유사한)로 업데이트
                    if score < file_scores[file_name]["score"]:
                        file_scores[file_name]["score"] = score

            if file_scores:
                # 점수순 정렬 (낮을수록 유사)
                sorted_files = sorted(file_scores.items(), key=lambda x: x[1]["score"])

                file_list = []
                for fname, info in sorted_files:
                    # 관련도가 낮은 문서는 제외 (score >= 1.0)
                    if info["score"] >= 1.0:
                        continue

                    # 관련도 표시
                    if info["score"] < 0.5:
                        relevance = "높음"
                    else:
                        relevance = "중간"
                    file_list.append(f"  - {fname} (관련도: {relevance}, 매칭: {info['count']}건)")

                if file_list:
                    answer = f"""'{keyword}' 관련 내용이 포함된 계약서입니다:

{chr(10).join(file_list)}

특정 계약서의 상세 내용이 궁금하시면 질문해주세요."""
                else:
                    answer = f"'{keyword}' 관련 내용이 포함된 계약서를 찾지 못했습니다."
            else:
                answer = f"'{keyword}' 관련 내용이 포함된 계약서를 찾지 못했습니다."

        except Exception as e:
            answer = f"문서 검색 중 오류가 발생했습니다: {str(e)}"

    # 단순 목록 요청인 경우
    else:
        docs_info = get_stored_documents_info()

        if docs_info.get("error"):
            answer = f"문서 목록을 조회하는 중 오류가 발생했습니다: {docs_info['error']}"
        elif docs_info["file_count"] == 0:
            answer = "현재 저장된 계약서가 없습니다. PDF 파일을 업로드해주세요."
        else:
            file_list = "\n".join([f"  {i+1}. {fname}" for i, fname in enumerate(docs_info["files"])])
            answer = f"""현재 저장된 계약서는 총 {docs_info['file_count']}개입니다:

{file_list}

특정 내용이 포함된 계약서를 찾으려면 "위약금 관련 계약서 뭐 있어?" 처럼 질문해주세요."""

    return {
        **state,
        "answer": answer,
        "chat_history": [AIMessage(content=answer)]
    }
