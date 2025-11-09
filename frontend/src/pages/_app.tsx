import type { AppProps } from "next/app"
import "@/styles/globals.css"
import TradeAssistant from "@/components/TradeAssistant"
import { ToastProvider } from "@/components/ToastProvider"

export default function App({ Component, pageProps }: AppProps) {
  return (
    <ToastProvider>
      {/* Render page content */}
      <Component {...pageProps} />

      {/* Global overlays */}
      <TradeAssistant />
    </ToastProvider>
  )
}