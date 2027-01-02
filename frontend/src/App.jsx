import { useEffect, useState } from 'react';
import { BrowserRouter, Link, Route, Routes } from 'react-router-dom';
import ChatWidget from './components/chat/ChatWidget';
import AssistantPage from './pages/AssistantPage';
import api from './services/api';

function HomePage() {
  const [health, setHealth] = useState({ state: 'loading', data: null, error: null });

  useEffect(() => {
    api
      .get('/health')
      .then((res) => setHealth({ state: 'ok', data: res.data, error: null }))
      .catch((err) => setHealth({ state: 'error', data: null, error: err.message }));
  }, []);

  return (
    <main className="min-h-screen flex items-center justify-center p-6">
      <div className="max-w-md w-full bg-surface border border-outline rounded-xl p-6 space-y-4">
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center justify-center w-10 h-10 rounded-lg bg-primary text-on-primary">
            <span className="material-symbols-outlined">pedal_bike</span>
          </span>
          <div>
            <h1 className="font-headline text-xl font-bold text-on-surface">VeloYellow</h1>
            <p className="text-sm text-on-surface-variant">React + Vite + FastAPI + PostgreSQL</p>
          </div>
        </div>

        <div className="p-4 rounded-lg border border-outline bg-surface-container-high text-sm">
          {health.state === 'loading' && <p>Đang kiểm tra kết nối Backend & PostgreSQL...</p>}
          {health.state === 'ok' && (
            <p className="text-on-success-container font-semibold">
              Kết nối thành công — API: {health.data.status} | DB: {health.data.database}
            </p>
          )}
          {health.state === 'error' && (
            <p className="text-error font-semibold">Lỗi kết nối: {health.error}</p>
          )}
        </div>

        <Link
          to="/assistant"
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#0A843C] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#086c31]"
        >
          <span className="material-symbols-outlined text-lg">smart_toy</span>
          <span>Mở Trợ lý tư vấn AI (UC-03)</span>
        </Link>
      </div>
    </main>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/assistant" element={<AssistantPage />} />
      </Routes>
      <ChatWidget />
    </BrowserRouter>
  );
}

export default App;