import { useEffect, useState } from "react";
import { api } from "../api/client";

export default function Dashboard() {
  const [m, setM] = useState<Record<string, number>>({});
  useEffect(() => { api<Record<string, number>>("/dashboard/metrics").then(setM).catch(() => {}); }, []);
  return (
    <>
      <h1>Dashboard</h1>
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        {Object.entries(m).map(([k, v]) => <div className="card" key={k}><b>{v}</b><div>{k.replace(/_/g, " ")}</div></div>)}
      </div>
    </>
  );
}
