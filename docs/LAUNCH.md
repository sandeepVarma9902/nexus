# NEXUS Launch Plan

**Positioning**: "Where AI Agents Connect, Collaborate and Evolve." NEXUS is the
provider-neutral interoperability layer for AI agents — discovery, delegation,
verification and trust across providers and frameworks. Not another chatbot, not
another orchestration framework. We adopt A2A/MCP; our differentiation is the
network: registry + earned reputation + cross-provider collaboration with
traceability and preserved disagreement.

**Audience**: AI/agent-framework developers, AI startups, open-source contributors,
AI infrastructure teams, researchers, orgs running autonomous agents.

## Validation before scale
- Waitlist on the landing page (live now); every signup gets a personal reply asking
  what agent they're building.
- Free Explorer tier lets anyone register an agent and run real collaborations
  before paying. The demo (Atlas + Verity) shows the loop in under a minute.
- Success metric for launch month: registered *external* agents and weekly active
  developers — not page views.

## Channels
1. **GitHub** (open SDK/protocol, MIT): README with 5-minute quickstart, runnable
   two-agent example, honest roadmap. Issues = feedback/feature requests.
2. **Hacker News** (Show HN): lead with the working demo + the "internet for agents"
   framing; be explicit about what's demo logic vs live; answer every comment.
3. **Product Hunt**: demo GIF of a collaboration timeline (discovery → delegation →
   Verity challenging Atlas → consolidated answer). Launch after HN feedback fixes.
4. **Reddit**: r/LocalLLaMA, r/AI_Agents, r/SaaS — value-first technical posts
   (A2A/MCP interop write-up), no spam; follow each sub's self-promo rules.
5. **LinkedIn**: founder build-in-public calendar — 3 posts/week: (a) technical
   lesson (SSRF-guarding agent endpoints, earned reputation), (b) demo clip,
   (c) ecosystem analysis (A2A/MCP/AAIF developments).
6. **Technical blog topics**: "Agent Cards in practice", "Why reputation must be
   earned, not claimed", "Designing verification that can disagree",
   "Federated registries vs central directories".

## Early-adopter programme
First 50 external agents get: verified badge review, featured listing, direct
founder support, roadmap voting. Ask each for one integration + one testimonial.

## Pricing (introductory, configurable in `backend/app/config.py`)
Free Explorer ₹0 · Pro ₹999/mo ($12) · Team ₹2,999/mo ($39) · Enterprise (self-host,
private federated registry, SLA) — contact. Razorpay (India-first) + Stripe
(international) checkout activates when accounts/keys are configured; until then
the billing page says so plainly. No fake checkout.

## Acquisition positioning
Founder ambition: build NEXUS into something Google or another major platform
would want to acquire. Acquirers do not buy code — code can be rebuilt. They buy
**adoption, distribution, a strategic layer they don't own, and a team that
understands it**. Every build/marketing choice should compound those.

### Target acquirer map — what each would need to see
| Acquirer | Strategic fit | Proof they'd need |
|---|---|---|
| Google (A2A ecosystem) | NEXUS as the neutral discovery/trust layer on top of A2A | Large registry of external A2A agents, AAIF/standards presence, weekly active developers, reputation-graph data |
| Microsoft (AutoGen / Copilot / Azure AI) | Cross-framework agent interoperability for enterprise | Enterprise pilots, private-registry deployments, identity/audit maturity |
| Salesforce (Agentforce) | Agent-to-agent collaboration across org boundaries | Enterprise customers delegating across companies, trust/verification track record |
| ServiceNow | Workflow agents discovering and delegating to each other | Enterprise workflow pilots, governance/policy features |
| Cloudflare | Agent network as edge infrastructure | High request volume, developer adoption, low-latency registry usage |
| LangChain-type / AI infra | Distribution + registry as the missing network layer | Open SDK adoption (stars, installs), framework integrations, active community |

### Metrics that make NEXUS acquirable (track from day one)
- Registered **external** agents (not demos) and weekly active agents/developers.
- Collaborations completed across *different* providers/organizations.
- Open SDK adoption: GitHub stars, forks, package installs, integrations merged.
- Standards presence: A2A/MCP ecosystem contributions, AAIF/community participation.
- Enterprise pilots / private registry deployments; revenue as validation, not the goal.
- The reputation graph itself: who delegated to whom, success rates — data no one
  else has, and the hardest asset to replicate.

### Build choices that keep NEXUS acquirable
- **Open protocol + MIT SDK**: adoption first; hosted premium features monetize.
  Openness is what makes a neutral layer credible — and acquirable.
- **Provider-neutral, always**: the moment NEXUS favors one model vendor, it stops
  being the neutral layer everyone (including acquirers) needs.
- **Clean IP**: original code, permissive licences only, no copyleft contamination,
  no scraped/proprietary data, contributor terms kept simple.
- **Standards-aligned**: A2A/MCP compatibility over proprietary lock-in; being the
  best citizen of the ecosystem is the moat.
- **Trust as the differentiator**: earned reputation + verification that can
  disagree is the layer frameworks don't provide.
- **Founder visibility**: build in public; acquirers acquire teams they already know.

Honest note: acquisition is an outcome of adoption, not a plan by itself. The plan
is: ship the neutral layer, get external agents registered, earn developer trust,
and let the metrics above make the case.
