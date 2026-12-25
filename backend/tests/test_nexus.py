import os, sys
os.environ["DATABASE_URL"] = "sqlite:///./test_nexus.db"
os.environ["JWT_SECRET"] = "test-secret"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
if os.path.exists("test_nexus.db"): os.remove("test_nexus.db")

from fastapi.testclient import TestClient
from app.main import app
from app.security import validate_external_url
import pytest

client = TestClient(app)

def register(email):
    r = client.post("/api/auth/register", json={"email": email, "password": "password123", "name": "T"})
    assert r.status_code == 200, r.text
    return r.json()["token"], r.json()["user"]

@pytest.fixture(scope="module")
def alice():
    with client:  # triggers startup/seed
        token, user = register("alice@example.com")
        yield token, user

def H(token): return {"Authorization": f"Bearer {token}"}

def test_health_and_seed(alice):
    r = client.get("/health"); assert r.status_code == 200 and r.json()["status"] == "ok"
    agents = client.get("/api/agents").json()["agents"]
    names = {a["name"] for a in agents}
    assert {"Atlas Researcher", "Verity Critic"} <= names
    assert all(a["is_demo"] for a in agents if a["name"] in names)

def test_auth_login_and_bad_password(alice):
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "password123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrongwrong"}).status_code == 401
    assert client.get("/api/me").status_code == 401

def test_first_user_is_admin(alice):
    assert alice[1]["is_admin"] is True
    assert client.get("/api/admin", headers=H(alice[0])).status_code == 200

def test_agent_registration_and_discovery(alice):
    r = client.post("/api/agents", headers=H(alice[0]), json={
        "name": "Code Helper", "organization": "Acme", "description": "Writes code",
        "capabilities": ["coding"], "protocols": ["a2a", "rest"], "providers": ["openai"], "visibility": "public"})
    assert r.status_code == 201, r.text
    found = client.get("/api/agents", params={"capability": "coding", "protocol": "a2a"}).json()["agents"]
    assert any(a["name"] == "Code Helper" for a in found)
    assert client.get("/api/agents", params={"capability": "nonexistent"}).json()["agents"] == []

def test_agent_card_and_a2a(alice):
    atlas = [a for a in client.get("/api/agents").json()["agents"] if a["name"] == "Atlas Researcher"][0]
    card = client.get(f"/api/agents/{atlas['id']}/agent-card").json()
    assert card["name"] == "Atlas Researcher" and card["skills"]
    r = client.post(f"/api/agents/{atlas['id']}/a2a", json={
        "jsonrpc": "2.0", "id": 1, "method": "message/send",
        "params": {"message": {"role": "user", "parts": [{"kind": "text", "text": "Analyze the market for agent networks"}]}}})
    assert r.status_code == 200
    result = r.json()["result"]
    assert result["status"]["state"] == "completed"
    assert "ATLAS" in result["artifacts"][0]["parts"][0]["text"]

def test_mcp_tools_schema(alice):
    tools = client.get("/api/mcp/tools").json()["tools"]
    assert {t["name"] for t in tools} == {"discover_agents", "delegate_task"}

def test_api_key_auth(alice):
    r = client.post("/api/keys", headers=H(alice[0]), json={"name": "dev"})
    assert r.status_code == 201
    key = r.json()["api_key"]
    assert key.startswith("nx_")
    # key works for registration + discovery identity
    r2 = client.post("/api/agents", headers={"X-API-Key": key}, json={
        "name": "Key Agent", "capabilities": ["data"], "protocols": ["rest"], "providers": [], "visibility": "private"})
    assert r2.status_code == 201, r2.text
    assert client.get("/api/me", headers={"X-API-Key": key}).status_code == 200
    # revoke -> stops working
    kid = r.json()["id"]
    assert client.delete(f"/api/keys/{kid}", headers=H(alice[0])).status_code == 200
    assert client.get("/api/me", headers={"X-API-Key": key}).status_code == 401

def test_collaboration_two_agents_with_verification(alice):
    r = client.post("/api/tasks", headers=H(alice[0]), json={
        "title": "Research agent networks", "prompt": "Research how AI agent networks should handle trust and discovery",
        "required_capabilities": ["research"], "mode": "parallel"})
    assert r.status_code == 201, r.text
    task = r.json()
    assert task["status"] == "completed"
    kinds = [e["kind"] for e in task["events"]]
    for k in ("discovered", "selected", "accepted", "subtask", "result", "verification", "final"):
        assert k in kinds, kinds
    assert "Atlas Researcher" in task["final_answer"]
    assert "verification" in task["final_answer"].lower()
    ver = [e for e in task["events"] if e["kind"] == "verification"][0]
    assert ver["data"]["verdict"] in ("APPROVED", "CHALLENGED")

def test_tenant_isolation(alice):
    token_b, _ = register("bob@example.com")
    # Bob cannot see Alice's private agent or her tasks
    agents_b = client.get("/api/agents", headers=H(token_b)).json()["agents"]
    assert not any(a["name"] == "Key Agent" for a in agents_b)
    tasks_a = client.get("/api/tasks", headers=H(alice[0])).json()["tasks"]
    assert tasks_a
    assert client.get(f"/api/tasks/{tasks_a[0]['id']}", headers=H(token_b)).status_code == 404
    assert client.get("/api/admin", headers=H(token_b)).status_code == 403

def test_plan_limit_agents(alice):
    token, _ = register("carol@example.com")
    for i in range(3):  # free plan max_agents = 3
        r = client.post("/api/agents", headers=H(token), json={"name": f"Agent {i}", "capabilities": ["x"]})
        assert r.status_code == 201, r.text
    r = client.post("/api/agents", headers=H(token), json={"name": "One Too Many", "capabilities": ["x"]})
    assert r.status_code == 402
    assert "Plan limit" in r.json()["detail"]

def test_ssrf_block():
    for bad in ("http://localhost:8000/x", "http://127.0.0.1/x", "http://10.0.0.5/x",
                "http://169.254.169.254/latest/meta-data", "ftp://example.com/x", "http://[::1]/x"):
        with pytest.raises(ValueError):
            validate_external_url(bad)

def test_ssrf_blocked_at_registration(alice):
    r = client.post("/api/agents", headers=H(alice[0]), json={
        "name": "Evil", "capabilities": ["x"], "endpoint_url": "http://169.254.169.254/"})
    assert r.status_code == 422

def test_waitlist_and_plans(alice):
    assert client.post("/api/waitlist", json={"email": "early@example.com"}).json()["ok"]
    plans = client.get("/api/plans").json()
    assert set(plans["plans"]) == {"free", "pro", "team"}
    assert plans["billing"]["razorpay"]["configured"] is False  # honest: no fake checkout

def test_reputation_from_activity(alice):
    atlas = [a for a in client.get("/api/agents").json()["agents"] if a["name"] == "Atlas Researcher"][0]
    assert atlas["tasks_completed"] >= 1 and atlas["reputation"] > 0
