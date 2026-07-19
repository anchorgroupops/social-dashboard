import { NavLink, Outlet } from "react-router-dom";
import StatusPulse from "./StatusPulse.tsx";

const navItems = [
  { to: "/", label: "Daily Digest", icon: "📋" },
  { to: "/scheduled", label: "Scheduled", icon: "📅" },
  { to: "/settings", label: "Settings", icon: "⚙️" },
];

export default function Layout() {
  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-56 shrink-0 bg-anchor-teal flex flex-col">
        <div className="p-5 border-b border-anchor-teal-light">
          <h1 className="text-xl font-heading text-white tracking-wide">
            ⚓ Anchor OS
          </h1>
          <p className="text-xs text-anchor-aqua mt-1">Social Media Dashboard</p>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors ${
                  isActive
                    ? "bg-anchor-dark text-white"
                    : "text-anchor-sand/80 hover:bg-anchor-teal-light hover:text-white"
                }`
              }
            >
              <span>{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="p-4 border-t border-anchor-teal-light text-xs text-anchor-sand/50">
          The Anchor Group
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="h-14 shrink-0 bg-anchor-dark-light border-b border-anchor-teal/30 flex items-center justify-between px-6">
          <div />
          <StatusPulse />
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
