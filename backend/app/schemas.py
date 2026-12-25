from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

class RegisterIn(BaseModel):
    email: str; password: str = Field(min_length=8); name: str = ""
    @field_validator("email")
    @classmethod
    def email_ok(cls, v):
        if "@" not in v or "." not in v.split("@")[-1]: raise ValueError("invalid email")
        return v.lower().strip()

class LoginIn(BaseModel):
    email: str; password: str

class AgentIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    organization: str = ""; description: str = ""
    capabilities: List[str] = []; protocols: List[str] = ["rest"]
    providers: List[str] = []; endpoint_url: str = ""
    visibility: str = "public"; auth_type: str = "api_key"; language: str = "en"
    @field_validator("visibility")
    @classmethod
    def vis(cls, v):
        if v not in ("public", "private"): raise ValueError("visibility must be public or private")
        return v
    @field_validator("protocols")
    @classmethod
    def protos(cls, v):
        allowed = {"a2a", "mcp", "rest", "websocket"}
        bad = [p for p in v if p.lower() not in allowed]
        if bad: raise ValueError(f"unsupported protocols: {bad}")
        return [p.lower() for p in v]

class TaskIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    prompt: str = Field(min_length=3)
    required_capabilities: List[str] = []
    mode: str = "parallel"
    @field_validator("mode")
    @classmethod
    def mode_ok(cls, v):
        if v not in ("parallel", "sequential"): raise ValueError("mode must be parallel or sequential")
        return v

class ApiKeyIn(BaseModel):
    name: str = "default"

class WaitlistIn(BaseModel):
    email: str
    @field_validator("email")
    @classmethod
    def email_ok(cls, v):
        if "@" not in v: raise ValueError("invalid email")
        return v.lower().strip()

def agent_out(a):
    return {"id": a.id, "name": a.name, "organization": a.organization, "description": a.description,
            "capabilities": a.capabilities or [], "protocols": a.protocols or [], "providers": a.providers or [],
            "endpoint_url": a.endpoint_url, "visibility": a.visibility, "auth_type": a.auth_type,
            "verified": a.verified, "is_demo": a.is_demo, "available": a.available, "language": a.language,
            "reputation": a.reputation, "tasks_completed": a.tasks_completed, "tasks_failed": a.tasks_failed,
            "owner_id": a.owner_id, "created_at": a.created_at.isoformat() if a.created_at else None}

def user_out(u):
    return {"id": u.id, "email": u.email, "name": u.name, "plan": u.plan, "is_admin": u.is_admin}
