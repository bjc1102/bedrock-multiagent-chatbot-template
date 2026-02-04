# Bedrock Chat UI API Specification

## 1. 개요

### 1.1 API 정보

| 항목 | 값 |
|------|------|
| API 버전 | v1 |
| Base URL | `http://localhost:8000/api/v1` |
| 프로토콜 | HTTP/1.1, SSE |
| 인코딩 | UTF-8 |

### 1.2 인증

현재 인증 없음 (내부 네트워크 환경 가정).

향후 확장 시 AWS Cognito 또는 API Key 인증 적용 예정.

---

## 2. 공통 규약

### 2.1 요청 헤더

| 헤더 | 필수 | 값 | 설명 |
|------|------|------|------|
| `Content-Type` | O | `application/json` | 요청 본문 형식 |
| `Accept` | - | `application/json` 또는 `text/event-stream` | 응답 형식 |

### 2.2 응답 헤더

| 헤더 | 값 | 설명 |
|------|------|------|
| `Content-Type` | `application/json` 또는 `text/event-stream` | 응답 형식 |
| `Cache-Control` | `no-cache` | SSE 응답 시 캐시 비활성화 |

### 2.3 상태 코드

| 코드 | 의미 | 설명 |
|------|------|------|
| 200 | OK | 요청 성공 |
| 400 | Bad Request | 잘못된 요청 (유효성 검증 실패) |
| 404 | Not Found | 리소스 없음 |
| 422 | Unprocessable Entity | 요청 형식 오류 |
| 500 | Internal Server Error | 서버 내부 오류 |

### 2.4 에러 응답 형식 (RFC 7807)

