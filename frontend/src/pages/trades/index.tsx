// frontend/src/pages/trades/index.tsx
import Layout from '@/components/Layout'
import Link from 'next/link'
import { useEffect, useState } from 'react'
import { getTrades, Trade } from '@/lib/trades'

export default function TradesList() {
  const [trades, setTrades] = useState<Trade[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getTrades().then(setTrades).finally(() => setLoading(false))
  }, [])

  return (
    <Layout title="Trades">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-xl font-semibold text-slate-100">Trades</h1>
      </div>

      {loading ? (
        <p className="text-slate-400">Loading…</p>
      ) : trades.length === 0 ? (
        <p className="text-slate-500">No trades yet.</p>
      ) : (
        <div className="overflow-auto rounded-lg border border-slate-700">
          <table className="w-full text-sm">
            <thead className="bg-slate-800 text-slate-300">
              <tr>
                <th className="p-2 text-left">ID</th>
                <th className="p-2 text-left">Symbol</th>
                <th className="p-2 text-left">Side</th>
                <th className="p-2 text-left">Entry</th>
                <th className="p-2 text-left">Exit</th>
                <th className="p-2 text-left">PnL %</th>
                <th className="p-2 text-left">Opened</th>
                <th className="p-2 text-left">Closed</th>
                <th className="p-2 text-left">Status</th>
                <th className="p-2 text-left">Action</th>
              </tr>
            </thead>
            <tbody>
              {trades.map((t) => (
                <tr key={t.id} className="hover:bg-slate-800">
                  <td className="p-2 font-mono">{t.id.slice(0, 8)}</td>
                  <td className="p-2">{t.symbol}</td>
                  <td className={`p-2 font-semibold ${t.side === 'BUY' ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {t.side}
                  </td>
                  <td className="p-2">{t.entry_price.toFixed(5)}</td>
                  <td className="p-2">{t.exit_price?.toFixed(5) ?? '—'}</td>
                  <td className={`p-2 ${t.pnl_percent && t.pnl_percent >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {t.pnl_percent?.toFixed(2) ?? '—'}
                  </td>
                  <td className="p-2">{new Date(t.opened_at).toLocaleString()}</td>
                  <td className="p-2">{t.closed_at ? new Date(t.closed_at).toLocaleString() : '—'}</td>
                  <td className="p-2">{t.status}</td>
                  <td className="p-2">
                    <Link href={`/trades/${t.id}`} className="text-emerald-400 hover:underline">
                      View
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Layout>
  )
}