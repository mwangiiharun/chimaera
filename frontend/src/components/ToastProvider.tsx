/**
 * ToastProvider.tsx — Chimaera v6+
 * ------------------------------------------------------------
 * Global toast notification context with glowing gradient borders
 * and emoji accent animations (✅ 🛑 ⚠️).
 *
 * Usage:
 *   const { pushToast } = useToast()
 *   pushToast("✅ Auto-trading enabled", "success")
 */

import { createContext, useContext, useState, useCallback } from "react"
import { motion, AnimatePresence } from "framer-motion"

interface Toast {
  id: string
  message: string
  type?: "success" | "error" | "info"
}

const ToastContext = createContext<{ pushToast: (msg: string, type?: Toast["type"]) => void }>({
  pushToast: () => {},
})

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])

  const pushToast = useCallback((message: string, type: Toast["type"] = "info") => {
    const id = Math.random().toString(36).slice(2)
    const toast = { id, message, type }
    setToasts((prev) => [...prev, toast])
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3500)
  }, [])

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      {/* Toast container (top-right corner) */}
      <div className="fixed top-4 right-4 z-[9999] space-y-3">
        <AnimatePresence>
          {toasts.map((t) => {
            const color =
              t.type === "success"
                ? "from-emerald-400 to-emerald-600 border-emerald-400/70"
                : t.type === "error"
                ? "from-red-400 to-red-600 border-red-400/70"
                : "from-slate-400 to-slate-600 border-slate-500/70"

            const emoji =
              t.type === "success" ? "✅" : t.type === "error" ? "🛑" : "⚙️"

            return (
              <motion.div
                key={t.id}
                initial={{ opacity: 0, y: -25, scale: 0.95 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: 25, scale: 0.9 }}
                transition={{ duration: 0.35 }}
                className={`relative overflow-hidden rounded-xl border shadow-lg backdrop-blur-md bg-gradient-to-br ${color} text-white px-4 py-3 font-medium`}
              >
                {/* Glow pulse ring */}
                <motion.div
                  className="absolute inset-0 rounded-xl blur-xl opacity-30 bg-gradient-to-br from-white/30 to-transparent"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: [0.1, 0.4, 0.1] }}
                  transition={{ repeat: Infinity, duration: 2 }}
                />
                <div className="relative flex items-center gap-2">
                  <motion.span
                    initial={{ scale: 0.8 }}
                    animate={{ scale: [1.1, 0.9, 1.1] }}
                    transition={{ repeat: Infinity, duration: 1.8 }}
                    className="text-xl"
                  >
                    {emoji}
                  </motion.span>
                  <span className="z-10">{t.message}</span>
                </div>
              </motion.div>
            )
          })}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  )
}

export const useToast = () => useContext(ToastContext)