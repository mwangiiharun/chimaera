// frontend/src/lib/backtests.ts
import { api } from '@/lib/api'
import { safeRequest } from '@/lib/safeRequest'

export type Backtest = {
  id: string
  strategy_id: string
  strategy_name?: string
  symbol: string
  timeframe: string
  profit_percent?: number | null
  sharpe_ratio?: number | null
  status: 'PENDING' | 'RUNNING' | 'DONE' | 'ERROR'
  created_at: string
}

export async function getBacktests(): Promise<Backtest[]> {
  const res = await safeRequest(() => api.get('/backtests'))
  return res.data
}

export async function getBacktest(id: string): Promise<Backtest> {
  const res = await safeRequest(() => api.get(`/backtests/${id}`))
  return res.data
}

export async function createBacktest(payload: {
  strategy_id: string
  symbol: string
  timeframe: string
}): Promise<Backtest> {
  const res = await safeRequest(() => api.post('/backtests', payload))
  return res.data
}