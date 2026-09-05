import React from "react";
import { AlertTriangle } from "lucide-react";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/common/Card";
import { Table, TableColumn } from "../components/common/Table";
import { EmptyState } from "../components/common/EmptyState";
import { Badge, BadgeVariant } from "../components/common/Badge";
import { SyntheticDataNotice } from "../components/common/SyntheticDataNotice";
import { usePayments } from "../services/paymentsApi";
import { useLatestSimulation } from "../services/simulationApi";
import { Payment } from "../types/payment";

const statusVariant: Record<string, BadgeVariant> = {
  captured: "success",
  recovered: "success",
  failed: "danger",
  pending: "warning",
  recovery_in_progress: "purple",
  abandoned: "neutral",
};

export const RecoveryPage: React.FC = () => {
  const inProgress = usePayments({ status: "recovery_in_progress", page_size: 20 });
  const recovered = usePayments({ status: "recovered", page_size: 20 });
  const abandoned = usePayments({ status: "abandoned", page_size: 1 });
  const { data: simulation } = useLatestSimulation();

  const isLoading = inProgress.isLoading || recovered.isLoading;
  const isError = inProgress.isError || recovered.isError;

  const communicationActionsCount = simulation
    ? Object.entries(simulation.breakdown_by_action)
        .filter(([action]) => action.startsWith("communication_"))
        .reduce((sum, [, stats]) => sum + stats.count, 0)
    : null;

  const smartRetryCount = simulation
    ? simulation.breakdown_by_action["smart_auto_retry"]?.count ?? 0
    : null;

  const jobs: Payment[] = [
    ...(inProgress.data?.items ?? []),
    ...(recovered.data?.items ?? []),
  ]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 15);

  const columns: TableColumn<Payment>[] = [
    {
      header: "Payment ID",
      cell: (item) => <span className="font-mono text-slate-300">{item.id.slice(0, 8)}...</span>,
    },
    {
      header: "Amount",
      cell: (item) => (
        <span className="font-mono font-medium text-slate-100">
          {item.currency} {item.amount.toFixed(2)}
        </span>
      ),
    },
    {
      header: "Status",
      cell: (item) => (
        <Badge variant={statusVariant[item.status] || "neutral"} size="sm">
          {item.status.toUpperCase()}
        </Badge>
      ),
    },
    {
      header: "Failure Code",
      cell: (item) => (
        <span className="font-mono text-rose-300 text-[11px]">{item.failure_code || "--"}</span>
      ),
    },
    {
      header: "Retry Count",
      accessorKey: "retry_count",
    },
    {
      header: "Updated",
      cell: (item) => (
        <span className="font-mono text-slate-400 text-[11px]">
          {new Date(item.updated_at).toLocaleString()}
        </span>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Recovery Execution Pipeline"
        subtitle="Live payment recovery state, sourced directly from GET /payments."
        badge={<Badge variant="purple">PIPELINE ENGINE</Badge>}
        breadcrumbs={["RazorRecover", "Recovery Pipeline"]}
      />

      <SyntheticDataNotice message="Payment records shown here are created by the batch recovery simulation (POST /simulate/batch) or manually ingested payment events — no live Razorpay traffic is involved." />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <Card title="Active Queue" subtitle="Payments in recovery_in_progress">
          <div className="text-2xl font-bold font-mono text-white">
            {inProgress.data?.pagination.total_count ?? "--"}
          </div>
          <div className="text-xs text-slate-400 mt-1">Pending dispatch</div>
        </Card>

        <Card title="Smart Retries" subtitle="From latest simulation batch">
          <div className="text-2xl font-bold font-mono text-white">
            {smartRetryCount ?? "--"}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {simulation ? "smart_auto_retry actions" : "Run a simulation to populate"}
          </div>
        </Card>

        <Card title="Outreach Dispatches" subtitle="WhatsApp / SMS / Email from latest batch">
          <div className="text-2xl font-bold font-mono text-white">
            {communicationActionsCount ?? "--"}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {simulation ? "communication actions" : "Run a simulation to populate"}
          </div>
        </Card>
      </div>

      <Card title="Active Recovery Jobs" subtitle={`${abandoned.data?.pagination.total_count ?? 0} abandoned payments`}>
        {isError ? (
          <EmptyState
            icon={<AlertTriangle className="w-6 h-6 text-rose-400" />}
            title="Failed to load recovery pipeline"
            description="Could not reach the payments service. Please try again."
          />
        ) : (
          <Table<Payment>
            columns={columns}
            data={jobs}
            isLoading={isLoading}
            emptyMessage="Recovery queue is currently empty"
            emptyDescription="When payment failures occur, the AI Decision Engine evaluates optimal recovery strategies and places actions in this execution queue."
          />
        )}
      </Card>
    </div>
  );
};
