import { NavLink, Route, Routes } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import Founders from "./pages/Founders";
import FounderDetail from "./pages/FounderDetail";
import Campaigns from "./pages/Campaigns";
import DispatchQueue from "./pages/DispatchQueue";
import Inbox from "./pages/Inbox";

const links = [
  ["/", "Dashboard"], ["/founders", "Founders"], ["/campaigns", "Campaigns"],
  ["/dispatch", "Review & Dispatch"], ["/inbox", "Inbox"],
] as const;

export default function App() {
  return (
    <div className="layout">
      <nav>
        <h3 style={{ color: "#fff" }}>Orbit</h3>
        {links.map(([to, label]) => <NavLink key={to} to={to} end>{label}</NavLink>)}
      </nav>
      <main>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/founders" element={<Founders />} />
          <Route path="/founders/:id" element={<FounderDetail />} />
          <Route path="/campaigns" element={<Campaigns />} />
          <Route path="/dispatch" element={<DispatchQueue />} />
          <Route path="/inbox" element={<Inbox />} />
        </Routes>
      </main>
    </div>
  );
}
