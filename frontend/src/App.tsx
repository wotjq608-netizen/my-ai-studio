import { useEffect, useState } from 'react';
import { Bot, Cpu, Home, MessageSquare, Plug, Send, Settings, Sparkles } from 'lucide-react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

interface HealthData {
  status: string;
  ollama: { connected: boolean; models: string[] };
  mcp_active_processes: number;
}

const API_BASE = 'http://127.0.0.1:8000';

export function App() {
  const [tab, setTab] = useState<'home' | 'chat' | 'mcp'>('home');
  const [health, setHealth] = useState<HealthData | null>(null);
  const [selectedModel, setSelectedModel] = useState('qwen2.5:7b');
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/api/health`)
      .then((r) => r.json())
      .then((data: HealthData) => {
        setHealth(data);
        if (data.ollama.models.length > 0) {
          setSelectedModel(data.ollama.models[0]);
        }
      })
      .catch(() => setHealth(null));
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
        body: JSON.stringify({ message: text, model: selectedModel, history: messages.slice(-6) }),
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

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">MY AI STUDIO</div>
        <button className={`nav-item ${tab === 'home' ? 'active' : ''}`} onClick={() => setTab('home')}>
          <Home size={18} /> 홈
        </button>
        <button className={`nav-item ${tab === 'chat' ? 'active' : ''}`} onClick={() => setTab('chat')}>
          <MessageSquare size={18} /> AI 채팅
        </button>
        <button className={`nav-item ${tab === 'mcp' ? 'active' : ''}`} onClick={() => setTab('mcp')}>
          <Plug size={18} /> MCP (기본 OFF)
        </button>
        <button className="nav-item" disabled>
          <Sparkles size={18} /> Skills (준비 중)
        </button>
        <button className="nav-item" disabled>
          <Settings size={18} /> 환경 설정
        </button>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <strong>{tab === 'home' ? '홈 대시보드' : tab === 'chat' ? 'AI 채팅' : 'MCP On-Demand 상태'}</strong>
          <div style={{ display: 'flex', gap: 10 }}>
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
          {tab !== 'mcp' && (
            <section className="hero-card">
              <h1>무엇을 도와드릴까요?</h1>
              <div className="chat-box">
                <div className="messages">
                  {messages.length === 0 && (
                    <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
                      로컬 AI 모델({selectedModel})과 대화를 시작해보세요. MCP는 기본 OFF 상태로 유지됩니다.
                    </p>
                  )}
                  {messages.map((m, idx) => (
                    <div key={idx} className={`msg ${m.role}`}>
                      {m.content || '...'}
                    </div>
                  ))}
                </div>
                <form className="input-row" onSubmit={sendMessage}>
                  <input
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="메시지를 입력하세요..."
                    disabled={loading}
                  />
                  <button className="btn-primary" type="submit" disabled={loading}>
                    <Send size={16} /> 전송
                  </button>
                </form>
              </div>
            </section>
          )}

          {tab === 'home' && (
            <section className="grid-cards">
              <div className="card">
                <h3><Bot size={16} /> 전문 에이전트</h3>
                <p>학습 · 업무 · 개발 · 데이터센터 · 자동화 비서 (PHASE 07에서 확장)</p>
              </div>
              <div className="card">
                <h3><Cpu size={16} /> 로컬 AI 상태</h3>
                <p>{health?.ollama.connected ? `사용 가능 모델 ${health.ollama.models.length}개` : 'Ollama 서버 대기 중 (localhost:11434)'}</p>
              </div>
              <div className="card">
                <h3><Plug size={16} /> MCP On-Demand</h3>
                <p>현재 실행 중인 MCP: {health?.mcp_active_processes ?? 0}개 (정상 기본 상태)</p>
              </div>
            </section>
          )}

          {tab === 'mcp' && (
            <section className="hero-card">
              <h1>MCP On-Demand 정책</h1>
              <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
                모든 MCP는 기본적으로 OFF 상태(<code>startup_enabled: false</code>)를 유지하며, 작업에 필요한 시점에만 활성화됩니다.
              </p>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
