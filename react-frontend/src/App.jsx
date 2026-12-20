import React, { useEffect, useState } from 'react';
import ChatInterface from './components/ChatInterface';
import TelemetryDashboard from './components/TelemetryDashboard';
import { Activity, ShieldAlert, Cpu } from 'lucide-react';
import { getHealth } from './services/api';
import './App.css';

function App() {
  const [health, setHealth] = useState({
    state: 'checking',
    mode: null,
    provider: null,
    modelName: null,
    npuAvailable: false,
  });

  useEffect(() => {
    let cancelled = false;
    let timeoutId;

    const checkHealth = async () => {
      try {
        const data = await getHealth();
        if (cancelled) return;
        const mode = data?.mode || (data?.mock_mode ? 'mock' : 'hardware');
        setHealth({
          state: 'online',
          mode,
          provider: data?.provider || null,
          modelName: data?.model_name || null,
          npuAvailable: Boolean(data?.npu_available),
        });
      } catch {
        if (cancelled) return;
        setHealth({ state: 'offline', mode: null, provider: null, modelName: null, npuAvailable: false });
      } finally {
        if (!cancelled) {
          timeoutId = setTimeout(checkHealth, 10000);
        }
      }
    };

    checkHealth();
    return () => {
      cancelled = true;
      clearTimeout(timeoutId);
    };
  }, []);

  const badgeLabel =
    health.state === 'checking'
      ? 'Checking backend...'
      : health.state === 'offline'
        ? 'Backend Offline'
        : health.mode === 'mock'
          ? 'Mock Mode (explicit)'
          : health.mode === 'unavailable'
            ? 'No Provider Ready'
            : `${health.provider || 'hardware'}: ${health.modelName || 'ready'}`;

  const dotStyle =
    health.state === 'offline' || health.mode === 'unavailable'
      ? { backgroundColor: '#ff4d4f' }
      : health.mode === 'mock'
        ? { backgroundColor: '#faad14' }
        : undefined;

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header glass-panel">
        <div className="logo-container">
          <ShieldAlert className="logo-icon" size={28} />
          <h1 className="logo-text">Aegis-8645 <span>DevOps</span></h1>
        </div>
        <div className="header-status">
          <div className={`status-badge ${health.state === 'online' ? 'pulse' : ''}`}>
            <span className="status-dot" style={dotStyle}></span>
            {badgeLabel}
          </div>
        </div>
      </header>

      {/* Main Content Layout */}
      <main className="app-main">
        {/* Left Column: AI Agent Interface */}
        <section className="agent-section glass-panel animate-fade-in">
          <div className="section-header">
            <Activity size={20} className="text-accent" />
            <h2>Root Cause Analyzer</h2>
          </div>
          <ChatInterface />
        </section>

        {/* Right Column: Telemetry & Hardware Stats */}
        <section className="telemetry-section glass-panel animate-fade-in" style={{ animationDelay: '0.1s' }}>
          <div className="section-header">
            <Cpu size={20} className="text-accent" />
            <h2>NPU Telemetry</h2>
          </div>
          <TelemetryDashboard />
        </section>
      </main>
    </div>
  );
}

export default App;
