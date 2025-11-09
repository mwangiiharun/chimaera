/**
 * Market Overview Dashboard (v6.3+)
 * --------------------------------------------------
 * - Persistent multi-symbol watchlist
 * - AI Sentiment banner
 * - Live WS aggregation
 * - TradeAssistant sync via localStorage
 */

import Layout from "@/components/Layout"
import MarketFeed from "@/components/MarketFeed"
import TradeAssistant from "@/components/TradeAssistant"
import { useEffect, useState, useRef } from "react"

interface Sentiment {
  action: string
  confidence: number
}

export default function MarketOverview() {
  const [symbols, setSymbols] = useState<string[]>([])
  const [input, setInput] = useState("")
  const [sentiments, setSentiments] = useState<Record<string, Sentiment>>({})
  const [summary, setSummary] = useState({
    BUY: 0,
    SELL: 0,
    HOLD: 0,
    avgConf: 0,
  })

  const wsRefs = useRef<Record<string, WebSocket>>({})

  // --- Load saved watchlist ---
  useEffect(() => {
    const saved = localStorage.getItem("market_symbols")
    if (saved) setSymbols(JSON.parse(saved))
    else setSymbols(["R_50", "EURUSD", "GBPUSD"])
  }, [])

  // --- Persist on change ---
  useEffect(() => {
    localStorage.setItem("market_symbols", JSON.stringify(symbols))
  }, [symbols])

  // --- Add/remove controls ---
  const addSymbol = () => {
    const sym = input.trim().toUpperCase()
    if (sym && !symbols.includes(sym)) {
      setSymbols((prev) => [...prev, sym])
      setInput("")
    }
  }

  const removeSymbol = (sym: string) => {
    setSymbols((prev) => prev.filter((s) => s !== sym))
    wsRefs.current[sym]?.close()
    delete wsRefs.current[sym]
  }

  // --- Aggregate sentiment banner ---
  useEffect(() => {
    const vals = Object.values(sentiments)
    if (vals.length === 0) {
      setSummary({ BUY: 0, SELL: 0, HOLD: 0, avgConf: 0 })
      return
    }

    const counts = { BUY: 0, SELL: 0, HOLD: 0 }
    let totalConf = 0

    vals.forEach((s) => {
      counts[s.action as "BUY" | "SELL" | "HOLD"]++
      totalConf += s.confidence
    })

    const avgConf = totalConf / vals.length
    setSummary({ ...counts, avgConf })
  }, [sentiments])

  // --- Live WS feeds for sentiment tracking ---
  useEffect(() => {
    symbols.forEach((sym) => {
      if (wsRefs.current[sym]) return // already connected

      const ws = new WebSocket(`ws://localhost:9021/market/ws/ticks?symbol=${sym}`)
      wsRefs.current[sym] = ws

      ws.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data)

          // ✅ Main sentiment + TradeAssistant sync
          setSentiments((prev) => {
            const next = {
              ...prev,
              [sym]: { action: data.ai_action, confidence: data.ai_confidence },
            }
            // 💾 Sync to TradeAssistant
            localStorage.setItem("ai_signals", JSON.stringify(next))
            return next
          })
        } catch (err) {
          console.error("WS parse error:", err)
        }
      }

      ws.onclose = () => console.warn(`WS closed for ${sym}`)
      ws.onerror = (e) => console.error(`WS error for ${sym}:`, e)
    })

    // Cleanup on unmount
    return () => {
      Object.values(wsRefs.current).forEach((ws) => ws.close())
      wsRefs.current = {}
    }
  }, [symbols])

  const bannerColor =
    summary.BUY > summary.SELL
      ? "bg-emerald-600/40 border-emerald-500/50"
      : summary.SELL > summary.BUY
      ? "bg-red-600/40 border-red-500/50"
      : "bg-slate-700/50 border-slate-600"

  return (
    <Layout title="Market Overview">
      {/* === AI Sentiment Banner === */}
      <div
        className={`flex justify-between items-center border ${bannerColor} rounded-xl p-3 mb-4 text-slate-200 backdrop-blur-sm`}
      >
        <div className="font-semibold tracking-wide">
          BUY: <span className="text-emerald-400">{summary.BUY}</span> | SELL:{" "}
          <span className="text-red-400">{summary.SELL}</span> | HOLD:{" "}
          <span className="text-slate-400">{summary.HOLD}</span>
        </div>
        <div className="text-sm italic text-slate-300">
          Avg confidence: {(summary.avgConf * 100).toFixed(1)}%
        </div>
      </div>

      {/* === Symbol Controls === */}
      <div className="flex items-center gap-3 mb-4">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && addSymbol()}
          className="bg-slate-900 border border-slate-700 rounded-md px-3 py-1 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-emerald-500"
          placeholder="Add symbol (e.g. BTCUSD)"
        />
        <button
          onClick={addSymbol}
          className="bg-emerald-500 text-slate-900 font-semibold px-3 py-1 rounded-md hover:bg-emerald-400 transition"
        >
          Add
        </button>
      </div>

      {/* === Market Feeds === */}
      {symbols.length === 0 ? (
        <p className="text-slate-400 italic">
          No symbols tracked. Add one above.
        </p>
      ) : (
        <div className="flex flex-wrap gap-4 justify-center p-2">
          {symbols.map((sym) => (
            <div
              key={sym}
              className="relative w-full sm:w-[48%] lg:w-[45%] xl:w-[30%]"
            >
              <button
                onClick={() => removeSymbol(sym)}
                className="absolute -top-2 -right-2 bg-red-600 text-white rounded-full w-6 h-6 text-xs font-bold shadow hover:bg-red-500"
              >
                ×
              </button>
              <MarketFeed symbol={sym} />
            </div>
          ))}
        </div>
      )}

      {/* === Floating AI Assistant === */}
      <TradeAssistant />
    </Layout>
  )
}