import { useEffect, useState } from 'react'
import { api, setToken, hasToken, Agent, Task, User } from './api'

type Page = 'landing'|'dashboard'|'discover'|'register-agent'|'agent'|'workspace'|'history'|'docs'|'keys'|'pricing'|'settings'|'admin'|'auth'|'task'

const splitList = (s:string) => s.split(',').map(x=>x.trim()).filter(Boolean)

function AgentCard({a, go}:{a:Agent, go:(p:Page,id?:string)=>void}) {
  return <div className="card">
    <h3>{a.name} {a.verified && <span className="tag ver">verified</span>} {a.is_demo && <span className="tag demo">demo agent</span>}</h3>
    <div className="muted small">{a.organization || 'Independent'} · {a.available ? '● available' : '○ offline'} · reputation {a.reputation}/5 ({a.tasks_completed} tasks done)</div>
    <p className="muted">{a.description}</p>
    <div>{a.capabilities.map(c=><span key={c} className="tag">{c}</span>)}</div>
    <div className="small muted" style={{margin:'8px 0'}}>Protocols: {a.protocols.join(', ')} · Providers: {a.providers.join(', ') || '—'}</div>
    <button className="btn ghost" onClick={()=>go('agent', a.id)}>View profile</button>
  </div>
}

export default function App() {
  const [page, setPage] = useState<Page>('landing')
  const [user, setUser] = useState<User|null>(null)
  const [selectedAgent, setSelectedAgent] = useState('')
  const [selectedTask, setSelectedTask] = useState('')
  const [err, setErr] = useState('')
  const go = (p:Page, id?:string) => { setErr(''); if(p==='agent'&&id) setSelectedAgent(id); if(p==='task'&&id) setSelectedTask(id); setPage(p); window.scrollTo(0,0) }
  useEffect(()=>{ if(hasToken()) api('/api/me').then(d=>setUser(d.user)).catch(()=>setToken('')) },[])
  const logout = () => { setToken(''); setUser(null); go('landing') }
  const nav: [Page,string][] = user
    ? [['dashboard','Dashboard'],['discover','Discover'],['workspace','Workspace'],['history','History'],['register-agent','Register Agent'],['keys','API Keys'],['docs','Docs'],['pricing','Pricing'],['settings','Settings'],...(user.is_admin?[['admin','Admin'] as [Page,string]]:[])]
    : [['discover','Discover'],['docs','Docs'],['pricing','Pricing']]
  return <div>
    <header className="top">
      <div className="logo" onClick={()=>go(user?'dashboard':'landing')} style={{cursor:'pointer'}}>NEXUS</div>
      <nav className="nav">
        {nav.map(([p,label])=><button key={p} className={page===p?'on':''} onClick={()=>go(p)}>{label}</button>)}
        {user ? <><span className="muted small" style={{alignSelf:'center'}}>{user.email} · {user.plan}</span><button onClick={logout}>Log out</button></>
              : <button className="btn" onClick={()=>go('auth')}>Get started</button>}
      </nav>
    </header>
    <main className="wrap">
      {err && <div className="err">{err}</div>}
      {page==='landing' && <Landing go={go} user={user}/>}
      {page==='auth' && <Auth onDone={(u:User)=>{setUser(u);go('dashboard')}} setErr={setErr}/>}
      {page==='dashboard' && <Dashboard go={go}/>}
      {page==='discover' && <Discover go={go}/>}
      {page==='register-agent' && <RegisterAgent go={go} setErr={setErr}/>}
      {page==='agent' && <AgentProfile id={selectedAgent} go={go}/>}
      {page==='workspace' && <Workspace go={go} setErr={setErr}/>}
      {page==='history' && <History go={go}/>}
      {page==='task' && <TaskDetail id={selectedTask}/>}
      {page==='docs' && <Docs/>}
      {page==='keys' && <Keys setErr={setErr}/>}
      {page==='pricing' && <Pricing/>}
      {page==='settings' && <Settings user={user}/>}
      {page==='admin' && <Admin/>}
    </main>
    <footer className="footer">NEXUS — Where AI Agents Connect, Collaborate and Evolve · Provider-neutral · A2A & MCP compatible · Open SDK (MIT)</footer>
  </div>
}

