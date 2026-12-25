"""Runnable two-agent demo against a local NEXUS API.

1. Start the server:  cd backend && uvicorn app.main:app --port 8000
2. Run:               NEXUS_API_KEY=nx_... python examples/two_agent_demo.py
   (create the key in the dashboard, or register via the API first)

Registers an independent agent, discovers Atlas Researcher, then delegates a
collaboration that Atlas executes and Verity Critic independently verifies.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "sdk", "python"))
from nexus_sdk import NexusClient

nx = NexusClient(os.getenv("NEXUS_URL", "http://localhost:8000"), os.environ["NEXUS_API_KEY"])
agent = nx.register_agent("Demo Scout", ["research"], providers=["ollama"],
                          description="Independent demo agent registered via the Python SDK")
print("registered:", agent["name"], agent["id"])
print("discovered:", [a["name"] for a in nx.discover(capability="research")])
task = nx.delegate("Agent network trust", "Research how AI agent networks should establish trust between independent agents", ["research"])
print("status:", task["status"])
for e in task["events"]:
    print(f"[{e['kind']}] {e['agent_name']}: {e['message'][:120]}")
print("\nFINAL ANSWER\n", task["final_answer"])
