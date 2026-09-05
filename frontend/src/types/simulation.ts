export interface BreakdownItem {
  count: number;
  total_revenue: number;
  recovered_revenue: number;
  successful_recoveries: number;
  recovery_rate: number;
}

export interface SimulationBatchRequest {
  merchant_id?: string;
  count?: number;
  seed?: number;
}

export interface SimulationBatchResult {
  simulation: boolean;
  mode: string;
  seed: number;
  batch_id: string;
  total_records: number;
  total_failed_revenue: number;
  revenue_at_risk: number;
  recovered_revenue: number;
  unrecovered_revenue: number;
  recovery_rate: number;
  recovery_rate_percentage: number;
  successful_recoveries: number;
  blocked_actions: number;
  human_approvals: number;
  breakdown_by_action: Record<string, BreakdownItem>;
  breakdown_by_failure_code: Record<string, BreakdownItem>;
}
