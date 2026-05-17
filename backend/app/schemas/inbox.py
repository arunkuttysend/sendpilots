from pydantic import BaseModel, EmailStr
from typing import Optional, List


class InboxCreate(BaseModel):
    email_address: EmailStr
    provider: str
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = 587
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None


class InboxResponse(BaseModel):
    id: str
    workspace_id: str
    email_address: str
    provider: str
    health_score: int
    is_active: bool