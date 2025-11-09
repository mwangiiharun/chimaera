/**
 * LiveStrategyMonitor.tsx
 * ------------------------------------------------------------
 * Displays all active strategies with live metrics updating
 * in real time via /market/ws/sentiment WebSocket.
 * Each card shows current price, action, confidence bar,
 * and miniature P/L trend sparkline (animated).
 */

import { useEffect, useState, useRef } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Line } from "react-chartjs-2"
import {
  Chart as ChartJS,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
} from "chart.js"

ChartJS.register(LineElement, PointElement, CategoryScale, LinearScale)

interface LiveSignal {
  symbol: string
  price: number
  ai_action: string
  ai_confidence: number
  timestamp: number
}

interface StrategyPulse extends LiveSignal {
  history: number[]
}

export default function LiveStrategyMonitor() {
  const [signals, setSignals] = useState<Record<string, StrategyPulse>>({})
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    const url = `ws://localhost:9021/market/ws/sentiment`
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onmessage = (event) => {
      try {
        const data: LiveSignal = JSON.parse(event.data)
        setSignals((prev) => {
          const prevHist = prev[data.symbol]?.history ?? []
          const nextHist = [...prevHist.slice(-30), data.price]
          return {
            ...prev,
            [data.symbol]: { ...data, history: nextHist },
          }
        })
      } catch (e) {
        console.error("sentiment WS parse error", e)
      }
    }

    ws.onerror = (err) => console.error("sentiment WS error", err)
    ws.onclose = () => console.warn("sentiment WS closed")
    return () => ws.close()
  }, [])

  const colorFor = (action: string) =>
    action === "BUY"
      ? "emerald"
      : action === "SELL"
      ? "red"
      : "slate"

  return (
    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4 mt-6">
      <AnimatePresence>
        {Object.values(signals).map((s) => {
          const color = colorFor(s.ai_action)
          const conf = (s.ai_confidence * 100).toFixed(1)
          const data = {
            labels: Array(s.history.length).fill(""),
            datasets: [
              {
                data: s.history,
                borderColor: `rgba(16,185,129,0.6)`,
                borderWidth: 2,
                tension: 0.3,
                pointRadius: 0,
              },
            ],
          }
          const opts = {
            scales: { x: { display: false }, y: { display: false } },
            plugins: { legend: { display: false } },
          }

          return (
            <motion.div
              key={s.symbol}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.3 }}
              className={`rounded-xl bg-slate-900/80 border border-${color}-600 shadow-md p-4`}
            >
              <div className="flex justify-between items-center mb-1">
                <h3 className="text-slate-200 font-semibold">
                  {s.symbol}
                </h3>
                <span className={`text-${color}-400 text-sm font-bold`}>
                  {s.ai_action}
                </span>
              </div>

              <div className="text-slate-300 text-sm mb-2">
                {s.price.toFixed(5)} • Conf {conf}%
              </div>

              <div className="h-1.5 bg-slate-700 rounded overflow-hidden mb-3">
                <motion.div
                  className={`h-1.5 bg-${color}-500`}
                  animate={{ width: `${conf}%` }}
                  transition={{ type: "spring", stiffness: 80, damping: 15 }}
                />
              </div>

              <div className="h-16">
                <Line data={data} options={opts} />
              </div>
            </motion.div>
          )
        })}
      </AnimatePresence>
    </div>
  )
}