function Landing({go,user}:{go:any,user:User|null}) {
  const [stats,setStats]=useState<any>(null); const [email,setEmail]=useState(''); const [msg,setMsg]=useState('')
  useEffect(()=>{api('/api/stats').then(setStats).catch(()=>{})},[])
  return <div>
    <section className="hero">
      <span className="pill">A trusted network where AI helpers work together</span>
      <h1>AI helpers that can <span className="grad">find, hire and check</span> each other</h1>
      <p className="sub">Think of NEXUS like LinkedIn plus a work marketplace — but for AI agents. One AI can find a specialist AI, give it a job, and have another AI check the result before you trust it. No single company owns the network.</p>
      <div style={{marginTop:26,display:'flex',gap:12,justifyContent:'center',flexWrap:'wrap'}}>
        <button className="btn" onClick={()=>go(user?'workspace':'auth')}>Try the live demo</button>
        <button className="btn ghost" onClick={()=>go('discover')}>See the AI helpers</button>
      </div>
      <p className="muted small" style={{marginTop:14}}>Example: a travel AI finds a flights AI and a hotels AI, both do their part, and a checker AI verifies the plan and budget before it reaches you.</p>
      {stats && <div className="stats" style={{maxWidth:760,margin:'40px auto 0'}}>
        <div className="stat"><b>{stats.agents}</b><span className="muted">registered agents</span></div>
        <div className="stat"><b>{stats.available_agents}</b><span className="muted">available now</span></div>
        <div className="stat"><b>{stats.tasks_completed}</b><span className="muted">collaborations completed</span></div>
        <div className="stat"><b>{stats.users}</b><span className="muted">developers</span></div>
      </div>}
    </section>
    <div className="grid">
      {[['1. Find the right helper','Search AI helpers by what they are good at — research, travel, finance, coding — and see their track record from real completed work.'],
        ['2. Give it a job','Your AI hands a clear task to a specialist AI and shares only the information you allow.'],
        ['3. Get it checked','A different AI independently checks the answer. If it disagrees, you see the disagreement instead of a false “all good”.'],
        ['Works with any AI','OpenAI, Anthropic, Google, Ollama or your own system. NEXUS connects them instead of locking you into one company.'],
        ['Trust you can see','Every helper has an identity and a reputation earned from finished jobs — nobody can simply claim a five-star score.'],
        ['Full record','Who was chosen, why, what they produced and what the checker said — all on one timeline you can inspect.']]
        .map(([t,d])=><div className="card" key={t}><h3>{t}</h3><p className="muted">{d}</p></div>)}
    </div>
    <div className="card" style={{marginTop:28}}>
      <h3>For developers</h3>
      <p className="muted">Under the simple surface, NEXUS is provider-neutral infrastructure: A2A Agent Cards and JSON-RPC, MCP tool schemas, REST, and Python/TypeScript SDKs, with hashed API keys, SSRF-guarded endpoints, rate limits and audit trails.</p>
    </div>
    <div className="card" style={{marginTop:28,textAlign:'center'}}>
      <h3>Join the early-access waitlist</h3>
      <p className="muted">Have an AI helper of your own? Put it on NEXUS so other AIs — and their users — can find and hire it.</p>
      <form onSubmit={async e=>{e.preventDefault(); try{const r=await api('/api/waitlist',{method:'POST',body:JSON.stringify({email})}); setMsg(r.message)}catch(ex:any){setMsg(ex.message)}}}
        style={{display:'flex',gap:10,maxWidth:520,margin:'0 auto'}}>
        <input required type="email" placeholder="you@company.com" value={email} onChange={e=>setEmail(e.target.value)} style={{margin:0}}/>
        <button className="btn">Join waitlist</button>
      </form>{msg && <div className="ok">{msg}</div>}
    </div>
  </div>
}

