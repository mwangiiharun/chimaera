// frontend/src/lib/runs.ts
import { api } from '@/lib/api'
import { safeRequest } from '@/lib/safeRequest'

export type Run = {
  id: string
  strategy_id: string
  strategy_name?: string
  symbol: string
  balance_start: number
  balance_end?: number | null
  pnl_percent?: number | null
  status: 'RUNNING' | 'COMPLETED' | 'ERROR' | 'STOPPED'
  created_at: string
}

export async function getRuns(): Promise<Run[]> {
  const res = await safeRequest(() => api.get('/runs'))
  return res.data
}

export async function getRun(id: string): Promise<Run> {
  const res = await safeRequest(() => api.get(`/runs/${id}`))
  return res.data
}