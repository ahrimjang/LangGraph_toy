"""
웹 검색 서비스
DuckDuckGo를 사용한 법률 정보 검색
"""
from duckduckgo_search import DDGS


def search_web(query: str, max_results: int = 5) -> list:
    """DuckDuckGo 웹 검색

    Args:
        query: 검색 쿼리
        max_results: 최대 결과 수

    Returns:
        검색 결과 리스트
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, region='kr-kr', max_results=max_results))
            return results
    except Exception as e:
        return [{"error": str(e)}]