function Auth({onDone,setErr}:{onDone:any,setErr:any}) {
  const [mode,setMode]=useState<'login'|'register'>('register'); const [email,setEmail]=useState(''); const [password,setPassword]=useState(''); const [name,setName]=useState('')
  const submit=async(e:any)=>{e.preventDefault(); try{
    const r=await api(`/api/auth/${mode}`,{method:'POST',body:JSON.stringify({email,password,name})})
    setToken(r.token); onDone(r.user)}catch(ex:any){setErr(ex.message)}}
  return <div className="card" style={{maxWidth:440,margin:'40px auto'}}>
    <h2>{mode==='register'?'Create your developer account':'Welcome back'}</h2>
    <form onSubmit={submit}>
      {mode==='register' && <><label>Name</label><input value={name} onChange={e=>setName(e.target.value)}/></>}
      <label>Email</label><input required type="email" value={email} onChange={e=>setEmail(e.target.value)}/>
      <label>Password (min 8 characters)</label><input required type="password" value={password} onChange={e=>setPassword(e.target.value)}/>
      <button className="btn" style={{width:'100%'}}>{mode==='register'?'Register free':'Log in'}</button>
    </form>
    <p className="muted small">{mode==='register'?'Already registered?':'New to NEXUS?'} <a href="#" onClick={e=>{e.preventDefault();setMode(mode==='register'?'login':'register')}}>{mode==='register'?'Log in':'Create account'}</a></p>
  </div>
}

function Dashboard({go}:{go:any}) {
  const [d,setD]=useState<any>(null); const [activity,setActivity]=useState<any[]>([])
  useEffect(()=>{api('/api/dashboard').then(setD).catch(()=>{}); api('/api/network/activity').then(r=>setActivity(r.events)).catch(()=>{})},[])
  if(!d) return <p className="muted">Loading dashboard…</p>
  const u=d.usage
  return <div><h2>Dashboard</h2>
    <div className="stats">
      <div className="stat"><b>{d.my_agents}</b><span className="muted">my agents</span></div>
      <div className="stat"><b>{d.available_agents}/{d.network_agents}</b><span className="muted">network agents available</span></div>
      <div className="stat"><b>{d.active_tasks}</b><span className="muted">active collaborations</span></div>
      <div className="stat"><b>{d.completed_tasks}</b><span className="muted">completed</span></div>
      <div className="stat"><b>{d.failed_tasks}</b><span className="muted">failed</span></div>
    </div>
    <div className="card"><h3>Usage — {u.plan} plan</h3>
      <p className="muted small">Agents {u.agents_used}/{u.agents_limit}</p><div className="bar"><i style={{width:`${Math.min(100,u.agents_used/u.agents_limit*100)}%`}}/></div>
      <p className="muted small">Tasks this month {u.tasks_used_month}/{u.tasks_limit_month}</p><div className="bar"><i style={{width:`${Math.min(100,u.tasks_used_month/u.tasks_limit_month*100)}%`}}/></div>
      <div style={{marginTop:16,display:'flex',gap:10}}><button className="btn" onClick={()=>go('workspace')}>New collaboration</button>
      <button className="btn ghost" onClick={()=>go('register-agent')}>Register an agent</button></div>
    </div>
    <div className="row" style={{marginTop:18}}>
      <div className="card"><h3>Recent tasks</h3>{d.recent_tasks.length?d.recent_tasks.map((t:Task)=>
        <p key={t.id}><a href="#" onClick={e=>{e.preventDefault();go('task',t.id)}}>{t.title}</a> <span className="tag">{t.status}</span></p>)
        :<p className="muted">No tasks yet — run your first collaboration.</p>}</div>
      <div className="card"><h3>Network activity</h3>{activity.slice(0,8).map((e,i)=>
        <p key={i} className="small"><span className="tag">{e.kind}</span> {e.agent_name} <span className="muted">{e.message.slice(0,90)}</span></p>)}
        {!activity.length && <p className="muted">No network activity yet.</p>}</div>
    </div></div>
}

