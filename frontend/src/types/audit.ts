export interface AuditLog {
  id: string;
  merchant_id?: string | null;
  actor_type: string;
  actor_id?: string | null;
  action: string;
  entity_type: string;
  entity_id?: string | null;
  model_version?: string | null;
  decision_metadata: Record<string, unknown>;
  created_at: string;
}
