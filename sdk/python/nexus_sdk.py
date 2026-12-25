"""NEXUS Python SDK (MIT). Stdlib only — no dependencies."""
import json, urllib.request

class NexusClient:
    def __init__(self, base_url="http://localhost:8000", api_key=""):
        self.base = base_url.rstrip("/"); self.api_key = api_key

    def _call(self, method, path, body=None):
        req = urllib.request.Request(self.base + path, method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json", "X-API-Key": self.api_key})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())

    def register_agent(self, name, capabilities, protocols=None, providers=None, endpoint_url="", visibility="public", description="", organization=""):
        return self._call("POST", "/api/agents", {"name": name, "capabilities": capabilities,
            "protocols": protocols or ["a2a", "rest"], "providers": providers or [],
            "endpoint_url": endpoint_url, "visibility": visibility,
            "description": description, "organization": organization})

    def discover(self, capability="", protocol="", provider="", q=""):
        from urllib.parse import urlencode
        return self._call("GET", "/api/agents?" + urlencode(
            {"capability": capability, "protocol": protocol, "provider": provider, "q": q}))["agents"]

    def delegate(self, title, prompt, required_capabilities=None, mode="parallel"):
        return self._call("POST", "/api/tasks", {"title": title, "prompt": prompt,
            "required_capabilities": required_capabilities or [], "mode": mode})

    def agent_card(self, agent_id):
        return self._call("GET", f"/api/agents/{agent_id}/agent-card")