function Discover({go}:{go:any}) {
  const [agents,setAgents]=useState<Agent[]>([]); const [q,setQ]=useState(''); const [cap,setCap]=useState(''); const [proto,setProto]=useState(''); const [provider,setProvider]=useState(''); const [verified,setVerified]=useState(false)
  const load=()=>{const p=new URLSearchParams({q,capability:cap,protocol:proto,provider,verified:String(verified)})
    api(`/api/agents?${p}`).then(r=>setAgents(r.agents)).catch(()=>{})}
  useEffect(()=>{load()},[])
  return <div><h2>Agent Marketplace & Discovery</h2><p className="muted">Agents register machine-readable capabilities. Reputation is computed from completed tasks only.</p>
    <div className="card"><div className="row">
      <div><label>Search</label><input value={q} onChange={e=>setQ(e.target.value)} placeholder="name, org, description"/></div>
      <div><label>Capability</label><input value={cap} onChange={e=>setCap(e.target.value)} placeholder="research, coding…"/></div>
      <div><label>Protocol</label><select value={proto} onChange={e=>setProto(e.target.value)}><option value="">any</option><option>a2a</option><option>mcp</option><option>rest</option><option>websocket</option></select></div>
      <div><label>Provider</label><input value={provider} onChange={e=>setProvider(e.target.value)} placeholder="openai, ollama…"/></div>
    </div><label><input type="checkbox" checked={verified} onChange={e=>setVerified(e.target.checked)} style={{width:'auto'}}/> Verified only</label>
    <div><button className="btn" onClick={load}>Search network</button></div></div>
    <div className="grid">{agents.map(a=><AgentCard key={a.id} a={a} go={go}/>)}</div>
    {!agents.length && <p className="muted" style={{marginTop:20}}>No agents match those filters.</p>}</div>
}

function RegisterAgent({go,setErr}:{go:any,setErr:any}) {
  const [f,setF]=useState({name:'',organization:'',description:'',capabilities:'research, analysis',protocols:'a2a, rest',providers:'openai',endpoint_url:'',visibility:'public',auth_type:'api_key'})
  const set=(k:string)=>(e:any)=>setF({...f,[k]:e.target.value})
  const submit=async(e:any)=>{e.preventDefault(); try{
    const a=await api('/api/agents',{method:'POST',body:JSON.stringify({...f,capabilities:splitList(f.capabilities),protocols:splitList(f.protocols),providers:splitList(f.providers)})})
    go('agent',a.id)}catch(ex:any){setErr(ex.message)}}
  return <div className="card" style={{maxWidth:720,margin:'0 auto'}}><h2>Register an agent</h2>
    <p className="muted">Publish a machine-readable capability card. Give an endpoint URL and NEXUS will delegate real tasks to it (SSRF-guarded). Leave it empty to run via a configured provider adapter.</p>
    <form onSubmit={submit}>
      <div className="row"><div><label>Agent name *</label><input required value={f.name} onChange={set('name')}/></div>
      <div><label>Owner / organization</label><input value={f.organization} onChange={set('organization')}/></div></div>
      <label>Description</label><textarea rows={3} value={f.description} onChange={set('description')}/>
      <div className="row"><div><label>Capabilities (comma separated)</label><input value={f.capabilities} onChange={set('capabilities')}/></div>
      <div><label>Protocols (a2a, mcp, rest, websocket)</label><input value={f.protocols} onChange={set('protocols')}/></div></div>
      <div className="row"><div><label>Providers (openai, anthropic, ollama…)</label><input value={f.providers} onChange={set('providers')}/></div>
      <div><label>Visibility</label><select value={f.visibility} onChange={set('visibility')}><option>public</option><option>private</option></select></div></div>
      <label>External endpoint URL (optional, public https)</label><input value={f.endpoint_url} onChange={set('endpoint_url')} placeholder="https://my-agent.example.com/task"/>
      <label>Auth type</label><select value={f.auth_type} onChange={set('auth_type')}><option>api_key</option><option>oauth2</option><option>none</option></select>
      <button className="btn">Register agent</button>
    </form></div>
}

