import { useEffect, useState } from 'react';
import { Bot, Brain, Cpu, FileText, Home, Image, MessageSquare, Plug, Send, Sparkles } from 'lucide-react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

interface HealthData {
  status: string;
  ollama: { connected: boolean; models: string[] };
  mcp_active_processes: number;
}

interface AgentItem {
  id: string;
  name: string;
  role: string;
  model: string;
  enabled: number;
}

interface SkillItem {
  id: string;
  name: string;
  description: string;
}

interface MemoryItem {
  id: number;
  memory_type: string;
  title: string;
  content: string;
}

interface DocItem {
  id: number;
  filename: string;
  char_count: number;
}

interface AutomationItem {
  id: number;
  name: string;
  schedule: string;
  action_prompt: string;
  enabled: number;
}

interface MCPServerItem {
  mcp_id: string;
  display_name: string;
  enabled: boolean;
  status: string;
}

const API_BASE = window.location.origin;

export function App() {
  const [tab, setTab] = useState<'home' | 'chat' | 'agents' | 'knowledge' | 'memory' | 'skills' | 'automation' | 'photos' | 'mcp'>('home');
  const [health, setHealth] = useState<HealthData | null>(null);
  const [selectedModel, setSelectedModel] = useState('qwen3.5:4b');
  const [selectedAgent, setSelectedAgent] = useState('main-assistant');
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);

  const [agents, setAgents] = useState<AgentItem[]>([]);
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [weather, setWeather] = useState<{ region: string; temperature: number; outfit: string } | null>(null);
  const [automations, setAutomations] = useState<AutomationItem[]>([]);
  const [mcpServers, setMcpServers] = useState<MCPServerItem[]>([]);
  const [autoName, setAutoName] = useState('');
  const [autoSchedule, setAutoSchedule] = useState('0 9 * * *');
  const [autoPrompt, setAutoPrompt] = useState('');
  const [photoGroups, setPhotoGroups] = useState<Record<string, { id: number; filename: string; photo_date: string }[]>>({});
  const [geminiKey, setGeminiKey] = useState(() => localStorage.getItem('my_ai_studio_gemini_key') || '');
  const [memTitle, setMemTitle] = useState('');
  const [memContent, setMemContent] = useState('');
  const [docName, setDocName] = useState('');
  const [docContent, setDocContent] = useState('');

  useEffect(() => {
    fetch(`${API_BASE}/api/health`)
      .then((r) => r.json())
      .then((data: HealthData) => {
        setHealth(data);
        if (data.ollama.models.length > 0) {
          const localModels = data.ollama.models.filter((m) => !m.includes(':cloud'));
          const fast = localModels.find((m) => m.includes('4b') || m.includes('7b'));
          setSelectedModel(fast || localModels[0] || data.ollama.models[0]);
        }
      })
      .catch(() => setHealth(null));

    fetch(`${API_BASE}/api/agents`).then((r) => r.json()).then((d) => setAgents(d.agents || [])).catch(() => {});
    fetch(`${API_BASE}/api/skills`).then((r) => r.json()).then((d) => setSkills(d.skills || [])).catch(() => {});
    fetch(`${API_BASE}/api/memories`).then((r) => r.json()).then((d) => setMemories(d.memories || [])).catch(() => {});
    fetch(`${API_BASE}/api/knowledge`).then((r) => r.json()).then((d) => setDocs(d.documents || [])).catch(() => {});
    fetch(`${API_BASE}/api/weather`).then((r) => r.ok ? r.json() : null).then((w) => setWeather(w)).catch(() => {});
    fetch(`${API_BASE}/api/automations`).then((r) => r.json()).then((d) => setAutomations(d.automations || [])).catch(() => {});
    fetch(`${API_BASE}/api/mcp/status`).then((r) => r.json()).then((d) => setMcpServers(d.servers || [])).catch(() => {});
    fetch(`${API_BASE}/api/photos`).then((r) => r.json()).then((d) => setPhotoGroups(d.groups || {})).catch(() => {});
  }, []);

  async function sendMessage(e: React.FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    const nextHistory = [...messages, { role: 'user' as const, content: text }];
    setMessages([...nextHistory, { role: 'assistant', content: '' }]);
    setInput('');
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          model: selectedModel,
          agent_id: selectedAgent,
          gemini_api_key: selectedModel === 'gemini-api' ? geminiKey : undefined,
          history: messages.slice(-6),
        }),
      });
      const reader = res.body?.getReader();
      const decoder = new TextDecoder();
      if (!reader) return;

      let acc = '';
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        for (const line of chunk.split('\n')) {
          if (!line.startsWith('data: ')) continue;
          const payload = JSON.parse(line.slice(6));
          if (payload.type === 'token') {
            acc += payload.content;
            setMessages([...nextHistory, { role: 'assistant', content: acc }]);
          } else if (payload.type === 'error') {
            setMessages([...nextHistory, { role: 'assistant', content: `⚠️ ${payload.message}` }]);
          }
        }
      }
    } catch {
      setMessages([...nextHistory, { role: 'assistant', content: '⚠️ 백엔드 서버에 연결할 수 없습니다.' }]);
    } finally {
      setLoading(false);
    }
  }

  async function addMemoryItem(e: React.FormEvent) {
    e.preventDefault();
    if (!memTitle.trim() || !memContent.trim()) return;
    const res = await fetch(`${API_BASE}/api/memories`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ memory_type: 'long', title: memTitle, content: memContent }),
    });
    if (res.ok) {
      const created = await res.json();
      setMemories([created, ...memories]);
      setMemTitle('');
      setMemContent('');
    }
  }

  async function addDocumentItem(e: React.FormEvent) {
    e.preventDefault();
    if (!docName.trim() || !docContent.trim()) return;
    const res = await fetch(`${API_BASE}/api/knowledge`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: docName, content: docContent }),
    });
    if (res.ok) {
      const created = await res.json();
      setDocs([created, ...docs.filter((d) => d.id !== created.id)]);
      setDocName('');
      setDocContent('');
    }
  }

  async function addAutomationItem(e: React.FormEvent) {
    e.preventDefault();
    if (!autoName.trim() || !autoPrompt.trim()) return;
    const res = await fetch(`${API_BASE}/api/automations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: autoName, schedule: autoSchedule, action_prompt: autoPrompt }),
    });
    if (res.ok) {
      const created = await res.json();
      setAutomations([created, ...automations]);
      setAutoName('');
      setAutoPrompt('');
    }
  }

  async function toggleMcpServer(mcpId: string, enabled: boolean) {
    const res = await fetch(`${API_BASE}/api/mcp/${mcpId}/toggle?enabled=${enabled}`, { method: 'POST' });
    if (res.ok) {
      setMcpServers(mcpServers.map((s) => (s.mcp_id === mcpId ? { ...s, enabled, status: enabled ? 'OFF' : 'DISABLED' } : s)));
    }
  }

  async function uploadPhotos(e: React.ChangeEvent<HTMLInputElement>) {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) formData.append('files', files[i]);
    const res = await fetch(`${API_BASE}/api/photos/upload`, { method: 'POST', body: formData });
    if (res.ok) {
      const refreshed = await fetch(`${API_BASE}/api/photos`).then((r) => r.json());
      setPhotoGroups(refreshed.groups || {});
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">MY AI STUDIO</div>
        <button className={`nav-item ${tab === 'home' ? 'active' : ''}`} onClick={() => setTab('home')}><Home size={18} /> 홈</button>
        <button className={`nav-item ${tab === 'chat' ? 'active' : ''}`} onClick={() => setTab('chat')}><MessageSquare size={18} /> AI 채팅</button>
        <button className={`nav-item ${tab === 'agents' ? 'active' : ''}`} onClick={() => setTab('agents')}><Bot size={18} /> 에이전트</button>
        <button className={`nav-item ${tab === 'memory' ? 'active' : ''}`} onClick={() => setTab('memory')}><Brain size={18} /> 개인 기억</button>
        <button className={`nav-item ${tab === 'knowledge' ? 'active' : ''}`} onClick={() => setTab('knowledge')}><FileText size={18} /> 개인 지식</button>
        <button className={`nav-item ${tab === 'skills' ? 'active' : ''}`} onClick={() => setTab('skills')}><Sparkles size={18} /> Skills</button>
        <button className={`nav-item ${tab === 'automation' ? 'active' : ''}`} onClick={() => setTab('automation')}><Cpu size={18} /> 자동화</button>
        <button className={`nav-item ${tab === 'photos' ? 'active' : ''}`} onClick={() => setTab('photos')}><Image size={18} /> 사진 정리</button>
        <button className={`nav-item ${tab === 'mcp' ? 'active' : ''}`} onClick={() => setTab('mcp')}><Plug size={18} /> MCP (기본 OFF)</button>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <strong>MY AI STUDIO v1.0</strong>
          <div style={{ display: 'flex', gap: 10 }}>
            {weather && (
              <span className="status-pill">
                {weather.region} {weather.temperature}°C · {weather.outfit}
              </span>
            )}
            <span className="status-pill">
              <span className={`dot ${health?.ollama.connected ? 'ok' : 'warn'}`} />
              Ollama: {health?.ollama.connected ? '연결됨' : '미연결'}
            </span>
            <span className="status-pill">
              <span className={`dot ${health?.mcp_active_processes === 0 ? 'off' : 'ok'}`} />
              MCP 활성: {health?.mcp_active_processes ?? 0}개
            </span>
          </div>
        </header>

        <main className="content">
          {(tab === 'home' || tab === 'chat') && (
            <section className="hero-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10, marginBottom: 12 }}>
                <h1 style={{ margin: 0 }}>무엇을 도와드릴까요?</h1>
                <div style={{ display: 'flex', gap: 8 }}>
                  <select
                    value={selectedAgent}
                    onChange={(e) => setSelectedAgent(e.target.value)}
                    style={{ padding: '6px 10px', borderRadius: 10, border: '1px solid rgba(82,119,232,0.25)', background: '#fff' }}
                  >
                    {agents.map((a) => (
                      <option key={a.id} value={a.id}>{a.name}</option>
                    ))}
                  </select>
                  <select
                    value={selectedModel}
                    onChange={(e) => setSelectedModel(e.target.value)}
                    style={{ padding: '6px 10px', borderRadius: 10, border: '1px solid rgba(82,119,232,0.25)', background: '#fff' }}
                  >
                    {(health?.ollama.models.length ? health.ollama.models : [selectedModel]).map((m) => (
                      <option key={m} value={m}>{m}</option>
                    ))}
                    <option value="gemini-api">Gemini API (외부)</option>
                  </select>
                </div>
              </div>
              {selectedModel === 'gemini-api' && (
                <div style={{ marginBottom: 12, display: 'flex', gap: 8, alignItems: 'center' }}>
                  <input
                    type="password"
                    value={geminiKey}
                    onChange={(e) => {
                      setGeminiKey(e.target.value);
                      localStorage.setItem('my_ai_studio_gemini_key', e.target.value);
                    }}
                    placeholder="Gemini API 키 입력 (브라우저에만 저장됨)"
                    style={{ flex: 1, padding: '8px 12px', borderRadius: 10, border: '1px solid rgba(82,119,232,0.25)' }}
                  />
                </div>
              )}
              <div className="chat-box">
                <div className="messages">
                  {messages.length === 0 && (
                    <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
                      로컬 AI 모델({selectedModel})과 대화를 시작해보세요. MCP는 기본 OFF 상태로 유지됩니다.
                    </p>
                  )}
                  {messages.map((m, idx) => (
                    <div key={idx} className={`msg ${m.role}`}>{m.content || '...'}</div>
                  ))}
                </div>
                <form className="input-row" onSubmit={sendMessage}>
                  <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="메시지를 입력하세요..." disabled={loading} />
                  <button className="btn-primary" type="submit" disabled={loading}><Send size={16} /> 전송</button>
                </form>
              </div>
            </section>
          )}

          {tab === 'home' && (
            <section className="grid-cards">
              <div className="card"><h3><Bot size={16} /> 전문 에이전트</h3><p>{agents.length}개 등록됨</p></div>
              <div className="card"><h3><Cpu size={16} /> 로컬 AI 상태</h3><p>{health?.ollama.connected ? `모델 ${health.ollama.models.length}개` : 'Ollama 대기 중'}</p></div>
              <div className="card"><h3><Plug size={16} /> MCP On-Demand</h3><p>실행 중: {health?.mcp_active_processes ?? 0}개 (정상)</p></div>
            </section>
          )}

          {tab === 'agents' && (
            <section className="grid-cards">
              {agents.map((a) => (
                <div key={a.id} className="card">
                  <h3>{a.name}</h3>
                  <p>{a.role}</p>
                  <p style={{ marginTop: 8, fontSize: 12 }}>모델: {a.model}</p>
                </div>
              ))}
            </section>
          )}

          {tab === 'memory' && (
            <section className="hero-card">
              <h1>개인 기억 (장기 기억)</h1>
              <form className="input-row" onSubmit={addMemoryItem} style={{ marginBottom: 16 }}>
                <input value={memTitle} onChange={(e) => setMemTitle(e.target.value)} placeholder="제목" />
                <input value={memContent} onChange={(e) => setMemContent(e.target.value)} placeholder="기억할 내용" />
                <button className="btn-primary" type="submit">저장</button>
              </form>
              <div className="grid-cards">
                {memories.map((m) => (
                  <div key={m.id} className="card"><h3>{m.title}</h3><p>{m.content}</p></div>
                ))}
              </div>
            </section>
          )}

          {tab === 'knowledge' && (
            <section className="hero-card">
              <h1>개인 지식 (로컬 RAG)</h1>
              <form className="input-row" onSubmit={addDocumentItem} style={{ marginBottom: 16 }}>
                <input value={docName} onChange={(e) => setDocName(e.target.value)} placeholder="문서명 (예: notes.md)" />
                <input value={docContent} onChange={(e) => setDocContent(e.target.value)} placeholder="문서 본문" />
                <button className="btn-primary" type="submit">등록</button>
              </form>
              <div className="grid-cards">
                {docs.map((d) => (
                  <div key={d.id} className="card"><h3>{d.filename}</h3><p>{d.char_count}자 저장됨</p></div>
                ))}
              </div>
            </section>
          )}

          {tab === 'skills' && (
            <section className="grid-cards">
              {skills.map((s) => (
                <div key={s.id} className="card"><h3>{s.name}</h3><p>{s.description}</p></div>
              ))}
            </section>
          )}

          {tab === 'automation' && (
            <section className="hero-card">
              <h1>자동화 관리</h1>
              <form className="input-row" onSubmit={addAutomationItem} style={{ marginBottom: 16 }}>
                <input value={autoName} onChange={(e) => setAutoName(e.target.value)} placeholder="작업명" />
                <input value={autoSchedule} onChange={(e) => setAutoSchedule(e.target.value)} placeholder="Cron (예: 0 9 * * *)" />
                <input value={autoPrompt} onChange={(e) => setAutoPrompt(e.target.value)} placeholder="실행할 AI 프롬프트" />
                <button className="btn-primary" type="submit">등록</button>
              </form>
              <div className="grid-cards">
                {automations.map((a) => (
                  <div key={a.id} className="card">
                    <h3>{a.name}</h3>
                    <p>주기: {a.schedule}</p>
                    <p style={{ marginTop: 6 }}>{a.action_prompt}</p>
                  </div>
                ))}
              </div>
            </section>
          )}

          {tab === 'photos' && (
            <section className="hero-card">
              <h1>사진 날짜별 자동 정리</h1>
              <p style={{ color: 'var(--text-secondary)', fontSize: 14, marginBottom: 12 }}>
                사진을 올리면 파일명/업로드 날짜 기준으로 <code>data/photos/YYYY-MM-DD/</code> 폴더에 자동 분류됩니다.
              </p>
              <input type="file" accept="image/*" multiple onChange={uploadPhotos} style={{ marginBottom: 20 }} />
              {Object.entries(photoGroups).map(([dateKey, items]) => (
                <div key={dateKey} style={{ marginBottom: 20 }}>
                  <h3 style={{ marginBottom: 10 }}>📅 {dateKey} ({items.length}장)</h3>
                  <div className="grid-cards">
                    {items.map((p) => (
                      <div key={p.id} className="card" style={{ padding: 12 }}>
                        <img
                          src={`${API_BASE}/api/photos/file/${p.id}`}
                          alt={p.filename}
                          style={{ width: '100%', height: 140, objectFit: 'cover', borderRadius: 12, marginBottom: 8 }}
                        />
                        <p style={{ fontSize: 12 }}>{p.filename}</p>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </section>
          )}

          {tab === 'mcp' && (
            <section className="hero-card">
              <h1>MCP On-Demand 정책</h1>
              <p style={{ color: 'var(--text-secondary)', fontSize: 14, marginBottom: 16 }}>
                모든 MCP는 기본적으로 OFF 상태(<code>startup_enabled: false</code>)를 유지하며, 작업에 필요한 시점에만 활성화됩니다.
              </p>
              <div className="grid-cards">
                {mcpServers.map((s) => (
                  <div key={s.mcp_id} className="card">
                    <h3>{s.display_name}</h3>
                    <p>상태: <strong>{s.status}</strong></p>
                    <button
                      className="btn-primary"
                      style={{ marginTop: 10, padding: '6px 12px', fontSize: 12 }}
                      onClick={() => toggleMcpServer(s.mcp_id, !s.enabled)}
                    >
                      {s.enabled ? '사용 금지(DISABLE)' : '사용 허용(OFF)'}
                    </button>
                  </div>
                ))}
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
