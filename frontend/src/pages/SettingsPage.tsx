import React from "react";
import { Save } from "lucide-react";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Badge } from "../components/common/Badge";

export const SettingsPage: React.FC = () => {
  return (
    <div>
      <PageHeader
        title="Merchant Policies & Integration"
        subtitle="Configure safety policies, rate limits, webhook endpoints, and API credentials."
        breadcrumbs={["RazorRecover", "Settings"]}
        actions={
          <Button
            variant="primary"
            size="sm"
            leftIcon={<Save className="w-3.5 h-3.5" />}
          >
            Save Changes
          </Button>
        }
      />

      <div className="space-y-6">
        {/* Safety Policy Engine Settings */}
        <Card
          title="Safety Policy Engine"
          subtitle="Guardrails to protect customer experience and prevent excessive retries"
          headerAction={<Badge variant="success">ENFORCED</Badge>}
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
            <div>
              <label className="block text-slate-300 font-medium mb-1">
                Maximum Auto-Retries per Transaction
              </label>
              <input
                type="number"
                defaultValue={3}
                className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-200"
              />
              <p className="text-[11px] text-slate-500 mt-1">
                Policy engine blocks actions exceeding this limit.
              </p>
            </div>

            <div>
              <label className="block text-slate-300 font-medium mb-1">
                Quiet Hours Constraint (Customer Outreach)
              </label>
              <input
                type="text"
                defaultValue="21:00 - 08:00 (IST)"
                disabled
                className="w-full bg-slate-950/60 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-400 font-mono"
              />
              <p className="text-[11px] text-slate-500 mt-1">
                WhatsApp / SMS outreach is automatically scheduled outside quiet hours.
              </p>
            </div>
          </div>
        </Card>

        {/* Razorpay Gateway Settings */}
        <Card
          title="Razorpay Gateway Integration"
          subtitle="Webhook endpoint and signature validation secrets"
          headerAction={<Badge variant="neutral">CONNECTED</Badge>}
        >
          <div className="space-y-4 text-xs">
            <div>
              <label className="block text-slate-300 font-medium mb-1">
                Webhook Ingestion URL
              </label>
              <input
                type="text"
                readOnly
                value="https://api.razorrecover.ai/api/v1/events/ingest"
                className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-300 font-mono"
              />
              <p className="text-[11px] text-slate-500 mt-1">
                Configure this URL in the Razorpay Merchant Dashboard for <code>payment.failed</code> events.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-slate-300 font-medium mb-1">
                  Razorpay Key ID
                </label>
                <input
                  type="text"
                  placeholder="rzp_test_..."
                  defaultValue="rzp_test_placeholder_key_id"
                  className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-300 font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-medium mb-1">
                  Webhook Secret (HMAC-SHA256)
                </label>
                <input
                  type="password"
                  value="••••••••••••••••••••••••"
                  readOnly
                  className="w-full bg-slate-950 border border-slate-800 rounded px-3 py-1.5 text-xs text-slate-300 font-mono"
                />
              </div>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
