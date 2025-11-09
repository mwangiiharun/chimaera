/**
 * Layout.tsx
 * ------------------------------------------------------------
 * Main app shell for all pages.
 * Provides sidebar navigation, top header, sentiment pulse,
 * and floating AI TradeAssistant overlay.
 */

import Link from "next/link"
import { useRouter } from "next/router"
import { ReactNode } from "react"
import SentimentPulse from "@/components/SentimentPulse"
import TradeAssistant from "@/components/TradeAssistant"

interface Props {
  children: ReactNode
  title?: string
}

const menu = [
  { name: "Dashboard", href: "/" },
  { name: "Strategies", href: "/strategies" },
  { name: "Backtests", href: "/backtests" },
  { name: "Runs", href: "/runs" },
  { name: "Trades", href: "/trades" },
  { name: "Risk", href: "/risk" },
  { name: "Market", href: "/market" },
  { name: "Sentiment", href: "/market/sentiment" },
]

export default function Layout({ children, title }: Props) {
  const router = useRouter()

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex">
      {/* === Sidebar === */}
      <aside className="hidden md:flex md:flex-col w-64 border-r border-slate-800 bg-slate-900/80 backdrop-blur-lg p-4">
        <div className="text-2xl font-extrabold mb-6 tracking-wide text-emerald-400">
          ⚡ Chimaera
        </div>

        <nav className="flex-1 space-y-1">
          {menu.map((item) => {
            const active = router.pathname === item.href
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`block px-3 py-2 rounded-lg text-sm font-medium transition-all ${
                  active
                    ? "bg-emerald-600/20 text-emerald-400"
                    : "text-slate-300 hover:bg-slate-800 hover:text-slate-100"
                }`}
              >
                {item.name}
              </Link>
            )
          })}
        </nav>

        {/* === Sidebar bottom widgets === */}
        <div className="mt-auto pt-4 border-t border-slate-800">
          <SentimentPulse />
          <p className="text-[11px] text-slate-500 mt-3">
            v6.2 — Adaptive Learning Mode (Demo)
          </p>
        </div>
      </aside>

      {/* === Main Content === */}
      <main className="flex-1 flex flex-col">
        {/* Header */}
        <header className="flex justify-between items-center px-4 md:px-6 py-3 border-b border-slate-800 bg-slate-900/60 backdrop-blur-md">
          <h1 className="text-lg font-semibold text-slate-200 truncate">
            {title || "Chimaera AI Trader"}
          </h1>
          <div className="md:hidden">
            {/* Small-screen Pulse */}
            <SentimentPulse />
          </div>
        </header>

        {/* Content */}
        <div className="flex-1 p-4 md:p-6 overflow-y-auto">{children}</div>
      </main>

      {/* Floating AI Assistant */}
      <TradeAssistant />
    </div>
  )
}