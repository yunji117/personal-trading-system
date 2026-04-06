# Personal Trading System (MVP)

개인 사용자를 위한 주식 매매 웹앱의 1차 MVP 보일러플레이트입니다.

## MVP 범위

현재 포함된 기능(기본 골격):
- 종목 현재가 조회
- 계좌 잔고 조회
- 수동 매수
- 수동 매도
- 주문 결과 확인

현재 제외된 기능:
- 자동매매
- AI 기능
- 뉴스 분석
- 고급 차트
- 다중 사용자 기능

## 기술 스택

- Frontend: Next.js + TypeScript
- Backend: FastAPI (Python)
- Database: PostgreSQL (연결 준비만 포함, 실제 연동은 다음 단계)

## 프로젝트 구조

```text
.
├── backend
│   ├── .env.example
│   ├── package.json
│   ├── requirements.txt
│   └── app
│       ├── __init__.py
│       ├── clients
│       │   ├── kis_auth_client.py
│       │   └── kis_client.py
│       ├── config.py
│       ├── main.py
│       ├── routers
│       │   ├── account.py
│       │   ├── order.py
│       │   └── stock.py
│       ├── schemas.py
│       └── services
│           ├── provider.py
│           ├── auth
│           ├── account
│           ├── order
│           └── stock
├── frontend
│   ├── .env.local.example
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.mjs
│   ├── next-env.d.ts
│   ├── .eslintrc.json
│   └── app
│       ├── globals.css
│       ├── layout.tsx
│       └── page.tsx
├── .gitignore
└── README.md
```

## 실행 방법

### 1) Backend 실행

```bash
cd backend
npm run start
```
`npm run start`는 최초 실행 시 필요한 경우 `venv/패키지/.env`를 자동 준비합니다.
수동으로 먼저 준비하고 싶다면 `npm run setup`을 실행하세요.

서버 확인:
- `http://localhost:8000/health`
- `http://localhost:8000/docs`

### 2) Frontend 실행

새 터미널에서:

```bash
cd frontend
cp .env.local.example .env.local
npm run dev
```
`npm run dev`는 `node_modules`가 없으면 의존성을 먼저 자동 설치한 뒤 실행합니다.

웹 접속:
- `http://localhost:3000`

## 환경 변수

### backend/.env

```env
APP_NAME=Personal Trading API
APP_ENV=development
CORS_ORIGINS=http://localhost:3000
USE_MOCK=true
KIS_API_BASE_URL=https://openapi.koreainvestment.com:9443
KIS_APP_KEY=your_app_key
KIS_APP_SECRET=your_app_secret
KIS_ACCOUNT_NO=12345678-01
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/personal_trading
```

### frontend/.env.local

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

## 참고

- 현재 Backend는 MVP 개발을 빠르게 시작하기 위해 메모리 기반 Mock 데이터로 동작합니다.
- PostgreSQL은 `.env`에 연결 문자열만 준비되어 있으며, 실제 DB 연동/마이그레이션은 다음 단계에서 추가하면 됩니다.
