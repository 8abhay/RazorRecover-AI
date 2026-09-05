import React from "react";
import { Search } from "lucide-react";
import { Badge } from "../common/Badge";
import { useSystemHealth } from "../../services/healthApi";

export const TopNav: React.FC = () => {
  const { data: health, isSuccess } = useSystemHealth();

  return (
    <header className="h-16 px-6 bg-slate-950/80 backdrop-blur-md border-b border-slate-800/80 flex items-center justify-between gap-4 sticky top-0 z-30">
      {/* Search & Scope */}
      <div className="flex items-center gap-4 flex-1 max-w-lg">
        <div className="relative w-full">
          <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            placeholder="Search payments, event IDs, customer IDs..."
            className="w-full bg-slate-900 border border-slate-800 rounded-md pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500 transition-colors"
          />
        </div>
      </div>

      {/* Global Actions & Status */}
      <div className="flex items-center gap-3">
        {/* Environment Indicator */}
        <Badge variant="info" size="sm">
          TEST / SANDBOX
        </Badge>

        {/* Backend & DB Health Telemetry Badge */}
        {isSuccess && health ? (
          <Badge
            variant={health.status === "healthy" ? "success" : "warning"}
            size="sm"
          >
            SYSTEM: {health.status.toUpperCase()}
          </Badge>
        ) : (
          <Badge variant="neutral" size="sm">
            CONNECTING...
          </Badge>
        )}

        <div className="h-5 w-px bg-slate-800 mx-1" />

        {/* Merchant Identity Shell */}
        <div className="flex items-center gap-2.5 px-2 py-1 rounded-md hover:bg-slate-900 cursor-pointer transition-colors border border-transparent hover:border-slate-800">
          <div className="w-7 h-7 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-xs font-semibold text-slate-300">
            M
          </div>
          <div className="text-left">
            <div className="text-xs font-semibold text-slate-200">Merchant Primary</div>
            <div className="text-[10px] text-slate-500 font-mono">Role: Operator</div>
          </div>
        </div>
      </div>
    </header>
  );
};
