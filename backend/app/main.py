from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.v1 import auth, campaigns, contacts, inboxes

app = FastAPI(
    title="SendPilots API",
    description="AI-Native Multi-Channel Outreach Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["campaigns"])
app.include_router(contacts.router, prefix="/api/v1/contacts", tags=["contacts"])
app.include_router(inboxes.router, prefix="/api/v1/inboxes", tags=["inboxes"])


@app.get("/")
async def root():
    return {"status": "ok", "service": "sendpilots-api"}


@app.get("/health")
async def health():
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/ready")
async def ready():
    return {"status": "ready"}