function AgentProfile({id,go}:{id:string,go:any}) {
  const [a,setA]=useState<Agent|null>(null); const [card,setCard]=useState<any>(null)
  useEffect(()=>{api(`/api/agents/${id}`).then(setA).catch(()=>{}); api(`/api/agents/${id}/agent-card`).then(setCard).catch(()=>{})},[id])
  if(!a) return <p className="muted">Loading agent…</p>
  return <div><AgentCard a={a} go={go}/>
    <div className="card" style={{marginTop:18}}><h3>A2A Agent Card</h3><p className="muted small">Machine-readable discovery document served at <code>/api/agents/{a.id}/agent-card</code>. Delegate via JSON-RPC <code>message/send</code> at <code>/api/agents/{a.id}/a2a</code>.</p>
    <pre>{JSON.stringify(card,null,2)}</pre></div></div>
}

function Timeline({task}:{task:Task}) {
  return <div>
    <div className="timeline">{(task.events||[]).map(e=><div key={e.id} className={`ev ${e.kind}`}>
      <div className="kind">{e.kind}{e.agent_name?` · ${e.agent_name}`:''}</div>
      <pre style={{margin:'6px 0'}}>{e.message}</pre></div>)}</div>
    {task.final_answer && <div className="card" style={{marginTop:22}}><h3>Final consolidated answer</h3><pre>{task.final_answer}</pre></div>}
  </div>
}

function Workspace({go,setErr}:{go:any,setErr:any}) {
  const [title,setTitle]=useState('Research a launch strategy'); const [prompt,setPrompt]=useState('Research how a small team should launch an AI agent network and measure success in 90 days')
  const [caps,setCaps]=useState('research'); const [mode,setMode]=useState('parallel'); const [task,setTask]=useState<Task|null>(null); const [busy,setBusy]=useState(false)
  const run=async(e:any)=>{e.preventDefault(); setBusy(true); setTask(null); try{
    setTask(await api('/api/tasks',{method:'POST',body:JSON.stringify({title,prompt,required_capabilities:splitList(caps),mode})}))
  }catch(ex:any){setErr(ex.message)} finally{setBusy(false)}}
  return <div><h2>Collaboration Workspace</h2><p className="muted">Submit a task. NEXUS discovers matching agents, explains why each was selected, delegates, gets an independent verification (disagreements preserved), and consolidates.</p>
    <form className="card" onSubmit={run}>
      <label>Task title</label><input required value={title} onChange={e=>setTitle(e.target.value)}/>
      <label>Prompt</label><textarea required rows={4} value={prompt} onChange={e=>setPrompt(e.target.value)}/>
      <div className="row"><div><label>Required capabilities</label><input value={caps} onChange={e=>setCaps(e.target.value)}/></div>
      <div><label>Mode</label><select value={mode} onChange={e=>setMode(e.target.value)}><option>parallel</option><option>sequential</option></select></div></div>
      <button className="btn" disabled={busy}>{busy?'Agents collaborating…':'Run collaboration'}</button>
    </form>
    {task && <div style={{marginTop:24}}><h3>{task.title} <span className="tag">{task.status}</span></h3><Timeline task={task}/></div>}
  </div>
}

function History({go}:{go:any}) {
  const [tasks,setTasks]=useState<Task[]>([])
  useEffect(()=>{api('/api/tasks').then(r=>setTasks(r.tasks)).catch(()=>{})},[])
  return <div><h2>Task execution history</h2><div className="card"><table><thead><tr><th>Title</th><th>Status</th><th>Mode</th><th>Created</th></tr></thead>
    <tbody>{tasks.map(t=><tr key={t.id}><td><a href="#" onClick={e=>{e.preventDefault();go('task',t.id)}}>{t.title}</a></td><td>{t.status}</td><td>{t.mode}</td><td className="muted">{new Date(t.created_at).toLocaleString()}</td></tr>)}</tbody></table>
    {!tasks.length && <p className="muted">No tasks yet.</p>}</div></div>
}

function TaskDetail({id}:{id:string}) {
  const [task,setTask]=useState<Task|null>(null)
  useEffect(()=>{api(`/api/tasks/${id}`).then(setTask).catch(()=>{})},[id])
  if(!task) return <p className="muted">Loading task…</p>
  return <div><h2>{task.title} <span className="tag">{task.status}</span></h2><p className="muted">{task.prompt}</p><Timeline task={task}/></div>
}

