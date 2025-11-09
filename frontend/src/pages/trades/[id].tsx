// frontend/src/pages/trades/[id].tsx
import Layout from '@/components/Layout'
import { useRouter } from 'next/router'
import { useEffect, useState } from 'react'
import { getTrade, Trade } from '@/lib/trades'
import Link from 'next/link'

export default function TradeDetail() {
  const router = useRouter()
  const { id } = router.query
  const [data, setData] = useState<Trade | null>(null)
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>('loading')

  useEffect(() => {
    if (!id) return
    getTrade(id as string)
      .then((d) => {
        setData(d)
        setStatus('ok')
      })
      .catch(() => setStatus('error'))
  }, [id])

  return (
    <Layout title="Trade Detail">
      {status === 'loading' && <p className="text-amber-400">Loading…</p>}
      {status === 'error' && <p className="text-rose-500">Failed to load trade.</p>}
      {status === 'ok' && data && (
        <div className="grid gap-4">
          <div className="flex items-center justify-between">
            <h1 className="text-xl font-semibold text-slate-100">
              Trade {data.id.slice(0, 8)}
            </h1>
            <Link href="/trades" className="text-emerald-400 hover:underline">
              ← All Trades
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-lg border border-slate-700 p-4">
              <h2 className="font-semibold text-slate-200 mb-2">Overview</h2>
              <div className="space-y-1 text-sm">
                <div><span className="text-slate-400">Symbol: </span>{data.symbol}</div>
                <div><span className="text-slate-400">Side: </span>
                  <span className={data.side === 'BUY' ? 'text-emerald-400' : 'text-rose-400'}>
                    {data.side}
                  </span>
                </div>
                <div><span className="text-slate-400">Status: </span>{data.status}</div>
                <div><span className="text-slate-400">Opened: </span>{new Date(data.opened_at).toLocaleString()}</div>
                {data.closed_at && (
                  <div><span className="text-slate-400">Closed: </span>{new Date(data.closed_at).toLocaleString()}</div>
                )}
              </div>
            </div>

            <div className="rounded-lg border border-slate-700 p-4">
              <h2 className="font-semibold text-slate-200 mb-2">Performance</h2>
              <div className="space-y-1 text-sm">
                <div><span className="text-slate-400">Entry: </span>{data.entry_price.toFixed(5)}</div>
                <div><span className="text-slate-400">Exit: </span>{data.exit_price?.toFixed(5) ?? '—'}</div>
                <div>
                  <span className="text-slate-400">PnL %: </span>
                  <span className={data.pnl_percent && data.pnl_percent >= 0 ? 'text-emerald-400' : 'text-rose-400'}>
                    {data.pnl_percent?.toFixed(2) ?? '—'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </Layout>
  )
}