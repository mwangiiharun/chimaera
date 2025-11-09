// frontend/src/components/Sidebar.tsx
import Link from 'next/link'
import { useRouter } from 'next/router'

const links = [
  { href: '/', label: 'Dashboard' },
  { href: '/strategies', label: 'Strategies' },
  { href: '/backtests', label: 'Backtests' },
  { href: '/runs', label: 'Runs' },
  { href: '/trades', label: 'Trades' },
  { href: '/risk', label: 'Risk' },
  { href: '/market', label: 'Market' },
]

export default function Sidebar() {
  const { pathname } = useRouter()
  return (
    <aside className="w-56 shrink-0 bg-slate-950 border-r border-slate-800 p-3">
      <div className="px-2 py-3 text-slate-200 font-bold">Chimaera</div>
      <nav className="grid gap-1">
        {links.map((l) => {
          const active = pathname === l.href || pathname.startsWith(l.href + '/')
          return (
            <Link
              key={l.href}
              href={l.href}
              className={`px-3 py-2 rounded-md text-sm ${
                active
                  ? 'bg-slate-800 text-slate-100'
                  : 'text-slate-300 hover:bg-slate-900'
              }`}
            >
              {l.label}
            </Link>
          )
        })}
      </nav>
    </aside>
  )
}