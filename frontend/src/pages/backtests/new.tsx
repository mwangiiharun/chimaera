// frontend/src/pages/backtests/new.tsx
import Layout from '@/components/Layout'
import { useEffect, useState } from 'react'
import { createBacktest } from '@/lib/backtests'
import { safeRequest } from '@/lib/safeRequest'
import { api } from '@/lib/api'
import { useRouter } from 'next/router'

type Strategy = { id: string; name: string }

export default function NewBacktest() {
  const router = useRouter()
  const [strategies, setStrategies] = useState<Strategy[]>([])
  const [strategyId, setStrategyId] = useState('')
  const [symbol, setSymbol] = useState('R_50')
  const [timeframe, setTimeframe] = useState('1m')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    safeRequest(() => api.get('/strategies'))
      .then((res) => setStrategies(res.data))
      .catch(() => setStrategies([]))
  }, [])

  const save = async () => {
    if (!strategyId) {
      alert('Pick a strategy')
      return
    }
    setSaving(true)
    try {
      const created = await createBacktest({ strategy_id: strategyId, symbol, timeframe })
      router.push(`/backtests/${created.id}`)
    } catch {
      alert('Failed to create backtest')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Layout title="New Backtest">
      <h1 className="text-xl font-semibold mb-4">New Backtest</h1>

      <div className="grid gap-4 max-w-xl">
        <label className="grid gap-1">
          <span className="text-sm text-slate-300">Strategy</span>
          <select
            className="px-3 py-2 bg-slate-900 rounded-md border border-slate-700"
            value={strategyId}
            onChange={(e) => setStrategyId(e.target.value)}
          >
            <option value="">— Select —</option>
            {strategies.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>

        <label className="grid gap-1">
          <span className="text-sm text-slate-300">Symbol</span>
          <input
            className="px-3 py-2 bg-slate-900 rounded-md border border-slate-700"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            placeholder="e.g. R_50"
          />
        </label>

        <label className="grid gap-1">
          <span className="text-sm text-slate-300">Timeframe</span>
          <input
            className="px-3 py-2 bg-slate-900 rounded-md border border-slate-700"
            value={timeframe}
            onChange={(e) => setTimeframe(e.target.value)}
            placeholder="e.g. 1m, 5m, 1h"
          />
        </label>

        <div className="flex gap-3">
          <button
            onClick={save}
            disabled={saving}
            className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-900 font-semibold disabled:opacity-60"
          >
            {saving ? 'Creating…' : 'Create'}
          </button>
        </div>
      </div>
    </Layout>
  )
}