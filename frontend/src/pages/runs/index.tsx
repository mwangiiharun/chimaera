// frontend/src/pages/runs/index.tsx
import Layout from '@/components/Layout'
import Link from 'next/link'
import { useEffect, useState } from 'react'
import { getRuns, Run } from '@/lib/runs'

export default function RunsList() {
  const [runs, setRuns] = useState<Run[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getRuns().then(setRuns).finally(() => setLoading(false))
  }, [])

  return (
    <Layout title="Runs">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-xl font-semibold text-slate-100">Runs</h1>
      </div>

      {loading ? (
        <p className="text-slate-400">Loading…</p>
      ) : runs.length === 0 ? (
        <p className="text-slate-500">No runs yet.</p>
      ) : (
        <div className="overflow-auto rounded-lg border border-slate-700">
          <table className="w-full text-sm">
            <thead className="bg-slate-800 text-slate-300">
              <tr>
                <th className="p-2 text-left">ID</th>
                <th className="p-2 text-left">Strategy</th>
                <th className="p-2 text-left">Symbol</th>
                <th className="p-2 text-left">Start Balance</th>
                <th className="p-2 text-left">End Balance</th>
                <th className="p-2 text-left">PnL %</th>
                <th className="p-2 text-left">Status</th>
                <th className="p-2 text-left">Action</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.id} className="hover:bg-slate-800">
                  <td className="p-2 font-mono">{r.id.slice(0, 8)}</td>
                  <td className="p-2">{r.strategy_name ?? r.strategy_id.slice(0, 8)}</td>
                  <td className="p-2">{r.symbol}</td>
                  <td className="p-2">{r.balance_start.toFixed(2)}</td>
                  <td className="p-2">{r.balance_end?.toFixed(2) ?? '—'}</td>
                  <td className={`p-2 ${r.pnl_percent && r.pnl_percent >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {r.pnl_percent?.toFixed(2) ?? '—'}
                  </td>
                  <td className="p-2">{r.status}</td>
                  <td className="p-2">
                    <Link href={`/runs/${r.id}`} className="text-emerald-400 hover:underline">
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