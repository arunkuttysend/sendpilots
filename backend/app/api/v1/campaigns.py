from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from ...schemas.campaign import CampaignCreate, CampaignUpdate, CampaignResponse, FlowDefinition
from ...core.supabase import supabase
from ...core.security import verify_token
import uuid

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

    if not workspace_id:
        raise HTTPException(status_code=400, detail="No workspace found")

    return user_id, workspace_id


@router.get("")
async def list_campaigns(
    workspace_id: str = Depends(get_auth),
    page: int = 1,
    limit: int = 50,
    search: Optional[str] = None
):
    """List all campaigns in workspace"""
    _, workspace_id = workspace_id if isinstance(workspace_id, tuple) else (None, workspace_id)
    offset = (page - 1) * limit

    query = supabase.table("campaigns").select("*", count="exact").eq("workspace_id", workspace_id)

    if search:
        query = query.ilike("name", f"%{search}%")

    response = query.order("created_at", ascending=False).range(offset, offset + limit - 1).execute()

    return {
        "campaigns": response.data or [],
        "total": response.count or 0,
        "page": page,
        "limit": limit
    }


@router.post("", response_model=CampaignResponse)
async def create_campaign(
    data: CampaignCreate,
    user_id: str = Depends(get_auth)
):
    """Create a new campaign"""
    if isinstance(user_id, tuple):
        user_id, workspace_id = user_id
    else:
        workspace_id = None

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


@router.get("/{campaign_id}")
async def get_campaign(
    campaign_id: str,
    workspace_id: str = Depends(get_auth)
):
    """Get a specific campaign"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    response = supabase.table("campaigns").select("*").eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return response.data[0]


@router.put("/{campaign_id}")
async def update_campaign(
    campaign_id: str,
    data: CampaignUpdate,
    workspace_id: str = Depends(get_auth)
):
    """Update a campaign"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    update_data = {}
    if data.name is not None:
        update_data["name"] = data.name
    if data.status is not None:
        update_data["status"] = data.status
    if data.flow_definition is not None:
        update_data["flow_definition"] = data.flow_definition.model_dump()

    if update_data:
        update_data["updated_at"] = "now()"

    response = supabase.table("campaigns").update(update_data).eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return response.data[0]


@router.post("/{campaign_id}/launch")
async def launch_campaign(
    campaign_id: str,
    workspace_id: str = Depends(get_auth)
):
    """Launch a campaign"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    response = supabase.table("campaigns").update({
        "status": "active",
        "launched_at": "now()"
    }).eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return {"status": "launched", "campaign_id": campaign_id}


@router.post("/{campaign_id}/pause")
async def pause_campaign(
    campaign_id: str,
    workspace_id: str = Depends(get_auth)
):
    """Pause a running campaign"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    response = supabase.table("campaigns").update({
        "status": "paused"
    }).eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Campaign not found")

    return {"status": "paused", "campaign_id": campaign_id}


@router.delete("/{campaign_id}")
async def delete_campaign(
    campaign_id: str,
    workspace_id: str = Depends(get_auth)
):
    """Delete a campaign"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    supabase.table("campaigns").delete().eq("id", campaign_id).eq("workspace_id", workspace_id).execute()

    return {"status": "deleted"}