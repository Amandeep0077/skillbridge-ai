import React from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  BookOpen,
  Briefcase,
  Compass,
  LayoutDashboard,
  LogOut,
  Map,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/profile", label: "Profile & Skills", icon: UserCheck },
  { to: "/roles", label: "Target Roles & Industry", icon: Briefcase },
  { to: "/gap-analysis", label: "Skill Gap Analyzer", icon: Compass },
  { to: "/roadmap", label: "Learning Roadmap", icon: Map },
  { to: "/resources", label: "Free Resources", icon: BookOpen },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const handleLogout = () => {
    logout();
    queryClient.clear();
    navigate("/");
  };

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-slate-50">
      {/* Sidebar */}
      <aside className="w-full md:w-64 md:sticky md:top-0 md:h-screen bg-slate-900 text-slate-100 flex flex-col shrink-0">
        <div className="p-5 border-b border-slate-800 flex items-center justify-between gap-2.5">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-blue-600 flex items-center justify-center shadow">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <div>
              <div className="font-bold text-base tracking-tight text-white">SkillBridge AI</div>
              <div className="text-xs text-slate-400">Career Readiness Platform</div>
            </div>
          </div>
          <Button
            variant="ghost"
            size="sm"
            className="md:hidden text-slate-200 hover:bg-slate-800 hover:text-white"
            onClick={handleLogout}
          >
            <LogOut className="h-4 w-4" />
            Logout
          </Button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors",
                    isActive
                      ? "bg-blue-600 text-white"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  )
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        <div className="hidden md:block p-4 border-t border-slate-800 space-y-3">
          <div className="text-xs text-slate-400">
            <div className="font-medium text-slate-200 truncate">{user?.full_name}</div>
            <div className="truncate">{user?.email}</div>
          </div>
          <Button
            variant="outline"
            size="sm"
            className="w-full justify-start border-slate-700 bg-slate-800 text-slate-100 hover:bg-rose-600 hover:border-rose-600 hover:text-white"
            onClick={handleLogout}
          >
            <LogOut className="h-4 w-4" />
            Logout
          </Button>
        </div>
      </aside>

      {/* Main Content Area with Sticky Top Bar */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 bg-white/90 backdrop-blur border-b border-slate-200 px-4 md:px-8 h-14 flex items-center justify-between">
          <div className="text-xs md:text-sm text-slate-500 truncate">
            Signed in as <span className="font-semibold text-slate-800">{user?.full_name}</span>
          </div>
          <Button
            variant="outline"
            size="sm"
            className="text-slate-700 hover:text-rose-700 hover:border-rose-300 hover:bg-rose-50"
            onClick={handleLogout}
          >
            <LogOut className="h-4 w-4" />
            Logout
          </Button>
        </header>

        <main className="flex-1 p-4 md:p-8 max-w-7xl mx-auto w-full">{children}</main>
      </div>
    </div>
  );
}
