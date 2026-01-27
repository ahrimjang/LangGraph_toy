"""
계약서 RAG Agent - 메인 실행 파일
LangGraph 기반 AI Agent로 계약서 질의응답 시스템
"""
import argparse
from database.ingest import run_ingestion
from core import run_agent, run_agent_with_trace, create_rag_agent


def ingest_command(args):
    """PDF 문서 인제스트 명령"""
    print("\n" + "="*50)
    print("계약서 PDF 인제스트 시작")
    print("="*50)

    data_dir = args.data_dir or "./data"
    db_path = args.db_path or "./db/chroma_db"

    print(f"데이터 디렉토리: {data_dir}")
    print(f"DB 저장 경로: {db_path}")

    run_ingestion(data_dir=data_dir, db_path=db_path)

    print("\n인제스트 완료!")


def query_command(args):
    """단일 질의 명령"""
    if not args.question:
        print("질문을 입력해주세요. (--question 또는 -q 옵션)")
        return

    print("\n[질문]:", args.question)

    if args.verbose:
        result = run_agent_with_trace(args.question)
        print("\n[최종 답변]:")
        print(result["answer"])
    else:
        answer = run_agent(args.question)
        print("\n[답변]:")
        print(answer)


def chat_command(args):
    """대화형 채팅 모드"""
    print("\n" + "="*50)
    print("계약서 RAG Agent 채팅 모드")
    print("="*50)
    print("계약서에 대해 질문해주세요.")
    print("종료하려면 'quit', 'exit', 또는 'q'를 입력하세요.")
    print("="*50)

    verbose = args.verbose

    while True:
        try:
            user_input = input("\n[You]: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n채팅을 종료합니다.")
                break

            # 특수 명령어 처리
            if user_input.lower() == '/verbose':
                verbose = not verbose
                print(f"Verbose 모드: {'ON' if verbose else 'OFF'}")
                continue

            if user_input.lower() == '/help':
                print("""
사용 가능한 명령어:
  /verbose  - 상세 출력 모드 토글
  /help     - 도움말 표시
  quit/exit/q - 채팅 종료
                """)
                continue

            # Agent 실행
            if verbose:
                result = run_agent_with_trace(user_input)
                print("\n[Agent]:", result["answer"])
            else:
                answer = run_agent(user_input)
                print("\n[Agent]:", answer)

        except KeyboardInterrupt:
            print("\n\n채팅이 중단되었습니다.")
            break


def visualize_command(args):
    """그래프 시각화 명령"""
    try:
        agent = create_rag_agent()
        graph = agent.get_graph()

        # Mermaid 형식으로 출력
        print("\n[LangGraph 구조 (Mermaid)]")
        print("-"*40)
        print(graph.draw_mermaid())

        # PNG 저장 (선택적)
        if args.output:
            try:
                png_data = graph.draw_mermaid_png()
                with open(args.output, "wb") as f:
                    f.write(png_data)
                print(f"\n그래프 이미지가 저장되었습니다: {args.output}")
            except Exception as e:
                print(f"\n이미지 저장 실패 (pyppeteer 필요): {e}")

    except Exception as e:
        print(f"시각화 오류: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="계약서 RAG Agent - LangGraph 기반 AI 질의응답 시스템"
    )

    subparsers = parser.add_subparsers(title="commands", dest="command")

    # ingest 명령
    ingest_parser = subparsers.add_parser("ingest", help="PDF 문서를 벡터 DB에 저장")
    ingest_parser.add_argument("--data-dir", "-d", help="PDF 파일이 있는 디렉토리")
    ingest_parser.add_argument("--db-path", "-b", help="ChromaDB 저장 경로")

    # query 명령
    query_parser = subparsers.add_parser("query", help="단일 질문에 답변")
    query_parser.add_argument("--question", "-q", help="질문 내용")
    query_parser.add_argument("--verbose", "-v", action="store_true", help="상세 출력")

    # chat 명령
    chat_parser = subparsers.add_parser("chat", help="대화형 채팅 모드")
    chat_parser.add_argument("--verbose", "-v", action="store_true", help="상세 출력")

    # visualize 명령
    viz_parser = subparsers.add_parser("visualize", help="Agent 그래프 시각화")
    viz_parser.add_argument("--output", "-o", help="PNG 이미지 저장 경로")

    args = parser.parse_args()

    # 명령어 실행
    if args.command == "ingest":
        ingest_command(args)
    elif args.command == "query":
        query_command(args)
    elif args.command == "chat":
        chat_command(args)
    elif args.command == "visualize":
        visualize_command(args)
    else:
        # 기본: 채팅 모드
        parser.print_help()
        print("\n" + "-"*50)
        print("기본 채팅 모드로 시작하려면: python main.py chat")
        print("-"*50)


if __name__ == "__main__":
    main()
