import React, { useState, useEffect } from 'react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { getStats } from '../services/api';
import './TelemetryDashboard.css';

const TelemetryDashboard = () => {
  const [metrics, setMetrics] = useState([]);
  const [currentStats, setCurrentStats] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    let timeoutId;
    const controller = new AbortController();

    const fetchMetrics = async () => {
      try {
        const stats = await getStats({ signal: controller.signal });
        if (cancelled) return;
        setError(false);

        const timestamp = new Date(stats.timestamp).toLocaleTimeString();
        const hasGpuLoad = typeof stats.gpu_utilization_percent === 'number';
        const hasNpuLoad = typeof stats.npu_load === 'number';
        const newPoint = {
          time: timestamp,
          cpu: stats.cpu_load,
          ...(hasGpuLoad ? { gpu: stats.gpu_utilization_percent } : {}),
          ...(hasNpuLoad ? { npu: stats.npu_load } : {}),
        };

        setCurrentStats(stats);
        setMetrics(prev => {
          const updated = [...prev, newPoint];
          return updated.length > 15 ? updated.slice(updated.length - 15) : updated;
        });
      } catch (err) {
        if (!cancelled && err?.code !== 'ERR_CANCELED') {
          setError(true);
        }
      } finally {
        if (!cancelled) {
          timeoutId = setTimeout(fetchMetrics, 2000);
        }
      }
    };

    fetchMetrics();

    return () => {
      cancelled = true;
      clearTimeout(timeoutId);
      controller.abort();
    };
  }, []);

  if (error) {
    return (
      <div className="telemetry-error">
        <div className="error-icon">⚠️</div>
        <p>Telemetry service unavailable. Please check backend connection.</p>
      </div>
    );
  }

  if (!currentStats) {
    return <div className="telemetry-loading pulse">Connecting to telemetry...</div>;
  }

  const hasGpu = Boolean(currentStats.gpu_detected);
  const hasGpuUtil = typeof currentStats.gpu_utilization_percent === 'number';
  const hasVram =
    typeof currentStats.gpu_memory_used_mb === 'number' &&
    typeof currentStats.gpu_memory_total_mb === 'number' &&
    currentStats.gpu_memory_total_mb > 0;
  const vramPercent = hasVram
    ? (currentStats.gpu_memory_used_mb / currentStats.gpu_memory_total_mb) * 100
    : 0;

  const hasNpuLoad = typeof currentStats.npu_load === 'number';
  const npuStatusText = hasNpuLoad
    ? `${currentStats.npu_load.toFixed(1)}%`
    : currentStats.npu_detected
      ? 'N/A'
      : 'Offline';
  const npuSubtext = hasNpuLoad
    ? (currentStats.npu_active ? 'Active' : 'Idle')
    : currentStats.npu_detected
      ? `Driver unsupported · ${currentStats.npu_active ? 'Inference active' : 'Idle'}`
      : 'NPU not detected';
  const npuBarWidth = hasNpuLoad ? `${currentStats.npu_load}%` : (currentStats.npu_active ? '100%' : '0%');
  const npuTitle = currentStats.npu_name ? `NPU (${currentStats.npu_name})` : 'NPU Status';

  return (
    <div className="telemetry-container">
      {/* Live Stats Gauges */}
      <div className="stats-grid">
        <div className="stat-card gpu-card">
          <h3 className="stat-label">{currentStats.gpu_name ? `GPU (${currentStats.gpu_name})` : 'GPU'}</h3>
          <div className="stat-value text-accent">
            {hasGpuUtil ? `${currentStats.gpu_utilization_percent.toFixed(1)}%` : (hasGpu ? 'N/A' : 'Offline')}
          </div>
          <div className="progress-bar-bg">
            <div
              className="progress-bar-fill npu-fill"
              style={{ width: hasGpuUtil ? `${currentStats.gpu_utilization_percent}%` : '0%' }}
            ></div>
          </div>
          <div className="stat-subtext">
            {hasVram
              ? `VRAM: ${(currentStats.gpu_memory_used_mb / 1024).toFixed(1)}GB / ${(currentStats.gpu_memory_total_mb / 1024).toFixed(1)}GB (${vramPercent.toFixed(0)}%)`
              : (hasGpu ? 'VRAM unavailable' : 'nvidia-smi not found')}
          </div>
        </div>

        <div className="stat-card npu-card">
          <h3 className="stat-label">{npuTitle}</h3>
          <div className="stat-value">{npuStatusText}</div>
          <div className="progress-bar-bg">
            <div
              className="progress-bar-fill npu-fill"
              style={{ width: npuBarWidth }}
            ></div>
          </div>
          <div className="stat-subtext">{npuSubtext}</div>
        </div>

        <div className="stat-card cpu-card">
          <h3 className="stat-label">CPU Load</h3>
          <div className="stat-value">{currentStats.cpu_load.toFixed(1)}%</div>
          <div className="progress-bar-bg">
            <div
              className="progress-bar-fill cpu-fill"
              style={{ width: `${currentStats.cpu_load}%` }}
            ></div>
          </div>
        </div>

        <div className="stat-card mem-card">
          <h3 className="stat-label">Memory Usage</h3>
          <div className="stat-value">{currentStats.memory_usage.percent.toFixed(1)}%</div>
          <div className="progress-bar-bg">
            <div
              className="progress-bar-fill mem-fill"
              style={{ width: `${currentStats.memory_usage.percent}%` }}
            ></div>
          </div>
          <div className="stat-subtext">
            {(currentStats.memory_usage.used_mb / 1024).toFixed(1)}GB / {(currentStats.memory_usage.total_mb / 1024).toFixed(1)}GB
          </div>
        </div>
      </div>

      {/* Live Graph */}
      <div className="graph-container">
        <h3 className="graph-title">Real-time Load Comparison</h3>
        <div className="chart-wrapper">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={metrics} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <defs>
                <linearGradient id="colorGpu" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8a2be2" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#8a2be2" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorCpu" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00ff9d" stopOpacity={0.2} />
                  <stop offset="95%" stopColor="#00ff9d" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="time" stroke="#a0a0b0" fontSize={12} tickMargin={10} />
              <YAxis stroke="#a0a0b0" fontSize={12} domain={[0, 100]} />
              <Tooltip
                contentStyle={{ backgroundColor: '#13131a', border: '1px solid #333', borderRadius: '8px' }}
                itemStyle={{ color: '#fff' }}
              />
              {metrics.some(p => typeof p.gpu === 'number') && (
                <Area
                  type="monotone"
                  dataKey="gpu"
                  name="GPU %"
                  stroke="#8a2be2"
                  strokeWidth={3}
                  fillOpacity={1}
                  fill="url(#colorGpu)"
                  animationDuration={300}
                />
              )}
              <Area
                type="monotone"
                dataKey="cpu"
                name="CPU %"
                stroke="#00ff9d"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#colorCpu)"
                animationDuration={300}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

export default TelemetryDashboard;
