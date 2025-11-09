import Layout from "@/components/Layout";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { safeRequest } from "@/lib/safeRequest";

export default function Risk(){
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(()=> {
    safeRequest(()=> api.get('/risk'))
      .then(r=> setRows(r.data))
      .finally(()=> setLoading(false));
  }, [])

  return (
    <Layout title="Risk Policies">
      {loading ? <p>Loading…</p> : rows.length===0 ? <p>No policies.</p> : (
        <div className="overflow-auto rounded-xl border border-slate-800">
          <table className="table">
            <thead>
              <tr>
                <th>Name</th><th>Max DD %</th><th>Daily Loss %</th><th>Pos Size %</th><th>Cooldown (s)</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r:any)=>(
                <tr key={r.id}>
                  <td className="font-semibold">{r.name}</td>
                  <td>{r.max_drawdown_pct}</td>
                  <td>{r.daily_loss_limit_pct}</td>
                  <td>{r.position_size_pct}</td>
                  <td>{r.cooldown_seconds}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Layout>
  );
}