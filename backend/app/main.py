import os, time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from .config import PLANS, billing_status, FRONTEND_DIST
from .models import Base, engine, get_db, User, Agent, ApiKey, Task, TaskEvent, Waitlist, AuditLog, audit
from .schemas import RegisterIn, LoginIn, AgentIn, TaskIn, ApiKeyIn, WaitlistIn, agent_out, user_out
from .security import hash_password, verify_password, create_jwt, decode_jwt, new_api_key, hash_api_key, validate_external_url
from .engine import run_collaboration, visible_agents
from .adapters import run_agent

app = FastAPI(title="NEXUS — Where AI Agents Connect, Collaborate and Evolve", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# --- simple in-memory rate limiting (per IP, sliding minute) ---
_hits = defaultdict(deque)
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        ip = request.client.host if request.client else "unknown"
        now_s = time.time(); q = _hits[ip]
        while q and q[0] < now_s - 60: q.popleft()
        if len(q) >= 300:
            return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)
        q.append(now_s)
    return await call_next(request)

DEMO_AGENTS = [
    dict(name="Atlas Researcher", organization="NEXUS Demo", is_demo=True, verified=True,
         description="Structured research & analysis agent. Decomposes tasks, identifies key concepts and constraints, and produces a reasoned plan. Demo logic until a provider key is configured.",
         capabilities=["research", "analysis", "planning"], protocols=["a2a", "mcp", "rest"],
         providers=["nexus-demo"], visibility="public", auth_type="api_key"),
    dict(name="Verity Critic", organization="NEXUS Demo", is_demo=True, verified=True,
         description="Independent verification agent. Audits other agents' results for completeness, unsupported claims and missing risks; can challenge and disagree. Demo logic until a provider key is configured.",
         capabilities=["verification", "critique"], protocols=["a2a", "mcp", "rest"],
         providers=["nexus-demo-verifier"], visibility="public", auth_type="api_key"),
]

def seed(db: Session):
    for spec in DEMO_AGENTS:
        if not db.query(Agent).filter(Agent.name == spec["name"]).first():
            db.add(Agent(**spec))
    db.commit()

@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    db = next(get_db()); seed(db)

# ---------------- auth helpers ----------------
def current_user(db: Session = Depends(get_db),
                 authorization: str = Header(default=""),
                 x_api_key: str = Header(default="")):
    if x_api_key:
        key = db.query(ApiKey).filter(ApiKey.key_hash == hash_api_key(x_api_key), ApiKey.revoked == False).first()  # noqa: E712
        if key: return db.query(User).get(key.user_id)
        raise HTTPException(401, "invalid API key")
    if authorization.startswith("Bearer "):
        uid = decode_jwt(authorization[7:])
        if uid:
            user = db.query(User).get(uid)
            if user: return user
    raise HTTPException(401, "authentication required")

def optional_user(db: Session = Depends(get_db), authorization: str = Header(default="")):
    if authorization.startswith("Bearer "):
        uid = decode_jwt(authorization[7:])
        if uid: return db.query(User).get(uid)
    return None

def usage(db, user):
    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    agents = db.query(Agent).filter(Agent.owner_id == user.id).count()
    tasks = db.query(Task).filter(Task.user_id == user.id, Task.created_at >= month_start).count()
    plan = PLANS.get(user.plan, PLANS["free"])
    return {"plan": user.plan, "agents_used": agents, "agents_limit": plan["max_agents"],
            "tasks_used_month": tasks, "tasks_limit_month": plan["max_tasks_month"]}

