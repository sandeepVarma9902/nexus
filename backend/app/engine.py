"""Collaboration engine: discover -> select (with reasons) -> delegate ->
verify (verifier may disagree) -> consolidate. Every step is persisted as a
TaskEvent so the user can inspect the full trace."""
import asyncio
from sqlalchemy.orm import Session
from .models import Agent, Task, TaskEvent, now
from .adapters import run_agent, verity_verify

def _event(db, task, kind, message, agent=None, data=None):
    ev = TaskEvent(task_id=task.id, kind=kind, message=message,
                   agent_id=agent.id if agent else "", agent_name=agent.name if agent else "",
                   data=data or {})
    db.add(ev); db.commit()
    return ev

def visible_agents(db: Session, user):
    q = db.query(Agent).filter(Agent.available == True)  # noqa: E712
    agents = q.all()
    return [a for a in agents if a.visibility == "public" or (user and a.owner_id == user.id)]

def discover(db, user, required_capabilities, exclude_verifier=False):
    req = [c.lower() for c in (required_capabilities or [])]
    scored = []
    for a in visible_agents(db, user):
        caps = [c.lower() for c in (a.capabilities or [])]
        if exclude_verifier and caps == ["verification"]:
            continue
        matched = [c for c in req if c in caps]
        score = len(matched) * 10 + a.reputation + (2 if a.verified else 0)
        if req and not matched:
            continue
        reason = (f"matched capabilities {matched}" if matched else "general-purpose agent") + \
                 f"; reputation {a.reputation}/5 from {a.tasks_completed} completed tasks" + \
                 ("; verified" if a.verified else "") + f"; protocols {a.protocols}"
        scored.append((score, a, reason))
    scored.sort(key=lambda x: -x[0])
    return scored

async def run_collaboration(db: Session, user, task: Task) -> Task:
    task.status = "running"; db.commit()
    try:
        scored = discover(db, user, task.required_capabilities, exclude_verifier=True)
        _event(db, task, "discovered",
               f"Discovered {len(scored)} candidate agent(s) for capabilities {task.required_capabilities or ['any']}",
               data={"candidates": [{"id": a.id, "name": a.name, "score": s} for s, a, _ in scored]})
        if not scored:
            task.status = "failed"; task.final_answer = "No available agent matches the required capabilities."
            _event(db, task, "error", task.final_answer); db.commit(); return task

        workers = scored[:3]
        for score, agent, reason in workers:
            _event(db, task, "selected", f"Selected {agent.name}: {reason}", agent=agent, data={"score": score})
            _event(db, task, "accepted", f"{agent.name} accepted the subtask", agent=agent)
            _event(db, task, "subtask", f"Delegated subtask to {agent.name} ({task.mode} mode)", agent=agent)

        async def delegate(agent, prompt):
            try:
                text = await run_agent(agent, prompt)
                agent.tasks_completed += 1; db.commit()
                _event(db, task, "result", text, agent=agent)
                return agent, text, None
            except Exception as e:  # noqa: BLE001 - failure recorded, not fatal
                agent.tasks_failed += 1; db.commit()
                _event(db, task, "error", f"{agent.name} failed: {e}", agent=agent)
                return agent, None, str(e)

        results = []
        if task.mode == "sequential":
            context = task.prompt
            for _s, agent, _r in workers:
                res = await delegate(agent, context)
                results.append(res)
                if res[1]: context = task.prompt + "\n\nPrevious agent output:\n" + res[1]
        else:
            results = list(await asyncio.gather(*[delegate(a, task.prompt) for _s, a, _r in workers]))

        successes = [(a, t) for a, t, err in results if t]
        if not successes:
            task.status = "failed"; task.final_answer = "All delegated agents failed. See timeline for errors."
            _event(db, task, "error", task.final_answer); db.commit(); return task

        # Independent verification — verifier may challenge/disagree; disagreement is preserved.
        combined = "\n\n".join(t for _a, t in successes)
        verifiers = [a for a in visible_agents(db, user) if "verification" in [c.lower() for c in (a.capabilities or [])]]
        verification = verity_verify(task.prompt, combined)
        v_agent = verifiers[0] if verifiers else None
        if v_agent:
            v_agent.tasks_completed += 1; db.commit()
        _event(db, task, "verification", verification["text"], agent=v_agent,
               data={"verdict": verification["verdict"], "confidence": verification["confidence"], "gaps": verification["gaps"]})

        parts = [f"## Consolidated result for: {task.title}", ""]
        for a, t in successes:
            parts += [f"### Contribution — {a.name} ({', '.join(a.providers or ['demo'])})", t, ""]
        parts += [f"### Independent verification — {v_agent.name if v_agent else 'Verity Critic'}",
                  f"Verdict: {verification['verdict']} (confidence {verification['confidence']})"]
        if verification["gaps"]:
            parts.append("Open disagreements preserved (not forced into consensus):")
            parts += [f"- {g}" for g in verification["gaps"]]
        task.final_answer = "\n".join(parts)
        task.status = "completed"; task.completed_at = now()
        _event(db, task, "final", "Collaboration completed; consolidated answer produced.",
               data={"agents": [a.name for a, _ in successes], "verdict": verification["verdict"]})
        db.commit()
        return task
    except Exception as e:  # noqa: BLE001
        task.status = "failed"; task.final_answer = f"Collaboration failed: {e}"
        _event(db, task, "error", task.final_answer); db.commit(); return task
