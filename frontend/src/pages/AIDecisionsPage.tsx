import React from "react";
import { AlertTriangle, Cpu } from "lucide-react";
import { PageHeader } from "../components/layout/PageHeader";
import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Badge, BadgeVariant } from "../components/common/Badge";
import { SyntheticDataNotice } from "../components/common/SyntheticDataNotice";
import { useAIDecisions } from "../services/aiDecisionsApi";

const verdictVariant = (verdict: string | null): BadgeVariant => {
  switch (verdict) {
    case "allow":
      return "success";
    case "block":
      return "danger";
    case "require_human_approval":
      return "warning";
    default:
      return "neutral";
  }
};

export const AIDecisionsPage: React.FC = () => {
  const { decisions, isLoading, isError, error, refetch } = useAIDecisions();

  return (
    <div>
      <PageHeader
        title="AI Decision Stream & Explainability"
        subtitle="Real stream of autonomous agent decisions, confidence levels, and rationale, sourced from the immutable audit trail."
        badge={<Badge variant="purple">AGENTIC CORE</Badge>}
        breadcrumbs={["RazorRecover", "AI Decisions"]}
      />

      <SyntheticDataNotice message="Decisions are generated as a byproduct of the batch recovery simulation pipeline (POST /simulate/batch), not from live merchant traffic." />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card
            title="Decision Audit Stream"
            subtitle="Transparent chain-of-thought rationale for each recovery action"
          >
            {isLoading ? (
              <div className="py-10">
                <LoadingSpinner message="Loading AI decisions..." />
              </div>
            ) : isError ? (
              <EmptyState
                icon={<AlertTriangle className="w-6 h-6 text-rose-400" />}
                title="Failed to load AI decisions"
                description={
                  (error as any)?.response?.data?.message ||
                  (error as Error)?.message ||
                  "Could not reach the audit trail service. Please try again."
                }
              />
            ) : decisions.length === 0 ? (
              <EmptyState
                icon={<Cpu className="w-6 h-6 text-purple-400" />}
                title="No AI decisions generated yet"
                description="Once failed payments are ingested or a simulation batch is run, the agent evaluates recovery probabilities and logs full explainability decisions here."
              />
            ) : (
              <div className="space-y-3">
                {decisions.map((decision) => (
                  <div
                    key={decision.id}
                    className="p-3.5 rounded border border-slate-800 bg-slate-950/40"
                  >
                    <div className="flex items-center justify-between gap-3 mb-2">
                      <span className="font-mono text-[11px] text-slate-400">
                        Payment {decision.payment_id ? `${decision.payment_id.slice(0, 8)}...` : "--"}
                      </span>
                      <div className="flex items-center gap-2">
                        {decision.policy_verdict && (
                          <Badge variant={verdictVariant(decision.policy_verdict)} size="sm">
                            {decision.policy_verdict.toUpperCase().replace(/_/g, " ")}
                          </Badge>
                        )}
                        <span className="text-[10px] text-slate-500 font-mono">
                          {new Date(decision.created_at).toLocaleString()}
                        </span>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-2 text-[11px]">
                      <div>
                        <div className="text-slate-500">Selected Action</div>
                        <div className="font-mono text-slate-200">
                          {decision.selected_action?.replace(/_/g, " ") || "--"}
                        </div>
                      </div>
                      <div>
                        <div className="text-slate-500">Recovery Probability</div>
                        <div className="font-mono text-emerald-400">
                          {decision.recovery_probability !== null
                            ? `${(decision.recovery_probability * 100).toFixed(1)}%`
                            : "--"}
                        </div>
                      </div>
                      <div>
                        <div className="text-slate-500">Confidence</div>
                        <div className="font-mono text-blue-300">
                          {decision.confidence !== null
                            ? `${(decision.confidence * 100).toFixed(1)}%`
                            : "--"}
                        </div>
                      </div>
                      <div>
                        <div className="text-slate-500">Outcome</div>
                        <div className="font-mono text-slate-200">
                          {decision.outcome?.replace(/_/g, " ") || "--"}
                        </div>
                      </div>
                    </div>

                    <div className="text-[11px] text-slate-400 border-t border-slate-800/70 pt-2 mt-2">
                      <span className="text-slate-500">Reasoning: </span>
                      {decision.reasoning || "No explicit reasoning recorded for this decision."}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        <div className="space-y-4">
          <Card title="Decision Engine Contracts" subtitle="Interface Specification">
            <div className="space-y-3 text-xs text-slate-300">
              <div className="p-2.5 rounded bg-slate-950/60 border border-slate-800">
                <div className="font-mono text-[11px] text-blue-400 font-semibold mb-1">
                  1. Input State
                </div>
                <div className="text-[11px] text-slate-400">
                  Payment amount, failure code, customer history, retry count.
                </div>
              </div>

              <div className="p-2.5 rounded bg-slate-950/60 border border-slate-800">
                <div className="font-mono text-[11px] text-purple-400 font-semibold mb-1">
                  2. ML Prediction Contract
                </div>
                <div className="text-[11px] text-slate-400">
                  Probability + Confidence + Model Version.
                </div>
              </div>

              <div className="p-2.5 rounded bg-slate-950/60 border border-slate-800">
                <div className="font-mono text-[11px] text-emerald-400 font-semibold mb-1">
                  3. Policy Enforcement
                </div>
                <div className="text-[11px] text-slate-400">
                  ALLOW / BLOCK / REQUIRE_HUMAN_APPROVAL verification.
                </div>
              </div>
            </div>
          </Card>

          {!isLoading && decisions.length > 0 && (
            <Card title="Stream Controls">
              <button
                onClick={() => refetch()}
                className="text-xs text-blue-400 hover:text-blue-300 font-medium"
              >
                Refresh decision stream
              </button>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};
