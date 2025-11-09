/**
 * TradeAssistant.tsx
 * ------------------------------------------------------------
 * Floating AI Assistant showing the strongest global signal.
 * Connects to /market/ws/signals (Redis-published AI sentiment).
 * Animates live BUY/SELL cues with confidence bar.
 */

import { motion, AnimatePresence } from "framer-motion"
import { useEffect, useState, useRef } from "react"

interface Signal {
  symbol: string
  action: string
  confidence: number
}

export default function TradeAssistant() {
  const [top, setTop] = useState<Signal | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    const url = `ws://localhost:9021/market/ws/signals`
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onmessage = (event) => {
      try {
        const data: Signal = JSON.parse(event.data)
        if (!data || !data.symbol) return
        setTop((prev) => {
          // replace only if higher confidence or different action
          if (!prev || data.confidence > prev.confidence || data.action !== prev.action) {
            return data
          }
          return prev
        })
      } catch (err) {
        console.error("Parse error:", err)
      }
    }

    ws.onerror = (err) => console.error("WS error:", err)
    ws.onclose = () => console.warn("WS closed")

    return () => ws.close()
  }, [])

  if (!top || top.action === "HOLD" || top.confidence < 0.15) return null

  const color =
    top.action === "BUY"
      ? "emerald"
      : top.action === "SELL"
      ? "red"
      : "slate"

  return (
    <AnimatePresence>
      <motion.div
        key={top.symbol + top.action}
        initial={{ opacity: 0, y: 50, scale: 0.9 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: 50, scale: 0.9 }}
        transition={{ duration: 0.4 }}
        className={`fixed bottom-6 right-6 z-50 bg-${color}-600/90 border border-${color}-400 
                    text-white rounded-2xl shadow-2xl backdrop-blur-md p-5 w-72`}
      >
        <div className="flex justify-between items-center mb-2">
          <h3 className="text-lg font-semibold">⚡ AI Signal</h3>
          <span className="text-sm opacity-80">{top.symbol}</span>
        </div>

        <div className="text-2xl font-bold mb-2 text-center">
          <span className={`text-${color}-300`}>{top.action}</span>
        </div>

        <div className="h-2 bg-slate-800 rounded overflow-hidden">
          <motion.div
            className={`h-2 bg-${color}-400`}
            initial={{ width: 0 }}
            animate={{ width: `${(top.confidence * 100).toFixed(1)}%` }}
            transition={{ type: "spring", stiffness: 70, damping: 15 }}
          />
        </div>

        <div className="text-xs mt-2 text-center text-slate-200">
          Confidence: {(top.confidence * 100).toFixed(1)}%
        </div>
      </motion.div>
    </AnimatePresence>
  )
}