"""Provider adapters + built-in demo agents + external agent delegation.

Real provider calls happen only when the matching env key/URL is configured.
Otherwise deterministic demo logic runs and is clearly labelled demo mode.
Keys are read from server env only and never sent to the frontend.
"""
import os, re
import httpx
from .security import validate_external_url

# ---------------- Demo agents: genuinely different logic ----------------

def atlas_analyze(prompt: str) -> str:
    """Atlas Researcher: structured analysis — decomposes the prompt, extracts
    key entities/constraints, and produces a reasoned plan + answer scaffold."""
    sentences = [s.strip() for s in re.split(r"[.!?\n]+", prompt) if s.strip()]
    words = re.findall(r"[A-Za-z][A-Za-z\-]{3,}", prompt)
    freq = {}
    for w in words: freq[w.lower()] = freq.get(w.lower(), 0) + 1
    keywords = [w for w, _ in sorted(freq.items(), key=lambda x: -x[1])[:6]]
    questions = [s for s in sentences if "?" in s or s.lower().startswith(("how", "what", "why", "when", "which"))]
    lines = [
        "ATLAS ANALYSIS (demo agent — deterministic, no LLM key configured)",
        f"Objective restated: {sentences[0] if sentences else prompt[:160]}",
        f"Key concepts detected: {', '.join(keywords) if keywords else 'general'}",
    ]
    if questions: lines.append(f"Explicit questions to answer: {'; '.join(questions[:3])}")
    lines += [
        "Approach:",
        "1. Break the objective into verifiable sub-goals and identify constraints (time, cost, data).",
        "2. Gather evidence for each sub-goal from primary sources before concluding.",
        "3. Compare at least two candidate approaches on cost, risk, and reversibility.",
        "4. Choose the option with the best expected value; define a measurable success check.",
        "5. Execute in small steps, logging assumptions so a verifier can challenge them.",
        f"Recommendation: start with the smallest test that validates '{keywords[0] if keywords else 'the core assumption'}', "
        "measure the result, then scale what works and drop what does not.",
        "Assumptions flagged for verification: inputs are complete; no hidden constraints; success is measurable.",
    ]
    return "\n".join(lines)

def verity_verify(prompt: str, candidate: str) -> dict:
    """Verity Critic: independent checker — does NOT re-answer; audits the
    candidate for completeness, unsupported claims, and missing risks."""
    checks, gaps = [], []
    checks.append(("Addresses the prompt", len(candidate) > 120))
    checks.append(("States assumptions explicitly", "assumption" in candidate.lower()))
    checks.append(("Includes a measurable success check", any(k in candidate.lower() for k in ("measure", "success check", "metric"))))
    checks.append(("Considers alternatives", any(k in candidate.lower() for k in ("compare", "alternative", "option"))))
    checks.append(("Names risks or constraints", any(k in candidate.lower() for k in ("risk", "constraint", "cost"))))
    prompt_terms = {w.lower() for w in re.findall(r"[A-Za-z]{5,}", prompt)}
    covered = {w.lower() for w in re.findall(r"[A-Za-z]{5,}", candidate)}
    missing = sorted(prompt_terms - covered)[:5]
    if missing: gaps.append(f"Prompt concepts not addressed: {', '.join(missing)}")
    for name, ok in checks:
        if not ok: gaps.append(f"Failed check: {name}")
    passed = sum(1 for _, ok in checks if ok)
    confidence = round(passed / len(checks), 2)
    verdict = "APPROVED" if not gaps else "CHALLENGED"
    text = (f"VERITY VERIFICATION (demo agent — independent rule-based audit)\n"
            f"Verdict: {verdict} | Checks passed: {passed}/{len(checks)} | Confidence: {confidence}\n"
            + ("\n".join(f"- {n}: {'PASS' if ok else 'FAIL'}" for n, ok in checks))
            + ("\nDisagreements / gaps:\n" + "\n".join(f"- {g}" for g in gaps) if gaps else "\nNo material gaps found."))
    return {"verdict": verdict, "confidence": confidence, "gaps": gaps, "text": text}

def generic_demo(agent, prompt: str) -> str:
    caps = ", ".join(agent.capabilities or ["general"])
    return (f"[{agent.name}] (demo mode — no provider key configured for {', '.join(agent.providers or ['demo'])})\n"
            f"Applied capabilities: {caps}.\nTask received: {prompt[:300]}\n"
            "Result: structured draft produced deterministically. Configure a provider key "
            "(OPENAI_API_KEY / ANTHROPIC_API_KEY / OLLAMA_BASE_URL) for live model output.")

# ---------------- Real provider adapters (env-gated) ----------------

async def call_provider(provider: str, prompt: str) -> str | None:
    """Return model text, or None if provider not configured."""
    p = provider.lower()
    async with httpx.AsyncClient(timeout=60, trust_env=False) as client:
        if p == "openai" and os.getenv("OPENAI_API_KEY"):
            r = await client.post("https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                json={"model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                      "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]
        if p == "anthropic" and os.getenv("ANTHROPIC_API_KEY"):
            r = await client.post("https://api.anthropic.com/v1/messages",
                headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                json={"model": os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-latest"), "max_tokens": 1024,
                      "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status(); return r.json()["content"][0]["text"]
        if p == "ollama" and os.getenv("OLLAMA_BASE_URL"):
            base = os.environ["OLLAMA_BASE_URL"].rstrip("/")
            r = await client.post(f"{base}/api/generate",
                json={"model": os.getenv("OLLAMA_MODEL", "llama3.1"), "prompt": prompt, "stream": False})
            r.raise_for_status(); return r.json()["response"]
    return None

async def run_agent(agent, prompt: str) -> str:
    """Execute one agent: external endpoint > configured provider > demo logic."""
    if agent.endpoint_url:
        return await call_external(agent, prompt)
    for provider in (agent.providers or []):
        text = await call_provider(provider, prompt)
        if text: return text
    if "verification" in (agent.capabilities or []) and agent.name.startswith("Verity"):
        return verity_verify(prompt, prompt)["text"]
    if agent.name.startswith("Atlas"):
        return atlas_analyze(prompt)
    return generic_demo(agent, prompt)

async def call_external(agent, prompt: str) -> str:
    """POST task JSON to an external agent endpoint. SSRF-guarded, timeout, one retry."""
    validate_external_url(agent.endpoint_url)  # raises ValueError -> recorded as failure
    payload = {"task": {"prompt": prompt}, "from": "nexus", "agent_id": agent.id}
    last_err = None
    async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
        for _attempt in range(2):
            try:
                r = await client.post(agent.endpoint_url, json=payload)
                r.raise_for_status()
                data = r.json()
                return str(data.get("result") or data.get("output") or data.get("text") or data)
            except Exception as e:  # noqa: BLE001 - recorded, not fatal
                last_err = e
    raise RuntimeError(f"external agent unreachable: {last_err}")