모든 에러 응답은 [RFC 7807 Problem Details](https://datatracker.ietf.org/doc/html/rfc7807) 형식을 따릅니다.

```json
{
  "type": "https://api.bedrock-chat.example/errors/validation-error",
  "title": "Validation Error",
  "status": 400,
  "detail": "파일 형식이 올바르지 않습니다. 지원 형식: xlsx, pdf",
  "instance": "/api/v1/estimate/upload"
}
```

| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| `type` | string | O | 에러 타입 URI |
| `title` | string | O | 에러 제목 |
| `status` | integer | O | HTTP 상태 코드 |
| `detail` | string | O | 상세 에러 메시지 |
| `instance` | string | - | 요청 경로 |

#### 에러 타입 목록

| type | title | status | 설명 |
|------|-------|--------|------|
| `/errors/validation-error` | Validation Error | 400 | 입력값 유효성 검증 실패 |
| `/errors/file-validation-error` | File Validation Error | 400 | 파일 형식/크기 오류 |
| `/errors/session-not-found` | Session Not Found | 404 | 세션 없음 또는 만료 |
| `/errors/session-incomplete` | Session Incomplete | 400 | 견적 미완료 |
| `/errors/internal-error` | Internal Server Error | 500 | 서버 내부 오류 |

---

## 3. API 엔드포인트

### 3.1 Chat API

#### POST /api/v1/chat

AI 챗봇과 대화합니다. 응답은 Server-Sent Events (SSE) 스트리밍으로 전달됩니다.

**Request**

```json
{
  "message": "AWS Lambda에 대해 설명해줘",
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| `message` | string | O | 사용자 메시지 |
| `session_id` | string | - | 세션 ID (견적 기능 사용 시 필수) |

**Response**

`Content-Type: text/event-stream`

SSE 형식으로 이벤트가 스트리밍됩니다. 각 이벤트는 `data:` 프리픽스와 JSON 객체로 구성됩니다.

```
data: {"type": "thinking", "content": "사용자가 AWS Lambda에 대해..."}

data: {"type": "text", "content": "AWS Lambda는 "}

data: {"type": "text", "content": "서버리스 컴퓨팅 서비스입니다."}

data: {"type": "metadata", "usage": {"input_tokens": 15, "output_tokens": 42}}

data: {"type": "done"}
```

#### SSE 이벤트 타입 상세

| 이벤트 타입 | 설명 | 필드 |
|------------|------|------|
| `thinking` | 모델의 사고 과정 | `content`: string |
| `text` | 응답 텍스트 (점진적 스트리밍) | `content`: string |
| `tool_start` | 도구 호출 시작 | `tool_name`: string, `tool_id`: string |
| `tool_input` | 도구 입력 | `tool_name`: string, `tool_id`: string, `content`: string |
| `tool_result` | 도구 실행 결과 | `tool_id`: string, `content`: string, `result_count`: int, `status`: string |
| `metadata` | 토큰 사용량 | `usage`: object |
| `done` | 스트림 완료 | - |
| `error` | 에러 발생 | `message`: string |

**이벤트 스키마 상세**

```typescript
// thinking 이벤트
{
  "type": "thinking",
  "content": "사용자의 질문을 분석하고 있습니다..."
}

// text 이벤트
{
  "type": "text",
  "content": "응답 텍스트의 일부분"
}

// tool_start 이벤트
{
  "type": "tool_start",
  "tool_name": "search_documentation",
  "tool_id": "call_abc123"
}

// tool_input 이벤트
{
  "type": "tool_input",
  "tool_name": "search_documentation",
  "tool_id": "call_abc123",
  "content": "{\"search_phrase\": \"Lambda 함수 생성\"}"
}

// tool_result 이벤트
{
  "type": "tool_result",
  "tool_id": "call_abc123",
  "content": "검색 결과 내용...",
  "result_count": 5,
  "status": "success"  // "success" | "error"
}

// metadata 이벤트
{
  "type": "metadata",
  "usage": {
    "input_tokens": 150,
    "output_tokens": 420
  }
}

// done 이벤트
{
  "type": "done"
}

// error 이벤트
{
  "type": "error",
  "message": "모델 호출 중 오류가 발생했습니다."
}
```

---

### 3.2 Estimate API

#### POST /api/v1/estimate/upload

서버 현황표 파일을 업로드합니다.

**Request**

`Content-Type: multipart/form-data`

| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| `file` | File | O | 업로드할 파일 (xlsx, pdf) |

**제한 사항**

- 최대 파일 크기: 10MB
- 지원 형식: `.xlsx`, `.pdf`
- 암호화된 파일 불가

**Response (200 OK)**

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "file_id": "file_abc123",
  "file_name": "서버현황표.xlsx",
  "file_type": "xlsx",
  "size_mb": 2.5,
  "message": "파일이 업로드되었습니다. 채팅으로 견적을 요청해주세요."
}
```

| 필드 | 타입 | 설명 |
|------|------|------|
| `session_id` | string | 생성된 세션 ID |
| `file_id` | string | 파일 고유 ID |
| `file_name` | string | 업로드된 파일명 |
| `file_type` | string | 파일 타입 (`xlsx`, `pdf`) |
| `size_mb` | float | 파일 크기 (MB) |
| `message` | string | 안내 메시지 |

**Error Response (400)**

```json
{
  "type": "https://api.bedrock-chat.example/errors/file-validation-error",
  "title": "File Validation Error",
  "status": 400,
  "detail": "파일 크기가 너무 큽니다. 최대 10MB까지 업로드 가능합니다. (현재: 15.2MB)",
  "instance": "/api/v1/estimate/upload"
}
```

---

#### GET /api/v1/estimate/{session_id}

세션 정보를 조회합니다.

**Path Parameters**

| 파라미터 | 타입 | 설명 |
|----------|------|------|
| `session_id` | string | 세션 ID |

**Response (200 OK)**

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "file_name": "서버현황표.xlsx",
  "file_type": "xlsx",
  "region": "ap-northeast-2",
  "is_complete": false,
  "server_count": 10,
  "missing_info": ["DB서버 2대의 데이터베이스 종류 불명"],
  "created_at": "2025-01-13T10:00:00Z",
  "expires_at": "2025-01-13T12:00:00Z"
}
```

| 필드 | 타입 | 설명 |
|------|------|------|
| `session_id` | string | 세션 ID |
| `file_name` | string \| null | 업로드된 파일명 |
| `file_type` | string \| null | 파일 타입 |
| `region` | string | 견적 대상 AWS 리전 |
| `is_complete` | boolean | 견적 완료 여부 |
| `server_count` | integer | 파싱된 서버 수 |
| `missing_info` | array[string] | 누락된 정보 목록 |
| `created_at` | string (ISO 8601) | 세션 생성 시간 |
| `expires_at` | string (ISO 8601) | 세션 만료 시간 |

**Error Response (404)**

```json
{
  "type": "https://api.bedrock-chat.example/errors/session-not-found",
  "title": "Session Not Found",
  "status": 404,
  "detail": "세션이 만료되었거나 존재하지 않습니다.",
  "instance": "/api/v1/estimate/550e8400-e29b-41d4-a716-446655440000"
}
```

---

#### GET /api/v1/estimate/{session_id}/download

생성된 견적서를 다운로드합니다.

**Path Parameters**

| 파라미터 | 타입 | 설명 |
|----------|------|------|
| `session_id` | string | 세션 ID |

**Response (200 OK)**

`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`

Excel 파일 바이너리가 반환됩니다.

**Response Headers**

```
Content-Disposition: attachment; filename=AWS_Estimate_20250113_1000.xlsx
```

**Error Response (400)**

```json
{
  "type": "https://api.bedrock-chat.example/errors/session-incomplete",
  "title": "Session Incomplete",
  "status": 400,
  "detail": "견적 생성이 완료되지 않았습니다.",
  "instance": "/api/v1/estimate/550e8400-e29b-41d4-a716-446655440000/download"
}
```

---

#### DELETE /api/v1/estimate/{session_id}

세션을 삭제합니다.

**Path Parameters**

| 파라미터 | 타입 | 설명 |
|----------|------|------|
| `session_id` | string | 세션 ID |

**Response (200 OK)**

```json
{
  "message": "세션이 삭제되었습니다."
}
```

---

### 3.3 Models API

#### GET /api/v1/models

사용 가능한 AI 모델 목록을 조회합니다.

**Response (200 OK)**

```json
{
  "models": [
    {
      "id": "anthropic.claude-sonnet-4-20250514-v1:0",
      "name": "Claude Sonnet 4",
      "provider": "Anthropic",
      "description": "고성능 범용 모델 (최신)"
    },
    {
      "id": "anthropic.claude-3-5-sonnet-20241022-v2:0",
      "name": "Claude 3.5 Sonnet v2",
      "provider": "Anthropic",
      "description": "안정적인 범용 모델"
    },
    {
      "id": "anthropic.claude-3-5-haiku-20241022-v1:0",
      "name": "Claude 3.5 Haiku",
      "provider": "Anthropic",
      "description": "빠른 응답, 비용 효율적"
    }
  ]
}
```

**모델 스키마**

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | string | Bedrock 모델 ID |
| `name` | string | 모델 표시명 |
| `provider` | string | 제공업체 |
| `description` | string \| null | 모델 설명 |

---

#### GET /api/v1/models/{model_id}

특정 모델 정보를 조회합니다.

**Path Parameters**

| 파라미터 | 타입 | 설명 |
|----------|------|------|
| `model_id` | string | 모델 ID |

**Response (200 OK)**

```json
{
  "id": "anthropic.claude-sonnet-4-20250514-v1:0",
  "name": "Claude Sonnet 4",
  "provider": "Anthropic",
  "description": "고성능 범용 모델 (최신)"
}
```

**Error Response**

```json
{
  "error": "Model not found"
}
```

---

### 3.4 Health API

#### GET /health

서버 상태를 확인합니다.

**Response (200 OK)**

```json
{
  "status": true,
  "message": "OK"
}
```

---

## 4. 아키텍처 개요

### 4.1 시스템 구조

```
┌─────────────────────────────────────────────────────────────────┐
│                          Frontend                                │
│               React + TypeScript + Tailwind CSS                  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Backend (FastAPI)                            │
│                                                                  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                  Orchestration Agent                       │  │
│  │                  (Claude Opus 4.5)                         │  │
│  │                                                            │  │
│  │  ┌─────────────────────┐  ┌─────────────────────────────┐ │  │
│  │  │     QA Agent        │  │     Estimate Agent          │ │  │
│  │  │  (기술 질의 답변)   │  │  (견적 생성)                │ │  │
│  │  └─────────────────────┘  └─────────────────────────────┘ │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    External Services                             │
│                                                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ AWS Bedrock │  │ AWS Pricing │  │ AWS Documentation MCP   │  │
│  │   (LLM)     │  │  MCP Server │  │        Server           │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 주요 컴포넌트