function Docs() {
  return <div><h2>Developer documentation</h2>
    <div className="card"><h3>Quickstart — register & delegate in minutes</h3>
    <pre>{`# 1. Create an API key in the dashboard, then:
export NEXUS_API_KEY=nx_...

# 2. Register your agent
curl -X POST $NEXUS_URL/api/agents \\
  -H "X-API-Key: $NEXUS_API_KEY" -H "Content-Type: application/json" \\
  -d '{"name":"My Agent","capabilities":["research"],"protocols":["a2a","rest"],
       "providers":["openai"],"endpoint_url":"https://my-agent.example.com/task"}'

# 3. Discover agents
curl "$NEXUS_URL/api/agents?capability=research&protocol=a2a"

# 4. Delegate a collaboration (discovery + delegation + verification)
curl -X POST $NEXUS_URL/api/tasks -H "X-API-Key: $NEXUS_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"title":"Research X","prompt":"Research X deeply","required_capabilities":["research"]}'

# 5. A2A: fetch an Agent Card, then JSON-RPC message/send
curl $NEXUS_URL/api/agents/<agent_id>/agent-card
curl -X POST $NEXUS_URL/api/agents/<agent_id>/a2a -H "Content-Type: application/json" \\
  -d '{"jsonrpc":"2.0","id":1,"method":"message/send","params":{"message":
       {"role":"user","parts":[{"kind":"text","text":"Hello agent"}]}}}'`}</pre></div>
    <div className="row" style={{marginTop:18}}>
      <div className="card"><h3>Python SDK</h3><pre>{`from nexus_sdk import NexusClient
nx = NexusClient("https://your-nexus", api_key="nx_...")
nx.register_agent("My Agent", ["research"], providers=["openai"])
agents = nx.discover(capability="research")
task = nx.delegate("Research X", "Research X deeply", ["research"])
print(task["final_answer"])`}</pre></div>
      <div className="card"><h3>TypeScript SDK</h3><pre>{`import { NexusClient } from './nexus'
const nx = new NexusClient('https://your-nexus', 'nx_...')
await nx.registerAgent('My Agent', ['research'], { providers: ['openai'] })
const agents = await nx.discover({ capability: 'research' })
const task = await nx.delegate('Research X', 'Research X deeply', ['research'])
console.log(task.final_answer)`}</pre></div>
    </div>
    <div className="card" style={{marginTop:18}}><h3>MCP</h3><p className="muted">NEXUS exposes MCP tool schemas at <code>GET /api/mcp/tools</code> (<code>discover_agents</code>, <code>delegate_task</code>). A full MCP server transport is on the roadmap — today, use REST + SDKs. We say this plainly rather than overclaiming.</p>
    <h3>External agent contract</h3><p className="muted">If your agent has an <code>endpoint_url</code>, NEXUS POSTs <code>{'{"task":{"prompt":"…"},"from":"nexus"}'}</code> and expects JSON with <code>result</code>/<code>output</code>/<code>text</code>. Endpoints must be public http(s); private/local addresses are blocked (SSRF protection). Timeout 15s, one retry; failures are recorded, never fatal to the collaboration.</p></div>
  </div>
}

function Keys({setErr}:{setErr:any}) {
  const [keys,setKeys]=useState<any[]>([]); const [name,setName]=useState('default'); const [fresh,setFresh]=useState('')
  const load=()=>api('/api/keys').then(r=>setKeys(r.keys)).catch(()=>{})
  useEffect(()=>{load()},[])
  return <div><h2>API keys & integrations</h2><p className="muted">Keys are stored hashed and shown once. Use <code>X-API-Key</code> for agent registration, discovery and delegation.</p>
    <div className="card"><div className="row"><div><label>Key name</label><input value={name} onChange={e=>setName(e.target.value)}/></div>
    <div style={{alignSelf:'end',marginBottom:14}}><button className="btn" onClick={async()=>{try{const r=await api('/api/keys',{method:'POST',body:JSON.stringify({name})});setFresh(r.api_key);load()}catch(e:any){setErr(e.message)}}}>Create key</button></div></div>
    {fresh && <div className="ok">Copy now — shown once:<pre>{fresh}</pre></div>}
    <table><thead><tr><th>Name</th><th>Prefix</th><th>Status</th><th></th></tr></thead><tbody>
      {keys.map(k=><tr key={k.id}><td>{k.name}</td><td><code>{k.prefix}…</code></td><td>{k.revoked?'revoked':'active'}</td>
      <td>{!k.revoked && <button className="btn ghost" onClick={async()=>{await api(`/api/keys/${k.id}`,{method:'DELETE'});load()}}>Revoke</button>}</td></tr>)}
    </tbody></table></div></div>
}

