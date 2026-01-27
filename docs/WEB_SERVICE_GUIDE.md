# 계약서 RAG Agent 웹 서비스 개발 가이드

## 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React/Vue)                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │
│  │ 파일     │  │ 채팅     │  │ 문서     │  │ 설정     │        │
│  │ 업로드   │  │ 인터페이스│  │ 목록     │  │ 관리     │        │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ REST API / SSE
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Backend (FastAPI)                             │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                   LangGraph RAG Agent                     │   │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐     │   │
│  │  │ analyze │→ │retrieve │→ │generate │→ │evaluate │     │   │
│  │  └─────────┘  └─────────┘  └─────────┘  └─────────┘     │   │
│  │       │            │                                      │   │
│  │       ▼            ▼                                      │   │
│  │  ┌─────────┐  ┌─────────┐                                │   │
│  │  │ legal   │  │  list   │                                │   │
│  │  │ search  │  │  docs   │                                │   │
│  │  └─────────┘  └─────────┘                                │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
          │                    │                    │
          ▼                    ▼                    ▼
    ┌──────────┐        ┌──────────┐        ┌──────────┐
    │ ChromaDB │        │ SQLite   │        │ Ollama   │
    │ (벡터DB) │        │ (대화DB) │        │ (LLM)    │
    └──────────┘        └──────────┘        └──────────┘
```

---

## 기능별 API 매핑

### 1. 파일 업로드 화면

```
┌─────────────────────────────────────┐
│  📁 계약서 업로드                    │
│                                     │
│  ┌─────────────────────────────┐   │
│  │                             │   │
│  │   PDF 파일을 드래그하거나    │   │
│  │   클릭하여 업로드           │   │
│  │                             │   │
│  └─────────────────────────────┘   │
│                                     │
│  📄 업로드된 파일                    │
│  ├─ 용역계약서_2024.pdf    [삭제]  │
│  ├─ 임대차계약서.pdf       [삭제]  │
│  └─ 공급계약서.pdf         [삭제]  │
│                                     │
└─────────────────────────────────────┘
```

| 기능 | API | 메서드 |
|------|-----|--------|
| 파일 업로드 | `/upload` | POST |
| 여러 파일 업로드 | `/upload/multiple` | POST |
| 파일 목록 | `/files` | GET |
| 파일 삭제 | `/files/{filename}` | DELETE |

---

### 2. 채팅 화면

```
┌─────────────────────────────────────┐
│  💬 계약서 AI 어시스턴트            │
├─────────────────────────────────────┤
│                                     │
│  👤 계약 기간이 어떻게 되나요?       │
│                                     │
│  🤖 계약 기간은 2024년 1월 1일부터  │
│     2024년 12월 31일까지입니다.     │
│                                     │
│     📄 참조: 용역계약서_2024.pdf    │
│                                     │
│  👤 위약금 30%가 법적으로 유효해?   │
│                                     │
│  🤖 민법 제398조에 따르면...        │
│     ⚠️ 정확한 법률 상담은 전문가와  │
│                                     │
├─────────────────────────────────────┤
│  [메시지 입력...]          [전송]   │
└─────────────────────────────────────┘
```

| 기능 | API | 메서드 |
|------|-----|--------|
| 세션 생성 | `/session` | POST |
| 질문하기 | `/query` | POST |
| 스트리밍 응답 | `/chat/stream` | POST |
| 대화 내역 | `/session/{id}/history` | GET |

---

### 3. 문서 관리 화면

```
┌─────────────────────────────────────┐
│  📊 문서 관리                        │
├─────────────────────────────────────┤
│                                     │
│  총 문서: 3개 | 청크: 150개          │
│                                     │
│  🔍 검색: [위약금        ] [검색]   │
│                                     │
│  검색 결과:                          │
│  ├─ 용역계약서_2024.pdf (0.23)      │
│  │   "제10조 위약금은 계약금액의..." │
│  └─ 임대차계약서.pdf (0.45)          │
│      "위약 시 보증금의 10%를..."     │
│                                     │
│  [DB 초기화]                         │
│                                     │
└─────────────────────────────────────┘
```

| 기능 | API | 메서드 |
|------|-----|--------|
| DB 정보 | `/db/info` | GET |
| 유사도 검색 | `/db/search` | POST |
| DB 초기화 | `/db/reset` | DELETE |

---

## 프론트엔드 구현 가이드

### 필수 화면 구성

```
src/
├── components/
│   ├── FileUpload.jsx      # 파일 업로드 컴포넌트
│   ├── ChatWindow.jsx      # 채팅 인터페이스
│   ├── MessageBubble.jsx   # 메시지 말풍선
│   ├── FileList.jsx        # 업로드된 파일 목록
│   └── SearchPanel.jsx     # 문서 검색
├── hooks/
│   ├── useSession.js       # 세션 관리
│   ├── useChat.js          # 채팅 로직
│   └── useFileUpload.js    # 파일 업로드
├── services/
│   └── api.js              # API 호출 함수
└── App.jsx
```

### API 서비스 레이어

```javascript
// services/api.js
const BASE_URL = 'http://localhost:8000';

