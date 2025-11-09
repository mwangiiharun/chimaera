// frontend/src/pages/backtests/[id].tsx
import Layout from '@/components/Layout'
import { useRouter } from 'next/router'
import { useEffect, useState } from 'react'
import { getBacktest, Backtest } from '@/lib/backtests'
import Link from 'next/link'

export default function BacktestDetail() {
  const router = useRouter()
  const { id } = router.query
  const [data, setData] = useState<Backtest | null>(null)
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>('loading')

  useEffect(() => {
    if (!id) return
    getBacktest(id as string)
      .then((d) => {
        setData(d)
        setStatus('ok')
      })
      .catch(() => setStatus('error'))
  }, [id])

  return (
    <Layout title="Backtest">
      {status === 'loading' && <p className="text-amber-400">Loading…</p>}
      {status === 'error' && <p className="text-rose-500">Failed to load backtest.</p>}
      {status === 'ok' && data && (
        <div className="grid gap-4">
          <div className="flex items-center justify-between">
            <h1 className="text-xl font-semibold text-slate-100">
              Backtest {data.id.slice(0, 8)}
            </h1>
            <Link href="/backtests" className="text-emerald-400 hover:underline">
              ← All Backtests
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-lg border border-slate-700 p-4">
              <h2 className="font-semibold text-slate-200 mb-2">Overview</h2>
              <div className="space-y-1 text-sm">
                <div><span className="text-slate-400">Strategy: </span>{data.strategy_name ?? data.strategy_id}</div>
                <div><span className="text-slate-400">Symbol: </span>{data.symbol}</div>
                <div><span className="text-slate-400">Timeframe: </span>{data.timeframe}</div>
                <div><span className="text-slate-400">Status: </span>{data.status}</div>
                <div><span className="text-slate-400">Created: </span>{new Date(data.created_at).toLocaleString()}</div>
              </div>
            </div>

            <div className="rounded-lg border border-slate-700 p-4">
              <h2 className="font-semibold text-slate-200 mb-2">Results</h2>
              <div className="space-y-1 text-sm">
                <div>
                  <span className="text-slate-400">Profit %: </span>
                  <span className="text-emerald-400">{data.profit_percent ?? '—'}</span>
                </div>
                <div>
                  <span className="text-slate-400">Sharpe: </span>
                  <span className="text-amber-300">{data.sharpe_ratio ?? '—'}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}