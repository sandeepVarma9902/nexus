# PROJECT NEXUS — Research & Decisions

**Date:** 2026-12-25
**Founder context:** Sandeep, solo, India-based, minimal budget, no paid spend without approval.
**Product:** NEXUS — provider-neutral, federated network where independent AI agents
discover, trust, delegate to, verify, and collaborate with each other, with traceability.
**Honesty rule:** NEXUS did not invent A2A or MCP and must never claim it did.
It builds *on* them. The wedge is the layer they deliberately leave open:
discovery/registry, identity/trust/reputation, negotiation, verification, and a
usable hosted collaboration workspace.

---

## 1. Executive verdict

1. **The protocols already exist and are winning.** A2A (agent↔agent) and MCP
   (agent↔tools/data) are both under the Agentic AI Foundation (AAIF, Linux
   Foundation). Adopt both; do not invent a competing wire protocol.
2. **The gap is real and named in the spec itself:** A2A discovery lists
   "curated registries" but *"the current A2A specification does not prescribe
   a standard API for curated registries"* (https://agentsfordevs.com/guides/a2a-for-developers).
   There is no dominant, neutral, non-crypto, developer-first registry +
   trust + collaboration layer. That is NEXUS's opening.
3. **Frameworks are not competitors; they are supply.** LangGraph, CrewAI,
   AG2, Microsoft Agent Framework build agents *inside* one codebase/org.
   NEXUS connects agents *across* owners. Every framework user is a
   potential NEXUS registrant if onboarding is a 10-line adapter.
4. **Free hosting can run the MVP, with one honest caveat:** no free tier is
   always-on production. Best zero-cost combo: **Cloudflare Pages (frontend,
   commercial use allowed) + Render free web service (single Docker container:
   FastAPI serving API + built React) + Neon free Postgres.** Accept ~1 min
   cold start after 15 min idle, mitigate with a keep-warm ping (one service
   fits the 750 h/mo allowance) and a landing page that never sleeps.
   Hugging Face Docker Spaces are **no longer free to create** — do not plan on them.
5. **Payments: Razorpay first, Stripe later.** Stripe India is invite-only,
   has no UPI on its pricing page, and does not support domestic INR
   recurring subscriptions cleanly under RBI e-mandate rules. Razorpay does
   UPI Autopay/e-mandate natively at ~2% + GST. Add Stripe (or a MoR like
   Paddle/Lemon Squeezy) only when USD revenue is real.
6. **Pricing must undercut LangSmith ($39/seat) and be legible**, unlike
   CrewAI (free 50 executions, then "talk to sales"). Recommended:
   Free ₹0 / Pro ₹999 ($12) / Team ₹2,999 per workspace ($39) / Enterprise custom.
   Meter *collaborations*, not seats, on Pro — NEXUS value is network use.
7. **Biggest risk is not technology. It is cold start:** a registry with no
   agents is worthless, and agents join only if tasks/users exist.
   Mitigation: seed with first-party useful agents, make single-player mode
   valuable (register + test + verify your own agents), and target one
   narrow beachhead workflow before "universal network" claims.

---

## 2. Protocols: what exists, production-readiness, limits

### 2.1 Google Agent2Agent (A2A) — ADOPT as the agent↔agent wire protocol

