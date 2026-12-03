import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { Founder } from "../types/contracts";

export default function Founders() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<Founder[]>([]);
  useEffect(() => { api<Founder[]>(`/founders?q=${encodeURIComponent(q)}`).then(setRows).catch(() => {}); }, [q]);
  // TODO(M5): CSV import upload, filters, tags, add-founder form, duplicate/co-founder flags
  return (
    <>
      <h1>Founders</h1>
      <input placeholder="Search…" value={q} onChange={(e) => setQ(e.target.value)} />
      {rows.map((f) => (
        <div className="card" key={f.id}><Link to={`/founders/${f.id}`}>{f.name}</Link> — {f.role ?? ""} <small>{f.review_status}</small></div>
      ))}
    </>
  );
}
