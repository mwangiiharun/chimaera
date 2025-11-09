/**
 * PerformanceHistory.tsx
 * ------------------------------------------------------------
 * Advanced real-time system performance chart.
 * Combines historic range selector (15m/30m/1h) with
 * WebSocket updates for CPU, Memory, Disk I/O, and Network I/O.
 */

import { useEffect, useRef, useState } from "react"
import { motion } from "framer-motion"
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts"
import { api } from "@/lib/api"
import { safeRequest } from "@/lib/safeRequest"

interface MetricPoint {
  t: string
  cpu: number
  mem: number
  disk_read: number
  disk_write: number
  net_up: number
  net_down: number
}

const RANGE_LIMITS = { "15m": 90, "30m": 180, "1h": 360 }

export default function PerformanceHistory() {
  const [data, setData] = useState<MetricPoint[]>([])
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [range, setRange] = useState<keyof typeof RANGE_LIMITS>("15m")
  const wsRef = useRef<WebSocket | null>(null)

  // === Fetch initial history (if available) ===
  async function fetchHistory() {
    try {
      const limit = RANGE_LIMITS[range]
      const res = await safeRequest(() =>
        api.get(`/system/metrics/history?limit=${limit}`)
      )
      setData(res.data.samples || [])
    } catch (err) {
      console.error("Failed to load history:", err)
      setError("Failed to load history")
    }
  }

  // === WebSocket updates ===
  useEffect(() => {
    const ws = new WebSocket("ws://localhost:9021/system/ws/status")
    wsRef.current = ws

    ws.onopen = () => setConnected(true)
    ws.onclose = () => setConnected(false)

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data)
        if (msg.type === "system_status") {
          const m = msg.data.metrics
          const newPoint: MetricPoint = {
            t: new Date().toISOString(),
            cpu: m.cpu_usage,
            mem: m.memory_usage,
            disk_read: m.disk_read_kbps,
            disk_write: m.disk_write_kbps,
            net_up: m.net_up_kbps,
            net_down: m.net_down_kbps,
          }
          setData((prev) => {
            const limit = RANGE_LIMITS[range]
            return [...prev.slice(-limit + 1), newPoint]
          })
        }
      } catch (err) {
        console.error("WS parse error:", err)
      }
    }

    return () => ws.close()
  }, [range])

  // === Initial poll ===
  useEffect(() => {
    fetchHistory()
    const iv = setInterval(fetchHistory, 60000)
    return () => clearInterval(iv)
  }, [range])

  const formatTime = (t: string) =>
    new Date(t).toLocaleTimeString("en-US", {
      hour12: false,
      minute: "2-digit",
      second: "2-digit",
    })

  return (
    <motion.div
      className="rounded-xl bg-slate-900/80 border border-slate-700 p-4 shadow-lg text-slate-200 mt-6 overflow-hidden"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      {/* Header */}
      <div className="flex justify-between items-center mb-2">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          System Performance
          <motion.span
            className={`w-2.5 h-2.5 rounded-full ${
              connected ? "bg-emerald-400" : "bg-red-500"
            }`}
            animate={{ opacity: [1, 0.3, 1] }}
            transition={{ repeat: Infinity, duration: connected ? 1.5 : 3 }}
          />
        </h2>
        <div className="flex items-center gap-1 bg-slate-800/50 border border-slate-700 rounded-lg p-1 text-xs">
          {Object.keys(RANGE_LIMITS).map((key) => (
            <button
              key={key}
              onClick={() => setRange(key as keyof typeof RANGE_LIMITS)}
              className={`px-3 py-1 rounded-md transition-colors ${
                range === key
                  ? "bg-slate-700 text-amber-300 font-semibold"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {key}
            </button>
          ))}
        </div>
      </div>

      {/* Chart */}
      {error ? (
        <p className="text-red-400 text-sm">{error}</p>
      ) : data.length === 0 ? (
        <p className="text-slate-400 text-sm">Loading performance data...</p>
      ) : (
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={data}>
            <defs>
              <linearGradient id="cpu" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#34d399" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#34d399" stopOpacity={0.05} />
              </linearGradient>
              <linearGradient id="mem" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#60a5fa" stopOpacity={0.8} />
                <stop offset="95%" stopColor="#60a5fa" stopOpacity={0.05} />
              </linearGradient>
              <linearGradient id="disk" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#38bdf8" stopOpacity={0.7} />
                <stop offset="95%" stopColor="#38bdf8" stopOpacity={0.05} />
              </linearGradient>
              <linearGradient id="net" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#f472b6" stopOpacity={0.7} />
                <stop offset="95%" stopColor="#f472b6" stopOpacity={0.05} />
              </linearGradient>
            </defs>

            <XAxis
              dataKey="t"
              tickFormatter={formatTime}
              stroke="#64748b"
              fontSize={11}
              tickMargin={8}
            />
            <YAxis
              stroke="#64748b"
              domain={[0, "auto"]}
              tickCount={6}
              fontSize={11}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#1e293b",
                border: "1px solid #334155",
                borderRadius: "0.5rem",
                color: "#e2e8f0",
                fontSize: "12px",
              }}
              formatter={(value: number, name: string) =>
                name.includes("KB/s")
                  ? [`${value.toFixed(1)} KB/s`, name]
                  : [`${value.toFixed(1)}%`, name]
              }
              labelFormatter={(label) => formatTime(label)}
            />
            <Legend verticalAlign="top" height={24} iconSize={8} />

            {/* Primary metrics */}
            <Area type="monotone" dataKey="cpu" stroke="#34d399" fill="url(#cpu)" name="CPU %" />
            <Area type="monotone" dataKey="mem" stroke="#60a5fa" fill="url(#mem)" name="Memory %" />

            {/* Disk I/O */}
            <Area type="monotone" dataKey="disk_read" stroke="#38bdf8" fill="url(#disk)" name="Disk Read (KB/s)" />
            <Area type="monotone" dataKey="disk_write" stroke="#60a5fa" fill="url(#disk)" name="Disk Write (KB/s)" />

            {/* Network I/O */}
            <Area type="monotone" dataKey="net_up" stroke="#fb7185" fill="url(#net)" name="Upload (KB/s)" />
            <Area type="monotone" dataKey="net_down" stroke="#f472b6" fill="url(#net)" name="Download (KB/s)" />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </motion.div>
  )
}