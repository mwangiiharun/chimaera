// frontend/src/lib/market.ts
import { api } from '@/lib/api'
import { safeRequest } from '@/lib/safeRequest'

export type MarketTick = {
  symbol: string
  price: number
  timestamp: number
  ai_action?: 'BUY' | 'SELL' | 'HOLD'
  ai_confidence?: number
}

export async function getSymbols(): Promise<string[]> {
  const res = await safeRequest(() => api.get('/market/symbols'))
  return res.data
}