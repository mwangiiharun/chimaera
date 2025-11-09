// frontend/src/lib/trades.ts
import { api } from '@/lib/api'
import { safeRequest } from '@/lib/safeRequest'

export type Trade = {
  id: string
  run_id: string
  symbol: string
  side: 'BUY' | 'SELL'
  entry_price: number
  exit_price?: number | null
  pnl_percent?: number | null
  opened_at: string
  closed_at?: string | null
  status: 'OPEN' | 'CLOSED'
}

export async function getTrades(): Promise<Trade[]> {
  const res = await safeRequest(() => api.get('/trades'))
  return res.data
}

export async function getTrade(id: string): Promise<Trade> {
  const res = await safeRequest(() => api.get(`/trades/${id}`))
  return res.data
}