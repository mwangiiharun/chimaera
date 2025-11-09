/**
 * /market/sentiment.tsx
 * ------------------------------------------------------------
 * Global Market Sentiment Dashboard
 * Fetches AI signals from /market/sentiment (Redis snapshot)
 * and visualizes them in a color-coded heatmap grid.
 * BUY → green, SELL → red, HOLD → grey.
 * Updates every 3 seconds automatically.
 */

import { useEffect, useState } from "react"
import Layout from "@/components/Layout"
import { motion, AnimatePresence } from "framer-motion"
import { api } from "@/lib/api"
import { safeRequest } from "@/lib/safeRequest"

interface Signal {
  symbol: string
  action: "BUY" | "SELL" | "HOLD"
  confidence: number
  price: number
}

interface Snapshot {
  timestamp: number
  signals: Record<string, Signal>
}

export default function MarketSentiment() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [loading, setLoading] = useState(true)

  async function fetchSentiment() {
    try {
      const res = await safeRequest(() => api.get("/market/sentiment"))
      setSnapshot(res.data)
    } catch (err) {
      console.error("Sentiment fetch failed", err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchSentiment()
    const iv = setInterval(fetchSentiment, 3000)
    return () => clearInterval(iv)
  }, [])

  if (loading) {
    return (
      <Layout title="Global Sentiment">
        <div className="flex items-center justify-center h-96 text-slate-400">
          Loading sentiment…
        </div>
      </Layout>
    )
  }

  const signals = snapshot?.signals || {}
  const symbols = Object.keys(signals)
  const lastUpdate = new Date(
    (snapshot?.timestamp || 0) * 1000
  ).toLocaleTimeString()

  const getColor = (s: Signal) => {
    const c = Math.min(1, Math.max(0, s.confidence))
    if (s.action === "BUY") return `rgba(16, 185, 129, ${c})` // emerald
    if (s.action === "SELL") return `rgba(239, 68, 68, ${c})` // red
    return `rgba(148, 163, 184, ${0.3 + c * 0.2})` // slate
  }

  return (
    <Layout title="Global Sentiment">
      <div className="mb-4 flex justify-between items-center">
        <h1 className="text-xl font-semibold text-slate-100">
          Global Market Sentiment
        </h1>
        <span className="text-slate-400 text-sm">
          Last update: {lastUpdate}
        </span>
      </div>

      {symbols.length === 0 ? (
        <p className="text-slate-400">No signal data yet.</p>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          <AnimatePresence>
            {symbols.map((sym) => {
              const s = signals[sym]
              return (
                <motion.div
                  key={sym}
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.8 }}
                  transition={{ duration: 0.3 }}
                  className="rounded-xl p-4 text-center shadow-lg border border-slate-700 bg-slate-900/70"
                  style={{ backgroundColor: getColor(s) }}
                >
                  <div className="text-lg font-semibold text-white mb-1">
                    {s.symbol}
                  </div>
                  <div className="text-sm text-white/90 mb-1">
                    {s.action}
                  </div>
                  <div className="text-xs text-white/70">
                    {(s.confidence * 100).toFixed(1)}% conf
                  </div>
                  <div className="text-xs text-slate-200 mt-1 font-mono">
                    {s.price.toFixed(5)}
                  </div>
                </motion.div>
              )
            })}
          </AnimatePresence>
        </div>
      )}
    </Layout>
  )
}