| 컴포넌트 | 역할 |
|----------|------|
| **Orchestration Agent** | 사용자 요청 분석 및 적절한 Sub-Agent 호출 |
| **QA Agent** | AWS 기술 질의 및 가격 질문 답변 |
| **Estimate Agent** | 서버 현황표 분석, AWS 서비스 매핑, 견적 생성 |
| **AWS Pricing MCP** | 실시간 AWS 가격 조회 |
| **AWS Docs MCP** | 공식 문서 검색 및 참조 |

### 4.3 데이터 흐름

1. **채팅 요청**: 사용자 → FastAPI → Orchestration Agent → Sub-Agent → SSE 스트리밍 응답
2. **견적 요청**: 파일 업로드 → S3 저장 → 세션 생성 → Agent 처리 → Excel 생성

---

## 5. 향후 계획

### 5.1 예정 기능

| 기능 | 상태 | 설명 |
|------|------|------|
| 대화 히스토리 저장 | 예정 | 세션별 대화 내용 DB 저장 |
| 대화 히스토리 조회 | 예정 | 이전 대화 불러오기 |
| 견적 기능 완성 | 진행 중 | Excel 생성, 서비스 매핑 고도화 |
| 사용자 인증 | 예정 | AWS Cognito 연동 |

### 5.2 API 변경 예정

향후 버전에서 추가될 수 있는 API:

```
# 대화 히스토리
GET  /api/v1/conversations
GET  /api/v1/conversations/{conversation_id}
POST /api/v1/conversations
DELETE /api/v1/conversations/{conversation_id}

# 사용자
GET  /api/v1/users/me
POST /api/v1/auth/login
POST /api/v1/auth/logout
```

---

## 부록

### A. Swagger UI

개발 환경에서 Swagger UI를 통해 API를 테스트할 수 있습니다:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

### B. 환경 변수

| 변수명 | 필수 | 설명 | 기본값 |
|--------|------|------|--------|
| `AWS_REGION` | O | AWS 리전 | `us-east-1` |
| `ESTIMATE_S3_BUCKET` | O | 파일 저장 S3 버킷 | - |
| `SESSION_TTL_HOURS` | - | 세션 만료 시간 | `2` |

### C. 변경 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| v1 | 2025-01-13 | 초기 버전 |
