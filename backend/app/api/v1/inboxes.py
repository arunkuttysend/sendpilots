from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from fastapi.responses import RedirectResponse
from ...schemas.inbox import InboxCreate, InboxResponse
from ...core.supabase import supabase
from ...core.security import verify_token
from ...core.config import settings
import httpx

router = APIRouter()


def get_auth(authorization: str = Header(...)):
    """Extract user_id and workspace_id from token"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization")

    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id: str = payload.get("sub")
    workspace_id: str = payload.get("workspace_id")

    return user_id, workspace_id


@router.get("")
async def list_inboxes(
    workspace_id: str = Depends(get_auth)
):
    """List all inboxes in workspace"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    response = supabase.table("inboxes").select("*").eq("workspace_id", workspace_id).execute()

    # Don't return sensitive tokens
    inboxes = []
    for inbox in (response.data or []):
        safe_inbox = {
            "id": inbox.get("id"),
            "workspace_id": inbox.get("workspace_id"),
            "email_address": inbox.get("email_address"),
            "provider": inbox.get("provider"),
            "health_score": inbox.get("health_score", 100),
            "bounce_rate": inbox.get("bounce_rate", 0),
            "spam_rate": inbox.get("spam_rate", 0),
            "warmup_score": inbox.get("warmup_score", 0),
            "days_active": inbox.get("days_active", 0),
            "is_active": inbox.get("is_active", True),
            "rotation_weight": inbox.get("rotation_weight", 100),
            "tags": inbox.get("tags", []),
            "created_at": inbox.get("created_at"),
            "updated_at": inbox.get("updated_at"),
        }
        inboxes.append(safe_inbox)

    return {"inboxes": inboxes}


@router.post("")
async def create_inbox(
    data: InboxCreate,
    workspace_id: str = Depends(get_auth)
):
    """Create a new inbox (SMTP)"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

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

    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to create inbox")

    return {"inbox": response.data[0]}


@router.post("/connect/google")
async def connect_google(
    workspace_id: str = Depends(get_auth)
):
    """Get Google OAuth URL"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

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
async def google_callback(code: str, state: Optional[str] = None):
    """Handle Google OAuth callback"""
    if not code:
        raise HTTPException(status_code=400, detail="Missing code")

    # Exchange code for tokens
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

    if token_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to exchange code for tokens")

    tokens = token_response.json()
    access_token = tokens.get("access_token")
    refresh_token = tokens.get("refresh_token")

    # Get email address
    async with httpx.AsyncClient() as client:
        profile_response = await client.get(
            "https://gmail.googleapis.com/gmail/v1/profile",
            headers={"Authorization": f"Bearer {access_token}"}
        )

    email = profile_response.json().get("emailAddress")

    # workspace_id from state or use default
    workspace_id = state or "default"

    # Save inbox
    response = supabase.table("inboxes").insert({
        "workspace_id": workspace_id,
        "email_address": email,
        "provider": "gmail",
        "oauth_access_token": access_token,
        "oauth_refresh_token": refresh_token,
        "is_active": True,
        "health_score": 100
    }).execute()

    return RedirectResponse(url=f"/dashboard/inbox?connected=true")


@router.post("/connect/outlook")
async def connect_outlook(
    workspace_id: str = Depends(get_auth)
):
    """Get Microsoft OAuth URL"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    redirect_uri = f"{settings.supabase_url}/inbox/callback/outlook"
    auth_url = (
        f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
        f"?client_id={settings.outlook_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&response_type=code"
        f"&scope=https://graph.microsoft.com/Mail.Send+offline_access"
    )

    return {"auth_url": auth_url}


@router.put("/{inbox_id}")
async def update_inbox(
    inbox_id: str,
    is_active: Optional[bool] = None,
    rotation_weight: Optional[int] = None,
    tags: Optional[list] = None,
    workspace_id: str = Depends(get_auth)
):
    """Update inbox settings"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    update_data = {}
    if is_active is not None:
        update_data["is_active"] = is_active
    if rotation_weight is not None:
        update_data["rotation_weight"] = rotation_weight
    if tags is not None:
        update_data["tags"] = tags

    response = supabase.table("inboxes").update(update_data).eq("id", inbox_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Inbox not found")

    return response.data[0]


@router.delete("/{inbox_id}")
async def delete_inbox(
    inbox_id: str,
    workspace_id: str = Depends(get_auth)
):
    """Delete an inbox"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    supabase.table("inboxes").delete().eq("id", inbox_id).eq("workspace_id", workspace_id).execute()

    return {"status": "deleted"}


@router.post("/{inbox_id}/test")
async def test_inbox(
    inbox_id: str,
    workspace_id: str = Depends(get_auth)
):
    """Test inbox connection"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    response = supabase.table("inboxes").select("*").eq("id", inbox_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Inbox not found")

    # TODO: Implement actual email test
    return {"status": "ok", "message": "Inbox test not yet implemented"}