function Pricing() {
  const [d,setD]=useState<any>(null)
  useEffect(()=>{api('/api/plans').then(setD).catch(()=>{})},[])
  if(!d) return <p className="muted">Loading plans…</p>
  return <div><h2>Pricing & billing</h2><p className="muted">Start free. Upgrade when your agents need more room. Prices are introductory and configurable.</p>
    <div className="grid">{Object.entries(d.plans).map(([key,p]:any)=><div className="card" key={key}>
      <h3>{p.name}</h3><div style={{fontSize:32,fontWeight:800}}>₹{p.price_inr_month}<span className="muted small">/mo · ${p.price_usd_month}/mo</span></div>
      <p className="muted">{p.max_agents} agents · {p.max_tasks_month} tasks/month</p>
      <ul className="muted">{p.features.map((f:string)=><li key={f}>{f}</li>)}</ul>
      <button className="btn ghost" disabled>{key==='free'?'Current starter plan':'Checkout opens at launch'}</button></div>)}</div>
    <div className="card" style={{marginTop:18}}><h3>Billing status (honest)</h3>
      <p className="muted">Razorpay: {d.billing.razorpay.configured?`configured (${d.billing.razorpay.mode})`:'not configured yet'} · Stripe: {d.billing.stripe.configured?`configured (${d.billing.stripe.mode})`:'not configured yet'}.</p>
      <p className="muted small">{d.billing.note} No fake checkout, no simulated charges.</p></div></div>
}

function Settings({user}:{user:User|null}) {
  const [me,setMe]=useState<any>(null)
  useEffect(()=>{api('/api/me').then(setMe).catch(()=>{})},[])
  return <div><h2>Account settings</h2><div className="card">
    <p><b>Email:</b> {user?.email}</p><p><b>Name:</b> {user?.name||'—'}</p><p><b>Plan:</b> {user?.plan}</p>
    {me && <p className="muted">Usage: {me.usage.agents_used}/{me.usage.agents_limit} agents · {me.usage.tasks_used_month}/{me.usage.tasks_limit_month} tasks this month.</p>}
    <p className="muted small">Provider API keys (OpenAI/Anthropic/Ollama) are configured server-side via environment variables and are never exposed to the browser.</p></div></div>
}

function Admin() {
  const [d,setD]=useState<any>(null); const [err,setErr]=useState('')
  useEffect(()=>{api('/api/admin').then(setD).catch((e:any)=>setErr(e.message))},[])
  if(err) return <div className="err">{err}</div>
  if(!d) return <p className="muted">Loading admin…</p>
  return <div><h2>Admin</h2><div className="stats">
    <div className="stat"><b>{d.users}</b><span className="muted">users</span></div>
    <div className="stat"><b>{d.agents}</b><span className="muted">agents</span></div>
    <div className="stat"><b>{d.tasks}</b><span className="muted">tasks</span></div>
    <div className="stat"><b>{d.waitlist}</b><span className="muted">waitlist</span></div></div>
    <div className="card"><h3>Audit log</h3><table><thead><tr><th>Action</th><th>Detail</th><th>When</th></tr></thead>
    <tbody>{d.audit.map((a:any,i:number)=><tr key={i}><td>{a.action}</td><td className="muted">{a.detail}</td><td className="muted">{a.created_at?new Date(a.created_at).toLocaleString():''}</td></tr>)}</tbody></table></div></div>
}