export const api = {
  // 세션
  createSession: () =>
    fetch(`${BASE_URL}/session`, { method: 'POST' }).then(r => r.json()),

  getHistory: (sessionId) =>
    fetch(`${BASE_URL}/session/${sessionId}/history`).then(r => r.json()),

  // 채팅
  query: (question, sessionId) =>
    fetch(`${BASE_URL}/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, session_id: sessionId })
    }).then(r => r.json()),

  // 스트리밍
  streamChat: async function* (question, sessionId) {
    const response = await fetch(`${BASE_URL}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, session_id: sessionId })
    });

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      for (const line of chunk.split('\n')) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data !== '[DONE]') {
            yield JSON.parse(data);
          }
        }
      }
    }
  },

  // 파일
  uploadFile: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return fetch(`${BASE_URL}/upload`, {
      method: 'POST',
      body: formData
    }).then(r => r.json());
  },

  uploadFiles: (files) => {
    const formData = new FormData();
    files.forEach(f => formData.append('files', f));
    return fetch(`${BASE_URL}/upload/multiple`, {
      method: 'POST',
      body: formData
    }).then(r => r.json());
  },

  getFiles: () =>
    fetch(`${BASE_URL}/files`).then(r => r.json()),

  deleteFile: (filename) =>
    fetch(`${BASE_URL}/files/${filename}`, { method: 'DELETE' }).then(r => r.json()),

  // DB
  getDbInfo: () =>
    fetch(`${BASE_URL}/db/info`).then(r => r.json()),

  searchDb: (query, k = 4) =>
    fetch(`${BASE_URL}/db/search`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, k })
    }).then(r => r.json()),

  resetDb: () =>
    fetch(`${BASE_URL}/db/reset`, { method: 'DELETE' }).then(r => r.json())
};
```

### 세션 관리 Hook

```javascript
// hooks/useSession.js
import { useState, useEffect } from 'react';
import { api } from '../services/api';

export function useSession() {
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // localStorage에서 기존 세션 확인
    const saved = localStorage.getItem('session_id');
    if (saved) {
      setSessionId(saved);
      setLoading(false);
    } else {
      // 새 세션 생성
      api.createSession().then(data => {
        setSessionId(data.session_id);
        localStorage.setItem('session_id', data.session_id);
        setLoading(false);
      });
    }
  }, []);

  const resetSession = async () => {
    const data = await api.createSession();
    setSessionId(data.session_id);
    localStorage.setItem('session_id', data.session_id);
    return data.session_id;
  };

  return { sessionId, loading, resetSession };
}
```

### 채팅 Hook

```javascript
// hooks/useChat.js
import { useState, useCallback } from 'react';
import { api } from '../services/api';

export function useChat(sessionId) {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  const sendMessage = useCallback(async (question) => {
    if (!question.trim() || isLoading) return;

    // 사용자 메시지 추가
    setMessages(prev => [...prev, { role: 'user', content: question }]);
    setIsLoading(true);

    try {
      const data = await api.query(question, sessionId);

      // AI 응답 추가
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.answer,
        sources: data.sources
      }]);
    } catch (error) {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: '오류가 발생했습니다. 다시 시도해주세요.',
        error: true
      }]);
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, isLoading]);

  // 스트리밍 버전
  const sendMessageStream = useCallback(async (question) => {
    if (!question.trim() || isLoading) return;

    setMessages(prev => [...prev, { role: 'user', content: question }]);
    setIsLoading(true);

    // 빈 AI 메시지 추가 (스트리밍용)
    const aiMessageIndex = messages.length + 1;
    setMessages(prev => [...prev, { role: 'assistant', content: '', streaming: true }]);

    try {
      for await (const event of api.streamChat(question, sessionId)) {
        if (event.node === 'generate' || event.node === 'direct_answer') {
          setMessages(prev => {
            const updated = [...prev];
            updated[aiMessageIndex] = {
              role: 'assistant',
              content: event.data.answer,
              streaming: false
            };
            return updated;
          });
        }
      }
    } catch (error) {
      console.error(error);
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, isLoading, messages.length]);

  const clearMessages = () => setMessages([]);

  return { messages, isLoading, sendMessage, sendMessageStream, clearMessages };
}
```

---

## 배포 가이드

### Docker 구성

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 소스 코드 복사
COPY . .

# 데이터 디렉토리 생성
RUN mkdir -p /app/data /app/db

# 포트 노출
EXPOSE 8000

# 서버 실행
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  # Ollama (LLM)
  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  # RAG API 서버
  rag-api:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
      - ./db:/app/db
    environment:
      - OLLAMA_HOST=http://ollama:11434
    depends_on:
      - ollama

  # 프론트엔드 (선택)
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    depends_on:
      - rag-api

volumes:
  ollama_data:
```

### 환경 변수

```bash
# .env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3
EMBEDDING_MODEL=mxbai-embed-large
DB_PATH=./db/chroma_db
CHAT_DB_PATH=./db/chat_history.db
UPLOAD_DIR=./data
```

---

## 체크리스트

### 백엔드 준비
- [ ] Ollama 설치 및 모델 다운로드 (`llama3`, `mxbai-embed-large`)
- [ ] Python 의존성 설치 (`pip install -r requirements.txt`)
- [ ] API 서버 실행 테스트
- [ ] Swagger UI 확인 (`/docs`)

### 프론트엔드 개발
- [ ] 파일 업로드 UI
- [ ] 채팅 인터페이스
- [ ] 세션 관리
- [ ] 에러 처리
- [ ] 로딩 상태 표시
- [ ] 반응형 디자인

### 테스트
- [ ] 파일 업로드 테스트
- [ ] 질의응답 테스트
- [ ] 대화 내역 유지 테스트
- [ ] 법률 검색 테스트
- [ ] 에러 케이스 테스트

### 배포
- [ ] Docker 이미지 빌드
- [ ] 환경 변수 설정
- [ ] CORS 설정 (프로덕션용)
- [ ] HTTPS 설정
- [ ] 로깅 설정
