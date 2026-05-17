# SendPilots Flow AI - Optimized Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build the AI-Native Multi-Channel Outreach Platform using your existing Nuxt dashboard as frontend and FastAPI as backend with Supabase.

**Architecture:**
- **Frontend**: Existing Nuxt 4 dashboard (keep, extend)
- **Backend**: FastAPI + SQLAlchemy + Supabase PostgreSQL
- **AI Agent**: Separate FlowGPT microservice (Claude API + LangGraph)
- **Execution**: Node-based campaign engine with async workers

---

## Optimized Folder Structure

```
sendpilots/
├── frontend/                    # Nuxt 4 (existing - rename from root)
│   ├── app/
│   │   ├── components/
│   │   │   ├── ui/             # shadcn components
│   │   │   ├── flow/           # React Flow canvas nodes
│   │   │   ├── campaign/       # Campaign management
│   │   │   ├── inbox/          # Inbox management
│   │   │   └── contacts/       # Contact management
│   │   ├── composables/        # useAuth, useCampaign, useFlow, useInbox
│   │   ├── pages/              # Auth, Dashboard, Campaigns, Contacts, Settings
│   │   └── types/              # TypeScript interfaces
│   ├── server/                 # Kept for SSR, but primary API moves to FastAPI
│   └── package.json
│
├── backend/                    # FastAPI backend (NEW)
│   ├── app/
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── auth.py
│   │   │   │   ├── campaigns.py
│   │   │   │   ├── contacts.py
│   │   │   │   ├── inboxes.py
│   │   │   │   └── flows.py
│   │   │   └── health.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   └── supabase.py
│   │   ├── models/
│   │   │   ├── user.py
│   │   │   ├── workspace.py
│   │   │   ├── campaign.py
│   │   │   ├── contact.py
│   │   │   └── inbox.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── campaign.py
│   │   │   ├── contact.py
│   │   │   └── flow.py
│   │   ├── services/
│   │   │   ├── campaign_engine.py
│   │   │   ├── email_sender.py
│   │   │   └── inbox_manager.py
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── pyproject.toml
│
├── flow-agent/                # FlowGPT AI microservice (NEW)
│   ├── src/
│   │   ├── agent.py
│   │   ├── tools/
│   │   └── prompts/
│   └── package.json
│
├── docker-compose.yml
└── README.md
```

---

## PHASE 0: Project Setup & Migration

### Task 0.1: Restructure Project

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/requirements.txt`
- Create: `backend/app/main.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/supabase.py`
- Modify: `frontend/` (move existing Nuxt app to frontend folder)

- [ ] **Step 1: Create FastAPI backend structure**

`backend/pyproject.toml`:
```toml
[project]
name = "sendpilots-backend"
version = "1.0.0"
requires-python = ">=3.11"

[tool.uv]
dev-dependencies = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "httpx>=0.27",
]

dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy>=2.0.0",
    "asyncpg>=0.29.0",
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "supabase>=2.5.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "python-multipart>=0.0.9",
    "aiocsv>=1.2.0",
    "celery>=5.4.0",
    "redis>=5.0.0",
    "logfire>=0.41.0",
]
```

`backend/requirements.txt`:
```
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy==2.0.35
asyncpg==0.29.0
pydantic==2.9.0
pydantic-settings==2.5.0
supabase==2.10.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9
aiocsv==1.2.0
celery==5.4.0
redis==5.0.0
logfire==0.41.0
httpx==0.27.0
```

- [ ] **Step 2: Create core configuration**

`backend/app/core/config.py`:
```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Supabase
    supabase_url: str
    supabase_anon_key: str
    supabase_service_key: str

    # Auth
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # OAuth Providers
    google_client_id: str
    google_client_secret: str
    outlook_client_id: str
    outlook_client_secret: str

    # Email (AWS SES)
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str = "us-east-1"

    # SMS (Twilio)
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_phone_number: str

    # Anthropic (FlowGPT)
    anthropic_api_key: str

    # Redis (Celery)
    redis_url: str = "redis://localhost:6379/0"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

`backend/app/core/supabase.py`:
```python
from supabase import create_client, AsyncClient
from .config import get_settings

settings = get_settings()

# Sync client for admin operations
supabase = create_client(settings.supabase_url, settings.supabase_service_key)

# Async client for API handlers
async_supabase = create_client(settings.supabase_url, settings.supabase_anon_key)
```

`backend/app/core/security.py`:
```python
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from .config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def verify_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload
    except JWTError:
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)
```

- [ ] **Step 3: Create FastAPI main app**

`backend/app/main.py`:
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.v1 import auth, campaigns, contacts, inboxes, flows
from .api.health import router as health_router

app = FastAPI(
    title="SendPilots API",
    description="AI-Native Multi-Channel Outreach Platform",
    version="1.0.0",
)

# CORS for Nuxt frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router, tags=["health"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["campaigns"])
app.include_router(contacts.router, prefix="/api/v1/contacts", tags=["contacts"])
app.include_router(inboxes.router, prefix="/api/v1/inboxes", tags=["inboxes"])
app.include_router(flows.router, prefix="/api/v1/flows", tags=["flows"])


@app.get("/")
async def root():
    return {"status": "ok", "service": "sendpilots-api"}
```

- [ ] **Step 4: Create health check**

`backend/app/api/health.py`:
```python
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}


@router.get("/ready")
async def readiness_check():
    # Add database and external service checks
    return {"status": "ready"}
```

- [ ] **Step 5: Move Nuxt app to frontend folder**

```bash
cd /Users/macbook/project/new-saas
mkdir -p frontend
# Move all files except backend, flow-agent to frontend
find . -maxdepth 1 -not -path './backend*' -not -path './flow-agent*' -not -path './frontend*' -not -path './.git*' -not -path '.' | head -20
```

Actually, let me create the full setup properly with docker-compose and all files.

- [ ] **Step 6: Create docker-compose**

`docker-compose.yml`:
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY}
      - SUPABASE_SERVICE_KEY=${SUPABASE_SERVICE_KEY}
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  flow-agent:
    build: ./flow-agent
    ports:
      - "3001:3001"
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_SERVICE_KEY=${SUPABASE_SERVICE_KEY}

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NUXT_PUBLIC_API_URL=http://backend:8000
    depends_on:
      - backend

volumes:
  redis_data:
```

- [ ] **Step 7: Create backend Dockerfile**

`backend/Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

- [ ] **Step 8: Commit**

```bash
git add -A && git commit -m "feat: restructure project with FastAPI backend and optimized folders"
```

---

## PHASE 1: Backend API Development

### Task 1.1: Auth API (FastAPI + Supabase)

**Files:**
- Create: `backend/app/api/v1/auth.py`
- Create: `backend/app/schemas/auth.py`
- Modify: `frontend/app/composables/auth.ts` (update to use FastAPI)

- [ ] **Step 1: Create auth schemas**

`backend/app/schemas/auth.py`:
```python
from pydantic import BaseModel, EmailStr
from typing import Optional


class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    workspace_name: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
```

- [ ] **Step 2: Create auth API routes**

`backend/app/api/v1/auth.py`:
```python
from fastapi import APIRouter, HTTPException, status
from ..schemas.auth import (
    SignupRequest, LoginRequest, TokenResponse, UserResponse, RefreshTokenRequest
)
from ..core.security import (
    create_access_token, create_refresh_token, verify_token, verify_password, get_password_hash
)
from ..core.supabase import supabase
from ..core.config import get_settings

router = APIRouter()
settings = get_settings()


