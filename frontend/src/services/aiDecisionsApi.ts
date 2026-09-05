import { useAuditLogs } from "./auditApi";

export interface AIDecisionRecord {
  id: string;
  payment_id: string | null;
  recovery_action_id: string | null;
  selected_action: string | null;
  recovery_probability: number | null;
  confidence: number | null;
  policy_verdict: string | null;
  reasoning: string | null;
  execution_status: string | null;
  outcome: string | null;
  model_version: string | null;
  created_at: string;
}

/**
 * Derives the AI Decision stream from the existing, already-tested audit
 * trail (GET /audit/logs) rather than introducing a new backend endpoint.
 *
 * - `RECOVERY_DECISION_GENERATED` audit entries (actor_type=AI_AGENT) carry the
 *   ML/agent decision: selected_action, recovery_probability, confidence,
 *   policy_verdict, execution_status, outcome.
 * - `SAFETY_POLICY_ENFORCED` audit entries (actor_type=SAFETY_POLICY) carry the
 *   human-readable policy reasoning, keyed by recovery_action_id.
 *
 * They are joined client-side on recovery_action_id to present a single,
 * explainable decision row per payment.
 */
export const useAIDecisions = (pageSize = 25) => {
  const decisionsQuery = useAuditLogs({
    action: "RECOVERY_DECISION_GENERATED",
    page_size: pageSize,
  });
  const policyQuery = useAuditLogs({
    action: "SAFETY_POLICY_ENFORCED",
    page_size: pageSize,
  });

  const isLoading = decisionsQuery.isLoading || policyQuery.isLoading;
  const isError = decisionsQuery.isError || policyQuery.isError;
  const error = decisionsQuery.error || policyQuery.error;

  const reasonByRecoveryActionId = new Map<string, string>();
  (policyQuery.data?.items ?? []).forEach((log) => {
    const reason = log.decision_metadata?.["reason"];
    if (log.entity_id && typeof reason === "string" && reason.length > 0) {
      reasonByRecoveryActionId.set(log.entity_id, reason);
    }
  });

  const decisions: AIDecisionRecord[] = (decisionsQuery.data?.items ?? []).map(
    (log) => {
      const meta = log.decision_metadata || {};
      const recoveryActionId = (meta["recovery_action_id"] as string) ?? null;
      const policyVerdict = (meta["policy_verdict"] as string) ?? null;
      const fallbackReasoning = policyVerdict
        ? `Policy verdict: ${policyVerdict.replace(/_/g, " ")}`
        : null;

      return {
        id: log.id,
        payment_id: log.entity_id ?? null,
        recovery_action_id: recoveryActionId,
        selected_action: (meta["selected_action"] as string) ?? null,
        recovery_probability: (meta["recovery_probability"] as number) ?? null,
        confidence: (meta["confidence"] as number) ?? null,
        policy_verdict: policyVerdict,
        reasoning:
          (recoveryActionId &&
            reasonByRecoveryActionId.get(recoveryActionId)) ||
          fallbackReasoning,
        execution_status: (meta["execution_status"] as string) ?? null,
        outcome: (meta["outcome"] as string) ?? null,
        model_version: log.model_version ?? null,
        created_at: log.created_at,
      };
    }
  );

  return {
    decisions,
    isLoading,
    isError,
    error,
    refetch: () => {
      decisionsQuery.refetch();
      policyQuery.refetch();
    },
  };
};
