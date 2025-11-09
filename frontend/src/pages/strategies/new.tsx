import Layout from "@/components/Layout";
import { useState } from "react";
import { api } from "@/lib/api";
import { safeRequest } from "@/lib/safeRequest";
import { useRouter } from "next/router";

export default function StrategyNew() {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [graph, setGraph] = useState("{\n  \"nodes\": [],\n  \"edges\": []\n}");
  const router = useRouter();

  async function save() {
    const payload = { name, description, graph: JSON.parse(graph) };
    const res = await safeRequest(() => api.post("/strategies", payload));
    router.push(`/strategies/${res.data.id}`);
  }

  return (
    <Layout title="New Strategy">
      <div className="grid gap-3">
        <input className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" placeholder="Name" value={name} onChange={e=>setName(e.target.value)} />
        <input className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" placeholder="Description" value={description} onChange={e=>setDescription(e.target.value)} />
        <textarea rows={12} className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700 font-mono" value={graph} onChange={e=>setGraph(e.target.value)} />
        <div><button onClick={save} className="btn btn-prim">Save</button></div>
      </div>
    </Layout>
  );
}