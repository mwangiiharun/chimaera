import Layout from "@/components/Layout";
import { useState } from "react";
import { api } from "@/lib/api";
import { safeRequest } from "@/lib/safeRequest";
import { useRouter } from "next/router";

export default function RiskNew() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [maxDD, setMaxDD] = useState(20);
  const [daily, setDaily] = useState(5);
  const [pos, setPos] = useState(1);
  const [cool, setCool] = useState(60);

  async function save() {
    await safeRequest(() => api.post("/risk", {
      name,
      max_drawdown_pct: maxDD,
      daily_loss_limit_pct: daily,
      position_size_pct: pos,
      cooldown_seconds: cool
    }));
    router.push("/risk");
  }

  return (
    <Layout title="New Risk Policy">
      <div className="grid gap-3">
        <input className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" placeholder="Name" value={name} onChange={e=>setName(e.target.value)} />
        <div className="grid grid-cols-2 gap-3">
          <label className="grid">
            <span className="text-sm text-slate-400">Max DD %</span>
            <input type="number" className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" value={maxDD} onChange={e=>setMaxDD(Number(e.target.value))} />
          </label>
          <label className="grid">
            <span className="text-sm text-slate-400">Daily Loss %</span>
            <input type="number" className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" value={daily} onChange={e=>setDaily(Number(e.target.value))} />
          </label>
          <label className="grid">
            <span className="text-sm text-slate-400">Position Size %</span>
            <input type="number" className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" value={pos} onChange={e=>setPos(Number(e.target.value))} />
          </label>
          <label className="grid">
            <span className="text-sm text-slate-400">Cooldown (s)</span>
            <input type="number" className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" value={cool} onChange={e=>setCool(Number(e.target.value))} />
          </label>
        </div>
        <button onClick={save} className="btn btn-prim">Save</button>
      </div>
    </Layout>
  );
}