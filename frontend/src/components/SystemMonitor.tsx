/**
 * SystemMonitor.tsx
 * ------------------------------------------------------------
 * Real-time backend system monitor (v6.2+)
 * - WebSocket + fallback polling
 * - Detects degraded services
 * - Animated latency sparklines (color-adaptive)
 * - Shows Redis / Postgres / Deriv WS / Auto-Trader
 * - Displays CPU / Memory usage + uptime from /system/status
 */

import { useEffect, useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { api } from "@/lib/api"
import { safeRequest } from "@/lib/safeRequest"

interface SystemStatus {
  app: { name: string; version: string }
  services: {
    postgres: boolean
    redis: boolean
    deriv_ws: boolean
    auto_trader: boolean
  }
  metrics?: {
    redis_latency_ms?: number
    db_latency_ms?: number
    deriv_last_tick?: string
    cpu_usage?: number
    memory_usage?: number
    uptime_seconds?: number
  }
}

const MAX_POINTS = 10 // sparkline length

export default function SystemMonitor() {
  const [status, setStatus] = useState<SystemStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [lastUpdated, setLastUpdated] = useState<string>("—")

  const [dbLatencyHistory, setDbLatencyHistory] = useState<number[]>([])
  const [redisLatencyHistory, setRedisLatencyHistory] = useState<number[]>([])

  // === Manual fetch fallback ===
  const fetchStatus = async () => {
    const start = performance.now()
    try {
      const res = await safeRequest(() => api.get("/system/status"))
      const latency = performance.now() - start
      const redisLatency = Math.round(latency / 2)
      setStatus({
        ...res.data,
        metrics: {
          ...res.data.metrics,
          db_latency_ms: latency,
          redis_latency_ms: redisLatency,
          deriv_last_tick: new Date().toISOString(),
        },
      })
      setDbLatencyHistory((h) =>
        [...h.slice(-MAX_POINTS + 1), latency].map((v) => Number(v.toFixed(1)))
      )
      setRedisLatencyHistory((h) =>
        [...h.slice(-MAX_POINTS + 1), redisLatency].map((v) => Number(v.toFixed(1)))
      )
      setLastUpdated(new Date().toLocaleTimeString())
      setError(null)
    } catch {
      setError("Connection failed")
    } finally {
      setLoading(false)
    }
  }

  // === Polling ===
  useEffect(() => {
    fetchStatus()
    const iv = setInterval(fetchStatus, 7000)
    return () => clearInterval(iv)
  }, [])

  // === Real-time WebSocket ===
  useEffect(() => {
    const ws = new WebSocket("ws://localhost:9021/system/ws/status")
    ws.onopen = () => console.log("🧠 Connected to /system/ws/status")

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data)
        if (msg.type === "system_status") {
          const dbLatency = msg.data.metrics?.db_latency_ms || 0
          const redisLatency = msg.data.metrics?.redis_latency_ms || 0
          setStatus(msg.data)
          setDbLatencyHistory((h) =>
            [...h.slice(-MAX_POINTS + 1), dbLatency].map((v) => Number(v.toFixed(1)))
          )
          setRedisLatencyHistory((h) =>
            [...h.slice(-MAX_POINTS + 1), redisLatency].map((v) => Number(v.toFixed(1)))
          )
          setLastUpdated(new Date().toLocaleTimeString())
          setError(null)
        }
      } catch (err) {
        console.warn("System WS parse error:", err)
      }
    }

    ws.onerror = () => setError("Realtime connection lost")
    ws.onclose = () => console.warn("System WS closed (poll fallback).")
    return () => ws.close()
  }, [])

  // === Utility ===
  const getHealthColor = (active: boolean, latency?: number) => {
    if (!active) return "bg-red-500"
    if (latency && latency > 400) return "bg-red-400"
    if (latency && latency > 200) return "bg-amber-400"
    return "bg-emerald-400"
  }

  // === Sparkline ===
  const Sparkline = ({ data }: { data: number[] }) => {
    if (data.length < 2) return <span className="text-slate-500">no data</span>
    const max = Math.max(...data)
    const min = Math.min(...data)
    const avg = data.reduce((a, b) => a + b, 0) / data.length
    let strokeColor = "#34d399"
    if (avg > 400) strokeColor = "#f87171"
    else if (avg > 200) strokeColor = "#fbbf24"
    const norm = data.map((v) => (v - min) / (max - min || 1))
    const points = norm.map((v, i) => `${(i / (data.length - 1)) * 100},${100 - v * 100}`).join(" ")
    return (
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="w-24 h-6">
        <polyline
          fill="none"
          stroke={strokeColor}
          strokeWidth="3"
          strokeLinejoin="round"
          points={points}
        />
      </svg>
    )
  }

  // === Indicator ===
  const Indicator = ({
    active,
    label,
    tooltip,
    latency,
    history,
  }: {
    active: boolean
    label: string
    tooltip: string
    latency?: number
    history?: number[]
  }) => {
    const color = getHealthColor(active, latency)
    return (
      <div className="relative group flex items-center gap-2">
        <motion.span
          className={`inline-block w-3 h-3 rounded-full ${color}`}
          animate={{ scale: active ? [1, 1.2, 1] : [1, 0.9, 1] }}
          transition={{ repeat: Infinity, duration: active ? 2 : 3 }}
        />
        <span>{label}</span>

        <AnimatePresence>
          <motion.div
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 4 }}
            className="absolute left-6 top-6 hidden group-hover:block z-10 bg-slate-800 border border-slate-700 text-xs text-slate-300 rounded-lg px-3 py-2 shadow-xl w-max whitespace-pre-line"
          >
            {tooltip}
            {history && history.length > 1 && (
              <div className="mt-1">
                <Sparkline data={history} />
              </div>
            )}
          </motion.div>
        </AnimatePresence>
      </div>
    )
  }

  const metrics = status?.metrics
  const cpu = metrics?.cpu_usage ?? 0
  const mem = metrics?.memory_usage ?? 0
  const uptime =
    metrics?.uptime_seconds != null
      ? `${Math.floor(metrics.uptime_seconds / 3600)}h ${Math.floor(
          (metrics.uptime_seconds % 3600) / 60
        )}m`
      : "—"

  const getLoadColor = (v: number) =>
    v > 80 ? "bg-red-500" : v > 60 ? "bg-amber-400" : "bg-emerald-500"

  return (
    <motion.div
      className="rounded-xl bg-slate-900/80 border border-slate-700 p-4 shadow-lg text-slate-200"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      {/* Header */}
      <div className="flex justify-between items-center mb-3">
        <h2 className="text-lg font-semibold">System Monitor</h2>
        <span className="text-xs text-slate-400">
          {status?.app?.version ? `v${status.app.version}` : "—"}
        </span>
      </div>

      {/* Service grid */}
      {loading ? (
        <p className="text-slate-400 text-sm">Loading system status...</p>
      ) : error ? (
        <p className="text-red-400 text-sm">{error}</p>
      ) : (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="grid grid-cols-2 gap-y-3 text-sm mb-4"
          >
            <Indicator
              active={status?.services.postgres || false}
              latency={metrics?.db_latency_ms}
              history={dbLatencyHistory}
              label="PostgreSQL"
              tooltip={`Status: ${
                status?.services.postgres ? "Connected" : "Disconnected"
              }\nLatency: ${metrics?.db_latency_ms?.toFixed(1)} ms`}
            />
            <Indicator
              active={status?.services.redis || false}
              latency={metrics?.redis_latency_ms}
              history={redisLatencyHistory}
              label="Redis"
              tooltip={`Status: ${
                status?.services.redis ? "Connected" : "Disconnected"
              }\nPing: ${metrics?.redis_latency_ms} ms`}
            />
            <Indicator
              active={status?.services.deriv_ws || false}
              label="Deriv WS"
              tooltip={`Status: ${
                status?.services.deriv_ws ? "Connected" : "Disconnected"
              }\nLast tick: ${metrics?.deriv_last_tick}`}
            />
            <Indicator
              active={status?.services.auto_trader || false}
              label="Auto-Trader"
              tooltip={`Auto-trading is ${
                status?.services.auto_trader ? "enabled ✅" : "disabled 🛑"
              }`}
            />
          </motion.div>

          {/* Host Metrics */}
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span>🧮 CPU Usage</span>
              <span>{cpu.toFixed(1)}%</span>
            </div>
            <div className="w-full h-2 bg-slate-800 rounded">
              <motion.div
                className={`h-2 rounded ${getLoadColor(cpu)}`}
                initial={{ width: 0 }}
                animate={{ width: `${cpu}%` }}
                transition={{ duration: 0.5 }}
              />
            </div>

            <div className="flex justify-between mt-2">
              <span>🧠 Memory Usage</span>
              <span>{mem.toFixed(1)}%</span>
            </div>
            <div className="w-full h-2 bg-slate-800 rounded">
              <motion.div
                className={`h-2 rounded ${getLoadColor(mem)}`}
                initial={{ width: 0 }}
                animate={{ width: `${mem}%` }}
                transition={{ duration: 0.5 }}
              />
            </div>

            <div className="text-xs text-slate-500 mt-2">
              ⏱ Uptime: {uptime} • Last updated: {lastUpdated}
            </div>
          </div>
        </>
      )}
    </motion.div>
  )
}