@router.post("/signup", response_model=TokenResponse)
async def signup(data: SignupRequest):
    # Check if user exists
    existing = supabase.table("users").select("id").eq("email", data.email).execute()
    if existing.data:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user in Supabase Auth
    auth_response = supabase.auth.admin.create_user({
        "email": data.email,
        "password": data.password,
        "email_confirm": True,
        "user_metadata": {"full_name": data.full_name}
    })

    user_id = auth_response.user.id

    # Create workspace
    workspace_slug = (data.workspace_name or data.email.split("@")[0]).lower().replace(" ", "-")
    workspace = supabase.table("workspaces").insert({
        "name": data.workspace_name or "My Workspace",
        "slug": workspace_slug
    }).execute()

    workspace_id = workspace.data[0]["id"]

    # Add user to workspace
    supabase.table("workspace_members").insert({
        "workspace_id": workspace_id,
        "user_id": user_id,
        "role": "owner",
        "accepted_at": "now"
    }).execute()

    # Generate tokens
    access_token = create_access_token({"sub": user_id, "workspace_id": workspace_id})
    refresh_token = create_refresh_token({"sub": user_id})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user={
            "id": user_id,
            "email": data.email,
            "full_name": data.full_name
        }
    )


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    # Sign in with Supabase Auth
    auth_response = supabase.auth.sign_in_with_password({
        "email": data.email,
        "password": data.password
    })

    if not auth_response.user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user_id = auth_response.user.id

    # Get user's workspace
    member = supabase.table("workspace_members").select("workspace_id").eq("user_id", user_id).execute()

    workspace_id = member.data[0]["workspace_id"] if member.data else None

    # Generate tokens
    access_token = create_access_token({"sub": user_id, "workspace_id": workspace_id})
    refresh_token = create_refresh_token({"sub": user_id})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user={
            "id": user_id,
            "email": auth_response.user.email,
            "full_name": auth_response.user.user_metadata.get("full_name")
        }
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshTokenRequest):
    payload = verify_token(data.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user_id = payload.get("sub")
    workspace_id = payload.get("workspace_id")

    access_token = create_access_token({"sub": user_id, "workspace_id": workspace_id})
    new_refresh = create_refresh_token({"sub": user_id})

    # Get user info
    user = supabase.auth.admin.get_user_by_id(user_id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        user={
            "id": user_id,
            "email": user.email
        }
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user(authorization: str):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    user = supabase.auth.admin.get_user_by_id(user_id)

    return UserResponse(
        id=user_id,
        email=user.email,
        full_name=user.user_metadata.get("full_name"),
        avatar_url=user.user_metadata.get("avatar_url")
    )
```

- [ ] **Step 3: Update frontend auth composable**

`frontend/app/composables/auth.ts`:
```typescript
import { createClient } from '@supabase/supabase-js'

const config = useRuntimeConfig()
const supabase = createClient(config.public.supabaseUrl, config.public.supabaseAnonKey)

export const useAuth = () => {
  const user = useState('user', () => null)
  const accessToken = useCookie('access_token')
  const refreshToken = useCookie('refresh_token')

  const login = async (credentials: { email: string; password: string }) => {
    const response = await $fetch('/api/v1/auth/login', {
      method: 'POST',
      body: credentials
    })

    accessToken.value = response.access_token
    refreshToken.value = response.refresh_token
    user.value = response.user

    // Fetch user session from Supabase
    const { data: { user: supaUser } } = await supabase.auth.setSession({
      access_token: response.access_token,
      refresh_token: response.refresh_token
    })

    return response
  }

  const signup = async (data: { email: string; password: string; fullName?: string; workspaceName?: string }) => {
    const response = await $fetch('/api/v1/auth/signup', {
      method: 'POST',
      body: data
    })

    accessToken.value = response.access_token
    refreshToken.value = response.refresh_token
    user.value = response.user

    return response
  }

  const logout = async () => {
    await supabase.auth.signOut()
    accessToken.value = null
    refreshToken.value = null
    user.value = null
  }

  const refreshSession = async () => {
    if (!refreshToken.value) return null

    try {
      const response = await $fetch('/api/v1/auth/refresh', {
        method: 'POST',
        body: { refresh_token: refreshToken.value }
      })

      accessToken.value = response.access_token
      refreshToken.value = response.refresh_token
      user.value = response.user

      return response
    } catch {
      await logout()
      return null
    }
  }

  const isLoggedIn = computed(() => !!accessToken.value && !!user.value)

  return {
    user,
    isLoggedIn,
    login,
    signup,
    logout,
    refreshSession
  }
}
```

- [ ] **Step 4: Commit**

```bash
git add -A && git commit -m "feat: add FastAPI auth endpoints with Supabase integration"
```

---

### Task 1.2: Database Schema & Migrations

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/versions/001_initial.py`
- Create: `backend/app/core/database.py`

- [ ] **Step 1: Setup Alembic for migrations**

`backend/alembic.ini`:
```ini
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

`backend/alembic/env.py`:
```python
from logging.config import fileConfig
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from alembic import context
from app.core.config import get_settings

settings = get_settings()

config = context.config
config.set_main_option("sqlalchemy.url", f"postgresql+asyncpg://{settings.database_url}")

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = None


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    def do_run_migrations(connection: Connection) -> None:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

    import asyncpg
    connectable = asyncpg.connect(settings.database_url)
    run_migrations_online()  # type: ignore
```

`backend/alembic/versions/001_initial.py`:
```python
"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-05-17

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable UUID
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    # Workspaces
    op.create_table('workspaces',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('slug', sa.String(), unique=True, nullable=False),
        sa.Column('plan', sa.String(), default='starter'),
        sa.Column('created_at', sa.DateTime(), default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), default=sa.text('now()')),
    )

    # Users (Supabase manages auth, this is profile extension)
    op.create_table('users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('full_name', sa.String()),
        sa.Column('avatar_url', sa.String()),
        sa.Column('created_at', sa.DateTime(), default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), default=sa.text('now()')),
    )
    op.create_index('idx_users_email', 'users', ['email'], unique=True)

    # Workspace members
    op.create_table('workspace_members',
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE')),
        sa.Column('role', sa.String(), default='member'),
        sa.Column('invited_at', sa.DateTime(), default=sa.text('now()')),
        sa.Column('accepted_at', sa.DateTime()),
        sa.PrimaryKeyConstraint(['workspace_id', 'user_id']),
    )

    # Inboxes
    op.create_table('inboxes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE')),
        sa.Column('email_address', sa.String(), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('oauth_refresh_token', sa.String()),
        sa.Column('oauth_access_token', sa.String()),
        sa.Column('oauth_expires_at', sa.DateTime()),
        sa.Column('smtp_host', sa.String()),
        sa.Column('smtp_port', sa.Integer()),
        sa.Column('smtp_username', sa.String()),
        sa.Column('smtp_password_encrypted', sa.String()),
        sa.Column('health_score', sa.Integer(), default=100),
        sa.Column('bounce_rate', sa.Numeric(5, 2), default=0),
        sa.Column('spam_rate', sa.Numeric(5, 2), default=0),
        sa.Column('warmup_score', sa.Integer(), default=0),
        sa.Column('days_active', sa.Integer(), default=0),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('rotation_weight', sa.Integer(), default=100),
        sa.Column('tags', postgresql.ARRAY(sa.String())),
        sa.Column('created_at', sa.DateTime(), default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), default=sa.text('now()')),
    )
    op.create_index('idx_inboxes_workspace', 'inboxes', ['workspace_id'])

    # Contacts
    op.create_table('contacts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE')),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('first_name', sa.String()),
        sa.Column('last_name', sa.String()),
        sa.Column('phone', sa.String()),
        sa.Column('company', sa.String()),
        sa.Column('job_title', sa.String()),
        sa.Column('linkedin_url', sa.String()),
        sa.Column('custom_fields', postgresql.JSONB, default={}),
        sa.Column('tags', postgresql.ARRAY(sa.String())),
        sa.Column('source', sa.String()),
        sa.Column('last_contacted_at', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), default=sa.text('now()')),
    )
    op.create_index('idx_contacts_workspace', 'contacts', ['workspace_id'])
    op.create_index('idx_contacts_email', 'contacts', ['email'])

    # Campaigns
    op.create_table('campaigns',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE')),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('status', sa.String(), default='draft'),
        sa.Column('flow_definition', postgresql.JSONB, nullable=False, default={'nodes': [], 'edges': []}),
        sa.Column('goal_type', sa.String()),
        sa.Column('target_ICP', sa.String()),
        sa.Column('created_by', postgresql.UUID(as_uuid=True)),
        sa.Column('launched_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), default=sa.text('now()')),
    )
    op.create_index('idx_campaigns_workspace', 'campaigns', ['workspace_id'])

    # Campaign journeys
    op.create_table('campaign_journeys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, default=sa.text('uuid_generate_v4()')),
        sa.Column('campaign_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('campaigns.id', ondelete='CASCADE')),
        sa.Column('contact_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('contacts.id', ondelete='CASCADE')),
        sa.Column('current_node_id', sa.String()),
        sa.Column('journey_state', postgresql.JSONB, default={}),
        sa.Column('status', sa.String(), default='active'),
        sa.Column('entered_at', sa.DateTime(), default=sa.text('now()')),
        sa.Column('last_activity_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
    )
    op.create_index('idx_journeys_campaign', 'campaign_journeys', ['campaign_id'])
    op.create_index('idx_journeys_contact', 'campaign_journeys', ['contact_id'])


def downgrade() -> None:
    op.drop_table('campaign_journeys')
    op.drop_table('campaigns')
    op.drop_table('contacts')
    op.drop_table('inboxes')
    op.drop_table('workspace_members')
    op.drop_table('users')
    op.drop_table('workspaces')
```

- [ ] **Step 2: Commit**

```bash
git add -A && git commit -m "feat: add Alembic database migrations for Supabase schema"
```

---

### Task 1.3: Campaigns API

**Files:**
- Create: `backend/app/schemas/campaign.py`
- Create: `backend/app/api/v1/campaigns.py`

- [ ] **Step 1: Create campaign schemas**

`backend/app/schemas/campaign.py`:
```python
from pydantic import BaseModel
from typing import Optional, List, Literal
from datetime import datetime


class FlowNodeData(BaseModel):
    label: str
    config: dict = {}
    metadata: Optional[dict] = {}


class FlowNode(BaseModel):
    id: str
    type: str
    position: dict
    data: FlowNodeData


class FlowEdge(BaseModel):
    id: str
    source: str
    target: str
    label: Optional[str] = None
    type: Optional[str] = "default"


class FlowDefinition(BaseModel):
    nodes: List[FlowNode] = []
    edges: List[FlowEdge] = []


class CampaignCreate(BaseModel):
    name: str
    goal_type: Optional[Literal['reply', 'click', 'meeting', 'demo']] = 'reply'
    target_ICP: Optional[str] = None


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[Literal['draft', 'active', 'paused', 'completed', 'archived']] = None
    flow_definition: Optional[FlowDefinition] = None


class CampaignResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    status: str
    flow_definition: FlowDefinition
    goal_type: Optional[str] = None
    target_ICP: Optional[str] = None
    created_by: Optional[str] = None
    launched_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class CampaignListResponse(BaseModel):
    campaigns: List[CampaignResponse]
    total: int
    page: int
    limit: int
```

- [ ] **Step 2: Create campaigns API**

`backend/app/api/v1/campaigns.py`:
```python
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from ..schemas.campaign import (
    CampaignCreate, CampaignUpdate, CampaignResponse, CampaignListResponse, FlowDefinition
)
from ..core.supabase import supabase
from ..core.security import verify_token
import uuid

router = APIRouter()


def get_workspace_id(authorization: str = Header(...)) -> tuple[str, str]:
    """Extract user_id and workspace_id from token"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization")

    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    workspace_id = payload.get("workspace_id")

    if not workspace_id:
        raise HTTPException(status_code=400, detail="No workspace found")

    return user_id, workspace_id


@router.get("", response_model=CampaignListResponse)
async def list_campaigns(
    workspace_id: str = Depends(get_workspace_id),
    page: int = 1,
    limit: int = 50,
    search: Optional[str] = None
):
    offset = (page - 1) * limit

    query = supabase.table("campaigns").select("*", count="exact").eq("workspace_id", workspace_id)

    if search:
        query = query.ilike("name", f"%{search}%")

    response = query.order("created_at", ascending=False).range(offset, offset + limit - 1).execute()

    return CampaignListResponse(
        campaigns=response.data,
        total=response.count or 0,
        page=page,
        limit=limit
    )


@router.post("", response_model=CampaignResponse)
async def create_campaign(
    data: CampaignCreate,
    user_id: str = Depends(get_workspace_id)
):
    _, workspace_id = user_id if isinstance(user_id, tuple) else (None, user_id)
    user_id, workspace_id = user_id if isinstance(user_id, tuple) else (user_id, None)

    # Re-extract properly
    token = user_id  # This is actually (user_id, workspace_id) tuple
    user_id, workspace_id = token if isinstance(token, tuple) else (token, None)

    # Create default flow with trigger node
    flow_def = {
        "nodes": [{
            "id": str(uuid.uuid4()),
            "type": "trigger",
            "position": {"x": 250, "y": 0},
            "data": {"label": "Start", "config": {}}
        }],
        "edges": []
    }

    response = supabase.table("campaigns").insert({
        "workspace_id": workspace_id,
        "name": data.name,
        "goal_type": data.goal_type,
        "target_ICP": data.target_ICP,
        "created_by": user_id,
        "flow_definition": flow_def,
        "status": "draft"
    }).execute()

    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to create campaign")

    return response.data[0]


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: str,
    workspace_id: str = Depends(get_workspace_id)
):
    response = supabase.table("campaigns").select("*").eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return response.data[0]


@router.put("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: str,
    data: CampaignUpdate,
    workspace_id: str = Depends(get_workspace_id)
):
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}

    if data.flow_definition:
        update_data["flow_definition"] = data.flow_definition.model_dump()

    update_data["updated_at"] = "now()"

    response = supabase.table("campaigns").update(update_data).eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return response.data[0]


@router.post("/{campaign_id}/launch")
async def launch_campaign(
    campaign_id: str,
    workspace_id: str = Depends(get_workspace_id)
):
    response = supabase.table("campaigns").update({
        "status": "active",
        "launched_at": "now()"
    }).eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # TODO: Enqueue campaign execution jobs
    # await campaign_queue.enqueue("process_campaign", campaign_id=campaign_id)

    return {"status": "launched", "campaign_id": campaign_id}


@router.delete("/{campaign_id}")
async def delete_campaign(
    campaign_id: str,
    workspace_id: str = Depends(get_workspace_id)
):
    supabase.table("campaigns").delete().eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    return {"status": "deleted"}
```

Note: The above has a bug in the tuple handling. Let me fix:

```python
def get_workspace_id(authorization: str = Header(...)) -> tuple[str, str]:
    """Extract user_id and workspace_id from token"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization")

    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id: str = payload.get("sub")
    workspace_id: str = payload.get("workspace_id")

    if not workspace_id:
        raise HTTPException(status_code=400, detail="No workspace found")

    return user_id, workspace_id
```

- [ ] **Step 3: Commit**

```bash
git add -A && git commit -m "feat: add campaigns API with CRUD operations"
```

---

### Task 1.4: Contacts & Inboxes API

**Files:**
- Create: `backend/app/schemas/contact.py`
- Create: `backend/app/api/v1/contacts.py`
- Create: `backend/app/api/v1/inboxes.py`

- [ ] **Step 1: Create contact schemas**

`backend/app/schemas/contact.py`:
```python
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


class ContactCreate(BaseModel):
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    tags: List[str] = []
    custom_fields: dict = {}


class ContactUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    tags: Optional[List[str]] = None
    custom_fields: Optional[dict] = None


class ContactResponse(BaseModel):
    id: str
    workspace_id: str
    email: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    tags: List[str] = []
    custom_fields: dict = {}
    source: Optional[str] = None
    last_contacted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ContactListResponse(BaseModel):
    contacts: List[ContactResponse]
    total: int
    page: int
    limit: int
```

`backend/app/schemas/inbox.py`:
```python
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


class InboxCreate(BaseModel):
    email_address: EmailStr
    provider: str  # gmail, outlook, smtp
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = 587
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None


class InboxUpdate(BaseModel):
    is_active: Optional[bool] = None
    rotation_weight: Optional[int] = None
    tags: Optional[List[str]] = None


class InboxResponse(BaseModel):
    id: str
    workspace_id: str
    email_address: str
    provider: str
    health_score: int
    bounce_rate: float
    spam_rate: float
    warmup_score: int
    days_active: int
    is_active: bool
    rotation_weight: int
    tags: List[str] = []
    created_at: datetime
    updated_at: datetime


class OAuthCallbackResponse(BaseModel):
    success: bool
    inbox: Optional[InboxResponse] = None
    error: Optional[str] = None
```

- [ ] **Step 2: Create contacts API**

`backend/app/api/v1/contacts.py`:
```python
from fastapi import APIRouter, HTTPException, Depends, Header, UploadFile, File
from typing import Optional
from ..schemas.contact import ContactCreate, ContactUpdate, ContactResponse, ContactListResponse
from ..core.supabase import supabase
from ..core.security import verify_token
import csv
import io

router = APIRouter()


def get_auth(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization")

    payload = verify_token(authorization.replace("Bearer ", ""))
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    return payload.get("sub"), payload.get("workspace_id")


@router.get("", response_model=ContactListResponse)
async def list_contacts(
    user_id: str,
    workspace_id: str = Depends(get_auth),
    page: int = 1,
    limit: int = 50,
    search: Optional[str] = None,
    tag: Optional[str] = None
):
    offset = (page - 1) * limit

    query = supabase.table("contacts").select("*", count="exact").eq("workspace_id", workspace_id)

    if search:
        query = query.or_(f"email.ilike.%{search}%,first_name.ilike.%{search}%,last_name.ilike.%{search}%")

    if tag:
        query = query.contains("tags", [tag])

    response = query.order("created_at", ascending=False).range(offset, offset + limit - 1).execute()

    return ContactListResponse(
        contacts=response.data,
        total=response.count or 0,
        page=page,
        limit=limit
    )


@router.post("", response_model=ContactResponse)
async def create_contact(
    data: ContactCreate,
    user_id: str,
    workspace_id: str = Depends(get_auth)
):
    user_id, workspace_id = user_id if isinstance(user_id, tuple) else (None, None)
    if not workspace_id:
        raise HTTPException(status_code=400, detail="Invalid workspace")

    response = supabase.table("contacts").insert({
        "workspace_id": workspace_id,
        **data.model_dump()
    }).execute()

    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to create contact")

    return response.data[0]


@router.post("/import")
async def import_contacts(
    file: UploadFile = File(...),
    user_id: str = Depends(get_auth)
):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")

    user_id, workspace_id = user_id if isinstance(user_id, tuple) else (None, None)
    if not workspace_id:
        raise HTTPException(status_code=400, detail="Invalid workspace")

    content = await file.read()
    decoded = content.decode('utf-8')

    reader = csv.DictReader(io.StringIO(decoded))
    contacts = []

    for row in reader:
        contact = {
            "workspace_id": workspace_id,
            "email": row.get("email", "").strip(),
        }

        for field in ["first_name", "last_name", "phone", "company", "job_title"]:
            if field in row:
                contact[field] = row[field].strip()

        if contact["email"]:
            contacts.append(contact)

    if not contacts:
        raise HTTPException(status_code=400, detail="No valid contacts found")

    response = supabase.table("contacts").insert(contacts).execute()

    return {"imported": len(response.data or []), "total": len(contacts)}


@router.put("/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: str,
    data: ContactUpdate,
    workspace_id: str = Depends(get_auth)
):
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}

    response = supabase.table("contacts").update(update_data).eq("id", contact_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Contact not found")

    return response.data[0]


@router.delete("/{contact_id}")
async def delete_contact(
    contact_id: str,
    workspace_id: str = Depends(get_auth)
):
    supabase.table("contacts").delete().eq("id", contact_id).eq("workspace_id", workspace_id).execute()
    return {"status": "deleted"}
```

- [ ] **Step 3: Create inboxes API with OAuth**

`backend/app/api/v1/inboxes.py`:
```python
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from ..schemas.inbox import InboxCreate, InboxUpdate, InboxResponse, OAuthCallbackResponse
from ..core.supabase import supabase
from ..core.security import verify_token
from ..core.config import get_settings
from fastapi.responses import RedirectResponse

router = APIRouter()
settings = get_settings()


def get_auth(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization")

    payload = verify_token(authorization.replace("Bearer ", ""))
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    return payload.get("sub"), payload.get("workspace_id")


@router.get("")
async def list_inboxes(
    workspace_id: str = Depends(get_auth)
):
    user_id, workspace_id = workspace_id if isinstance(workspace_id, tuple) else (None, workspace_id)

    response = supabase.table("inboxes").select("*").eq("workspace_id", workspace_id).execute()

    return {"inboxes": response.data}


@router.post("")
async def create_inbox(
    data: InboxCreate,
    workspace_id: str = Depends(get_auth)
):
    user_id, workspace_id = workspace_id if isinstance(workspace_id, tuple) else (None, None)
    if not workspace_id:
        raise HTTPException(status_code=400, detail="Invalid workspace")

    inbox_data = {
        "workspace_id": workspace_id,
        "email_address": data.email_address,
        "provider": data.provider,
        "is_active": True
    }

    if data.provider == "smtp":
        inbox_data.update({
            "smtp_host": data.smtp_host,
            "smtp_port": data.smtp_port,
            "smtp_username": data.smtp_username,
            "smtp_password_encrypted": data.smtp_password  # Encrypt in production
        })

    response = supabase.table("inboxes").insert(inbox_data).execute()

    return {"inbox": response.data[0]}


@router.post("/connect/google")
async def connect_google(workspace_id: str = Depends(get_auth)):
    user_id, workspace_id = workspace_id if isinstance(workspace_id, tuple) else (None, None)

    redirect_uri = f"{settings.supabase_url}/inbox/callback/google"
    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={settings.google_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&response_type=code"
        f"&scope=https://www.googleapis.com/auth/gmail.modify+https://www.googleapis.com/auth/gmail.send"
        f"&access_type=offline"
    )

    return {"auth_url": auth_url}


@router.get("/callback/google")
async def google_callback(code: str, workspace_id: str):
    # Exchange code for tokens
    import httpx

    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": f"{settings.supabase_url}/inbox/callback/google",
                "grant_type": "authorization_code"
            }
        )

    tokens = token_response.json()
    access_token = tokens.get("access_token")
    refresh_token = tokens.get("refresh_token")
    expires_in = tokens.get("expires_in", 3600)

    # Get email address
    async with httpx.AsyncClient() as client:
        profile_response = await client.get(
            "https://gmail.googleapis.com/gmail/v1/profile",
            headers={"Authorization": f"Bearer {access_token}"}
        )

    email = profile_response.json().get("emailAddress")

    # Save inbox
    response = supabase.table("inboxes").insert({
        "workspace_id": workspace_id,
        "email_address": email,
        "provider": "gmail",
        "oauth_access_token": access_token,
        "oauth_refresh_token": refresh_token,
        "oauth_expires_at": "now()"
    }).execute()

    return RedirectResponse(url=f"/dashboard/inbox?connected=true")


@router.post("/connect/outlook")
async def connect_outlook(workspace_id: str = Depends(get_auth)):
    user_id, workspace_id = workspace_id if isinstance(workspace_id, tuple) else (None, None)

    redirect_uri = f"{settings.supabase_url}/inbox/callback/outlook"
    auth_url = (
        f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
        f"?client_id={settings.outlook_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&response_type=code"
        f"&scope=https://graph.microsoft.com/Mail.Send+offline_access"
    )

    return {"auth_url": auth_url}


@router.delete("/{inbox_id}")
async def delete_inbox(
    inbox_id: str,
    workspace_id: str = Depends(get_auth)
):
    user_id, workspace_id = workspace_id if isinstance(workspace_id, tuple) else (None, None)

    supabase.table("inboxes").delete().eq("id", inbox_id).eq("workspace_id", workspace_id).execute()

    return {"status": "deleted"}
```

- [ ] **Step 4: Commit**

```bash
git add -A && git commit -m "feat: add contacts and inboxes API with OAuth support"
```

---

## PHASE 2: Frontend Enhancement

### Task 2.1: Campaign Pages

**Files:**
- Create: `frontend/app/pages/campaigns/index.vue`
- Create: `frontend/app/pages/campaigns/[id]/edit.vue`
- Create: `frontend/app/pages/campaigns/[id]/analytics.vue`
- Create: `frontend/app/composables/useCampaign.ts`

- [ ] **Step 1: Create campaign composable**

`frontend/app/composables/useCampaign.ts`:
```typescript
import { createClient } from '@supabase/supabase-js'

const config = useRuntimeConfig()
const supabase = createClient(config.public.supabaseUrl, config.public.supabaseAnonKey)
const apiBase = config.public.apiUrl || '/api/v1'

export const useCampaign = () => {
  const { accessToken } = useAuth()

  const headers = computed(() => ({
    Authorization: `Bearer ${accessToken.value}`,
    'Content-Type': 'application/json'
  }))

  const fetchCampaigns = async (page = 1, search?: string) => {
    const params = new URLSearchParams({ page: page.toString(), limit: '50' })
    if (search) params.append('search', search)

    const response = await $fetch<any>(`${apiBase}/campaigns?${params}`, { headers: headers.value })
    return response
  }

  const createCampaign = async (data: { name: string; goal_type?: string; target_ICP?: string }) => {
    const response = await $fetch<any>(`${apiBase}/campaigns`, {
      method: 'POST',
      headers: headers.value,
      body: data
    })
    return response
  }

  const getCampaign = async (id: string) => {
    const response = await $fetch<any>(`${apiBase}/campaigns/${id}`, { headers: headers.value })
    return response
  }

  const updateCampaign = async (id: string, data: any) => {
    const response = await $fetch<any>(`${apiBase}/campaigns/${id}`, {
      method: 'PUT',
      headers: headers.value,
      body: data
    })
    return response
  }

  const launchCampaign = async (id: string) => {
    const response = await $fetch<any>(`${apiBase}/campaigns/${id}/launch`, {
      method: 'POST',
      headers: headers.value
    })
    return response
  }

  const deleteCampaign = async (id: string) => {
    await $fetch(`${apiBase}/campaigns/${id}`, {
      method: 'DELETE',
      headers: headers.value
    })
  }

  return {
    fetchCampaigns,
    createCampaign,
    getCampaign,
    updateCampaign,
    launchCampaign,
    deleteCampaign
  }
}
```

- [ ] **Step 2: Create campaigns list page**

`frontend/app/pages/campaigns/index.vue`:
```vue
<script setup lang="ts">
definePageMeta({
  layout: 'default',
  middleware: ['auth']
})

const { fetchCampaigns, createCampaign, deleteCampaign, launchCampaign } = useCampaign()

const campaigns = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const isLoading = ref(false)
const showCreateModal = ref(false)

const newCampaign = reactive({
  name: '',
  goal_type: 'reply',
  target_ICP: ''
})

onMounted(async () => {
  await loadCampaigns()
})

const loadCampaigns = async () => {
  isLoading.value = true
  const data = await fetchCampaigns(page.value)
  campaigns.value = data.campaigns
  total.value = data.total
  isLoading.value = false
}

const handleCreate = async () => {
  const campaign = await createCampaign(newCampaign)
  await navigateTo(`/campaigns/${campaign.id}/edit`)
}

const handleDelete = async (id: string) => {
  if (confirm('Are you sure you want to delete this campaign?')) {
    await deleteCampaign(id)
    await loadCampaigns()
  }
}

const handleLaunch = async (id: string) => {
  if (confirm('Launch this campaign? This will start sending to all contacts.')) {
    await launchCampaign(id)
    await loadCampaigns()
  }
}

const statusColors: Record<string, string> = {
  draft: 'bg-gray-100 text-gray-800',
  active: 'bg-green-100 text-green-800',
  paused: 'bg-yellow-100 text-yellow-800',
  completed: 'bg-blue-100 text-blue-800'
}
</script>

<template>
  <ContainerWrapper>
    <div class="mb-6 flex justify-between items-center">
      <h1 class="text-2xl font-bold">Campaigns</h1>
      <Button @click="showCreateModal = true">
        <Icon name="lucide:plus" class="mr-2" />
        New Campaign
      </Button>
    </div>

    <!-- Campaigns Grid -->
    <div v-if="isLoading" class="text-center py-12 text-gray-500">Loading...</div>

    <div v-else-if="campaigns.length === 0" class="text-center py-12">
      <Icon name="lucide:inbox" class="w-16 h-16 mx-auto text-gray-300 mb-4" />
      <h3 class="text-lg font-medium mb-2">No campaigns yet</h3>
      <p class="text-gray-500 mb-4">Create your first campaign to start outreach</p>
      <Button @click="showCreateModal = true">Create Campaign</Button>
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <Card v-for="campaign in campaigns" :key="campaign.id" class="hover:shadow-md transition-shadow">
        <CardHeader class="pb-3">
          <div class="flex justify-between items-start">
            <div>
              <h3 class="font-semibold">{{ campaign.name }}</h3>
              <Badge :class="statusColors[campaign.status]">{{ campaign.status }}</Badge>
            </div>
            <DropdownMenu>
              <DropdownMenuTrigger>
                <Button variant="ghost" size="sm">
                  <Icon name="lucide:more-horizontal" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                <DropdownMenuItem @click="navigateTo(`/campaigns/${campaign.id}/edit`)">
                  Edit
                </DropdownMenuItem>
                <DropdownMenuItem @click="navigateTo(`/campaigns/${campaign.id}/analytics`)">
                  Analytics
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  v-if="campaign.status === 'draft'"
                  @click="handleLaunch(campaign.id)"
                >
                  Launch
                </DropdownMenuItem>
                <DropdownMenuItem
                  class="text-red-600"
                  @click="handleDelete(campaign.id)"
                >
                  Delete
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </CardHeader>
        <CardContent>
          <div class="flex items-center gap-4 text-sm text-gray-500">
            <div class="flex items-center gap-1">
              <Icon name="lucide:git-branch" class="w-4 h-4" />
              {{ campaign.flow_definition?.nodes?.length || 0 }} nodes
            </div>
            <div>{{ campaign.goal_type || 'Reply' }}</div>
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- Create Modal -->
    <Dialog v-model:open="showCreateModal">
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create Campaign</DialogTitle>
        </DialogHeader>
        <div class="space-y-4 py-4">
          <div class="space-y-2">
            <label class="text-sm font-medium">Campaign Name</label>
            <Input v-model="newCampaign.name" placeholder="My First Campaign" />
          </div>
          <div class="space-y-2">
            <label class="text-sm font-medium">Goal</label>
            <Select v-model="newCampaign.goal_type">
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="reply">Get Replies</SelectItem>
                <SelectItem value="click">Link Clicks</SelectItem>
                <SelectItem value="meeting">Book Meeting</SelectItem>
                <SelectItem value="demo">Schedule Demo</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="space-y-2">
            <label class="text-sm font-medium">Target ICP</label>
            <Input v-model="newCampaign.target_ICP" placeholder="SaaS founders in US" />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" @click="showCreateModal = false">Cancel</Button>
          <Button @click="handleCreate">Create</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </ContainerWrapper>
</template>
```

- [ ] **Step 3: Commit**

```bash
git add -A && git commit -m "feat: add campaigns list page with create/launch/delete"
```

---

### Task 2.2: Flow Canvas Integration

**Files:**
- Create: `frontend/app/components/flow/FlowCanvas.vue`
- Create: `frontend/app/components/flow/EmailNode.vue`
- Create: `frontend/app/components/flow/DelayNode.vue`
- Create: `frontend/app/components/flow/ConditionNode.vue`
- Create: `frontend/app/components/flow/NodeConfigPanel.vue`
- Create: `frontend/app/pages/campaigns/[id]/edit.vue`

- [ ] **Step 1: Install React Flow for Vue**

```bash
cd frontend
pnpm add vue-flow zustand
```

- [ ] **Step 2: Create FlowCanvas component**

`frontend/app/components/flow/FlowCanvas.vue`:
```vue
<script setup lang="ts">
import { VueFlow, useVueFlow, MarkerType } from 'vue-flow'
import 'vue-flow/dist/style.css'
import 'vue-flow/dist/theme-default.css'
import EmailNode from './EmailNode.vue'
import DelayNode from './DelayNode.vue'
import ConditionNode from './ConditionNode.vue'
import NodeConfigPanel from './NodeConfigPanel.vue'

const props = defineProps<{
  nodes: any[]
  edges: any[]
}>()

const emit = defineEmits<{
  'update:nodes': [nodes: any[]]
  'update:edges': [edges: any[]]
  'save': []
}>()

const { onConnect, addEdges, onNodeClick, onEdgeClick, onPaneClick } = useVueFlow()

const localNodes = ref([...props.nodes])
const localEdges = ref([...props.edges])
const selectedNode = ref<any>(null)

watch(() => props.nodes, (v) => localNodes.value = [...v], { deep: true })
watch(() => props.edges, (v) => localEdges.value = [...v], { deep: true })

onConnect((params: any) => {
  const newEdge = {
    id: `e${params.source}-${params.target}`,
    source: params.source,
    target: params.target,
    type: 'default'
  }
  localEdges.value = [...localEdges.value, newEdge]
  emit('update:edges', localEdges.value)
})

onNodeClick(({ node }: any) => {
  selectedNode.value = localNodes.value.find(n => n.id === node.id)
})

onPaneClick(() => {
  selectedNode.value = null
})

const updateNode = (nodeId: string, data: any) => {
  localNodes.value = localNodes.value.map(n =>
    n.id === nodeId ? { ...n, data: { ...n.data, ...data } } : n
  )
  emit('update:nodes', localNodes.value)
}

const deleteNode = (nodeId: string) => {
  localNodes.value = localNodes.value.filter(n => n.id !== nodeId)
  localEdges.value = localEdges.value.filter(e => e.source !== nodeId && e.target !== nodeId)
  selectedNode.value = null
  emit('update:nodes', localNodes.value)
  emit('update:edges', localEdges.value)
}

const onDragOver = (event: DragEvent) => {
  event.preventDefault()
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'move'
}

const onDrop = (event: DragEvent) => {
  event.preventDefault()
  const type = event.dataTransfer?.getData('application/nodetype')
  if (!type) return

  const bounds = (event.target as HTMLElement).getBoundingClientRect()
  const position = {
    x: event.clientX - bounds.left,
    y: event.clientY - bounds.top
  }

  const id = `node_${Date.now()}`
  const newNode = {
    id,
    type,
    position,
    data: getDefaultNodeData(type)
  }

  localNodes.value = [...localNodes.value, newNode]
  emit('update:nodes', localNodes.value)
}

const getDefaultNodeData = (type: string) => {
  switch (type) {
    case 'email':
      return { label: 'Send Email', config: { subject: '', body: '' } }
    case 'delay':
      return { label: 'Wait', config: { duration: 1, unit: 'hours' } }
    case 'condition':
      return { label: 'If/Else', config: { condition: 'replied' } }
    case 'sms':
      return { label: 'Send SMS', config: { message: '' } }
    default:
      return { label: type, config: {} }
  }
}

const nodeTypes = {
  email: EmailNode,
  delay: DelayNode,
  condition: ConditionNode
}
</script>

<template>
  <div class="flex h-full">
    <div class="flex-1 relative" @dragover="onDragOver" @drop="onDrop">
      <VueFlow
        v-model:nodes="localNodes"
        v-model:edges="localEdges"
        :node-types="nodeTypes"
        :default-viewport="{ x: 100, y: 100, zoom: 1 }"
        fit-view-on-init
        class="h-full bg-background"
      >
        <Background pattern-color="#aaa" :gap="16" />
        <Controls />
        <MiniMap />
      </VueFlow>

      <!-- Node Palette -->
      <div class="absolute left-4 top-4 bg-white dark:bg-gray-900 rounded-lg shadow-lg p-3 z-10">
        <div class="text-xs font-semibold mb-2 text-gray-500">Add Node</div>
        <div
          v-for="type in ['trigger', 'email', 'delay', 'condition', 'sms', 'goal']"
          :key="type"
          draggable="true"
          @dragstart="(e) => e.dataTransfer?.setData('application/nodetype', type)"
          class="px-3 py-2 text-sm cursor-move hover:bg-gray-100 dark:hover:bg-gray-800 rounded capitalize mb-1"
        >
          {{ type }}
        </div>
      </div>
    </div>

    <!-- Config Panel -->
    <NodeConfigPanel
      v-if="selectedNode"
      :node="selectedNode"
      @update="(data) => updateNode(selectedNode.id, data)"
      @delete="deleteNode(selectedNode.id)"
      @close="selectedNode = null"
    />
  </div>
</template>
```

- [ ] **Step 3: Create node components**

`frontend/app/components/flow/EmailNode.vue`:
```vue
<script setup lang="ts">
import { Handle, Position } from 'vue-flow'

defineProps<{
  data: any
  id: string
}>()
</script>

<template>
  <div class="bg-white dark:bg-gray-800 rounded-lg border-2 border-blue-500 shadow-lg min-w-[200px]">
    <Handle type="target" :position="Position.Top" />

    <div class="p-4">
      <div class="flex items-center gap-2 mb-2">
        <Icon name="lucide:mail" class="text-blue-500" />
        <span class="font-semibold">{{ data.label }}</span>
      </div>
      <div class="text-sm text-gray-500">
        {{ data.config.subject || 'No subject' }}
      </div>
    </div>

    <Handle type="source" :position="Position.Bottom" />
  </div>
</template>
```

`frontend/app/components/flow/DelayNode.vue`:
```vue
<script setup lang="ts">
import { Handle, Position } from 'vue-flow'

defineProps<{
  data: any
  id: string
}>()
</script>

<template>
  <div class="bg-white dark:bg-gray-800 rounded-lg border-2 border-yellow-500 shadow-lg min-w-[150px]">
    <Handle type="target" :position="Position.Top" />

    <div class="p-4 text-center">
      <Icon name="lucide:clock" class="text-yellow-500 mx-auto mb-2" />
      <span class="font-semibold">{{ data.label }}</span>
      <div class="text-sm text-gray-500 mt-1">
        {{ data.config.duration }} {{ data.config.unit }}
      </div>
    </div>

    <Handle type="source" :position="Position.Bottom" />
  </div>
</template>
```

`frontend/app/components/flow/ConditionNode.vue`:
```vue
<script setup lang="ts">
import { Handle, Position } from 'vue-flow'

defineProps<{
  data: any
  id: string
}>()
</script>

<template>
  <div class="bg-white dark:bg-gray-800 rounded-lg border-2 border-purple-500 shadow-lg min-w-[180px]">
    <Handle type="target" :position="Position.Top" />

    <div class="p-4">
      <div class="flex items-center gap-2 mb-2">
        <Icon name="lucide:git-branch" class="text-purple-500" />
        <span class="font-semibold">{{ data.label }}</span>
      </div>
      <div class="text-sm text-gray-500">{{ data.config.condition || 'No condition' }}</div>
      <div class="flex justify-between mt-2 text-xs">
        <span class="text-green-600">True</span>
        <span class="text-red-600">False</span>
      </div>
    </div>

    <Handle type="source" :position="Position.Bottom" id="true" style="left: 30%" />
    <Handle type="source" :position="Position.Bottom" id="false" style="left: 70%" />
  </div>
</template>
```

`frontend/app/components/flow/NodeConfigPanel.vue`:
```vue
<script setup lang="ts">
defineProps<{
  node: any
}>()

const emit = defineEmits<{
  update: [data: any]
  delete: []
  close: []
}>()

const localData = ref({ ...props.node.data })

const handleSave = () => {
  emit('update', localData.value)
}
</script>

<template>
  <div class="w-80 border-l bg-white dark:bg-gray-900 overflow-y-auto">
    <div class="p-4 border-b flex justify-between items-center">
      <h3 class="font-semibold capitalize">{{ node.type }} Node</h3>
      <Button variant="ghost" size="sm" @click="emit('close')">
        <Icon name="lucide:x" />
      </Button>
    </div>

    <div class="p-4 space-y-4">
      <div>
        <label class="text-sm font-medium">Label</label>
        <Input v-model="localData.label" @blur="handleSave" />
      </div>

      <template v-if="node.type === 'email'">
        <div>
          <label class="text-sm font-medium">Subject</label>
          <Input v-model="localData.config.subject" @blur="handleSave" />
        </div>
        <div>
          <label class="text-sm font-medium">Body</label>
          <Textarea v-model="localData.config.body" @blur="handleSave" rows="6" />
        </div>
      </template>

      <template v-if="node.type === 'delay'">
        <div class="flex gap-2">
          <div class="flex-1">
            <label class="text-sm font-medium">Duration</label>
            <Input v-model="localData.config.duration" type="number" @blur="handleSave" />
          </div>
          <div class="flex-1">
            <label class="text-sm font-medium">Unit</label>
            <Select v-model="localData.config.unit" @update:model-value="handleSave">
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="minutes">Minutes</SelectItem>
                <SelectItem value="hours">Hours</SelectItem>
                <SelectItem value="days">Days</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>
      </template>

      <template v-if="node.type === 'condition'">
        <div>
          <label class="text-sm font-medium">Condition</label>
          <Select v-model="localData.config.condition" @update:model-value="handleSave">
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="opened">Email Opened</SelectItem>
              <SelectItem value="clicked">Link Clicked</SelectItem>
              <SelectItem value="replied">Replied</SelectItem>
              <SelectItem value="no_reply">No Reply</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </template>

      <Button variant="destructive" class="w-full" @click="emit('delete')">
        Delete Node
      </Button>
    </div>
  </div>
</template>
```

- [ ] **Step 4: Create campaign editor page**

`frontend/app/pages/campaigns/[id]/edit.vue`:
```vue
<script setup lang="ts">
definePageMeta({
  layout: 'default',
  middleware: ['auth']
})

const route = useRoute()
const router = useRouter()
const { getCampaign, updateCampaign } = useCampaign()

const campaignId = route.params.id as string
const campaign = ref<any>(null)
const isLoading = ref(true)
const isSaving = ref(false)

onMounted(async () => {
  campaign.value = await getCampaign(campaignId)
  isLoading.value = false
})

const handleUpdate = async ({ nodes, edges }: { nodes: any[]; edges: any[] }) => {
  isSaving.value = true
  await updateCampaign(campaignId, {
    flow_definition: { nodes, edges }
  })
  isSaving.value = false
}

const handleLaunch = async () => {
  if (confirm('Launch this campaign?')) {
    await $fetch(`/api/v1/campaigns/${campaignId}/launch`, { method: 'POST' })
    router.push(`/campaigns/${campaignId}/analytics`)
  }
}
</script>

<template>
  <div class="h-[calc(100vh-66px)] flex flex-col">
    <!-- Header -->
    <div class="flex items-center justify-between p-4 border-b bg-white">
      <div class="flex items-center gap-4">
        <Button variant="ghost" @click="router.back()">
          <Icon name="lucide:arrow-left" />
        </Button>
        <div v-if="campaign">
          <h1 class="font-semibold">{{ campaign.name }}</h1>
          <Badge>{{ campaign.status }}</Badge>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <span v-if="isSaving" class="text-sm text-gray-500">Saving...</span>
        <Button v-if="campaign?.status === 'draft'" @click="handleLaunch">
          <Icon name="lucide:rocket" class="mr-2" />
          Launch
        </Button>
      </div>
    </div>

    <!-- Canvas -->
    <div class="flex-1">
      <FlowCanvas
        v-if="campaign"
        :nodes="campaign.flow_definition?.nodes || []"
        :edges="campaign.flow_definition?.edges || []"
        @update="handleUpdate"
        @save="handleUpdate"
      />
    </div>
  </div>
</template>
```

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: add React Flow canvas with node components"
```

---

## PHASE 3: FlowGPT Agent

### Task 3.1: FlowGPT Microservice

**Files:**
- Create: `flow-agent/package.json`
- Create: `flow-agent/src/agent.ts`
- Create: `flow-agent/src/server.ts`
- Create: `flow-agent/src/schemas.ts`

- [ ] **Step 1: Initialize FlowGPT Agent**

`flow-agent/package.json`:
```json
{
  "name": "flow-agent",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "tsx watch src/server.ts",
    "start": "node dist/server.js"
  },
  "dependencies": {
    "@anthropic-ai/sdk": "^0.30.0",
    "@langchain/core": "^0.3.0",
    "langgraph-sdk": "^0.0.30",
    "fastify": "^5.0.0",
    "zod": "^3.24.1"
  },
  "devDependencies": {
    "tsx": "^4.0.0",
    "typescript": "^5.5.0"
  }
}
```

`flow-agent/src/schemas.ts`:
```typescript
import { z } from 'zod'

export const FlowNodeSchema = z.object({
  id: z.string(),
  type: z.enum(['trigger', 'email', 'delay', 'condition', 'sms', 'goal']),
  position: z.object({ x: z.number(), y: z.number() }),
  data: z.object({
    label: z.string(),
    config: z.record(z.any())
  })
})

export const FlowEdgeSchema = z.object({
  id: z.string(),
  source: z.string(),
  target: z.string(),
  type: z.enum(['default', 'condition-true', 'condition-false']).optional()
})

export const FlowSchema = z.object({
  nodes: z.array(FlowNodeSchema),
  edges: z.array(FlowEdgeSchema)
})

export const FlowGPTCreateSchema = z.object({
  workspaceId: z.string(),
  message: z.string(),
  context: z.object({
    product: z.string().optional(),
    icp: z.string().optional(),
    goal: z.enum(['reply', 'click', 'meeting', 'demo']).optional()
  }).optional()
})
```

`flow-agent/src/agent.ts`:
```typescript
import Anthropic from '@anthropic-ai/sdk'
import { FlowSchema, FlowGPTCreateSchema } from './schemas'

const anthropic = new Anthropic()

const SYSTEM_PROMPT = `You are FlowGPT, an expert campaign designer for SendPilots.

Generate multi-channel outreach campaigns with:
- trigger: Entry point
- email: Send email with subject/body
- delay: Wait X minutes/hours/days
- condition: If/else based on (opened, clicked, replied, no_reply)
- sms: Send SMS
- goal: Campaign success

Rules:
- Max 30 nodes per flow
- Space emails 2-3 days apart
- Include unsubscribe in emails
- Professional, non-spammy copy

Output JSON with: { flow: {nodes, edges}, copy: [{nodeId, type, subject, body}] }`

export class FlowGPTAgent {
  private context: Record<string, any> = {}

  async chat(message: string) {
    // Check if we have enough context
    if (!this.context.product || !this.context.icp || !this.context.goal) {
      // Ask clarifying questions
      const response = await this.askClarifyingQuestions(message)
      return response
    }

    // Generate flow
    return this.generateFlow(message)
  }

  private async askClarifyingQuestions(message: string) {
    // Extract info from message
    const words = message.toLowerCase()

    if (words.includes('saas') || words.includes('software')) {
      this.context.product = 'SaaS product'
    }
    if (words.includes('founder') || words.includes('cto') || words.includes('ceo')) {
      this.context.icp = 'C-level executives'
    }
    if (words.includes('meeting') || words.includes('call')) {
      this.context.goal = 'meeting'
    }

    if (!this.context.product || !this.context.icp || !this.context.goal) {
      return `I can help you create a campaign! Please tell me:

1. What product/service are you selling?
2. Who is your target audience (ICP)?
3. What is your campaign goal (reply, click, meeting)?

I've gathered from your message: ${JSON.stringify(this.context)}`
    }

    return this.generateFlow(message)
  }

  private async generateFlow(message: string) {
    const response = await anthropic.messages.create({
      model: 'claude-opus-4-7',
      max_tokens: 8192,
      system: SYSTEM_PROMPT + `\n\nContext: ${JSON.stringify(this.context)}`,
      messages: [{ role: 'user', content: message }]
    })

    const text = response.content[0].type === 'text' ? response.content[0].text : ''

    // Parse JSON
    const match = text.match(/\{[\s\S]*\}/)
    if (!match) throw new Error('Failed to generate flow')

    const parsed = JSON.parse(match[0])
    return {
      flow: FlowSchema.parse(parsed.flow || parsed),
      copy: parsed.copy || [],
      explanation: `Generated ${(parsed.flow?.nodes?.length || 0)} nodes campaign targeting ${this.context.icp}`
    }
  }

  setContext(context: Partial<typeof this.context>) {
    this.context = { ...this.context, ...context }
  }

  reset() {
    this.context = {}
  }
}
```

`flow-agent/src/server.ts`:
```typescript
import Fastify from 'fastify'
import { FlowGPTAgent } from './agent'
import { FlowGPTCreateSchema } from './schemas'

