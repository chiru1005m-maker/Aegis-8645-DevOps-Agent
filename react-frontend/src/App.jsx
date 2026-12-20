import React, { useCallback, useEffect, useState } from 'react';
import ChatInterface from './components/ChatInterface';
import TelemetryDashboard from './components/TelemetryDashboard';
import { ShieldAlert, Cpu, RefreshCw } from 'lucide-react';
import { getHealth } from './services/api';
import './App.css';

function App() {
  const [health, setHealth] = useState({
    state: 'checking',
    mode: null,
    provider: null,
    modelName: null,
    simulated: false,
    npuAvailable: false,
  });
  const [telemetryStatus, setTelemetryStatus] = useState({
    state: 'connecting',
    lastUpdated: null,
  });
  const [refreshSignal, setRefreshSignal] = useState(0);
  const [isRefreshing, setIsRefreshing] = useState(false);

  const fetchHealth = useCallback(async () => {
    try {
      const data = await getHealth();
      const mode = data?.mode || (data?.mock_mode ? 'mock' : 'hardware');
      const simulated = Boolean(data?.simulated || data?.mock_mode || mode === 'mock');
      setHealth({
        state: 'online',
        mode,
        provider: data?.provider || null,
        modelName: data?.model_name || null,
        simulated,
        npuAvailable: Boolean(data?.npu_available),
      });
    } catch {
      setHealth({
        state: 'offline',
        mode: null,
        provider: null,
        modelName: null,
        simulated: false,
        npuAvailable: false,
      });
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    let timeoutId;

    const poll = async () => {
      await fetchHealth();
      if (!cancelled) {
        timeoutId = setTimeout(poll, 10000);
      }
    };

    poll();
    return () => {
      cancelled = true;
      clearTimeout(timeoutId);
    };
  }, [fetchHealth]);

  const handleTelemetryStatus = useCallback((status) => {
    setTelemetryStatus(status);
  }, []);

  const handleManualRefresh = async () => {
    if (isRefreshing) return;
    setIsRefreshing(true);
    setRefreshSignal((n) => n + 1);
    await fetchHealth();
    setTimeout(() => setIsRefreshing(false), 350);
  };

  const isOffline = health.state === 'offline' || health.mode === 'unavailable';
  const isSimulated = health.state === 'online' && health.simulated;
  const isChecking = health.state === 'checking';

  const badgeTone = isOffline
    ? 'badge-danger'
    : isSimulated
      ? 'badge-warning'
      : isChecking
        ? 'badge-neutral'
        : 'badge-success';

  const badgeLabel = isChecking
    ? 'Checking backend...'
    : health.state === 'offline'
      ? 'Backend Offline'
      : health.mode === 'unavailable'
        ? 'No Provider Ready'
        : isSimulated
          ? `${health.provider || 'mock'}: ${health.modelName || 'simulated'} (simulated)`
          : `${health.provider || 'hardware'}: ${health.modelName || 'ready'}`;

  const telemetryTone =
    telemetryStatus.state === 'live'
      ? 'live-dot-ok'
      : telemetryStatus.state === 'error'
        ? 'live-dot-err'
        : 'live-dot-wait';

  const telemetryLabel =
    telemetryStatus.state === 'live'
      ? 'Live'
      : telemetryStatus.state === 'error'
        ? 'Stale'
        : 'Polling';

  const formattedUpdated = telemetryStatus.lastUpdated
    ? telemetryStatus.lastUpdated.toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      })
    : null;

  const activeModelLabel = health.modelName || health.provider || 'local model';

  return (
    <div className="app-container">
      {/* Top Bar */}
      <header className="app-header glass-panel">
        <div className="logo-container">
          <div className="logo-mark">
            <ShieldAlert className="logo-icon" size={22} />
          </div>
          <h1 className="logo-text">
            Aegis-8645 <span>DevOps</span>
          </h1>
        </div>

        <div className="header-status">
          <div className={`status-badge ${badgeTone}`} title="Active inference provider and model">
            <span className="status-dot"></span>
            <span className="status-label">{badgeLabel}</span>
          </div>

          <div
            className="telemetry-pill"
            title={
              formattedUpdated
                ? `Last telemetry update: ${formattedUpdated}`
                : 'Waiting for telemetry response'
            }
          >
            <span className={`live-dot ${telemetryTone}`}></span>
            <span className="telemetry-pill-text">{telemetryLabel}</span>
            {formattedUpdated && (
              <span className="telemetry-pill-time tabular-nums">{formattedUpdated}</span>
            )}
          </div>

          <button
            type="button"
            className="refresh-btn"
            onClick={handleManualRefresh}
            disabled={isRefreshing}
            title="Refresh health & telemetry"
            aria-label="Refresh health and telemetry"
          >
            <RefreshCw size={15} className={isRefreshing ? 'spin-icon' : ''} />
          </button>
        </div>
      </header>

      {/* Main Content Layout */}
      <main className="app-main">
        {/* Left Column: AI Agent Interface */}
        <section className="agent-section glass-panel animate-fade-in">
          <ChatInterface activeModel={activeModelLabel} />
        </section>

        {/* Right Column: Telemetry & Hardware Stats */}
        <section
          className="telemetry-section glass-panel animate-fade-in"
          style={{ animationDelay: '0.08s' }}
        >
          <div className="section-header">
            <div className="section-title-group">
              <Cpu size={19} className="text-accent" />
              <h2>System &amp; NPU Telemetry</h2>
            </div>
            <span className="section-meta tabular-nums">2s poll</span>
          </div>
          <TelemetryDashboard
            onStatusChange={handleTelemetryStatus}
            refreshSignal={refreshSignal}
          />
        </section>
      </main>
    </div>
  );
}

export default App;
