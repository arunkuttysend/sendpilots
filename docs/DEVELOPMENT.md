# SendPilots Flow AI - Development Guide

## Architecture

```
sendpilots/
├── frontend/          # Nuxt 4 (Vue 3 + shadcn-vue)
├── backend/           # FastAPI + Supabase
├── flow-agent/        # FlowGPT AI microservice
├── docker-compose.yml  # Local infrastructure
└── scripts/           # Setup scripts
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Nuxt 4, Vue 3, Tailwind CSS, shadcn-vue |
| Backend | FastAPI, Pydantic, SQLAlchemy |
| Database | Supabase PostgreSQL |
| Auth | Supabase Auth + JWT |
| AI Agent | Claude API (FlowGPT) |
| Queue | Celery + Redis (optional) |

## Quick Start

### 1. Run Setup Script

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

### 2. Configure Environment

Edit the `.env` files in `frontend/` and `backend/` with your Supabase credentials.

### 3. Start Services

**Terminal 1 - Backend (FastAPI)**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - FlowGPT Agent**
```bash
cd flow-agent
npm run dev
```

**Terminal 3 - Frontend (Nuxt)**
```bash
cd frontend
pnpm dev
```

### 4. Access Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- FlowGPT Agent: http://localhost:3001

## Features

### Pages

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | `/` | Main dashboard (existing) |
| Campaigns | `/campaigns` | Campaign list and management |
| Campaign Editor | `/campaigns/[id]/edit` | Visual flow builder |
| Campaign Analytics | `/campaigns/[id]/analytics` | Campaign metrics |
| Contacts | `/contacts` | Contact management with CSV import |
| Inbox | `/inbox` | Email account management |

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/signup` | POST | Register new user |
| `/api/v1/auth/login` | POST | Sign in |
| `/api/v1/auth/refresh` | POST | Refresh access token |
| `/api/v1/auth/me` | GET | Get current user |
| `/api/v1/campaigns` | GET, POST | List/create campaigns |
| `/api/v1/campaigns/[id]` | GET, PUT, DELETE | Campaign CRUD |
| `/api/v1/campaigns/[id]/launch` | POST | Launch campaign |
| `/api/v1/contacts` | GET, POST | List/create contacts |
| `/api/v1/contacts/import` | POST | CSV import |
| `/api/v1/inboxes` | GET, POST | List/create inboxes |
| `/api/v1/inboxes/connect/google` | POST | Google OAuth |
| `/api/v1/inboxes/connect/outlook` | POST | Microsoft OAuth |

## FlowGPT Agent

The FlowGPT agent generates campaign flows using natural language:

```
cd flow-agent
npm run dev
```

Then interact with the API:
- `POST /api/chat` - Chat with FlowGPT
- `POST /api/generate` - Generate a flow directly
- `POST /api/reset` - Reset conversation

## Database Migrations

```bash
cd backend

# Create a new migration
alembic revision -m "add new table"

# Run migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Testing

### Backend Tests
```bash
cd backend
pytest
```

### Frontend Tests
```bash
cd frontend
pnpm test
```

## Docker (Optional)

```bash
# Start all services
docker-compose up

# Start only Redis
docker-compose up redis

# Build images
docker-compose build
```

## Environment Variables

### Frontend (.env)
```
NUXT_PUBLIC_API_URL=http://localhost:8000
NUXT_PUBLIC_SUPABASE_URL=your-supabase-url
NUXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
NUXT_PUBLIC_FLOW_AGENT_URL=http://localhost:3001
```

### Backend (.env)
```
SUPABASE_URL=your-supabase-url
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-key
SECRET_KEY=your-secret-key
```

## Branch Strategy

- `main` - Production-ready code
- `feature/*` - Feature branches
- `bugfix/*` - Bug fix branches

## Contributing

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Make changes and commit
3. Push and create PR
4. Review and merge

## License

MIT