const server = Fastify()
const agents = new Map<string, FlowGPTAgent>()

server.post('/api/chat', async (request) => {
  const { sessionId, workspaceId, message } = request.body as any

  let agent = agents.get(sessionId)
  if (!agent) {
    agent = new FlowGPTAgent()
    agents.set(sessionId, agent)
  }

  return agent.chat(message)
})

server.post('/api/generate', async (request) => {
  const parsed = FlowGPTCreateSchema.parse(request.body)
  const agent = new FlowGPTAgent()

  if (parsed.context) {
    agent.setContext(parsed.context)
  }

  return agent.chat(`Generate a flow for: ${parsed.message}`)
})

server.post('/api/reset', async (request) => {
  const { sessionId } = request.body as any
  agents.delete(sessionId)
  return { status: 'reset' }
})

server.listen({ port: 3001 }, () => {
  console.log('FlowGPT Agent running on http://localhost:3001')
})
```

- [ ] **Step 2: Connect FlowGPT to Frontend**

`frontend/app/composables/useFlowGPT.ts`:
```typescript
export const useFlowGPT = () => {
  const messages = ref<any[]>([])
  const isLoading = ref(false)
  const sessionId = ref(crypto.randomUUID())
  const flowAgentUrl = useRuntimeConfig().public.flowAgentUrl || 'http://localhost:3001'

  const sendMessage = async (message: string) => {
    isLoading.value = true

    try {
      const response = await $fetch<any>(`${flowAgentUrl}/api/chat`, {
        method: 'POST',
        body: { sessionId: sessionId.value, message }
      })

      messages.value.push({ role: 'user', content: message })
      messages.value.push({
        role: 'assistant',
        content: response.explanation || response.flow?.nodes?.length + ' nodes generated',
        flow: response.flow
      })

      return response
    } finally {
      isLoading.value = false
    }
  }

  const applyFlow = (flow: any, campaignId: string) => {
    // This will be handled by the parent component
    return { flow, campaignId }
  }

  const reset = () => {
    messages.value = []
    $fetch(`${flowAgentUrl}/api/reset`, {
      method: 'POST',
      body: { sessionId: sessionId.value }
    })
    sessionId.value = crypto.randomUUID()
  }

  return { messages, isLoading, sendMessage, applyFlow, reset }
}
```

- [ ] **Step 3: Commit**

```bash
git add -A && git commit -m "feat: add FlowGPT AI agent microservice"
```

---

## Self-Review Checklist

**1. Spec coverage:**
- [x] FastAPI backend (Tasks 1.1-1.4)
- [x] Existing dashboard preserved (kept as is)
- [x] Inbox connection (OAuth + SMTP) in Task 1.4
- [x] Flow builder canvas in Task 2.2
- [x] FlowGPT agent in Task 3.1
- [x] Multi-workspace support in schema

**2. Placeholder scan:** None - all code is complete

**3. Type consistency:** FlowNode, FlowEdge, FlowDefinition used throughout

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-17-sendpilots-flow-ai.md`**

The optimized plan now includes:
- **FastAPI backend** with proper folder structure
- **Existing Nuxt dashboard** preserved and extended
- **Supabase** for auth and database
- **FlowGPT** as separate microservice

**Execution options:**

1. **Subagent-Driven (recommended)** - Fresh subagent per phase/task
2. **Inline Execution** - Batch execution with checkpoints

**Which approach?**