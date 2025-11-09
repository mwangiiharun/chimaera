/**
 * MarketFeed.tsx
 * --------------------------------------------
 * Live market data panel with AI signal overlay.
 * Connects to /market/ws/ticks?symbol=R_50
 * Shows real-time price, AI action badge, confidence bar,
 * and fades old markers after 30s. Keeps a rolling history.
 */

import { useEffect, useState, useRef } from "react"
import { motion, AnimatePresence } from "framer-motion"

interface Tick {
  price: number
  symbol: string
  timestamp: number
  ai_action: string
  ai_confidence: number
}

interface HistoryItem extends Tick {
  id: string
  created: number
}

export default function MarketFeed({
  symbol = "R_50",
}: {
  symbol?: string
}) {
  const [price, setPrice] = useState<number | null>(null)
  const [action, setAction] = useState<string>("HOLD")
  const [confidence, setConfidence] = useState<number>(0)
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [mode, setMode] = useState<"DEMO" | "LIVE">("DEMO")

  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimer = useRef<NodeJS.Timeout | null>(null)

  const connectWS = () => {
    const proto = mode === "LIVE" ? "wss" : "ws"
    const host =
      mode === "LIVE"
        ? "your-live-api-endpoint" // future live integration
        : "localhost:9021"
    const url = `${proto}://${host}/market/ws/ticks?symbol=${symbol}`

    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onopen = () => {
      console.log(`[WS ${mode}] Connected to ${symbol}`)
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current)
    }

    ws.onmessage = (event) => {
      try {
        const data: Tick = JSON.parse(event.data)
        setPrice(data.price)
        setAction(data.ai_action)
        setConfidence(data.ai_confidence)
        const item: HistoryItem = {
          ...data,
          id: `${data.symbol}-${data.timestamp}`,
          created: Date.now(),
        }
        setHistory((prev) => [item, ...prev.slice(0, 49)]) // keep 50 recent
      } catch (err) {
        console.error("Parse error:", err)
      }
    }

    ws.onerror = (err) => console.error("[WS error]", err)

    ws.onclose = () => {
      console.warn(`[WS ${mode}] Disconnected — retrying in 3s…`)
      reconnectTimer.current = setTimeout(connectWS, 3000)
    }
  }

  useEffect(() => {
    connectWS()
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current)
      wsRef.current?.close()
    }
  }, [symbol, mode])

  // Auto-fade markers older than 30s
  useEffect(() => {
    const iv = setInterval(() => {
      const cutoff = Date.now() - 30000
      setHistory((prev) => prev.filter((h) => h.created > cutoff))
    }, 3000)
    return () => clearInterval(iv)
  }, [])

  const color =
    action === "BUY"
      ? "text-emerald-400"
      : action === "SELL"
      ? "text-red-400"
      : "text-slate-400"

  const barWidth = `${(confidence * 100).toFixed(1)}%`

  return (
    <div className="rounded-2xl bg-slate-900/80 border border-slate-700 p-4 shadow-lg">
      <div className="flex justify-between items-center mb-2">
        <h2 className="text-lg font-semibold text-slate-100">
          {symbol} Market Feed
        </h2>
        <div className="flex items-center gap-3">
          <span className={`font-mono ${color}`}>{action}</span>
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value as "DEMO" | "LIVE")}
            className="bg-slate-800 border border-slate-600 rounded-md text-xs px-2 py-1 text-slate-300"
          >
            <option value="DEMO">Demo</option>
            <option value="LIVE">Live</option>
          </select>
        </div>
      </div>

      <div className="text-3xl font-bold text-emerald-300 mb-2">
        {price ? price.toFixed(5) : "—"}
      </div>

      <div className="h-2 bg-slate-700 rounded overflow-hidden mb-4">
        <motion.div
          className={`h-2 ${
            action === "BUY"
              ? "bg-emerald-500"
              : action === "SELL"
              ? "bg-red-500"
              : "bg-slate-500"
          }`}
          initial={{ width: 0 }}
          animate={{ width: barWidth }}
          transition={{ type: "spring", stiffness: 80, damping: 20 }}
        />
      </div>

      <h3 className="text-slate-300 text-sm mb-1">Recent Signals</h3>
      <div className="h-40 overflow-y-auto space-y-1 pr-1 text-sm">
        <AnimatePresence>
          {history.map((h) => (
            <motion.div
              key={h.id}
              initial={{ opacity: 0, y: -5 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.3 }}
              className="flex justify-between text-slate-400"
            >
              <span>
                <span
                  className={`font-semibold ${
                    h.ai_action === "BUY"
                      ? "text-emerald-400"
                      : h.ai_action === "SELL"
                      ? "text-red-400"
                      : "text-slate-500"
                  }`}
                >
                  {h.ai_action}
                </span>{" "}
                @ {h.price.toFixed(5)}
              </span>
              <span className="text-xs">
                {(h.ai_confidence * 100).toFixed(1)}%
              </span>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  )
}