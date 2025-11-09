/**
 * SentimentPulse.tsx — v6.2-final
 * ------------------------------------------------------------
 * Displays global market bias, confidence, and recent sparkline.
 * Listens to both:
 *   - {type:"sentiment"} per-symbol AI events
 *   - {type:"aggregate"} global ratios snapshot
 */

import { useEffect, useState, useRef } from "react"
import { motion } from "framer-motion"
import { api } from "@/lib/api"
import { safeRequest } from "@/lib/safeRequest"

export default function SentimentPulse() {
  const [ratio, setRatio] = useState(0)
  const [avgConf, setAvgConf] = useState(0)
  const [history, setHistory] = useState<number[]>([])
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)

  const color =
    ratio > 10 ? "emerald" : ratio < -10 ? "red" : "slate"
  const label =
    ratio > 10 ? "Bullish" : ratio < -10 ? "Bearish" : "Neutral"

  function handleAggregate(msg: any) {
    if (msg.type !== "aggregate") return
    const buyPct = (msg.buy_ratio - msg.sell_ratio) * 100
    setRatio(buyPct)
    setAvgConf(msg.avg_confidence * 100)
    setHistory((prev) => [...prev.slice(-49), buyPct])
  }

  useEffect(() => {
    function connect() {
      const ws = new WebSocket("ws://localhost:9021/market/ws/sentiment")
      wsRef.current = ws
      ws.onopen = () => setConnected(true)
      ws.onclose = () => setConnected(false)
      ws.onerror = () => setConnected(false)
      ws.onmessage = (evt) => {
        const msg = JSON.parse(evt.data)
        if (msg.type === "sentiment") return // already handled elsewhere if needed
        if (msg.type === "aggregate") handleAggregate(msg)
      }
    }
    connect()
    return () => wsRef.current?.close()
  }, [])

  const pathD = (() => {
    if (history.length < 2) return ""
    const w = 100,
      h = 30
    const min = Math.min(...history)
    const max = Math.max(...history)
    const scaleY = (v: number) =>
      h - ((v - min) / (max - min || 1)) * h
    const stepX = w / (history.length - 1)
    return history
      .map((v, i) => `${i === 0 ? "M" : "L"}${i * stepX},${scaleY(v)}`)
      .join(" ")
  })()

  return (
    <div className="rounded-xl bg-slate-900/80 border border-slate-700 p-3 shadow-md">
      <div className="flex justify-between items-center mb-2">
        <div className="text-xs text-slate-400">
          Sentiment Pulse{" "}
          {connected && <span className="text-emerald-400 ml-1">● live</span>}
        </div>
        <motion.div
          className={`w-2 h-2 rounded-full bg-${color}-400`}
          animate={{ scale: [1, 1.3, 1], opacity: [0.8, 1, 0.8] }}
          transition={{ repeat: Infinity, duration: 1.5 }}
        />
      </div>

      <div className="flex justify-between items-end">
        <div>
          <div className="text-lg font-semibold text-slate-100">{label}</div>
          <div className="text-sm text-slate-400">
            {ratio.toFixed(1)}% bias • {avgConf.toFixed(1)}% conf
          </div>
        </div>

        <svg viewBox="0 0 100 30" width="100" height="30">
          <path
            d={pathD}
            fill="none"
            stroke={`var(--tw-color-${color}-400, ${
              ratio > 0 ? "#10B981" : ratio < 0 ? "#EF4444" : "#94A3B8"
            })`}
            strokeWidth="1.5"
          />
        </svg>
      </div>
    </div>
  )
}