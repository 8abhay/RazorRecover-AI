import React from "react";
import ReactECharts from "echarts-for-react";
import { AlertOctagon, BarChart3, Play, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { Button } from "../components/common/Button";
import { Badge } from "../components/common/Badge";
import { SyntheticDataNotice } from "../components/common/SyntheticDataNotice";
import { useLatestSimulation } from "../services/simulationApi";
import { BreakdownItem } from "../types/simulation";

const formatCurrency = (value: number): string =>
  `₹ ${value.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const formatLabel = (key: string): string =>
  key
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");

const buildFailureCodeChart = (breakdown: Record<string, BreakdownItem>) => {
  const entries = Object.entries(breakdown);
  return {
    backgroundColor: "transparent",
    tooltip: { trigger: "item" },
    legend: {
      top: "bottom",
      textStyle: { color: "#94a3b8", fontSize: 10 },
    },
    series: [
      {
        name: "Failed Revenue",
        type: "pie",
        radius: ["45%", "70%"],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: "#0f172a", borderWidth: 2 },
        label: { color: "#cbd5e1", fontSize: 10 },
        data: entries.map(([code, stats]) => ({
          name: formatLabel(code),
          value: stats.total_revenue,
        })),
      },
    ],
    color: ["#f43f5e", "#f59e0b", "#3b82f6", "#a855f7", "#10b981", "#64748b"],
  };
};

const buildActionChart = (breakdown: Record<string, BreakdownItem>) => {
  const entries = Object.entries(breakdown);
  return {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    grid: { left: 60, right: 20, top: 30, bottom: 40 },
    xAxis: {
      type: "category",
      data: entries.map(([action]) => formatLabel(action)),
      axisLabel: { color: "#94a3b8", fontSize: 9, interval: 0, rotate: 20 },
      axisLine: { lineStyle: { color: "#334155" } },
    },
    yAxis: {
      type: "value",
      name: "Recovery Rate (%)",
      nameTextStyle: { color: "#64748b", fontSize: 10 },
      axisLabel: { color: "#94a3b8", fontSize: 10 },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    series: [
      {
        name: "Recovery Rate",
        type: "bar",
        barWidth: "45%",
        itemStyle: { color: "#10b981", borderRadius: [4, 4, 0, 0] },
        data: entries.map(([, stats]) => Number((stats.recovery_rate * 100).toFixed(2))),
      },
    ],
  };
};

export const AnalyticsPage: React.FC = () => {
  const { data: simulation, isLoading } = useLatestSimulation();

  return (
    <div>
      <PageHeader
        title="Revenue & Failure Analytics"
        subtitle="Failure code distribution, recovery success rates, and revenue optimization metrics."
        badge={<Badge variant="info">ANALYTICS ENGINE</Badge>}
        breadcrumbs={["RazorRecover", "Analytics"]}
      />

      {isLoading ? null : !simulation ? (
        <Card className="mb-6">
          <EmptyState
            icon={<AlertOctagon className="w-6 h-6 text-amber-400" />}
            title="No analytics data yet"
            description="Analytics are computed from the latest batch recovery simulation. Run a simulation to populate failure code distribution and recovery performance charts."
            action={
              <Link to="/simulation">
                <Button variant="primary" size="sm" leftIcon={<Play className="w-3.5 h-3.5" />}>
                  Go to Simulation Lab
                </Button>
              </Link>
            }
          />
        </Card>
      ) : (
        <>
          <SyntheticDataNotice />

          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <Card title="Total Failed Revenue">
              <div className="text-xl font-bold font-mono text-white">
                {formatCurrency(simulation.total_failed_revenue)}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                From {simulation.total_records} simulated events
              </div>
            </Card>
            <Card title="Recovered Revenue">
              <div className="text-xl font-bold font-mono text-emerald-400">
                {formatCurrency(simulation.recovered_revenue)}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {simulation.recovery_rate_percentage.toFixed(2)}% recovery rate
              </div>
            </Card>
            <Card title="Unrecovered Revenue">
              <div className="text-xl font-bold font-mono text-rose-300">
                {formatCurrency(simulation.unrecovered_revenue)}
              </div>
              <div className="text-xs text-slate-500 mt-1">Still at risk or abandoned</div>
            </Card>
            <Card title="Governance Actions">
              <div className="text-xl font-bold font-mono text-amber-300">
                {simulation.blocked_actions + simulation.human_approvals}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {simulation.blocked_actions} blocked · {simulation.human_approvals} human approvals
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card title="Failure Code Breakdown">
              {Object.keys(simulation.breakdown_by_failure_code).length === 0 ? (
                <EmptyState
                  icon={<BarChart3 className="w-6 h-6 text-blue-400" />}
                  title="No failure code data"
                  description="This simulation batch did not produce any failure code breakdown."
                />
              ) : (
                <ReactECharts
                  option={buildFailureCodeChart(simulation.breakdown_by_failure_code)}
                  style={{ height: 300 }}
                  notMerge
                />
              )}
            </Card>

            <Card title="Recovery Rate by Action">
              {Object.keys(simulation.breakdown_by_action).length === 0 ? (
                <EmptyState
                  icon={<TrendingUp className="w-6 h-6 text-emerald-400" />}
                  title="No action breakdown data"
                  description="This simulation batch did not produce any recovery action breakdown."
                />
              ) : (
                <ReactECharts
                  option={buildActionChart(simulation.breakdown_by_action)}
                  style={{ height: 300 }}
                  notMerge
                />
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
};
