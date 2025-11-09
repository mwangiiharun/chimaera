// frontend/src/pages/backtests/index.tsx
import Layout from '@/components/Layout'
import Link from 'next/link'
import { useEffect, useState } from 'react'
import { getBacktests, Backtest } from '@/lib/backtests'

export default function BacktestList() {
  const [backtests, setBacktests] = useState<Backtest[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getBacktests()
      .then(setBacktests)
      .finally(() => setLoading(false))
  }, [])

  return (
    <Layout title="Backtests">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-xl font-semibold text-slate-100">Backtests</h1>
        <Link
          href="/backtests/new"
          className="bg-emerald-500 hover:bg-emerald-400 text-slate-900 px-4 py-2 rounded-lg font-semibold"
        >
          + New Backtest
        </Link>
      </div>

      {loading ? (
        <p className="text-slate-400">Loading…</p>
      ) : backtests.length === 0 ? (
        <p className="text-slate-500">No backtests yet.</p>
      ) : (
        <div className="overflow-auto rounded-lg border border-slate-700">
          <table className="w-full text-sm">
            <thead className="bg-slate-800 text-slate-300">
              <tr>
                <th className="p-2 text-left">ID</th>
                <th className="p-2 text-left">Strategy</th>
                <th className="p-2 text-left">Symbol</th>
                <th className="p-2 text-left">Timeframe</th>
                <th className="p-2 text-left">Profit %</th>
                <th className="p-2 text-left">Sharpe</th>
                <th className="p-2 text-left">Status</th>
                <th className="p-2 text-left">Action</th>
              </tr>
            </thead>
            <tbody>
              {backtests.map((b) => (
                <tr key={b.id} className="hover:bg-slate-800">
                  <td className="p-2 font-mono">{b.id.slice(0, 8)}</td>
                  <td className="p-2">{b.strategy_name ?? b.strategy_id.slice(0, 8)}</td>
                  <td className="p-2">{b.symbol}</td>
                  <td className="p-2">{b.timeframe}</td>
                  <td className="p-2 text-emerald-400">
                    {b.profit_percent ?? '—'}
                  </td>
                  <td className="p-2 text-amber-300">
                    {b.sharpe_ratio ?? '—'}
                  </td>
                  <td className="p-2">{b.status}</td>
                  <td className="p-2">
                    <Link
                      href={`/backtests/${b.id}`}
                      className="text-emerald-400 hover:underline"
                    >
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