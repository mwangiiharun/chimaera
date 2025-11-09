/**
 * index.tsx
 * ------------------------------------------------------------
 * Main Chimaera dashboard (v6.2)
 * - Global market sentiment summary
 * - Auto-Trading toggle (Redis + WS sync)
 * - Live Strategy Monitor
 * - System Health Monitor (Redis / DB / WS / Auto-Trader)
 */

import { useEffect, useState } from "react"
import Layout from "@/components/Layout"
import LiveStrategyMonitor from "@/components/LiveStrategyMonitor"
import SystemMonitor from "@/components/SystemMonitor"
import { api } from "@/lib/api"
import { safeRequest } from "@/lib/safeRequest"
import { motion } from "framer-motion"
import { useToast } from "@/components/ToastProvider"
import PerformanceHistory from "@/components/PerformanceHistory"


interface Signal {
  symbol: string
  action: "BUY" | "SELL" | "HOLD"
  confidence: number
}

export default function Dashboard() {
  const [summary, setSummary] = useState({
    buy: 0,
    sell: 0,
    hold: 0,
    avgConf: 0,
    total: 0,
  })
  const [loading, setLoading] = useState(true)
  const [enabled, setEnabled] = useState(false)
  const [saving, setSaving] = useState(false)

  const { pushToast } = useToast()

  // === Fetch sentiment summary ===
  async function fetchSentiment() {
    try {
      const res = await safeRequest(() => api.get("/market/sentiment"))
      const signals = Object.values(res.data.signals || {}) as Signal[]
      if (signals.length === 0) {
        setSummary({ buy: 0, sell: 0, hold: 0, avgConf: 0, total: 0 })
        return
      }
      const buy = signals.filter((s) => s.action === "BUY").length
      const sell = signals.filter((s) => s.action === "SELL").length
      const hold = signals.filter((s) => s.action === "HOLD").length
      const avgConf =
        signals.reduce((a, s) => a + s.confidence, 0) / signals.length
      setSummary({ buy, sell, hold, avgConf, total: signals.length })
    } catch (err) {
      console.error("Sentiment summary failed", err)
    } finally {
      setLoading(false)
    }
  }

  // === Fetch autotrader state ===
  useEffect(() => {
    safeRequest(() => api.get("/autotrader/status"))
      .then((r) => setEnabled(r.data.enabled))
      .catch(() => setEnabled(false))
  }, [])

  // === Toggle handler ===
  async function toggleAutoTrader() {
    setSaving(true)
    try {
      const res = await safeRequest(() =>
        api.post("/autotrader/toggle", { enabled: !enabled })
      )
      setEnabled(res.data.enabled)
      pushToast(
        res.data.enabled
          ? "✅ Auto-trading enabled"
          : "🛑 Auto-trading disabled",
        res.data.enabled ? "success" : "error"
      )
    } catch (e) {
      console.error("toggle failed", e)
      pushToast("⚠️ Failed to toggle auto-trading", "error")
    } finally {
      setSaving(false)
    }
  }

  // === Periodic sentiment refresh ===
  useEffect(() => {
    fetchSentiment()
    const iv = setInterval(fetchSentiment, 4000)
    return () => clearInterval(iv)
  }, [])

  // === WebSocket sync for real-time toggle ===
  useEffect(() => {
    const ws = new WebSocket("ws://localhost:9021/autotrader/ws/status")
    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data)
        if (msg.type === "autotrader_state") {
          setEnabled(msg.data.enabled)
          pushToast(
            msg.data.enabled
              ? "✅ Auto-trading enabled (remote)"
              : "🛑 Auto-trading disabled (remote)",
            msg.data.enabled ? "success" : "error"
          )
        }
      } catch (e) {
        console.error("WS parse error", e)
      }
    }
    ws.onclose = () => console.warn("AutoTrader WS closed")
    return () => ws.close()
  }, [])

  const ratio =
    summary.total > 0
      ? ((summary.buy - summary.sell) / summary.total) * 100
      : 0
  const color =
    ratio > 10
      ? "text-emerald-400"
      : ratio < -10
      ? "text-red-400"
      : "text-slate-400"

  return (
    <Layout>
      {/* === Header === */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-bold text-slate-100">
            Welcome to Chimaera
          </h1>
          {enabled && (
            <motion.span
              className="w-3 h-3 rounded-full bg-emerald-400 shadow-[0_0_10px_#34d399]"
              animate={{ opacity: [1, 0.3, 1] }}
              transition={{ repeat: Infinity, duration: 1.5 }}
            />
          )}
        </div>

        <button
          onClick={toggleAutoTrader}
          disabled={saving}
          className={`px-4 py-2 rounded-lg font-semibold transition-colors ${
            enabled
              ? "bg-emerald-600 hover:bg-emerald-500 text-white"
              : "bg-slate-700 hover:bg-slate-600 text-slate-200"
          }`}
        >
          {saving
            ? "Updating..."
            : enabled
            ? "🟢 Auto-Trading ON"
            : "⚪ Auto-Trading OFF"}
        </button>
      </div>

      {/* === System Monitor + Sentiment Overview === */}
      <div className="grid md:grid-cols-2 gap-6 mb-8">
        <SystemMonitor />
        <motion.div
          className="rounded-xl bg-slate-900/80 border border-slate-700 shadow-lg p-4 md:p-6"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
        >
          <h2 className="text-lg font-semibold text-slate-200 mb-2">
            Market Sentiment Overview
          </h2>
          <div className="flex flex-wrap gap-6 text-sm text-slate-300">
            <div>
              🟢{" "}
              <span className="font-bold text-emerald-400">{summary.buy}</span>{" "}
              Buy signals
            </div>
            <div>
              🔴{" "}
              <span className="font-bold text-red-400">{summary.sell}</span>{" "}
              Sell signals
            </div>
            <div>
              ⚪{" "}
              <span className="font-bold text-slate-400">{summary.hold}</span>{" "}
              Hold signals
            </div>
            <div>
              📊 Avg Confidence:{" "}
              <span className="font-bold text-amber-400">
                {(summary.avgConf * 100).toFixed(1)}%
              </span>
            </div>
            <div>
              🧭 Bias:{" "}
              <span className={`font-bold ${color}`}>
                {ratio > 0
                  ? "Bullish"
                  : ratio < 0
                  ? "Bearish"
                  : "Neutral"}{" "}
                ({ratio.toFixed(1)}%)
              </span>
            </div>
          </div>
        </motion.div>
      </div>

      {/* === Live Strategy Monitor === */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3, duration: 0.5 }}
      >
        <h2 className="text-lg font-semibold text-slate-200 mb-3">
          Live Strategy Monitor
        </h2>
        <LiveStrategyMonitor />
        <PerformanceHistory />
      </motion.div>
    </Layout>
  )
}