export interface Agent { id:string; name:string; organization:string; description:string; capabilities:string[]; protocols:string[]; providers:string[]; endpoint_url:string; visibility:string; auth_type:string; verified:boolean; is_demo:boolean; available:boolean; language:string; reputation:number; tasks_completed:number; tasks_failed:number; owner_id:string|null }
export interface TaskEvent { id:string; kind:string; agent_name:string; message:string; data:any; created_at:string }
export interface Task { id:string; title:string; prompt:string; mode:string; status:string; required_capabilities:string[]; final_answer:string; created_at:string; events?:TaskEvent[] }
export interface User { id:string; email:string; name:string; plan:string; is_admin:boolean }

const token = () => localStorage.getItem('nexus_token') || ''
export async function api(path:string, opts:RequestInit={}):Promise<any> {
  const r = await fetch(path, { ...opts, headers: { 'Content-Type':'application/json', ...(token()?{Authorization:`Bearer ${token()}`}:{}), ...(opts.headers||{}) } })
  const data = await r.json().catch(()=>({}))
  if (!r.ok) throw new Error(data.detail || `Request failed (${r.status})`)
  return data
}
export const setToken = (t:string) => t ? localStorage.setItem('nexus_token', t) : localStorage.removeItem('nexus_token')
export const hasToken = () => !!token()
