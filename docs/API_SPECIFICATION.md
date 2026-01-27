# 계약서 RAG Agent API 명세서

## 개요

LangGraph 기반 계약서 질의응답 시스템 REST API

- **Base URL**: `http://localhost:8000`
- **Swagger UI**: `http://localhost:8000/docs`
- **Content-Type**: `application/json`

---

## 빠른 시작

### 1. 서버 실행
```bash
python api.py
# 또는
uvicorn api:app --reload --port 8000
```

### 2. 기본 사용 흐름
```
1. PDF 업로드 (/upload)
2. 세션 생성 (/session)
3. 질문하기 (/query)
4. 대화 내역 조회 (/session/{id}/history)
```

---

## API 엔드포인트

### 1. 파일 업로드 & 인덱싱

#### `POST /upload` - 단일 파일 업로드
PDF 파일을 업로드하고 자동으로 벡터 DB에 인덱싱합니다.

**Request**
```
Content-Type: multipart/form-data
```
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| file | File | O | PDF 파일 |

**Response**
```json
{
  "status": "success",
  "message": "'계약서.pdf' 업로드 및 인덱싱 완료",
  "file_name": "계약서.pdf"
}
```

**JavaScript 예시**
```javascript
const formData = new FormData();
formData.append('file', fileInput.files[0]);

const response = await fetch('/upload', {
  method: 'POST',
  body: formData
});
```

---

#### `POST /upload/multiple` - 여러 파일 업로드

**Request**
```
Content-Type: multipart/form-data
```
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| files | File[] | O | PDF 파일 배열 |

**Response**
```json
{
  "status": "success",
  "uploaded": ["계약서1.pdf", "계약서2.pdf"],
  "errors": [],
  "message": "2개 파일 업로드 및 인덱싱 완료"
}
```

**JavaScript 예시**
```javascript
const formData = new FormData();
for (const file of fileInput.files) {
  formData.append('files', file);
}

const response = await fetch('/upload/multiple', {
  method: 'POST',
  body: formData
});
```

---

#### `GET /files` - 업로드된 파일 목록

**Response**
```json
{
  "files": ["계약서1.pdf", "계약서2.pdf"],
  "count": 2
}
```

---

#### `DELETE /files/{filename}` - 파일 삭제

**Response**
```json
{
  "status": "success",
  "message": "'계약서.pdf' 삭제 완료. DB 재인덱싱이 필요할 수 있습니다."
}
```

---

### 2. 세션 관리

#### `POST /session` - 새 세션 생성
대화 내역을 유지하려면 세션을 생성해야 합니다.

**Response**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**JavaScript 예시**
```javascript
const response = await fetch('/session', { method: 'POST' });
const { session_id } = await response.json();
// session_id를 localStorage에 저장
localStorage.setItem('session_id', session_id);
```

---

#### `GET /session/{session_id}/history` - 대화 내역 조회

