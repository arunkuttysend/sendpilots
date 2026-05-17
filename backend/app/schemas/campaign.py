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
    created_at: datetime