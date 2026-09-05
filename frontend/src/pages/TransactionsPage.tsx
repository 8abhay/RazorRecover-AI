import React from "react";
import { Filter, Search } from "lucide-react";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/common/Card";
import { Table, TableColumn } from "../components/common/Table";
import { Button } from "../components/common/Button";
import { Badge, BadgeVariant } from "../components/common/Badge";
import { Payment } from "../types/payment";

export const TransactionsPage: React.FC = () => {
  const columns: TableColumn<Payment>[] = [
    {
      header: "Payment ID",
      accessorKey: "id",
      cell: (item) => (
        <span className="font-mono text-slate-300">{item.id.slice(0, 8)}...</span>
      ),
    },
    {
      header: "Razorpay Reference",
      accessorKey: "razorpay_payment_id",
      cell: (item) => (
        <span className="font-mono text-slate-400">
          {item.razorpay_payment_id || "--"}
        </span>
      ),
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
      header: "Method",
      accessorKey: "payment_method",
      cell: (item) => (
        <span className="uppercase text-[11px] font-mono text-slate-400">
          {item.payment_method || "N/A"}
        </span>
      ),
    },
    {
      header: "Status",
      cell: (item) => {
        const variantMap: Record<string, BadgeVariant> = {
          captured: "success",
          recovered: "success",
          failed: "danger",
          pending: "warning",
          recovery_in_progress: "purple",
          abandoned: "neutral",
        };
        return (
          <Badge variant={variantMap[item.status] || "neutral"} size="sm">
            {item.status.toUpperCase()}
          </Badge>
        );
      },
    },
    {
      header: "Failure Code",
      accessorKey: "failure_code",
      cell: (item) => (
        <span className="font-mono text-rose-300 text-[11px]">
          {item.failure_code || "--"}
        </span>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title="Transaction Explorer"
        subtitle="Ingested payments, failure intelligence codes, and real-time lifecycle tracking."
        breadcrumbs={["RazorRecover", "Transactions"]}
        actions={
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              leftIcon={<Filter className="w-3.5 h-3.5" />}
            >
              Filter Status
            </Button>
          </div>
        }
      />

      <Card>
        {/* Search & Filter Bar */}
        <div className="flex items-center justify-between gap-4 mb-4">
          <div className="relative w-72">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              placeholder="Search by Payment ID or Order ID..."
              className="w-full bg-slate-950 border border-slate-800 rounded-md pl-9 pr-3 py-1.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>

        {/* Real Table with Clean Enterprise Empty State */}
        <Table<Payment>
          columns={columns}
          data={[]}
          emptyMessage="No transactions ingested yet"
          emptyDescription="As webhooks or payment events are ingested via /api/v1/events/ingest, they will appear here with full failure intelligence."
        />
      </Card>
    </div>
  );
};