**Response**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "history": [
    {"role": "user", "content": "계약 기간이 어떻게 되나요?"},
    {"role": "assistant", "content": "계약 기간은 2024년 1월 1일부터..."}
  ]
}
```

---

### 3. 질의응답 (핵심 API)

#### `POST /query` - 질문하기

**Request**
```json
{
  "question": "계약 기간이 어떻게 되나요?",
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "verbose": false
}
```
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| question | string | O | 질문 내용 |
| session_id | string | X | 세션 ID (대화 유지용) |
| verbose | boolean | X | 상세 정보 포함 여부 (기본: false) |

**Response**
```json
{
  "question": "계약 기간이 어떻게 되나요?",
  "answer": "계약 기간은 2024년 1월 1일부터 2024년 12월 31일까지입니다.\n\n📄 **참조 문서:** 용역계약서_2024.pdf",
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "search_count": 1,
  "sources": ["용역계약서_2024.pdf"]
}
```

**JavaScript 예시**
```javascript
const response = await fetch('/query', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    question: '계약 기간이 어떻게 되나요?',
    session_id: localStorage.getItem('session_id')
  })
});
const data = await response.json();
console.log(data.answer);
```

---

#### `POST /chat/stream` - 스트리밍 응답 (SSE)
실시간으로 Agent 진행 상황을 받을 수 있습니다.

**Request**
```json
{
  "question": "위약금 조항 알려줘",
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response (Server-Sent Events)**
```
data: {"node": "analyze", "session_id": "...", "data": {"query_type": "search"}}

data: {"node": "retrieve", "session_id": "...", "data": {"doc_count": 4}}

data: {"node": "generate", "session_id": "...", "data": {"answer": "위약금은..."}}

data: [DONE]
```

**JavaScript 예시**
```javascript
const eventSource = new EventSource('/chat/stream?' + new URLSearchParams({
  question: '위약금 조항 알려줘',
  session_id: localStorage.getItem('session_id')
}));

// 또는 fetch로 처리
const response = await fetch('/chat/stream', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    question: '위약금 조항 알려줘',
    session_id: localStorage.getItem('session_id')
  })
});

const reader = response.body.getReader();
const decoder = new TextDecoder();

while (true) {
  const { done, value } = await reader.read();
  if (done) break;

  const chunk = decoder.decode(value);
  const lines = chunk.split('\n');

  for (const line of lines) {
    if (line.startsWith('data: ')) {
      const data = line.slice(6);
      if (data === '[DONE]') {
        console.log('완료');
      } else {
        const event = JSON.parse(data);
        console.log('노드:', event.node, '데이터:', event.data);
      }
    }
  }
}
```

---

### 4. DB 관리

#### `GET /db/info` - DB 정보 조회

**Response**
```json
{
  "name": "contracts_docs",
  "count": 150
}
```

---

#### `POST /db/search` - 유사도 검색 테스트

**Request**
```json
{
  "query": "위약금",
  "k": 4
}
```

**Response**
```json
{
  "query": "위약금",
  "results": [
    {
      "content": "제10조 (위약금) 계약 해지 시...",
      "score": 0.234,
      "source": "용역계약서_2024.pdf"
    }
  ]
}
```

---

#### `DELETE /db/reset` - DB 초기화

**Response**
```json
{
  "status": "success",
  "message": "DB가 초기화되었습니다"
}
```

---

### 5. 시스템

#### `GET /health` - 서버 상태 확인

**Response**
```json
{
  "status": "healthy"
}
```

---

#### `GET /graph` - Agent 그래프 구조

**Response**
```json
{
  "mermaid": "graph TD\n  analyze --> retrieve\n  ..."
}
```

---

## 질문 유형별 동작

Agent는 질문을 분석하여 자동으로 적절한 처리를 합니다.

| 질문 유형 | 예시 | 동작 |
|-----------|------|------|
| **문서 목록** | "계약서 뭐 있어?" | 저장된 문서 목록 반환 |
| **내용 검색** | "위약금 관련 계약서?" | 벡터 검색으로 관련 문서 찾기 |
| **계약 내용** | "계약 기간은?" | 문서 검색 → 답변 생성 |
| **법률 정보** | "이거 법적으로 문제없어?" | 웹 검색 → 법률 정보 제공 |
| **일반 대화** | "안녕" | 직접 답변 |

---

## 에러 처리

**에러 응답 형식**
```json
{
  "detail": "에러 메시지"
}
```

| 상태 코드 | 설명 |
|-----------|------|
| 400 | 잘못된 요청 (예: PDF가 아닌 파일 업로드) |
| 404 | 리소스를 찾을 수 없음 |
| 500 | 서버 내부 오류 |

---

## 프론트엔드 통합 예시

### React 예시
```jsx
import { useState, useEffect } from 'react';

function ChatApp() {
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');

  // 세션 생성
  useEffect(() => {
    fetch('/session', { method: 'POST' })
      .then(res => res.json())
      .then(data => setSessionId(data.session_id));
  }, []);

  // 질문 전송
  const sendMessage = async () => {
    if (!input.trim()) return;

    // 사용자 메시지 추가
    setMessages(prev => [...prev, { role: 'user', content: input }]);

    const response = await fetch('/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question: input,
        session_id: sessionId
      })
    });

    const data = await response.json();

    // AI 응답 추가
    setMessages(prev => [...prev, { role: 'assistant', content: data.answer }]);
    setInput('');
  };

  // 파일 업로드
  const uploadFile = async (e) => {
    const file = e.target.files[0];
    const formData = new FormData();
    formData.append('file', file);

    await fetch('/upload', {
      method: 'POST',
      body: formData
    });

    alert('업로드 완료!');
  };

  return (
    <div>
      <input type="file" accept=".pdf" onChange={uploadFile} />

      <div className="messages">
        {messages.map((msg, i) => (
          <div key={i} className={msg.role}>
            {msg.content}
          </div>
        ))}
      </div>

      <input
        value={input}
        onChange={e => setInput(e.target.value)}
        onKeyPress={e => e.key === 'Enter' && sendMessage()}
      />
      <button onClick={sendMessage}>전송</button>
    </div>
  );
}
```

---

## 주의사항

1. **세션 관리**: 대화 내역을 유지하려면 반드시 `session_id`를 전달해야 합니다.
2. **파일 형식**: PDF 파일만 업로드 가능합니다.
3. **법률 정보**: 웹 검색 결과는 참고용이며, 법적 조언이 아닙니다.
4. **CORS**: 모든 origin 허용됨 (프로덕션에서는 제한 필요)
