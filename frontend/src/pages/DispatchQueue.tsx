import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import type { DispatchQueueItem } from "../types/contracts";

/** High-speed human-assisted dispatch: C = copy, O = open profile, S = confirm sent, J/K = next/prev. */
export default function DispatchQueue() {
  const [items, setItems] = useState<DispatchQueueItem[]>([]);
  const [i, setI] = useState(0);
  const load = () => api<DispatchQueueItem[]>("/dispatch/queue").then(setItems).catch(() => {});
  useEffect(() => { load(); }, []);
  const cur = items[i];

  const confirmSent = useCallback(async () => {
    if (!cur) return;
    await api(`/dispatch/${cur.draft_id}/confirm`, { method: "POST", headers: { "Idempotency-Key": `draft-${cur.draft_id}` } });
    load();
  }, [cur]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!cur || (e.target as HTMLElement).tagName === "TEXTAREA") return;
      if (e.key === "c") navigator.clipboard.writeText(cur.body);
      if (e.key === "o" && cur.linkedin_url) window.open(cur.linkedin_url, "_blank", "noopener");
      if (e.key === "s") confirmSent();
      if (e.key === "j") setI((x) => Math.min(x + 1, items.length - 1));
      if (e.key === "k") setI((x) => Math.max(x - 1, 0));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [cur, items.length, confirmSent]);

  if (!cur) return <><h1>Review & Dispatch</h1><p>Queue empty.</p></>;
  return (
    <>
      <h1>Review & Dispatch ({i + 1}/{items.length})</h1>
      <div className="card">
        <h3>{cur.founder_name}</h3>
        {cur.warnings.map((w) => <p className="warn" key={w}>⚠ {w}</p>)}
        <pre style={{ whiteSpace: "pre-wrap" }}>{cur.body}</pre>
        <button onClick={() => navigator.clipboard.writeText(cur.body)}>Copy (C)</button>{" "}
        <button disabled={!cur.linkedin_url} onClick={() => window.open(cur.linkedin_url!, "_blank", "noopener")}>Open profile (O)</button>{" "}
        <button onClick={confirmSent}>Mark sent (S)</button>
      </div>
    </>
  );
}