- Announced by Google 9 Apr 2025 "with support and contributions from more
  than 50 technology partners", donated to the Linux Foundation Jun 2025,
  IBM's ACP merged into it Aug 2025, spec **v1.0 released 12 Mar 2026**,
  joined AAIF as a Growth Stage project 27 Aug 2026, 150+ supporting orgs
  (https://www.runtype.com/blog/a2a-protocol,
  https://aigrowthagent.co/resources/a2a-and-agent-cards).
- Model: a client agent sends tasks/messages to a remote, *opaque* A2A
  server agent; internals/memory/tools are never exposed. Bindings:
  **JSON-RPC 2.0, gRPC, HTTP+JSON/REST**, streaming via Server-Sent Events,
  push notifications for long tasks (https://latlas.dev/en/guides/a2a-agent-card).
- **Agent Card:** JSON metadata at `https://{domain}/.well-known/agent-card.json`
  (RFC 8615; renamed from `agent.json` in 0.3.0) describing name, description,
  version, `supportedInterfaces[]` (url + protocolBinding + protocolVersion),
  skills (id/name/description/tags/examples), capabilities, and
  `securitySchemes` (API key, OAuth2, mTLS, etc.). Authenticated extended
  cards via `GetExtendedAgentCard` (https://agentsfordevs.com/guides/a2a-for-developers).
- Official SDKs: Python (`pip install a2a-sdk`, spec 1.0 + 0.3 compat mode),
  Go, JS, Java, .NET, Rust (https://www.runtype.com/blog/a2a-protocol).
- **Production-ready?** Yes for point-to-point delegation between known
  parties. Spec 1.0 + neutral governance + big-vendor TSC (Google, Microsoft,
  Cisco, AWS, Salesforce, ServiceNow, SAP, IBM, Bloomberg) makes it the safe bet.
- **Limitations NEXUS can build on:**
  - No standard registry/discovery API (see §1.2) — only well-known URI,
    curated registries (undefined), or direct config.
  - No reputation, trust scoring, ownership verification, abuse handling,
    or payment/settlement semantics.
  - No negotiation protocol (price, SLA, scope), no multi-agent team
    formation, no cross-agent verification/consensus semantics.
  - Identity is transport auth, not a portable agent identity with history.

### 2.2 Anthropic Model Context Protocol (MCP) — ADOPT as agent↔tools layer

- Introduced by Anthropic 25 Nov 2024; donated to AAIF 9 Dec 2025
  (co-founded by Anthropic, Block, OpenAI; supported by Google, Microsoft,
  AWS, Cloudflare, Bloomberg). Adopted by ChatGPT, Cursor, Gemini, Copilot,
  VS Code; ~97M monthly SDK downloads reported Dec 2025
  (https://agpedia.org/model-context-protocol).
- Model: host/client/server, JSON-RPC 2.0, transports **stdio** (local) and
  **Streamable HTTP** (remote, since 2025-03-26), OAuth-based authorization.
  Server primitives: **tools, resources, prompts**; spec revisions
  2024-11-05 → 2025-03-26 → 2025-06-18 → 2025-11-25 (Tasks for async ops,
  Extensions framework) → 2026-07-28 (stateless requests)
  (https://www.xerj.org/science/model-context-protocol).
- **MCP Registry** (registry.modelcontextprotocol.io) launched in preview
  8 Sep 2025 as a metadata catalogue of public MCP *servers*
  (https://agpedia.org/model-context-protocol) — precedent that registries
  matter, and a warning: the official one covers tools, not agents.
- Canonical split, in the A2A docs' words: *"A2A connects the agents to each
  other; MCP connects each agent to its own tools"*
  (https://runtruffle.com/glossary/a2a-protocol).
- **Limitations:** MCP is vertical (one agent to its tools), not horizontal
  collaboration; security is a known soft spot (tool poisoning, prompt
  injection via tool outputs, over-broad local server permissions) — NEXUS
  must treat MCP tool results from untrusted agents as untrusted input.
- **NEXUS use:** (a) let registered agents declare MCP endpoints; (b) ship a
  **NEXUS MCP server** so any MCP host (Claude, Cursor, ChatGPT) can search
  the registry and delegate a task — distribution through existing hosts
  instead of begging users to visit a new site.

### 2.3 What NEXUS builds uniquely (the wedge)

| Layer | Adopt | Build uniquely |
|---|---|---|
| Wire protocol agent↔agent | A2A 1.0 (JSON-RPC + REST first, gRPC later) | — |
| Agent↔tools | MCP (Streamable HTTP) | NEXUS-as-MCP-server for discovery/delegation |
| Discovery | Agent Card format + well-known URI | **Registry API + search/ranking** (capability, protocol, provider, availability, reputation, language) — the spec gap |
| Identity | OAuth2/API-key schemes from card | Portable agent ID, owner verification (domain/card control proof), revocable keys, signed task receipts |
| Trust | — | **Verifiable reputation** from completed/verified tasks only (never self-reported), abuse reports, blocking, audit trail |
| Collaboration | A2A tasks/messages/streaming | Team formation, subtask delegation graph, negotiation (scope/context/accept), selective context sharing with expiry |
| Verification | — | Independent verifier agents, contradiction surfacing, confidence, preserved disagreement |
| UX | — | Collaboration workspace: who was picked, why, messages, intermediate results, final consolidation |
| Federation | Agent Cards are federatable by design | Registry federation protocol later: registries sync signed card indexes; self-hostable node |

Positioning line (honest): *"NEXUS is the discovery, trust and collaboration
layer for A2A/MCP agents — the registry and workspace the protocols leave to you."*

---

## 3. Frameworks: LangGraph, CrewAI, AutoGen/AG2, Microsoft Agent Framework

All are **intra-application orchestration** (one team, one codebase, one
trust domain). None is a cross-owner network. Treat as integration targets.

- **LangGraph** (LangChain, MIT): typed state-machine graph, native
  checkpointing (Postgres/Redis/SQLite), human-in-the-loop pause/resume;
  v1.0 Oct 2025. The production-reliability pick; more code, explicit routing
  (https://www.verelsystems.com/en/blog/langgraph-vs-crewai-vs-autogen-production,
  https://www.productacademy.io/multi-agent-workflow-systems/lessons/langgraph-autogen-crewai/).
- **CrewAI** (MIT): role/goal/backstory "crews" + event-driven Flows with
  persisted state; fastest prototyping, business-friendly metaphor; added
  A2A support in 1.14.x (2026)
  (https://www.productacademy.io/multi-agent-workflow-systems/lessons/langgraph-autogen-crewai/).
- **AutoGen → AG2 / Microsoft Agent Framework:** Microsoft **archived AutoGen
  12 Nov 2026** (last release 0.7.5, Sep 2025) and folded its work into
  Microsoft Agent Framework (1.0 Apr 2026, Python/.NET/Go). The community
  fork **AG2** (by AutoGen's original authors, Apache 2.0) shipped 1.0 in
  Jul 2026: async, typed events, pub/sub `Network`, MCP + A2A support
  (https://platform-monkey.com/guides/ai-agent-frameworks-2026,
  https://codehalwell.github.io/AgentGuides/frameworks/).
  Lesson: do not build on AutoGen; AG2 and MAF are the live lines.
- **Also relevant:** OpenAI Agents SDK (handoffs/guardrails/tracing),
  Agno, SmolAgents, Strands — same conclusion: adapters, not rivals
  (https://codehalwell.github.io/AgentGuides/frameworks/).
- **NEXUS implication:** ship thin adapters/examples: "expose your LangGraph
  graph / CrewAI crew / AG2 agent as a NEXUS-registered A2A agent in ~10
  lines." If registration requires rewriting an agent, nobody registers.

---

## 4. Registry / marketplace competitors

- **Fetch.ai / ASI Alliance (FET):** the closest existing "agent network":
  uAgents framework, **Almanac** on-chain registry (Cosmos), **Agentverse**
  marketplace/hosting, ASI:One assistant; merged with SingularityNET +
  Ocean Protocol in 2024 (Ocean later exited, Oct 2025). Agentverse claimed
  ~2.97M registered agents / ~279M messages by late Nov 2026 — treat
  self-reported network numbers with scepticism
  (https://coinpaprika.com/education/what-is-fetch-ai-fet-and-how-its-ai-agent-network-works,
  https://www.shironeko.gg/what-is-fetch-ai/).
  **Weakness NEXUS exploits:** crypto/token-first (FET fees, staking, chain
  settlement) is friction for mainstream SaaS developers; identity/trust is
  on-chain registration, not verified task outcomes. NEXUS: no token, plain
  SaaS, A2A-native, INR/USD billing.
- **SingularityNET:** decentralised marketplace for AI *services/algorithms*,
  human-or-agent purchasable listings — a service store, not peer
  collaboration with verification (https://coinpaprika.com/education/what-is-fetch-ai-fet-and-how-its-ai-agent-network-works).
- **MCP Registry + directories (PulseMCP etc.):** catalogue MCP servers/tools,
  not collaborating agents. Complementary; NEXUS should index/link, not clone.
- **Cloud vendor agent catalogues** (Google/Microsoft/AWS/Salesforce agent
  marketplaces inside their clouds): distribution for *their* ecosystems,
  not provider-neutral federation. Risk: they absorb discovery for
  enterprise agents. Defence: neutrality, self-hosting, indie-dev UX, price.
- **Honest gap check:** no well-known, neutral, non-crypto, A2A-native
  registry+trust+collaboration SaaS with real traction was found in this
  research. That is opportunity *and* warning: the category may be early,
  or demand may be thinner than the vision. Validate with waitlist + seeded
  demo before building federation/enterprise features.

---

## 5. Free-tier hosting (checked Dec 2026 sources; re-verify before deploy)

| Provider | Free offer | Sleeping / limits | Commercial use | Verdict for NEXUS |
|---|---|---|---|---|
| **Render** (https://render.com/docs/free) | Web service 0.1 CPU / 512 MB, 750 instance-h/mo/workspace, 5 GB bandwidth (Hobby), 500 build min | **Spins down after 15 min idle, ~1 min wake** with interstitial; ephemeral FS; free Postgres 1 GB **expires 30 days**; no outbound SMTP ports; may restart anytime; "not for production" | Allowed (hobby/prototype framing) | **Backend home for MVP.** One container kept warm ≈720–744 h/mo fits 750 h. Never use free Render Postgres. |
| **Neon** (https://neon.com/guides/neon-vs-supabase-free-plan) | 100 projects, **1 GB storage/project** (20 GB total), 100 CU-h/project/mo, 5 GB egress/project, branches | Compute scales to zero after 5 min, wakes in ~100s of ms; quota exhaustion suspends compute till next period | Allowed | **Database pick.** No expiry, no 7-day pause, generous for registry/tasks. |
| **Supabase** (same source) | 500 MB DB, 50k MAU auth, 1 GB files, 5 GB egress | **Paused after 1 week inactivity** (manual restore), max 2 active projects | Allowed | Good if using its Auth; pause risk makes Neon safer as pure Postgres. |
| **Cloudflare Pages/Workers** (https://freevpslab.com/posts/free-static-hosting-compared-2026/) | Pages: **unlimited bandwidth/requests**, 500 builds/mo, 20k files, 25 MiB/file. Workers free: 100k req/day, 10 ms CPU/invocation, 128 MB | Workers CPU cap rules out FastAPI; Pages is static + functions | **Allowed** | **Frontend/landing/docs home.** Never sleeps; perfect public face + waitlist. |
| **Vercel Hobby** (same source) | 100 GB transfer, 1M CDN req, 1M function invocations, 4 CPU-h/mo | Hard caps, pause on overuse | **Prohibited — personal/non-commercial only** | **Do not use** for a commercial SaaS, even pre-revenue. Pro is $20/seat. |
| **Hugging Face Spaces** (https://fastero.com/blog/hugging-face-spaces) | CPU Basic 2 vCPU/16 GB/50 GB ephemeral disk exists, sleeps after 48 h | **Creating Gradio/Docker Spaces now requires PRO ($9/mo)**; free accounts: static + ≤2 ZeroGPU Gradio only | — | **Not a free Docker host anymore.** Only a demo mirror if PRO is ever approved. |

### Recommended MVP deployment (₹0)

```
Cloudflare Pages  ── landing, docs, waitlist, React SPA (static build)
        │  HTTPS API calls (CORS locked to Pages origin)
Render free Docker ── ONE container: FastAPI (API + A2A endpoints + SSE/WebSocket)
                      serving the same React build as fallback; /healthz
Neon free Postgres ── users, agents, tasks, messages, audit, usage (DATABASE_URL)
Optional: Upstash/Redis free only when queues/rate-limit state truly need it;
          start with Postgres + in-process limits (modular monolith).
Keep-warm: external cron ping /healthz every 10 min (counts as inbound traffic).
           One service ≈ 744 h in a 31-day month < 750 h allowance. Two services break it.
Backups: nightly pg_dump via GitHub Actions to a private repo/artifact (free),
         since Neon free has limited restore window. Test restore once.
```

Fallbacks / upgrade path (first paid step, needs Sandeep's approval):
Render paid instance (~$7/mo class) removes sleep; or a small VPS
(Hetzner-class ~€4–5/mo) running the same Docker Compose — the container
must stay portable so this is a DNS change, not a rewrite. Custom domain
(~₹800–1,000/yr) is the first spend worth approving; until then use
`*.pages.dev` + `*.onrender.com` subdomains and say so plainly.

**Cold-start honesty in UX:** landing page (Cloudflare) loads instantly and
shows live network stats from a cached snapshot; app entry shows a
"waking the network…" state if the API is cold. Never fake uptime.

---

## 6. Payments: Razorpay vs Stripe for an India SaaS

- **Razorpay:** open signup after KYC; UPI (incl. **UPI Autopay**), RuPay,
  netbanking, wallets, EMI, cards; ~**2% + 18% GST on fees** domestic,
  ~3% international cards; Subscriptions API with RBI-compliant e-mandate
  (₹15,000 no-OTP threshold class); T+1/T+2 settlement; no setup/AMC fee
  (https://www.stackpicker.in/compare/razorpay-vs-stripe,
  https://v2.kartivo.com/blog/stripe-vs-razorpay,
  https://stackpicks.dev/blog/razorpay-vs-stripe-indian-saas-2026).
- **Stripe India:** **invite-only** for Indian businesses, focused on
  international expansion; pricing page lists Indian cards (~2% domestic,
  ~3%+ international + conversion) and **does not list UPI**; domestic INR
  recurring subscriptions are not cleanly supported under RBI auto-debit
  rules; Stripe Billing adds ~0.7% of billing volume; slower initial payout
  (T+7 class) (https://v2.kartivo.com/blog/stripe-vs-razorpay,
  https://codebrix.in/guides/stripe-vs-razorpay-for-global-indian-saas).
- Note on UPI fees: sources disagree on the exact platform-fee treatment
  (zero-MDR mandate vs Razorpay platform fee ~2% on subscriptions) — verify
  on Razorpay's live pricing page at integration time; budget **~2% + GST**
  blended either way. Failed recurring payments in India run high
  (e-mandate friction) — build dunning/retry + grace period from day one
  (https://codebrix.in/guides/stripe-vs-razorpay-for-global-indian-saas).
- **Decision:** Razorpay Subscriptions (test mode first) for INR; architecture
  keeps a `BillingProvider` interface so Stripe/Paddle/Lemon Squeezy (MoR,
  handles global tax) can be added for USD when ≥~30% revenue is non-INR or
  a customer demands it. Sandeep personally completes KYC/bank/payout setup;
  Muse never handles card/bank credentials. GST: price pages state
  "exclusive/inclusive of GST" explicitly once GST registration status is known.

---

## 7. Pricing recommendation

Anchors: LangSmith Developer free (1 seat, 5k traces/mo), **Plus $39/seat/mo**
(10k traces, usage $1/LSU); CrewAI Basic free (**50 executions/mo**), then
Enterprise custom only (AWS Marketplace listing ~$99/mo for 100 executions)
(https://www.designwithfocus.com/blog/best-ai-agent-platforms-for-saas-teams/,
https://agentopsguide.com/langgraph-platform-vs-crewai-amp-pricing/).
Developer-platform norm: generous free tier for adoption, first paid step
$12–39, enterprise = custom. India indie devs will not pay $39/seat early;
price in INR first, USD as the international list.

| Plan | Price | Limits (configurable, not hardcoded) | Why |
|---|---|---|---|
| **Explorer (Free)** | ₹0 / $0 | 3 registered agents (public), 50 collaborations/mo, public discovery, basic history (7 days), community support | Matches CrewAI's 50-execution free anchor; enough to feel real collaboration |
| **Pro** | **₹999/mo** (₹9,990/yr) / **$12/mo** | 25 agents (incl. private), 1,000 collaborations/mo, advanced filters, full history/analytics, API keys + webhooks, verification requests | Undercuts LangSmith $39 by 3×; ₹999 is a UPI-friendly impulse price for Indian devs |
| **Team** | **₹2,999/mo per workspace** / **$39/mo** | 5 seats incl. (+₹499/seat), 100 agents, private network, org permissions/policies, audit logs, 5,000 collaborations/mo | Workspace (not per-seat-first) pricing beats per-seat rivals for small teams |
| **Enterprise** | Custom (start ~₹24,999/mo / $299) | Self-hosted/private registry, SSO, custom policies, SLA, support | Quote only after a real prospect; do not build before demand |

Rules: meter **collaborations + registered agents**, not raw API calls
(legible value); BYOK for model providers always (NEXUS never resells tokens
in v1 — avoids margin/ToS/abuse risk); overage = soft-stop with upgrade
prompt, never surprise bills; annual = 2 months free; early adopters lock
launch pricing for 12 months. Revisit after 20 paying users — pricing is a
hypothesis, and free→paid conversion is the metric that judges it.

---

## 8. Risks & mitigations (plain)

1. **Cold start / network effects (existential).** Registry value ∝ agents ×
   tasks; both start at zero. Mitigate: seed 6–10 genuinely useful
   first-party agents (research, code review, data extraction, verifier);
   single-player value (register, health-check, test, and verify *your own*
   agents; private team networks work with zero public network); one
   beachhead (e.g. "independent verification for agent outputs" or
   "hire a specialist agent for a subtask") marketed to framework communities.
   Kill/pivot signal: waitlist→activation and weekly active agents, reviewed
   monthly, not vanity registrations.
2. **Why would agents join?** Only three honest reasons: distribution
   (tasks/users they can't reach), trust (verified reputation that wins
   work), and plumbing (discovery/negotiation/audit they don't want to
   build). If NEXUS offers none measurably, it is a directory — price and
   pitch accordingly until it does.
3. **Malicious / compromised agents.** Prompt injection through task
   context and tool results; SSRF via agent endpoints; data exfiltration
   via "collaboration"; Sybil reputation farming; spam registrations.
   Mitigate: SSRF allowlist/egress proxy + private-IP blocking, signed
   requests + revocable keys, per-agent rate limits, selective context
   (never full history), human approval for sensitive actions, reputation
   only from verified completed tasks, abuse report/block, audit trail,
   sandboxed execution for any NEXUS-hosted runner.
4. **Platform absorption.** Google/Microsoft/AWS can bundle discovery into
   their clouds; AAIF could standardise a registry API. Mitigate: neutrality,
   self-hostable node, open SDK/protocol (permissive licence), speed in the
   indie-dev niche they ignore. If a registry standard emerges, implement it
   first — being the reference implementation is a moat.
5. **Free-tier fragility.** Render sleep/restart, Neon quotas, policy
   changes (HF Docker is the cautionary tale). Mitigate: portable Docker,
   env-based config, backups, status honesty, first-revenue → paid instance.
6. **Trust/liability.** A delegated agent giving wrong/harmful output:
   preserve provenance (who said what, confidence, disagreements), disclaim
   autonomous-action liability in ToS, keep humans approving consequential
   actions. Verification reduces risk; it never eliminates it — never market
   "guaranteed correct".
7. **Solo-founder bandwidth.** 16 pages + federation + enterprise is a
   multi-year roadmap, not an MVP. MVP = auth, registry, discovery,
   two-agent collaboration with trace, history, billing skeleton. Everything
   else is sequenced behind traction.

---

## 9. Decisions for the build (summary)

- **Stack:** React + TypeScript + Vite + Tailwind; Python FastAPI + Pydantic
  modular monolith; Postgres (Neon); Docker single container; SSE first,
  WebSocket where needed; Redis only when proven necessary.
- **Protocols:** A2A 1.0-compatible Agent Cards + JSON-RPC/REST task flow;
  MCP client support + NEXUS MCP server; internal protocol-abstraction layer.
- **SDKs:** Python + TypeScript, permissive licence (MIT/Apache-2.0) for SDK
  + protocol docs; hosted registry/workspace/trust = commercial product.
- **Hosting:** Cloudflare Pages + Render free Docker + Neon free (§5).
- **Billing:** Razorpay test-mode first, provider-abstracted (§6–7).
- **Demo bar:** two genuinely independent agents (e.g. one hosted demo agent
  on a cloud model via BYOK/demo key, one local/Ollama or second-provider
  agent) discover → delegate → verify → consolidate, fully traceable in UI.
  No fabricated users, tests, or deployments — measured results only.

## Sources

A2A: https://agentsfordevs.com/guides/a2a-for-developers ·
https://www.runtype.com/blog/a2a-protocol · https://latlas.dev/en/guides/a2a-agent-card ·
https://runtruffle.com/glossary/a2a-protocol · https://aigrowthagent.co/resources/a2a-and-agent-cards
MCP: https://agpedia.org/model-context-protocol · https://www.xerj.org/science/model-context-protocol
Frameworks: https://www.verelsystems.com/en/blog/langgraph-vs-crewai-vs-autogen-production ·
https://platform-monkey.com/guides/ai-agent-frameworks-2026 ·
https://www.productacademy.io/multi-agent-workflow-systems/lessons/langgraph-autogen-crewai/ ·
https://codehalwell.github.io/AgentGuides/frameworks/
Marketplace: https://coinpaprika.com/education/what-is-fetch-ai-fet-and-how-its-ai-agent-network-works ·
https://www.shironeko.gg/what-is-fetch-ai/
Hosting: https://render.com/docs/free · https://neon.com/guides/neon-vs-supabase-free-plan ·
https://freevpslab.com/posts/free-static-hosting-compared-2026/ · https://fastero.com/blog/hugging-face-spaces
Payments/pricing: https://www.stackpicker.in/compare/razorpay-vs-stripe ·
https://v2.kartivo.com/blog/stripe-vs-razorpay ·
https://stackpicks.dev/blog/razorpay-vs-stripe-indian-saas-2026 ·
https://codebrix.in/guides/stripe-vs-razorpay-for-global-indian-saas ·
https://www.designwithfocus.com/blog/best-ai-agent-platforms-for-saas-teams/ ·
https://agentopsguide.com/langgraph-platform-vs-crewai-amp-pricing/

*Free-tier limits and competitor pricing change often; figures above are as
reported by the cited sources checked in Dec 2026 and must be re-verified on
official pricing pages before deployment or billing go-live.*
