"""
API 테스트 스크립트
실행: python tests/test_api.py
"""
import requests
import time
import os

BASE_URL = "http://localhost:8000"


def test_health():
    """서버 상태 확인"""
    print("\n[1] 서버 상태 확인")
    res = requests.get(f"{BASE_URL}/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
    print("   ✅ 서버 정상")


def test_session():
    """세션 생성 및 조회"""
    print("\n[2] 세션 관리")

    # 세션 생성
    res = requests.post(f"{BASE_URL}/session")
    assert res.status_code == 200
    session_id = res.json()["session_id"]
    assert session_id is not None
    print(f"   ✅ 세션 생성: {session_id[:8]}...")

    # 대화 내역 조회
    res = requests.get(f"{BASE_URL}/session/{session_id}/history")
    assert res.status_code == 200
    print("   ✅ 대화 내역 조회 성공")

    return session_id


def test_file_upload():
    """파일 업로드 테스트"""
    print("\n[3] 파일 업로드")

    # 테스트용 PDF 확인
    test_pdf = "./data/test.pdf"
    if not os.path.exists(test_pdf):
        print("   ⚠️ 테스트 PDF 없음, 스킵")
        return

    with open(test_pdf, "rb") as f:
        res = requests.post(
            f"{BASE_URL}/upload",
            files={"file": ("test.pdf", f, "application/pdf")}
        )

    assert res.status_code == 200
    print(f"   ✅ 업로드 완료: {res.json()}")


def test_files_list():
    """파일 목록 조회"""
    print("\n[4] 파일 목록")
    res = requests.get(f"{BASE_URL}/files")
    assert res.status_code == 200
    data = res.json()
    print(f"   ✅ 파일 수: {data['count']}")
    for f in data["files"]:
        print(f"      - {f}")


def test_db_info():
    """DB 정보 조회"""
    print("\n[5] DB 정보")
    res = requests.get(f"{BASE_URL}/db/info")
    assert res.status_code == 200
    data = res.json()
    print(f"   ✅ 컬렉션: {data.get('name')}, 문서 수: {data.get('count')}")


def test_query(session_id):
    """질의응답 테스트"""
    print("\n[6] 질의응답")

    questions = [
        "계약서 뭐 있어?",
        "계약 기간이 어떻게 되나요?",
    ]

    for q in questions:
        print(f"\n   Q: {q}")
        res = requests.post(
            f"{BASE_URL}/query",
            json={"question": q, "session_id": session_id}
        )
        assert res.status_code == 200
        answer = res.json()["answer"]
        # 답변 일부만 출력
        print(f"   A: {answer[:100]}...")


def test_db_search():
    """유사도 검색 테스트"""
    print("\n[7] 유사도 검색")
    res = requests.post(
        f"{BASE_URL}/db/search",
        json={"query": "계약 기간", "k": 3}
    )
    assert res.status_code == 200
    data = res.json()
    print(f"   ✅ 검색 결과 수: {len(data['results'])}")
    for r in data["results"]:
        print(f"      - {r['source']} (점수: {r['score']:.3f})")


def test_stream():
    """스트리밍 응답 테스트"""
    print("\n[8] 스트리밍 응답")

    res = requests.post(
        f"{BASE_URL}/chat/stream",
        json={"question": "안녕"},
        stream=True
    )

    print("   노드 실행 순서:")
    for line in res.iter_lines():
        if line:
            text = line.decode('utf-8')
            if text.startswith('data: ') and text != 'data: [DONE]':
                import json
                event = json.loads(text[6:])
                print(f"      → {event['node']}")

    print("   ✅ 스트리밍 완료")


def test_graph():
    """그래프 구조 조회"""
    print("\n[9] Agent 그래프 구조")
    res = requests.get(f"{BASE_URL}/graph")
    assert res.status_code == 200
    mermaid = res.json()["mermaid"]
    print(f"   ✅ Mermaid 코드 길이: {len(mermaid)} chars")


def run_all_tests():
    """전체 테스트 실행"""
    print("=" * 50)
    print("계약서 RAG Agent API 테스트")
    print("=" * 50)

    try:
        test_health()
        session_id = test_session()
        test_file_upload()
        test_files_list()
        test_db_info()
        test_query(session_id)
        test_db_search()
        test_stream()
        test_graph()

        print("\n" + "=" * 50)
        print("✅ 모든 테스트 통과!")
        print("=" * 50)

    except requests.exceptions.ConnectionError:
        print("\n❌ 서버에 연결할 수 없습니다.")
        print("   python api.py 로 서버를 먼저 실행해주세요.")

    except AssertionError as e:
        print(f"\n❌ 테스트 실패: {e}")

    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")


if __name__ == "__main__":
    run_all_tests()
