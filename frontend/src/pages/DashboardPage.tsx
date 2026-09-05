import React from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  Ban,
  CheckCircle2,
  Database,
  Gauge,
  Play,
  Server,
  ShieldAlert,
  UserCheck,
  Wallet,
} from "lucide-react";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/common/Card";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyState } from "../components/common/EmptyState";
import { SyntheticDataNotice } from "../components/common/SyntheticDataNotice";
import { useSystemHealth } from "../services/healthApi";
import { useLatestSimulation } from "../services/simulationApi";

const formatCurrency = (value: number): string =>
  `₹ ${value.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export const DashboardPage: React.FC = () => {
  const { data: health, isLoading } = useSystemHealth();
  const { data: simulation, isLoading: isSimulationLoading } = useLatestSimulation();

  return (
    <div>
      <PageHeader
        title="Recovery Command Center"
        subtitle="Real-time telemetry, failure intelligence, and autonomous recovery orchestration."
        badge={<Badge variant="info">ARCHITECTURE FOUNDATION</Badge>}
        breadcrumbs={["RazorRecover", "Command Center"]}
      />

      {/* Recovery Performance Metrics - sourced from the latest /simulate/batch run */}
      {isSimulationLoading ? null : simulation ? (
        <>
          <SyntheticDataNotice className="mb-4" />
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-6">
            <Card title="Revenue at Risk" subtitle="Failed transaction exposure">
              <div className="flex items-center gap-2">
                <Wallet className="w-4 h-4 text-rose-400" />
                <div className="text-lg font-bold font-mono text-white">
                  {formatCurrency(simulation.revenue_at_risk)}
                </div>
              </div>
            </Card>

            <Card title="Simulated Recovered Revenue" subtitle="Recovered via agent actions">
              <div className="flex items-center gap-2">
                <Gauge className="w-4 h-4 text-emerald-400" />
                <div className="text-lg font-bold font-mono text-emerald-400">
                  {formatCurrency(simulation.recovered_revenue)}
                </div>
              </div>
            </Card>

            <Card title="Recovery Rate" subtitle="Recovered / total failed revenue">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-blue-400" />
                <div className="text-lg font-bold font-mono text-white">
                  {simulation.recovery_rate_percentage.toFixed(2)}%
                </div>
              </div>
            </Card>

            <Card title="Successful Recoveries" subtitle="Payments recovered">
              <div className="flex items-center gap-2">
                <UserCheck className="w-4 h-4 text-emerald-400" />
                <div className="text-lg font-bold font-mono text-white">
                  {simulation.successful_recoveries}
                </div>
              </div>
            </Card>

            <Card title="Blocked Actions" subtitle="Blocked by safety policy">
              <div className="flex items-center gap-2">
                <Ban className="w-4 h-4 text-rose-400" />
                <div className="text-lg font-bold font-mono text-white">
                  {simulation.blocked_actions}
                </div>
              </div>
            </Card>

            <Card title="Human Approvals" subtitle="Routed for manual review">
              <div className="flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-amber-400" />
                <div className="text-lg font-bold font-mono text-white">
                  {simulation.human_approvals}
                </div>
              </div>
            </Card>
          </div>
        </>
      ) : (
        <Card className="mb-6">
          <EmptyState
            icon={<AlertOctagon className="w-6 h-6 text-amber-400" />}
            title="No simulation data yet"
            description="Recovery metrics are derived from the deterministic batch simulation pipeline. Run a simulation to populate Revenue at Risk, Recovery Rate, and governance metrics with real backend results."
            action={
              <Link to="/simulation">
                <Button variant="primary" size="sm" leftIcon={<Play className="w-3.5 h-3.5" />}>
                  Go to Simulation Lab
                </Button>
              </Link>
            }
          />
        </Card>
      )}

      {/* Real Infrastructure Health Matrix */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <Card
          title="FastAPI Application"
          subtitle="Modular Monolith Runtime"
          headerAction={<Badge variant="success">ACTIVE</Badge>}
        >
          <div className="flex items-center gap-3">
            <Server className="w-8 h-8 text-blue-400 p-1.5 bg-blue-950/60 rounded border border-blue-800/60" />
            <div>
              <div className="text-lg font-bold text-white font-mono">
                {health?.version ? `v${health.version}` : "v0.1.0"}
              </div>
              <div className="text-xs text-slate-400">
                Environment: <span className="font-mono text-slate-300">{health?.environment || "development"}</span>
              </div>
            </div>
          </div>
        </Card>

        <Card
          title="PostgreSQL 16"
          subtitle="Primary Relational & Event Store"
          headerAction={
            <Badge
              variant={
                health?.services.database.status === "healthy" ? "success" : "danger"
              }
            >
              {health?.services.database.status?.toUpperCase() || (isLoading ? "CHECKING" : "OFFLINE")}
            </Badge>
          }
        >
          <div className="flex items-center gap-3">
            <Database className="w-8 h-8 text-emerald-400 p-1.5 bg-emerald-950/60 rounded border border-emerald-800/60" />
            <div>
              <div className="text-lg font-bold text-white font-mono">
                {health?.services.database.latency_ms !== undefined
                  ? `${health.services.database.latency_ms} ms`
                  : "--"}
              </div>
              <div className="text-xs text-slate-400">
                {health?.services.database.details || "PostgreSQL connection pool"}
              </div>
            </div>
          </div>
        </Card>

        <Card
          title="Redis 7 Engine"
          subtitle="Pub/Sub & Idempotency Locking"
          headerAction={
            <Badge
              variant={
                health?.services.redis.status === "healthy"
                  ? "success"
                  : health?.services.redis.status === "degraded"
                  ? "warning"
                  : "danger"
              }
            >
              {health?.services.redis.status?.toUpperCase() || (isLoading ? "CHECKING" : "OFFLINE")}
            </Badge>
          }
        >
          <div className="flex items-center gap-3">
            <Activity className="w-8 h-8 text-amber-400 p-1.5 bg-amber-950/60 rounded border border-amber-800/60" />
            <div>
              <div className="text-lg font-bold text-white font-mono">
                {health?.services.redis.latency_ms !== undefined
                  ? `${health.services.redis.latency_ms} ms`
                  : "--"}
              </div>
              <div className="text-xs text-slate-400">
                {health?.services.redis.details || "Redis event queue & locks"}
              </div>
            </div>
          </div>
        </Card>
      </div>

      {/* Architecture Readiness Checklist */}
      <Card
        title="Foundation Architecture & Module Contracts"
        subtitle="Core modules established in compliance with August 26, 2026 MVP scope"
        className="mb-6"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="p-3.5 rounded border border-slate-800 bg-slate-950/40">
            <div className="flex items-center gap-2 mb-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <h4 className="text-xs font-semibold text-slate-200">Database & Alembic</h4>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              PostgreSQL schema initialized with UUIDs, indexes, and idempotency protection.
            </p>
          </div>

          <div className="p-3.5 rounded border border-slate-800 bg-slate-950/40">
            <div className="flex items-center gap-2 mb-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <h4 className="text-xs font-semibold text-slate-200">Webhook Deduplication</h4>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              Two-stage idempotency engine using PostgreSQL constraints + Redis atomic locks.
            </p>
          </div>

          <div className="p-3.5 rounded border border-slate-800 bg-slate-950/40">
            <div className="flex items-center gap-2 mb-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <h4 className="text-xs font-semibold text-slate-200">ML Contract Boundary</h4>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              Strict XGBoost & scikit-learn interfaces: Probability, Confidence, Model Version.
            </p>
          </div>

          <div className="p-3.5 rounded border border-slate-800 bg-slate-950/40">
            <div className="flex items-center gap-2 mb-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <h4 className="text-xs font-semibold text-slate-200">Agentic AI Contract</h4>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              LangGraph state machine contracts: Input State → Reasoning → Decision + Explanation.
            </p>
          </div>

          <div className="p-3.5 rounded border border-slate-800 bg-slate-950/40">
            <div className="flex items-center gap-2 mb-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <h4 className="text-xs font-semibold text-slate-200">Safety Policy Engine</h4>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              Merchant constraints boundary: ALLOW, BLOCK, REQUIRE_HUMAN_APPROVAL.
            </p>
          </div>

          <div className="p-3.5 rounded border border-slate-800 bg-slate-950/40">
            <div className="flex items-center gap-2 mb-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <h4 className="text-xs font-semibold text-slate-200">Append-Only Audit Trail</h4>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              Tamper-evident audit logging for all ingested events, decisions, and outcomes.
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
};
