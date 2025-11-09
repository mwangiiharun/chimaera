import Layout from "@/components/Layout";
import { useRouter } from "next/router";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { safeRequest } from "@/lib/safeRequest";

export default function StrategyDetail() {
  const router = useRouter();
  const { id } = router.query;
  const [data, setData] = useState<any>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [graph, setGraph] = useState("");

  useEffect(() => {
    if (!id) return;
    safeRequest(() => api.get(`/strategies/${id}`))
      .then(r => {
        setData(r.data);
        setName(r.data.name ?? "");
        setDescription(r.data.description ?? "");
        setGraph(JSON.stringify(r.data.graph ?? {}, null, 2));
      });
  }, [id]);

  async function save() {
    const payload = { name, description, graph: JSON.parse(graph) };
    const res = await safeRequest(() => api.post(`/strategies`, payload)); // simple: create new version
    setData(res.data);
    alert("Saved");
  }

  return (
    <Layout title="Edit Strategy">
      {!data ? <p>Loading…</p> : (
        <div className="grid gap-3">
          <input className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" value={name} onChange={e=>setName(e.target.value)} />
          <input className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700" value={description} onChange={e=>setDescription(e.target.value)} />
          <textarea rows={16} className="px-3 py-2 rounded-md bg-slate-900 border border-slate-700 font-mono" value={graph} onChange={e=>setGraph(e.target.value)} />
          <div><button onClick={save} className="btn btn-prim">Save</button></div>
        </div>
      )}
    </Layout>
  );
}