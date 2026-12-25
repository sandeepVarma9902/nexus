/** NEXUS TypeScript SDK (MIT). Works in Node 18+ and browsers (fetch). */
export class NexusClient {
  constructor(private baseUrl = 'http://localhost:8000', private apiKey = '') {}
  private async call(method: string, path: string, body?: unknown): Promise<any> {
    const r = await fetch(this.baseUrl.replace(/\/$/, '') + path, {
      method, headers: { 'Content-Type': 'application/json', 'X-API-Key': this.apiKey },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
    const data = await r.json()
    if (!r.ok) throw new Error(data.detail || `NEXUS request failed (${r.status})`)
    return data
  }
  registerAgent(name: string, capabilities: string[], opts: Record<string, unknown> = {}) {
    return this.call('POST', '/api/agents', { name, capabilities, protocols: ['a2a', 'rest'], ...opts })
  }
  async discover(params: Record<string, string> = {}) {
    return (await this.call('GET', '/api/agents?' + new URLSearchParams(params))).agents
  }
  delegate(title: string, prompt: string, requiredCapabilities: string[] = [], mode = 'parallel') {
    return this.call('POST', '/api/tasks', { title, prompt, required_capabilities: requiredCapabilities, mode })
  }
  agentCard(agentId: string) { return this.call('GET', `/api/agents/${agentId}/agent-card`) }
}