# ---------------- public / health / stats ----------------
@app.get("/health")
def health(db: Session = Depends(get_db)):
    return {"status": "ok", "service": "nexus", "agents": db.query(Agent).count(),
            "demo_mode": not any(os.getenv(k) for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OLLAMA_BASE_URL"))}

@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    return {"agents": db.query(Agent).count(),
            "available_agents": db.query(Agent).filter(Agent.available == True).count(),  # noqa: E712
            "tasks_completed": db.query(Task).filter(Task.status == "completed").count(),
            "tasks_total": db.query(Task).count(), "users": db.query(User).count()}

@app.post("/api/waitlist")
def waitlist(body: WaitlistIn, db: Session = Depends(get_db)):
    if db.query(Waitlist).filter(Waitlist.email == body.email).first():
        return {"ok": True, "message": "already on the waitlist"}
    db.add(Waitlist(email=body.email)); db.commit()
    return {"ok": True, "message": "added to waitlist"}

@app.get("/api/plans")
def plans():
    return {"plans": PLANS, "billing": billing_status()}

# ---------------- auth ----------------
@app.post("/api/auth/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(409, "email already registered")
    first = db.query(User).count() == 0
    user = User(email=body.email, name=body.name, password_hash=hash_password(body.password), is_admin=first)
    db.add(user); db.commit(); audit(db, user.id, "register", body.email); db.commit()
    return {"token": create_jwt(user.id), "user": user_out(user)}

@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower().strip()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "invalid email or password")
    audit(db, user.id, "login"); db.commit()
    return {"token": create_jwt(user.id), "user": user_out(user)}

@app.get("/api/me")
def me(user=Depends(current_user), db: Session = Depends(get_db)):
    return {"user": user_out(user), "usage": usage(db, user)}

# ---------------- agents / discovery ----------------
@app.get("/api/agents")
def list_agents(db: Session = Depends(get_db), user=Depends(optional_user),
                q: str = "", capability: str = "", protocol: str = "", provider: str = "",
                verified: bool = False, mine: bool = False):
    agents = visible_agents(db, user)
    if mine:
        if not user: raise HTTPException(401, "authentication required")
        agents = [a for a in db.query(Agent).all() if a.owner_id == user.id]
    def match(a):
        if q and q.lower() not in (a.name + " " + a.description + " " + a.organization).lower(): return False
        if capability and capability.lower() not in [c.lower() for c in (a.capabilities or [])]: return False
        if protocol and protocol.lower() not in [p.lower() for p in (a.protocols or [])]: return False
        if provider and provider.lower() not in [p.lower() for p in (a.providers or [])]: return False
        if verified and not a.verified: return False
        return True
    return {"agents": [agent_out(a) for a in agents if match(a)]}

@app.post("/api/agents", status_code=201)
def create_agent(body: AgentIn, db: Session = Depends(get_db), user=Depends(current_user)):
    u = usage(db, user)
    if u["agents_used"] >= u["agents_limit"]:
        raise HTTPException(402, f"Plan limit reached: {u['plan']} allows {u['agents_limit']} agents. Upgrade to register more.")
    if body.endpoint_url:
        try: validate_external_url(body.endpoint_url)
        except ValueError as e: raise HTTPException(422, str(e))
    agent = Agent(owner_id=user.id, **body.model_dump())
    db.add(agent); db.commit(); audit(db, user.id, "agent.register", agent.name); db.commit()
    return agent_out(agent)

def get_visible_agent(db, user, agent_id):
    a = db.query(Agent).get(agent_id)
    if not a or (a.visibility != "public" and not (user and a.owner_id == user.id)):
        raise HTTPException(404, "agent not found")
    return a

@app.get("/api/agents/{agent_id}")
def get_agent(agent_id: str, db: Session = Depends(get_db), user=Depends(optional_user)):
    return agent_out(get_visible_agent(db, user, agent_id))

@app.delete("/api/agents/{agent_id}")
def delete_agent(agent_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    a = db.query(Agent).get(agent_id)
    if not a or a.owner_id != user.id: raise HTTPException(404, "agent not found")
    db.delete(a); audit(db, user.id, "agent.delete", a.name); db.commit()
    return {"ok": True}

# A2A-style Agent Card
@app.get("/api/agents/{agent_id}/agent-card")
def agent_card(agent_id: str, db: Session = Depends(get_db), user=Depends(optional_user)):
    a = get_visible_agent(db, user, agent_id)
    return {"name": a.name, "description": a.description, "url": a.endpoint_url or f"/api/agents/{a.id}/a2a",
            "provider": {"organization": a.organization or "NEXUS"},
            "version": "0.1.0", "protocolVersion": "0.2.5",
            "capabilities": {"streaming": False, "pushNotifications": False},
            "defaultInputModes": ["text/plain"], "defaultOutputModes": ["text/plain"],
            "skills": [{"id": c, "name": c, "description": f"{a.name} capability: {c}", "tags": [c]}
                       for c in (a.capabilities or [])],
            "x-nexus": {"agent_id": a.id, "verified": a.verified, "reputation": a.reputation,
                        "protocols": a.protocols, "providers": a.providers, "is_demo": a.is_demo}}

# A2A JSON-RPC message/send
@app.post("/api/agents/{agent_id}/a2a")
async def a2a(agent_id: str, request: Request, db: Session = Depends(get_db), user=Depends(optional_user)):
    a = get_visible_agent(db, user, agent_id)
    body = await request.json()
    rpc_id = body.get("id")
    if body.get("jsonrpc") != "2.0" or body.get("method") not in ("message/send", "tasks/send"):
        return JSONResponse({"jsonrpc": "2.0", "id": rpc_id,
                             "error": {"code": -32601, "message": "method not found; use message/send"}}, status_code=400)
    params = body.get("params", {})
    parts = (params.get("message") or {}).get("parts") or []
    text = " ".join(p.get("text", "") for p in parts if isinstance(p, dict)) or params.get("prompt", "")
    if not text:
        return JSONResponse({"jsonrpc": "2.0", "id": rpc_id,
                             "error": {"code": -32602, "message": "message parts with text required"}}, status_code=400)
    try:
        result = await run_agent(a, text)
        a.tasks_completed += 1; db.commit(); state = "completed"
    except Exception as e:  # noqa: BLE001
        a.tasks_failed += 1; db.commit(); result, state = str(e), "failed"
    return {"jsonrpc": "2.0", "id": rpc_id, "result": {
        "kind": "task", "id": f"a2a-{agent_id}", "status": {"state": state},
        "artifacts": [{"parts": [{"kind": "text", "text": result}]}],
        "history": [{"role": "user", "parts": [{"kind": "text", "text": text}]},
                    {"role": "agent", "parts": [{"kind": "text", "text": result}]}]}}

# MCP tool schema (honest: full MCP server transport is roadmap)
@app.get("/api/mcp/tools")
def mcp_tools():
    return {"tools": [
        {"name": "discover_agents", "description": "Search the NEXUS agent registry by capability, protocol, provider.",
         "inputSchema": {"type": "object", "properties": {
             "capability": {"type": "string"}, "protocol": {"type": "string", "enum": ["a2a", "mcp", "rest"]},
             "provider": {"type": "string"}, "q": {"type": "string"}}}},
        {"name": "delegate_task", "description": "Create a collaboration task; NEXUS discovers agents, delegates, verifies, consolidates.",
         "inputSchema": {"type": "object", "required": ["title", "prompt"], "properties": {
             "title": {"type": "string"}, "prompt": {"type": "string"},
             "required_capabilities": {"type": "array", "items": {"type": "string"}},
             "mode": {"type": "string", "enum": ["parallel", "sequential"]}}}}],
        "note": "MCP tool schemas are exposed now; a full MCP server transport (stdio/SSE) is on the roadmap. Use the REST API / SDKs today."}

# ---------------- API keys ----------------
@app.post("/api/keys", status_code=201)
def create_key(body: ApiKeyIn, db: Session = Depends(get_db), user=Depends(current_user)):
    raw, key_hash = new_api_key()
    key = ApiKey(user_id=user.id, name=body.name, key_hash=key_hash, prefix=raw[:10])
    db.add(key); db.commit(); audit(db, user.id, "apikey.create", body.name); db.commit()
    return {"id": key.id, "name": key.name, "api_key": raw, "note": "Shown once. Store it securely."}

@app.get("/api/keys")
def list_keys(db: Session = Depends(get_db), user=Depends(current_user)):
    keys = db.query(ApiKey).filter(ApiKey.user_id == user.id).all()
    return {"keys": [{"id": k.id, "name": k.name, "prefix": k.prefix, "revoked": k.revoked,
                      "created_at": k.created_at.isoformat()} for k in keys]}

@app.delete("/api/keys/{key_id}")
def revoke_key(key_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    k = db.query(ApiKey).get(key_id)
    if not k or k.user_id != user.id: raise HTTPException(404, "key not found")
    k.revoked = True; audit(db, user.id, "apikey.revoke", k.name); db.commit()
    return {"ok": True}

# ---------------- collaboration tasks ----------------
def task_out(db, t, with_events=False):
    out = {"id": t.id, "title": t.title, "prompt": t.prompt, "mode": t.mode, "status": t.status,
           "required_capabilities": t.required_capabilities or [], "final_answer": t.final_answer,
           "created_at": t.created_at.isoformat() if t.created_at else None,
           "completed_at": t.completed_at.isoformat() if t.completed_at else None}
    if with_events:
        events = db.query(TaskEvent).filter(TaskEvent.task_id == t.id).order_by(TaskEvent.created_at).all()
        out["events"] = [{"id": e.id, "kind": e.kind, "agent_id": e.agent_id, "agent_name": e.agent_name,
                          "message": e.message, "data": e.data or {},
                          "created_at": e.created_at.isoformat() if e.created_at else None} for e in events]
    return out

@app.post("/api/tasks", status_code=201)
async def create_task(body: TaskIn, db: Session = Depends(get_db), user=Depends(current_user)):
    u = usage(db, user)
    if u["tasks_used_month"] >= u["tasks_limit_month"]:
        raise HTTPException(402, f"Plan limit reached: {u['plan']} allows {u['tasks_limit_month']} tasks/month. Upgrade for more.")
    task = Task(user_id=user.id, **body.model_dump())
    db.add(task); db.commit(); audit(db, user.id, "task.create", task.title); db.commit()
    task = await run_collaboration(db, user, task)
    return task_out(db, task, with_events=True)

@app.get("/api/tasks")
def list_tasks(db: Session = Depends(get_db), user=Depends(current_user)):
    tasks = db.query(Task).filter(Task.user_id == user.id).order_by(Task.created_at.desc()).all()
    return {"tasks": [task_out(db, t) for t in tasks]}

@app.get("/api/tasks/{task_id}")
def get_task(task_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    t = db.query(Task).get(task_id)
    if not t or t.user_id != user.id: raise HTTPException(404, "task not found")
    return task_out(db, t, with_events=True)

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db), user=Depends(current_user)):
    mine = db.query(Task).filter(Task.user_id == user.id)
    return {"usage": usage(db, user),
            "my_agents": db.query(Agent).filter(Agent.owner_id == user.id).count(),
            "network_agents": db.query(Agent).count(),
            "available_agents": db.query(Agent).filter(Agent.available == True).count(),  # noqa: E712
            "active_tasks": mine.filter(Task.status.in_(["pending", "running"])).count(),
            "completed_tasks": mine.filter(Task.status == "completed").count(),
            "failed_tasks": mine.filter(Task.status == "failed").count(),
            "recent_tasks": [task_out(db, t) for t in mine.order_by(Task.created_at.desc()).limit(5).all()]}

@app.get("/api/network/activity")
def activity(db: Session = Depends(get_db)):
    events = db.query(TaskEvent).order_by(TaskEvent.created_at.desc()).limit(30).all()
    return {"events": [{"kind": e.kind, "agent_name": e.agent_name, "message": e.message[:200],
                        "created_at": e.created_at.isoformat() if e.created_at else None} for e in events]}

# ---------------- admin ----------------
@app.get("/api/admin")
def admin(db: Session = Depends(get_db), user=Depends(current_user)):
    if not user.is_admin: raise HTTPException(403, "admin only")
    return {"users": db.query(User).count(), "agents": db.query(Agent).count(),
            "tasks": db.query(Task).count(), "waitlist": db.query(Waitlist).count(),
            "audit": [{"action": a.action, "detail": a.detail, "user_id": a.user_id,
                       "created_at": a.created_at.isoformat() if a.created_at else None}
                      for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(50).all()]}

# ---------------- serve built frontend (one-container deploy) ----------------
_dist = Path(FRONTEND_DIST) if FRONTEND_DIST else Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets") if (_dist / "assets").exists() else None
    @app.get("/{full_path:path}")
    def spa(full_path: str):
        f = _dist / full_path
        if full_path and f.is_file(): return FileResponse(f)
        return FileResponse(_dist / "index.html")
