import React, { useState } from "react";
import { SlidersHorizontal, Play, AlertTriangle } from "lucide-react";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { Button } from "../components/common/Button";
import { Badge } from "../components/common/Badge";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { SyntheticDataNotice } from "../components/common/SyntheticDataNotice";
import { useRunBatchSimulation } from "../services/simulationApi";
import { BreakdownItem } from "../types/simulation";

const formatCurrency = (value: number): string =>
  `₹ ${value.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const formatLabel = (key: string): string =>
  key
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");

const BreakdownTable: React.FC<{ title: string; data: Record<string, BreakdownItem> }> = ({
  title,
  data,
}) => {
  const entries = Object.entries(data || {});
  if (entries.length === 0) {
    return (
      <div className="text-xs text-slate-500 italic py-3">No records for this breakdown.</div>
    );
  }

  return (
    <div>
      <h4 className="text-xs font-semibold text-slate-300 mb-2">{title}</h4>
      <div className="overflow-x-auto rounded-md border border-slate-800">
        <table className="w-full text-left text-[11px] border-collapse">
          <thead>
            <tr className="bg-slate-900/90 border-b border-slate-800 text-slate-400 font-semibold uppercase tracking-wider text-[10px]">
              <th className="py-2 px-3">Segment</th>
              <th className="py-2 px-3">Count</th>
              <th className="py-2 px-3">Total Revenue</th>
              <th className="py-2 px-3">Recovered</th>
              <th className="py-2 px-3">Recovery Rate</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 bg-slate-900/30">
            {entries.map(([key, stats]) => (
              <tr key={key} className="hover:bg-slate-800/40 transition-colors">
                <td className="py-2.5 px-3 font-mono text-slate-200">{formatLabel(key)}</td>
                <td className="py-2.5 px-3 text-slate-300">{stats.count}</td>
                <td className="py-2.5 px-3 font-mono text-slate-300">
                  {formatCurrency(stats.total_revenue)}
                </td>
                <td className="py-2.5 px-3 font-mono text-emerald-400">
                  {formatCurrency(stats.recovered_revenue)}
                </td>
                <td className="py-2.5 px-3 font-mono text-blue-300">
                  {(stats.recovery_rate * 100).toFixed(1)}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export const SimulationPage: React.FC = () => {
  const [count, setCount] = useState(100);
  const [seed, setSeed] = useState(42);
  const { mutate, data, isPending, isError, error } = useRunBatchSimulation();

  const handleRun = () => {
    mutate({ count, seed });
  };

  return (
    <div>
      <PageHeader
        title="What-If Strategy Simulator"
        subtitle="Runs a deterministic synthetic batch through the full ML → Agent → Policy → Executor pipeline and measures real revenue recovery lift."
        badge={<Badge variant="purple">SIMULATION LAB</Badge>}
        breadcrumbs={["RazorRecover", "What-If Simulation"]}
        actions={
          <Button
            variant="primary"
            size="sm"
            leftIcon={<Play className="w-3.5 h-3.5" />}
            isLoading={isPending}
            onClick={handleRun}
          >
            Run Simulation
          </Button>
        }
      />

      <SyntheticDataNotice message="This page calls POST /simulate/batch, which generates a deterministic synthetic batch of failed payments and runs each one through the real pipeline. No live Razorpay, SMS, or WhatsApp integrations are triggered." />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <Card title="Simulation Parameters" subtitle="Configure the synthetic batch (POST /simulate/batch)">
            <div className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-300 font-medium mb-1">
                  Batch Size ({count} records)
                </label>
                <input
                  type="range"
                  min={10}
                  max={200}
                  step={10}
                  value={count}
                  onChange={(e) => setCount(Number(e.target.value))}
                  className="w-full accent-blue-600 bg-slate-800"
                  disabled={isPending}
                />
                <div className="flex justify-between text-[10px] text-slate-500 font-mono mt-1">
                  <span>10 (Min)</span>
                  <span>100 (Recommended)</span>
                  <span>200 (Max)</span>
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-medium mb-1">
                  Deterministic Seed
                </label>
                <input
                  type="number"
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-800 rounded px-2.5 py-1.5 text-xs text-slate-200"
                  disabled={isPending}
                />
                <p className="text-[10px] text-slate-500 mt-1">
                  Same seed + batch size reproduces identical synthetic data and outcomes.
                </p>
              </div>

              <Button
                variant="primary"
                size="sm"
                className="w-full"
                leftIcon={<Play className="w-3.5 h-3.5" />}
                isLoading={isPending}
                onClick={handleRun}
              >
                Run Simulation
              </Button>
            </div>
          </Card>

          {data && (
            <Card title="Batch Identity" subtitle="Execution metadata">
              <div className="space-y-2 text-[11px] font-mono">
                <div className="flex justify-between">
                  <span className="text-slate-500">Mode</span>
                  <span className="text-amber-300">{data.mode}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Batch ID</span>
                  <span className="text-slate-300">{data.batch_id.slice(0, 13)}...</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Seed</span>
                  <span className="text-slate-300">{data.seed}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Records</span>
                  <span className="text-slate-300">{data.total_records}</span>
                </div>
              </div>
            </Card>
          )}
        </div>

        <div className="lg:col-span-2 space-y-6">
          <Card title="Projected Recovery Impact" subtitle="Measured outcome of the executed batch">
            {isPending ? (
              <div className="py-10">
                <LoadingSpinner message="Running batch through ML → Agent → Policy → Executor pipeline..." />
              </div>
            ) : isError ? (
              <EmptyState
                icon={<AlertTriangle className="w-6 h-6 text-rose-400" />}
                title="Simulation failed"
                description={
                  (error as any)?.response?.data?.message ||
                  (error as Error)?.message ||
                  "The simulation request could not be completed. Please try again."
                }
                action={
                  <Button variant="outline" size="sm" onClick={handleRun}>
                    Retry
                  </Button>
                }
              />
            ) : !data ? (
              <EmptyState
                icon={<SlidersHorizontal className="w-6 h-6 text-blue-400" />}
                title="Simulator Workspace Ready"
                description="Adjust the batch size and seed on the left and trigger 'Run Simulation' to evaluate real measured revenue recovery lift across a synthetic test set."
              />
            ) : (
              <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                <div className="p-3 rounded border border-slate-800 bg-slate-950/40">
                  <div className="text-[10px] uppercase text-slate-500 mb-1">Revenue at Risk</div>
                  <div className="text-base font-bold font-mono text-white">
                    {formatCurrency(data.revenue_at_risk)}
                  </div>
                </div>
                <div className="p-3 rounded border border-slate-800 bg-slate-950/40">
                  <div className="text-[10px] uppercase text-slate-500 mb-1">Recovered Revenue</div>
                  <div className="text-base font-bold font-mono text-emerald-400">
                    {formatCurrency(data.recovered_revenue)}
                  </div>
                </div>
                <div className="p-3 rounded border border-slate-800 bg-slate-950/40">
                  <div className="text-[10px] uppercase text-slate-500 mb-1">Recovery Rate</div>
                  <div className="text-base font-bold font-mono text-blue-300">
                    {data.recovery_rate_percentage.toFixed(2)}%
                  </div>
                </div>
                <div className="p-3 rounded border border-slate-800 bg-slate-950/40">
                  <div className="text-[10px] uppercase text-slate-500 mb-1">Successful Recoveries</div>
                  <div className="text-base font-bold font-mono text-white">
                    {data.successful_recoveries}
                  </div>
                </div>
                <div className="p-3 rounded border border-slate-800 bg-slate-950/40">
                  <div className="text-[10px] uppercase text-slate-500 mb-1">Blocked Actions</div>
                  <div className="text-base font-bold font-mono text-rose-300">
                    {data.blocked_actions}
                  </div>
                </div>
                <div className="p-3 rounded border border-slate-800 bg-slate-950/40">
                  <div className="text-[10px] uppercase text-slate-500 mb-1">Human Approvals</div>
                  <div className="text-base font-bold font-mono text-amber-300">
                    {data.human_approvals}
                  </div>
                </div>
              </div>
            )}
          </Card>

          {data && (
            <Card title="Dimensional Breakdowns" subtitle="Performance by recovery action and failure code">
              <div className="space-y-6">
                <BreakdownTable title="By Recovery Action" data={data.breakdown_by_action} />
                <BreakdownTable title="By Failure Code" data={data.breakdown_by_failure_code} />
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};
