import Layout from "@/components/Layout";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { safeRequest } from "@/lib/safeRequest";

export default function StrategyList() {
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    safeRequest(() => api.get("/strategies"))
      .then(r => setRows(r.data))
      .finally(() => setLoading(false));
  }, []);

  return (
    <Layout title="Strategies">
      <div className="flex justify-between mb-3">
        <div />
        <Link href="/strategies/new" className="btn btn-prim">+ New Strategy</Link>
      </div>
      {loading ? <p>Loading…</p> : rows.length === 0 ? <p>No strategies yet.</p> : (
        <div className="overflow-auto rounded-xl border border-slate-800">
          <table className="table">
            <thead>
              <tr>
                <th>Name</th><th>Description</th><th>Created</th><th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((s: any) => (
                <tr key={s.id}>
                  <td className="font-semibold">{s.name}</td>
                  <td className="text-slate-300">{s.description}</td>
                  <td>{new Date(s.created_at).toLocaleString()}</td>
                  <td>
                    <Link href={`/strategies/${s.id}`} className="btn btn-ghost">Edit</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Layout>
  );
}