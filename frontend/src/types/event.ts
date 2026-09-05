export type EventProcessingStatus =
  | "received"
  | "processing"
  | "processed"
  | "failed"
  | "duplicate_skipped";

export interface PaymentEvent {
  id: string;
  event_id: string;
  event_type: string;
  merchant_id?: string | null;
  payment_id?: string | null;
  external_payment_id?: string | null;
  idempotency_key: string;
  payload: Record<string, unknown>;
  processing_status: EventProcessingStatus;
  error_detail?: string | null;
  received_at: string;
  processed_at?: string | null;
  created_at: string;
}
