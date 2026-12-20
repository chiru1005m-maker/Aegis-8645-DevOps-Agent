import React, { useState, useEffect } from 'react';
import {
  AreaChart,
  Area,
  CartesianGrid,
  Legend,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { Cpu, HardDrive, Monitor, Sparkles, AlertCircle } from 'lucide-react';
import { getStats } from '../services/api';
import './TelemetryDashboard.css';

const getLoadTone = (percent) => {
  if (typeof percent !== 'number' || Number.isNaN(percent)) return 'bar-muted';
  if (percent > 85) return 'bar-high';
  if (percent >= 60) return 'bar-mid';
  return 'bar-low';
};

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload || payload.length === 0) return null;
  return (
    <div className="chart-tooltip">
      <div className="chart-tooltip-time tabular-nums">{label}</div>
      {payload.map((entry) => (
        <div key={entry.dataKey} className="chart-tooltip-row">
          <span className="chart-tooltip-dot" style={{ backgroundColor: entry.color }} />
          <span className="chart-tooltip-name">{entry.name}</span>
          <span className="chart-tooltip-val tabular-nums">
            {typeof entry.value === 'number' ? `${entry.value.toFixed(1)}%` : 'N/A'}
          </span>
        </div>
      ))}
    </div>
  );
};

const TelemetryDashboard = ({ onStatusChange, refreshSignal = 0 }) => {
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

        const now = new Date();
        const timestamp = stats.timestamp
          ? new Date(stats.timestamp).toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit',
            })
          : now.toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit',
            });

        const hasGpuLoad = typeof stats.gpu_utilization_percent === 'number';
        const hasNpuLoad = typeof stats.npu_load === 'number';
        const newPoint = {
          time: timestamp,
          cpu: stats.cpu_load,
          ...(hasGpuLoad ? { gpu: stats.gpu_utilization_percent } : {}),
          ...(hasNpuLoad ? { npu: stats.npu_load } : {}),
        };

        setCurrentStats(stats);
        setMetrics((prev) => {
          const updated = [...prev, newPoint];
          return updated.length > 15 ? updated.slice(updated.length - 15) : updated;
        });
        if (onStatusChange) {
          onStatusChange({ state: 'live', lastUpdated: now });
        }
      } catch (err) {
        if (!cancelled && err?.code !== 'ERR_CANCELED') {
          setError(true);
          if (onStatusChange) {
            onStatusChange({ state: 'error', lastUpdated: null });
          }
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
  }, [onStatusChange, refreshSignal]);

  if (error) {
    return (
      <div className="telemetry-error">
        <AlertCircle size={28} />
        <p>Telemetry service unavailable. Please check backend connection.</p>
      </div>
    );
  }

  if (!currentStats) {
    return <div className="telemetry-loading pulse">Connecting to telemetry...</div>;
  }

  const hasGpu = Boolean(currentStats.gpu_detected);
  const hasGpuUtil = typeof currentStats.gpu_utilization_percent === 'number';
  const gpuUtil = hasGpuUtil ? Math.min(100, Math.max(0, currentStats.gpu_utilization_percent)) : 0;
  const hasVram =
    typeof currentStats.gpu_memory_used_mb === 'number' &&
    typeof currentStats.gpu_memory_total_mb === 'number' &&
    currentStats.gpu_memory_total_mb > 0;
  const vramPercent = hasVram
    ? (currentStats.gpu_memory_used_mb / currentStats.gpu_memory_total_mb) * 100
    : 0;
  const gpuShortName = currentStats.gpu_name
    ? currentStats.gpu_name.replace(/^NVIDIA GeForce\s+/i, '').replace(/\s+Laptop GPU$/i, '')
    : 'GPU';

  const hasNpuLoad = typeof currentStats.npu_load === 'number';
  const npuUtil = hasNpuLoad ? Math.min(100, Math.max(0, currentStats.npu_load)) : 0;
  const npuStatusText = hasNpuLoad
    ? `${currentStats.npu_load.toFixed(1)}%`
    : currentStats.npu_detected
      ? 'N/A'
      : 'Offline';
  const npuSubtext = hasNpuLoad
    ? currentStats.npu_active
      ? 'Inference active'
      : 'Idle'
    : currentStats.npu_detected
      ? `Driver unsupported · ${currentStats.npu_active ? 'Inference active' : 'Idle'}`
      : 'NPU not detected';
  const npuTitle = currentStats.npu_name ? `NPU · ${currentStats.npu_name}` : 'NPU Status';

  const cpuLoad = Math.min(100, Math.max(0, currentStats.cpu_load ?? 0));
  const memPercent = Math.min(100, Math.max(0, currentStats.memory_usage?.percent ?? 0));
  const hasGpuSeries = metrics.some((p) => typeof p.gpu === 'number');

  return (
    <div className="telemetry-container">
      {/* Live Stats Grid */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-card-top">
            <h3 className="stat-label" title={currentStats.gpu_name || 'GPU'}>
              GPU · {gpuShortName}
            </h3>
            <Monitor size={15} className="stat-icon" />
          </div>
          <div className="stat-value tabular-nums">
            {hasGpuUtil
              ? `${currentStats.gpu_utilization_percent.toFixed(1)}%`
              : hasGpu
                ? 'N/A'
                : 'Offline'}
          </div>
          <div className="progress-bar-bg">
            <div
              className={`progress-bar-fill ${getLoadTone(hasGpuUtil ? gpuUtil : null)}`}
              style={{ width: `${hasGpuUtil ? gpuUtil : 0}%` }}
            />
          </div>
          <div className="stat-subtext tabular-nums">
            {hasVram
              ? `VRAM ${(currentStats.gpu_memory_used_mb / 1024).toFixed(1)} / ${(currentStats.gpu_memory_total_mb / 1024).toFixed(1)} GB (${vramPercent.toFixed(0)}%)`
              : hasGpu
                ? 'VRAM unavailable'
                : 'nvidia-smi not found'}
          </div>
        </div>

        <div className="stat-card npu-card">
          <div className="stat-card-top">
            <h3 className="stat-label">{npuTitle}</h3>
            <Sparkles size={15} className="stat-icon stat-icon-npu" />
          </div>
          <div className="stat-value tabular-nums">{npuStatusText}</div>
          <div className="progress-bar-bg">
            <div
              className={`progress-bar-fill ${
                hasNpuLoad
                  ? getLoadTone(npuUtil)
                  : currentStats.npu_active
                    ? 'bar-indeterminate'
                    : 'bar-muted'
              }`}
              style={{ width: hasNpuLoad ? `${npuUtil}%` : currentStats.npu_active ? '100%' : '0%' }}
            />
          </div>
          <div className="stat-subtext">{npuSubtext}</div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <h3 className="stat-label">CPU Load</h3>
            <Cpu size={15} className="stat-icon" />
          </div>
          <div className="stat-value tabular-nums">{cpuLoad.toFixed(1)}%</div>
          <div className="progress-bar-bg">
            <div
              className={`progress-bar-fill ${getLoadTone(cpuLoad)}`}
              style={{ width: `${cpuLoad}%` }}
            />
          </div>
          <div className="stat-subtext tabular-nums">
            {cpuLoad > 85 ? 'High utilization' : cpuLoad >= 60 ? 'Moderate load' : 'Normal headroom'}
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-card-top">
            <h3 className="stat-label">Memory Usage</h3>
            <HardDrive size={15} className="stat-icon" />
          </div>
          <div className="stat-value tabular-nums">{memPercent.toFixed(1)}%</div>
          <div className="progress-bar-bg">
            <div
              className={`progress-bar-fill ${getLoadTone(memPercent)}`}
              style={{ width: `${memPercent}%` }}
            />
          </div>
          <div className="stat-subtext tabular-nums">
            {(currentStats.memory_usage.used_mb / 1024).toFixed(1)} /{' '}
            {(currentStats.memory_usage.total_mb / 1024).toFixed(1)} GB RAM
          </div>
        </div>
      </div>

      {/* Live Graph */}
      <div className="graph-container">
        <div className="graph-header">
          <h3 className="graph-title">Real-time Load Comparison</h3>
          <span className="graph-subtitle tabular-nums">Last {metrics.length} samples</span>
        </div>
        <div className="chart-wrapper">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={metrics} margin={{ top: 8, right: 10, left: -18, bottom: 0 }}>
              <defs>
                <linearGradient id="colorGpu" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8a2be2" stopOpacity={0.38} />
                  <stop offset="95%" stopColor="#8a2be2" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="colorCpu" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00ff9d" stopOpacity={0.22} />
                  <stop offset="95%" stopColor="#00ff9d" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid
                stroke="rgba(255, 255, 255, 0.06)"
                strokeDasharray="3 3"
                vertical={false}
              />
              <XAxis
                dataKey="time"
                stroke="#858599"
                fontSize={11}
                tickLine={false}
                axisLine={{ stroke: 'rgba(255,255,255,0.08)' }}
                tickMargin={8}
                minTickGap={22}
              />
              <YAxis
                stroke="#858599"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                domain={[0, 100]}
                tickFormatter={(v) => `${v}%`}
              />
              <Tooltip content={<CustomTooltip />} />
              <Legend
                verticalAlign="top"
                align="right"
                iconType="circle"
                iconSize={8}
                wrapperStyle={{ fontSize: '12px', color: '#a0a0b0', paddingBottom: '10px' }}
              />
              {hasGpuSeries && (
                <Area
                  type="monotone"
                  dataKey="gpu"
                  name="GPU %"
                  stroke="#a855f7"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#colorGpu)"
                  isAnimationActive={false}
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
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};

export default TelemetryDashboard;
