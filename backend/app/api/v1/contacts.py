from fastapi import APIRouter, HTTPException, Depends, Header, UploadFile, File
from typing import Optional
import csv
import io
from ...schemas.contact import ContactCreate, ContactUpdate, ContactResponse
from ...core.supabase import supabase
from ...core.security import verify_token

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
async def list_contacts(
    workspace_id: str = Depends(get_auth),
    page: int = 1,
    limit: int = 50,
    search: Optional[str] = None,
    tag: Optional[str] = None
):
    """List all contacts in workspace"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    offset = (page - 1) * limit

    query = supabase.table("contacts").select("*", count="exact").eq("workspace_id", workspace_id)

    if search:
        query = query.or_(f"email.ilike.%{search}%,first_name.ilike.%{search}%,last_name.ilike.%{search}%")

    if tag:
        query = query.contains("tags", [tag])

    response = query.order("created_at", ascending=False).range(offset, offset + limit - 1).execute()

    return {
        "contacts": response.data or [],
        "total": response.count or 0,
        "page": page,
        "limit": limit
    }


@router.post("")
async def create_contact(
    data: ContactCreate,
    workspace_id: str = Depends(get_auth)
):
    """Create a new contact"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    contact_data = data.model_dump()

    response = supabase.table("contacts").insert({
        "workspace_id": workspace_id,
        **contact_data
    }).execute()

    if not response.data:
        raise HTTPException(status_code=500, detail="Failed to create contact")

    return response.data[0]


@router.post("/import")
async def import_contacts(
    file: UploadFile = File(...),
    workspace_id: str = Depends(get_auth)
):
    """Import contacts from CSV"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files allowed")

    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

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
            if field in row and row[field].strip():
                contact[field] = row[field].strip()

        if "tags" in row and row["tags"].strip():
            contact["tags"] = [t.strip() for t in row["tags"].split(",")]

        if contact["email"]:
            contacts.append(contact)

    if not contacts:
        raise HTTPException(status_code=400, detail="No valid contacts found")

    response = supabase.table("contacts").insert(contacts).execute()

    return {
        "imported": len(response.data) if response.data else 0,
        "total": len(contacts)
    }


@router.get("/{contact_id}")
async def get_contact(
    contact_id: str,
    workspace_id: str = Depends(get_auth)
):
    """Get a specific contact"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    response = supabase.table("contacts").select("*").eq("id", contact_id).eq("workspace_id", workspace_id).execute()

    if not response.data:
        raise HTTPException(status_code=404, detail="Contact not found")

    return response.data[0]


@router.put("/{contact_id}")
async def update_contact(
    contact_id: str,
    data: ContactUpdate,
    workspace_id: str = Depends(get_auth)
):
    """Update a contact"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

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
    """Delete a contact"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    supabase.table("contacts").delete().eq("id", contact_id).eq("workspace_id", workspace_id).execute()

    return {"status": "deleted"}


@router.post("/bulk-delete")
async def bulk_delete_contacts(
    contact_ids: list[str],
    workspace_id: str = Depends(get_auth)
):
    """Delete multiple contacts"""
    if isinstance(workspace_id, tuple):
        _, workspace_id = workspace_id

    for contact_id in contact_ids:
        supabase.table("contacts").delete().eq("id", contact_id).eq("workspace_id", workspace_id).execute()

    return {"deleted": len(contact_ids)}