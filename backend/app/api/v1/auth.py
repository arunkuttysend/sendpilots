from fastapi import APIRouter, HTTPException, Header
from typing import Optional
from ...schemas.auth import SignupRequest, LoginRequest, TokenResponse, UserResponse, RefreshTokenRequest
from ...core.security import create_access_token, create_refresh_token, verify_token
from ...core.supabase import supabase

router = APIRouter()


@router.post("/signup", response_model=TokenResponse)
async def signup(data: SignupRequest):
    """Register a new user and create workspace"""
    # Check if user exists
    existing = supabase.table("users").select("id").eq("email", data.email).execute()
    if existing.data:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user in Supabase Auth
    try:
        auth_response = supabase.auth.admin.create_user({
            "email": data.email,
            "password": data.password,
            "email_confirm": True,
            "user_metadata": {"full_name": data.full_name}
        })
        user_id = auth_response.user.id
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to create user: {str(e)}")

    # Create workspace
    workspace_slug = (data.workspace_name or data.email.split("@")[0]).lower().replace(" ", "-")
    try:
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
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to create workspace: {str(e)}")

    # Generate tokens
    access_token = create_access_token({"sub": user_id, "workspace_id": workspace_id})
    refresh_token = create_refresh_token({"sub": user_id, "workspace_id": workspace_id})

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
    """Sign in with email and password"""
    try:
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
        refresh_token = create_refresh_token({"sub": user_id, "workspace_id": workspace_id})

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user={
                "id": user_id,
                "email": auth_response.user.email,
                "full_name": auth_response.user.user_metadata.get("full_name")
            }
        )
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Login failed: {str(e)}")


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshTokenRequest):
    """Refresh access token"""
    payload = verify_token(data.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user_id = payload.get("sub")
    workspace_id = payload.get("workspace_id")

    access_token = create_access_token({"sub": user_id, "workspace_id": workspace_id})
    new_refresh = create_refresh_token({"sub": user_id, "workspace_id": workspace_id})

    # Get user info
    try:
        user = supabase.auth.admin.get_user_by_id(user_id)
        user_data = {
            "id": user_id,
            "email": user.email,
            "full_name": user.user_metadata.get("full_name") if hasattr(user, 'user_metadata') else None
        }
    except:
        user_data = {"id": user_id, "email": "unknown"}

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        user=user_data
    )


@router.get("/me", response_model=UserResponse)
async def get_me(authorization: str = Header(...)):
    """Get current user info"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = authorization.replace("Bearer ", "")
    payload = verify_token(token)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")

    try:
        user = supabase.auth.admin.get_user_by_id(user_id)
        return UserResponse(
            id=user_id,
            email=user.email,
            full_name=user.user_metadata.get("full_name") if hasattr(user, 'user_metadata') else None,
            avatar_url=user.user_metadata.get("avatar_url") if hasattr(user, 'user_metadata') else None
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"User not found: {str(e)}")


@router.post("/logout")
async def logout():
    """Logout user"""
    return {"success": True}